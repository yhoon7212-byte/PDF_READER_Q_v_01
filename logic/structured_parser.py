# logic/structured_parser.py
# -*- coding: utf-8 -*-

import re
from typing import List, Dict, Any, Optional

# 로마 숫자 → 아라비아 숫자 (교시 표기 보정)
_ROMAN_MAP = {"Ⅰ": "1", "Ⅱ": "2", "Ⅲ": "3", "Ⅳ": "4"}

# 원형 숫자 → "N)" (세부 문항 표기 보정)
_CIRCLED = {
    "①": "1)", "②": "2)", "③": "3)", "④": "4)", "⑤": "5)",
    "⑥": "6)", "⑦": "7)", "⑧": "8)", "⑨": "9)", "⑩": "10)"
}

# ---------- helpers ----------
def _compile_list(patterns: List[str]) -> List[re.Pattern]:
    """패턴들을 개별 컴파일(이름 중복 충돌 방지)"""
    return [re.compile(p, re.MULTILINE) for p in (patterns or [])]

def _match_any(regex_list: List[re.Pattern], line: str):
    for r in regex_list:
        m = r.search(line)  # ✅ 줄 어디서든 매칭
        if m:
            return m
        
def _search_any(regex_list, line: str):
    """리스트 중 처음 'search'로 매칭되는 (match, regex) 반환"""
    for r in regex_list:
        m = r.search(line)   # ★ 기존 match → search
        if m:
            return m, r
    return None, None
# -----------------------------

def normalize_text(text: str) -> str:
    # 기호 표준화
    rep = {
        "．": ".", "。": ".", "∙": ".", "·": ".", "•": ".",
        "\r\n": "\n", "\r": "\n",
    }
    for a, b in rep.items():
        text = text.replace(a, b)

    # 로마 숫자 → 아라비아
    for k, v in _ROMAN_MAP.items():
        text = text.replace(k, v)

    # 원형 숫자 → "N)" 로 치환 (세부 문항 인식 강화)
    for k, v in _CIRCLED.items():
        text = text.replace(k, v)

    # 각 줄의 우측 공백 제거
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return text

_ZWS_RE = re.compile(r"[\u200b\u200c\u200d\u2009\u200a\u202f\u2060\ufeff]")

def _inject_line_breaks(text: str) -> str:
    """
    PDF 추출 텍스트에서 줄바꿈이 뭉개진 경우,
    '12. ' / '3) ' / '제123회' / '제 1 교시' 등의 토큰 앞에 개행을 삽입한다.
    - CRLF/NBSP/제로폭 공백 정규화
    - 세부 문항 개행은 줄 시작에서만 작동(오인식 완화)
    - 캡처치환 대신 lookahead 사용
    """
    # 0) 개행/공백 정규화
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _ZWS_RE.sub("", text)
    text = text.replace("\u00A0", " ")  # NBSP -> space

    # 1) 문제 번호: '12.' 앞에 개행
    text = re.sub(r"(?m)(?<!^)\s+(?=\d{1,3}\.\s+)", "\n", text)

    # 2) 세부 문항: '3)' 앞에 개행  ▶ 수정안 A (줄 시작에서만)
    #   - 직전 문자가 개행(\n)이고, 그 뒤에 2칸 이상 공백 후 '(또는 [)숫자)'가 올 때만 줄바꿈
    text = re.sub(r"(?m)(?<=\n)\s{2,}(?=(?:\(|\[)?\d{1,2}\)\s+)", "\n", text)

    # 3) 회차 헤더
    text = re.sub(r"(?m)(?<!^)\s+(?=제?\s*\d{1,3}\s*회(?:\s*차)?\b)", "\n", text)

    # 4) 교시 헤더
    text = re.sub(r"(?m)(?<!^)\s+(?=제?\s*(?:[1-4]|[ⅠⅡⅢⅣ])\s*교시\b)", "\n", text)

    # 5) 과도한 연속 개행 정리
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text

def _is_boundary_line(line: str, r_round, r_session, r_problem, r_detail) -> bool:
    """회차/교시/문제/세부 '시작' 라인인지 판단"""
    # 문제/세부는 '줄 시작'에서만 인정
    for p in r_problem:
        if p.match(line):
            return True
    for p in r_detail:
        if p.match(line):
            return True
    # 회차/교시는 줄 어디서든 허용 (헤더가 문장 중간에 있는 PDF 대비)
    for p in r_round:
        if p.search(line):
            return True
    for p in r_session:
        if p.search(line):
            return True
    return False

def _collapse_newlines_except_boundaries(text: str, r_round, r_session, r_problem, r_detail) -> str:
    """
    경계(회차/교시/문제/세부 시작)가 아닌 줄 앞의 개행은 공백으로 접는다.
    => 본문이 불필요하게 줄바꿈되어도 한 줄로 합쳐져 '세부 문항 전환' 착시 제거
    """
    lines = text.split("\n")
    if not lines:
        return text

    out = []
    buf = lines[0]
    for i in range(1, len(lines)):
        nxt = lines[i]
        if nxt.strip() and not _is_boundary_line(nxt, r_round, r_session, r_problem, r_detail):
            # 경계가 아니면 이전 줄과 합친다
            buf = (buf.rstrip() + " " + nxt.lstrip())
        else:
            out.append(buf)
            buf = nxt
    out.append(buf)
    return "\n".join(out)



def parse_hierarchical(full_text: str, rules: Dict[str, Any]) -> List[Dict[str, Any]]:
    # 1) 표준화 & 강제 개행
    text = normalize_text(full_text)
    text = _inject_line_breaks(text)

    # ⬇️ 정규식 준비를 먼저
    pat_years = [re.compile(p) for p in rules.get("patterns", {}).get("year", [])]
    r_round   = _compile_list(rules.get("headers", {}).get("round_line", []))
    r_session = _compile_list(rules.get("headers", {}).get("session_line", []))
    r_problem = _compile_list(rules.get("problem_line", []))
    r_detail  = _compile_list(rules.get("detail_line", []))

    # ⬇️ 경계가 아닌 개행을 모두 공백으로 접기 (핵심)
    text = _collapse_newlines_except_boundaries(text, r_round, r_session, r_problem, r_detail)

    # ⬇️ 이제 라인 단위 처리
    lines = text.splitlines()
    # 3) 년도(전역)
    year = ""
    for pr in pat_years:
        m = pr.search(text)
        if m and "year" in m.groupdict():
            year = m.group("year")
            break

    results: List[Dict[str, Any]] = []

    current_round = ""
    current_session = ""
    current_problem: Optional[Dict[str, Any]] = None
    current_detail_idx: Optional[int] = None  # 0-based

    def flush_problem():
        nonlocal current_problem
        if not current_problem:
            return
        # 비어있는 세부 문항 제거
        detail_items = [d.strip() for d in current_problem["detail_items"]]
        detail_items = [d for d in detail_items if d]
        results.append({
            "year": year,
            "round": current_problem["round"],
            "session": current_problem["session"],
            "number": current_problem["number"],
            "content": (current_problem["content"] or "").strip(),
            "detail_items": detail_items,
        })
        current_problem = None

    for raw in lines:
        line = raw.strip()
        if not line:
            continue

        # 4) 회차 헤더
        m = _match_any(r_round, line)
        if m and "round" in m.groupdict():
            flush_problem()
            current_round = m.group("round")
            current_session = ""
            current_detail_idx = None
            continue

        # 5) 교시 헤더
        m = _match_any(r_session, line)
        if m and "session" in m.groupdict():
            flush_problem()
            sess = m.group("session")
            sess = _ROMAN_MAP.get(sess, sess)  # 로마 숫자 보정
            current_session = sess
            current_detail_idx = None
            continue

        # 6) 문제 시작
        m = _match_any(r_problem, line)
        if m and "number" in m.groupdict():
            flush_problem()
            num = m.group("number")
            content = ""  # 안전 초기화
            # 어떤 패턴이 걸렸는지 모르니, 해당 패턴으로만 선행토큰 제거
            for r in r_problem:
                if r.match(line):
                    content = r.sub("", raw, count=1).strip()
                    break
            current_problem = {
                "round": current_round,
                "session": current_session,
                "number": num,
                "content": content,
                "detail_items": [],
            }
            current_detail_idx = None
            continue

        # 7) 세부 문항 시작  ▶ 교체
        if current_problem:
            m = None
            used = None
            for r in r_detail:
                mm = r.match(line)  # ★ 줄 시작에서만 인정 (search 대신 match)
                if mm and "dnum" in mm.groupdict():
                    m = mm
                    used = r
                    break

            if m:
                dnum = int(m.group("dnum"))  # 규칙: ^\s*(?P<dnum>\d{1,2})\s*\)\s+
                # ★ 번호 순차 가드: 현재까지 수집된 개수 + 1만 허용
                expected = len(current_problem["detail_items"]) + 1
                if 1 <= dnum <= 10 and dnum == expected:
                    # 필요한 만큼만 1개 확장
                    while len(current_problem["detail_items"]) < dnum:
                        current_problem["detail_items"].append("")
                    current_detail_idx = dnum - 1

                    # ★ 토큰 뒤부터 본문만 슬라이싱
                    start = m.end()
                    content = raw[start:].strip()

                    if content:
                        cur = current_problem["detail_items"][current_detail_idx]
                        current_problem["detail_items"][current_detail_idx] = (
                            cur + ("\n" if cur else "") + content
                        )
                    continue
                # dnum이 순차가 아니면 세부 문항으로 간주하지 않고 일반 줄로 처리(아래로 통과)

        # 8) 일반 줄: 현재 문맥에 붙임
        if current_problem:
            if current_detail_idx is not None:
                # 마지막 세부 문항에 이어붙임
                cur = current_problem["detail_items"][current_detail_idx]
                current_problem["detail_items"][current_detail_idx] = (cur + ("\n" if cur else "") + raw.strip())
            else:
                # 문제 본문에 이어붙임
                cur = current_problem["content"]
                current_problem["content"] = (cur + ("\n" if cur else "") + raw.strip())

    # 9) 마지막 문제 마감
    flush_problem()
    return results
