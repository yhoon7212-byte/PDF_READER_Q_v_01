# header_hash
from PIL import Image
from typing import Tuple

def dhash(image: Image.Image, hash_size: int = 8) -> int:
    """
    Perceptual dHash (PIL만 사용).
    - 그레이스케일 → (hash_size+1) x hash_size 리사이즈
    - 가로 인접 픽셀 비교(bit)로 64비트 해시 생성
    """
    img = image.convert("L").resize((hash_size + 1, hash_size), Image.BILINEAR)
    bits = []
    pixels = list(img.getdata())
    for row in range(hash_size):
        row_start = row * (hash_size + 1)
        for col in range(hash_size):
            left = pixels[row_start + col]
            right = pixels[row_start + col + 1]
            bits.append(1 if right > left else 0)
    # bits → int
    v = 0
    for b in bits:
        v = (v << 1) | b
    return v

def hamming(a: int, b: int) -> int:
    x = a ^ b
    # 비트카운트
    cnt = 0
    while x:
        x &= x - 1
        cnt += 1
    return cnt
