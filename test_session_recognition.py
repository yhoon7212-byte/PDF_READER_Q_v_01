# test_session_recognition.py
# 사용법 예)
#   python test_session_recognition.py "D:\path\시험지.pdf"
#
# 기능:
#  - pdfplumber로 페이지별 텍스트 추출
#  - 교시 패턴 매칭 결과를 줄번호/페이지번호와 함께 출력
#  - 요약 집계(페이지별/전체)까지 표시

import sys
import re
import pdfplumber
from collections import defaultdict

# ---- 교시 패턴 설정 ----------------------------------------------------------
# (A) 줄 어디서든 찾는 유연한 패턴
PAT_SESSION_FLEX = re.compile(r"제?\s*(?P<session>[1-4])\s*교시")

# (B) 라인 전체가 '제1교시' 같은 형식일 때만 잡는 엄격한 패턴
PAT_SESSION_STRICT = re.compile(r"^제?\s*(?P<session>[1-4])\s*교시$")

# (C) 로마숫자(Ⅰ~Ⅳ) 허용: normalize 선처리로 치환 후 (A) 사용 권장
_ROMAN_MAP = {"Ⅰ": "1", "Ⅱ": "2", "Ⅲ": "3", "Ⅳ": "4"}

def normalize_roman(s: str) -> str:
    for k, v in _ROMAN_MAP.items():
        s = s.replace(k, v)
    return s

# -----------------------------------------------------------------------------

def extract_text_lines(pdf_path: str):
    """페이지별로 줄 리스트 반환: [(page_no, [line1, line2, ...]), ...]"""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            # CRLF 정규화 및 줄단위 split
            lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
            pages.append((i, lines))
    return pages

def test_session_detection(pdf_path: str, strict: bool = False, use_roman_norm: bool = True):
    pattern = PAT_SESSION_STRICT if strict else PAT_SESSION_FLEX
    pages = extract_text_lines(pdf_path)

    total_hits = 0
    per_page_hits = defaultdict(int)

    print(f"\n[교시 인식 점검]\n- 파일: {pdf_path}\n- 모드: {'STRICT(^$)' if strict else 'FLEX'}"
          f"\n- 로마숫자 정규화: {'ON' if use_roman_norm else 'OFF'}\n")

    for page_no, lines in pages:
        for ln, raw in enumerate(lines, start=1):
            line = normalize_roman(raw) if use_roman_norm else raw
            m = pattern.search(line)  # FLEX: search / STRICT: 그래도 search로 충분
            if m:
                session = m.group("session")
                total_hits += 1
                per_page_hits[page_no] += 1
                # 앞뒤 자투리 문맥 보기 좋게 100자 제한
                preview = raw.strip()
                if len(preview) > 100:
                    preview = preview[:100] + " ..."
                print(f"[p.{page_no:>3} | line {ln:>4}] session={session} | {preview}")

    print("\n[요약]")
    if total_hits == 0:
        print("- 매칭 결과 없음 (패턴/모드/정규화 옵션을 바꿔 재시도하세요)")
    else:
        for p in sorted(per_page_hits):
            print(f"- p.{p}: {per_page_hits[p]} hit(s)")
        print(f"- 총 {total_hits} hit(s)")

def main():
    if len(sys.argv) < 2:
        print("사용법: python test_session_recognition.py <pdf_path> [--strict] [--no-roman]")
        return

    pdf_path = sys.argv[1]
    strict = "--strict" in sys.argv
    use_roman_norm = "--no-roman" not in sys.argv

    test_session_detection(pdf_path, strict=strict, use_roman_norm=use_roman_norm)

if __name__ == "__main__":
    main()
