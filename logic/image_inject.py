# image_inject
import re
import pdfplumber
from logic.image_session_hash import detect_session_by_hash

_PAT_SESSION = re.compile(r"제?\s*(?P<num>[1-4]|[ⅠⅡⅢⅣ])\s*교시")
_ROMAN = {"Ⅰ":"1","Ⅱ":"2","Ⅲ":"3","Ⅳ":"4"}

def _extract_session_from_text_head(text: str, head_lines: int = 10):
    head = "\n".join(text.splitlines()[:head_lines])
    m = _PAT_SESSION.search(head)
    if not m:
        return None
    s = m.group("num")
    return _ROMAN.get(s, s)  # 로마숫자 보정

def extract_text_with_session_by_hash(pdf_path: str, templates_dir: str, log_mismatch: bool = True) -> str:
    """
    1) 페이지 상단 텍스트에 교시가 있으면 그대로 사용 (텍스트 우선).
    2) 없으면 상단 이미지를 해시 매칭하여 '제 n 교시'를 주입.
    3) 둘 다 나오고 값이 다르면 텍스트를 채택(필요시 로그).
    """
    pages_text = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            sess_text = _extract_session_from_text_head(text)

            if sess_text:
                # 텍스트가 있으면 바로 사용 (그림도 있든 말든 텍스트 우선)
                pages_text.append(text)
                continue

            # 텍스트가 없을 때만 상단 헤더 이미지로 판별
            im = page.to_image(resolution=200).original
            w, h = im.size
            header = im.crop((0, 0, w, int(h * 0.22)))
            sess_img = detect_session_by_hash(header, templates_dir=templates_dir, threshold=12)

            if sess_img:
                # 주입 형태를 텍스트 규칙과 맞춤
                text = f"제 {sess_img} 교시\n" + text

            pages_text.append(text)

    return "\n".join(pages_text)
