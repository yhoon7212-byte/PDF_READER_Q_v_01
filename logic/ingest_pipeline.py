# logic/ingest_pipeline.py
import os, re, sys
from pathlib import Path
from typing import List
from logic.rules_engine import load_rules
from logic.structured_parser import parse_hierarchical
from logic.problem_model import Problem
from logic.image_inject import extract_text_with_session_by_hash  # ← 추가
from logic.pdf_reader import read_pdf_text                        # ← 기존 유지

def _default_templates_dir() -> Path:
    """pdf_ingest_test.py(= __main__) 기준으로 templates 폴더 경로를 만든다."""
    try:
        main_file = Path(sys.modules["__main__"].__file__).resolve()
        base_dir = main_file.parent
    except Exception:
        # REPL/특수 환경 대비: 현재 작업 디렉터리로 폴백
        base_dir = Path.cwd()
    tpl = base_dir / "templates"
    tpl.mkdir(parents=True, exist_ok=True)
    return tpl

def _has_template_images(tpl: Path) -> bool:
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    return any(p.suffix.lower() in exts for p in tpl.glob("*"))

def pdf_to_problems(
    pdf_path: str,
    rules_path: str,
    ai_provider: str = "none",
    templates_dir: str | None = None,
) -> List[Problem]:
    rules = load_rules(rules_path)

    # 1) templates 경로 자동결정(인자 없을 때)
    tpl_dir = Path(templates_dir) if templates_dir else _default_templates_dir()

    # 2) 템플릿 이미지가 있으면 이미지-해시 주입 사용, 없으면 기존 리더 사용
    if _has_template_images(tpl_dir):
        full = extract_text_with_session_by_hash(pdf_path, templates_dir=str(tpl_dir))
    else:
        full = read_pdf_text(pdf_path, rules=rules)

    parsed = parse_hierarchical(full, rules)

    # ★ 연도 보강: parsed[0]["year"]가 비면 파일명에서 (20xx년) 추출
    if parsed and not parsed[0].get("year"):
        m = re.search(r"(20\d{2})\s*년", os.path.basename(pdf_path))
        if m:
            for it in parsed:
                it["year"] = m.group(1)

    problems: List[Problem] = []
    for item in parsed:
        problems.append(Problem(
            year=item.get("year", ""),
            round=item.get("round", ""),
            session=item.get("session", ""),
            number=item.get("number", ""),
            content=item.get("content", ""),
            main_category="",
            sub_category="",
            name_category="",
            detail_items="\n".join(item.get("detail_items", [])),
            table="",
            image="",
        ))
    return problems
