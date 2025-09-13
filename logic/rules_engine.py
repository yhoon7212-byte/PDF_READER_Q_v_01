# rules_engine.py

import re, yaml
from typing import Dict, Any, List, Tuple

def load_rules(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def extract_header_fields(text: str, rules: Dict[str, Any]) -> Dict[str, str]:
    out = {}
    pats = rules.get("patterns", {})
    for key, patterns in pats.items():
        for pat in patterns:
            m = re.search(pat, text, flags=re.MULTILINE)
            if m and key in m.groupdict():
                out[key] = m.group(key)
                break
    return out

def extract_number_and_content(block: str, rules: Dict[str, Any]) -> Tuple[str, str]:
    pats = rules.get("patterns", {})
    for key in ("number", "number_alt"):
        for pat in pats.get(key, []):
            m = re.match(pat, block.strip())
            if m and "number" in m.groupdict():
                number = m.group("number")
                content = re.sub(pat, "", block.strip(), count=1).strip()
                return number, content
    return "", block.strip()

def split_detail_items(content: str, rules: Dict[str, Any]) -> List[str]:
    detail_pats = [re.compile(p, re.MULTILINE) for p in rules.get("detail", [])]
    lines = content.splitlines()
    buckets = [[] for _ in range(10)]
    idx = -1
    for line in lines:
        hit = False
        for i, rp in enumerate(detail_pats):
            if rp.search(line.strip()):
                idx = i
                hit = True
                line = rp.sub("", line, count=1).strip()
                if line:
                    buckets[idx].append(line)
                break
        if not hit and idx >= 0:
            buckets[idx].append(line.strip())
    return ["\n".join(b).strip() for b in buckets]

def score_confidence(parsed: Dict[str, Any]) -> float:
    score = 0.0
    if parsed.get("number"): score += 0.3
    if parsed.get("content"): score += 0.3
    if parsed.get("detail_items") and any(parsed["detail_items"]): score += 0.2
    hdr = parsed.get("header", {})
    score += 0.2 * sum(1 for k in ("year", "round", "session") if hdr.get(k))
    return min(score, 1.0)
