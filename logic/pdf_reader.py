# pdf_reader.py

from typing import List, Optional, Tuple
import re

import pdfplumber


def read_pdf_pages(
    pdf_path: str,
    keep_layout: bool = True,
    password: Optional[str] = None,
) -> List[str]:
    """
    PDF 각 페이지의 텍스트를 리스트로 반환.
    - keep_layout=True: pdfplumber 기본 레이아웃 기반 추출 (띄어쓰기/줄바꿈 최대 유지)
    """
    pages_text: List[str] = []
    open_kwargs = {}
    if password:
        open_kwargs["password"] = password

    with pdfplumber.open(pdf_path, **open_kwargs) as pdf:
        for page in pdf.pages:
            # pdfplumber는 layout 모드는 별도 플래그가 아니라 추출 알고리즘 특성.
            # page.extract_text(x_tolerance, y_tolerance)로 튜닝 가능.
            # 필요시 아래 tolerance 값을 조절하세요.
            text = page.extract_text() or ""
            pages_text.append(text)
    return pages_text


def clean_text(raw_text: str, rules: dict) -> str:
    """
    PDF 추출 텍스트에서 제외할 문구들을 제거하는 전처리
    """
    exclude_words = rules.get("exclude_words", [])

    # 단순 포함된 문구 제거
    for word in exclude_words:
        raw_text = raw_text.replace(word, "")

    return raw_text

def read_pdf_text(
    pdf_path: str,
    keep_layout: bool = True,
    password: Optional[str] = None,
    joiner: str = "\n\n",
    rules: Optional[dict] = None,  # ✅ rules 인자 추가
) -> str:
    """
    PDF 전체 텍스트를 하나의 문자열로 반환.
    전처리 옵션 포함.
    """
    pages = read_pdf_pages(pdf_path, keep_layout=keep_layout, password=password)
    text = joiner.join(pages)

    if rules:
        text = clean_text(text, rules)  # ✅ 전처리 실행

    return text

def split_into_problem_blocks(text: str, split_patterns: List[str]) -> List[str]:
    """
    기존 규칙 분할 함수와 호환되도록 유지.
    split_patterns 예) [r'^\s*\d+\)\s+', r'^\s*문제\s*\d+\s*[:.)]']
    여러 패턴을 하나의 멀티라인 분할기로 통합해 블록을 나눔.
    """
    if not text.strip():
        return []

    # 패턴들을 캡처 없이 OR로 묶고, 매치 지점 앞에 구분자 삽입 후 split
    # (문제 번호 라인 자체를 블록의 시작으로 유지하기 위함)
    combined = "|".join(f"(?:{p})" for p in split_patterns if p)
    if not combined:
        return [text]

    # 각 문제 시작 앞에 특수 토큰을 삽입한 뒤 split
    marker = "\n<<<__SPLIT_MARK__>>>\n"
    regex = re.compile(combined, flags=re.MULTILINE)

    def _inject_marker(m: re.Match) -> str:
        s = m.group(0)
        return marker + s

    marked = regex.sub(_inject_marker, text)
    blocks = [b.strip() for b in marked.split(marker) if b.strip()]
    return blocks


def detect_special_symbols(text: str) -> Tuple[int, List[str]]:
    """
    특수 기호/수식으로 추정되는 문자의 개수와 예시를 반환.
    - 규칙엔진/AI 추출기로 넘길지의 힌트로 사용할 수 있음.
    """
    # 필요에 따라 확장하세요(수식, 그리스 문자 등)
    special_pattern = r"[∑∫√≈≠≤≥±÷×°∞μΩαβγδλπσθΦφΔ□■○●※①-⑳Ⅰ-Ⅻ™®©‰→←↑↓↔⇔◆◇★☆▶▷◀◁ρ]"
    found = re.findall(special_pattern, text)
    return len(found), list(dict.fromkeys(found))  # 유니크 예시


__all__ = [
    "read_pdf_pages",
    "read_pdf_text",
    "split_into_problem_blocks",
    "detect_special_symbols",
]
