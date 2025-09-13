# image_session_hash
import os
from typing import Optional, Dict, Tuple
from PIL import Image, ImageOps
from logic.header_hash import dhash, hamming

def _load_templates(dir_path: str) -> Dict[str, int]:
    """
    dir_path 안에 session1.png ~ session4.png (또는 1.png~4.png) 를 두고 로드합니다.
    파일이 없으면 빈 dict 반환.
    """
    mapping = {}
    candidates = [
        ("1", ["session1.png", "1.png"]),
        ("2", ["session2.png", "2.png"]),
        ("3", ["session3.png", "3.png"]),
        ("4", ["session4.png", "4.png"]),
    ]
    for label, names in candidates:
        for name in names:
            p = os.path.join(dir_path, name)
            if os.path.exists(p):
                im = Image.open(p)
                # 약간의 좌우/상하 패딩 차이를 줄이려고 리사이즈 기준 맞춤
                im = ImageOps.grayscale(im).resize((600, 120))
                mapping[label] = dhash(im)
                break
    return mapping

def detect_session_by_hash(header_image, templates_dir: str, threshold: int = 12) -> Optional[str]:
    """
    header_image: PIL.Image (페이지 상단 크롭 이미지)
    templates_dir: 템플릿 이미지 폴더 경로
    threshold: 해밍거리 허용치 (작을수록 엄격; 8~16 범위에서 튜닝)
    반환: "1"~"4" 또는 None
    """
    tmaps = _load_templates(templates_dir)
    if not tmaps:
        return None

    # 헤더 이미지 전처리 및 동일 스케일 리사이즈
    im = ImageOps.grayscale(header_image).resize((600, 120))
    hv = dhash(im)

    best_label, best_dist = None, 1e9
    for label, hv_ref in tmaps.items():
        dist = hamming(hv, hv_ref)
        if dist < best_dist:
            best_label, best_dist = label, dist

    return best_label if best_dist <= threshold else None
