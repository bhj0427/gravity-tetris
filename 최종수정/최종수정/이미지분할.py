from pathlib import Path
import pygame

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "테마배경"

THEME_GRID_MAP = [
    ("수성", "MERCURY", (0, 1)),
    ("금성", "VENUS", (0, 2)),
    ("지구", "EARTH", (1, 0)),
    ("화성", "MARS", (1, 1)),
    ("목성", "JUPITER", (1, 2)),
    ("토성", "SATURN", (2, 0)),
    ("천왕성", "URANUS", (2, 1)),
    ("해왕성", "NEPTUNE", (2, 2)),
    ("태양", "SUN", (0, 0)),
]

def split_grid_image(src_path: Path, board_w: int = 300, board_h: int = 600):
    pygame.init()
    img = pygame.image.load(str(src_path))
    w, h = img.get_size()
    cell_w, cell_h = w // 3, h // 3
    OUT_DIR.mkdir(exist_ok=True)

    for idx, (ko_name, en_name, (r, c)) in enumerate(THEME_GRID_MAP, start=1):
        pad_x = max(2, int(cell_w * 0.03))
        pad_y = max(2, int(cell_h * 0.015))
        rect = pygame.Rect(c * cell_w + pad_x, r * cell_h + pad_y, cell_w - pad_x * 2, cell_h - pad_y * 2)
        cropped = img.subsurface(rect).copy()
        scaled = pygame.transform.smoothscale(cropped, (board_w, board_h))
        out_file = OUT_DIR / f"{idx}_{ko_name}.png"
        pygame.image.save(scaled, str(out_file))
        print(f"저장 완료: {out_file.name}")

    pygame.quit()

if __name__ == "__main__":
    for name in ("원본테마.jpg", "원본테마.png", "image_7acd62.jpg"):
        p = BASE_DIR / name
        if p.exists():
            split_grid_image(p)
            break
    else:
        print("원본테마.jpg 또는 원본테마.png 파일을 테트리스.py 폴더에 넣어주세요.")
