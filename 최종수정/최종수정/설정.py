from pathlib import Path
import pygame

BASE_DIR = Path(__file__).resolve().parent
BG_DIR = BASE_DIR / "테마배경"
HIGHSCORE_FILE = BASE_DIR / "solo_scoreboard.json"

BLOCK_SIZE = 30
GRID_WIDTH = 10
GRID_HEIGHT = 20
SINGLE_PLAYER_WIDTH = BLOCK_SIZE * GRID_WIDTH + 220
SCREEN_WIDTH = SINGLE_PLAYER_WIDTH
SCREEN_HEIGHT = BLOCK_SIZE * GRID_HEIGHT

AUDIO_SAMPLE_RATE = 44100

LOCK_DELAY_MS = 500
MAX_LOCK_RESETS = 15
SOFT_DROP_INTERVAL_MS = 45
HORIZONTAL_REPEAT_DELAY_MS = 150
HORIZONTAL_REPEAT_INTERVAL_MS = 50
GRAVITY_WARNING_MS = 4500

BLACK = (18, 18, 18)
WHITE = (255, 255, 255)
GRAY = (60, 60, 60)
LIGHT_GRAY = (145, 150, 165)
RED = (230, 50, 50)
BLUE = (50, 150, 230)
YELLOW_GLOW = (255, 240, 90)
GREEN_GLOW = (0, 230, 118)
BORDER_COLOR = (30, 30, 30)
OBSTACLE_COLOR = (95, 100, 115)

COLORS = [
    (0, 229, 255),
    (255, 234, 0),
    (170, 0, 255),
    (0, 230, 118),
    (255, 23, 68),
    (41, 121, 255),
    (255, 145, 0),
]

SHAPES = [
    [[1, 1, 1, 1]],
    [[1, 1], [1, 1]],
    [[0, 1, 0], [1, 1, 1]],
    [[0, 1, 1], [1, 1, 0]],
    [[1, 1, 0], [0, 1, 1]],
    [[1, 0, 0], [1, 1, 1]],
    [[0, 0, 1], [1, 1, 1]],
]

DIFFICULTY_ORDER = ["EASY", "NORMAL", "HARD"]
DIFFICULTY_CONFIGS = {
    "EASY": {
        "label": "쉬움",
        "color": GREEN_GLOW,
        "fall_base_ms": 650,
        "fall_step_ms": 45,
        "fall_min_ms": 220,
        "gravity_base_ms": 75000,
        "gravity_step_ms": 7000,
        "gravity_min_ms": 40000,
        "obstacle_start_stage": 999,
        "score_mult": 0.8,
        "desc": "느린 낙하 및 긴 중력 반전 주기 (점수 x0.8)",
    },
    "NORMAL": {
        "label": "보통",
        "color": YELLOW_GLOW,
        "fall_base_ms": 500,
        "fall_step_ms": 55,
        "fall_min_ms": 120,
        "gravity_base_ms": 60000,
        "gravity_step_ms": 9000,
        "gravity_min_ms": 25000,
        "obstacle_start_stage": 3,
        "score_mult": 1.0,
        "desc": "균형 잡힌 중력과 행성 진행 속도 (점수 x1.0)",
    },
    "HARD": {
        "label": "어려움",
        "color": RED,
        "fall_base_ms": 340,
        "fall_step_ms": 45,
        "fall_min_ms": 85,
        "gravity_base_ms": 40000,
        "gravity_step_ms": 6000,
        "gravity_min_ms": 18000,
        "obstacle_start_stage": 2,
        "score_mult": 1.4,
        "desc": "빠른 낙하, 잦은 중력 반전 및 방해 블록 (점수 x1.4)",
    },
}

SOLO_STAGE_MISSIONS = (
    ("lines", 5, 7, 10),
    ("score", 1600, 2400, 3800),
    ("multi", 2, 3, 4),
    ("lines", 9, 12, 16),
    ("flips", 2, 3, 4),
    ("score", 3500, 5000, 7500),
    ("lines", 12, 16, 20),
    ("multi", 3, 4, 6),
    ("score", 5200, 7500, 11000),
)

SOLAR_STAGE_THEMES = [
    {
        "index": 1,
        "ko_name": "수성",
        "en_name": "MERCURY",
        "name": "수성 (MERCURY)",
        "bg_file": "1_수성.png",
        "story": "수성 궤도: 태양열 플레어 속 항로 개척",
        "board_bg": (24, 21, 20),
        "grid_line": (68, 62, 60),
        "border": (175, 160, 145),
        "box_bg": (36, 31, 30),
        "accent": (220, 195, 165),
    },
    {
        "index": 2,
        "ko_name": "금성",
        "en_name": "VENUS",
        "name": "금성 (VENUS)",
        "bg_file": "2_금성.png",
        "story": "금성 대기: 황금빛 구름층 돌파 작전",
        "board_bg": (30, 22, 12),
        "grid_line": (82, 64, 38),
        "border": (235, 180, 80),
        "box_bg": (45, 33, 18),
        "accent": (255, 205, 95),
    },
    {
        "index": 3,
        "ko_name": "지구",
        "en_name": "EARTH",
        "name": "지구 (EARTH)",
        "bg_file": "3_지구.png",
        "story": "지구 궤도: 푸른 행성 방어 그리드 안정화",
        "board_bg": (14, 24, 34),
        "grid_line": (42, 72, 98),
        "border": (95, 185, 255),
        "box_bg": (22, 36, 52),
        "accent": (95, 215, 255),
    },
    {
        "index": 4,
        "ko_name": "화성",
        "en_name": "MARS",
        "name": "화성 (MARS)",
        "bg_file": "4_화성.png",
        "story": "화성 전초기지: 붉은 모래폭풍과 유성 돌파",
        "board_bg": (32, 15, 14),
        "grid_line": (88, 46, 42),
        "border": (235, 100, 80),
        "box_bg": (48, 22, 20),
        "accent": (255, 120, 95),
    },
    {
        "index": 5,
        "ko_name": "목성",
        "en_name": "JUPITER",
        "name": "목성 (JUPITER)",
        "bg_file": "5_목성.png",
        "story": "목성 중력권: 거대 가스 행성의 중력 반전",
        "board_bg": (28, 20, 18),
        "grid_line": (78, 60, 54),
        "border": (225, 175, 130),
        "box_bg": (42, 30, 27),
        "accent": (255, 190, 135),
    },
    {
        "index": 6,
        "ko_name": "토성",
        "en_name": "SATURN",
        "name": "토성 (SATURN)",
        "bg_file": "6_토성.png",
        "story": "토성 고리: 얼음 소행성대 통과 미션",
        "board_bg": (26, 24, 16),
        "grid_line": (76, 70, 48),
        "border": (230, 205, 135),
        "box_bg": (38, 35, 24),
        "accent": (250, 225, 150),
    },
    {
        "index": 7,
        "ko_name": "천왕성",
        "en_name": "URANUS",
        "name": "천왕성 (URANUS)",
        "bg_file": "7_천왕성.png",
        "story": "천왕성 극지방: 기울어진 자전축과 한파",
        "board_bg": (13, 27, 30),
        "grid_line": (42, 78, 86),
        "border": (110, 220, 235),
        "box_bg": (20, 41, 46),
        "accent": (140, 245, 255),
    },
    {
        "index": 8,
        "ko_name": "해왕성",
        "en_name": "NEPTUNE",
        "name": "해왕성 (NEPTUNE)",
        "bg_file": "8_해왕성.png",
        "story": "해왕성 심우주: 초음속 돌풍과 심해 궤도",
        "board_bg": (14, 16, 36),
        "grid_line": (44, 52, 102),
        "border": (105, 135, 255),
        "box_bg": (22, 26, 54),
        "accent": (130, 160, 255),
    },
    {
        "index": 9,
        "ko_name": "태양",
        "en_name": "SUN",
        "name": "태양 (SUN)",
        "bg_file": "9_태양.png",
        "story": "태양 코어: 태양계 중심 항성 에너지 귀환",
        "board_bg": (34, 20, 10),
        "grid_line": (96, 62, 28),
        "border": (255, 200, 70),
        "box_bg": (48, 28, 14),
        "accent": (255, 230, 110),
    },
]


def lerp_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


class VisualThemeController:
    def __init__(self, board_w=BLOCK_SIZE * GRID_WIDTH, board_h=SCREEN_HEIGHT):
        self.board_w = board_w
        self.board_h = board_h
        self._bg_cache = {}

        initial = SOLAR_STAGE_THEMES[0]
        self.current = {
            k: v for k, v in initial.items()
            if k not in ("index", "ko_name", "en_name", "name", "bg_file", "story")
        }
        self._apply_meta(initial)
        self.target = dict(self.current)
        self.transition_speed = 4.5

    def _apply_meta(self, theme):
        self.current["index"] = theme["index"]
        self.current["ko_name"] = theme["ko_name"]
        self.current["en_name"] = theme["en_name"]
        self.current["name"] = theme["name"]
        self.current["story"] = theme["story"]
        self.current["bg_image"] = self._load_bg(theme["bg_file"])

    def _load_bg(self, filename):
        if filename in self._bg_cache:
            return self._bg_cache[filename]

        path = BG_DIR / filename
        if path.exists():
            img = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                img = img.convert()
            if img.get_size() != (self.board_w, self.board_h):
                img = pygame.transform.smoothscale(img, (self.board_w, self.board_h))
            self._bg_cache[filename] = img
            return img

        self._bg_cache[filename] = None
        return None

    def set_stage(self, stage_num):
        theme = SOLAR_STAGE_THEMES[(stage_num - 1) % len(SOLAR_STAGE_THEMES)]
        self.target = {
            k: v for k, v in theme.items()
            if k not in ("index", "ko_name", "en_name", "name", "bg_file", "story")
        }
        self.target["index"] = theme["index"]
        self.target["ko_name"] = theme["ko_name"]
        self.target["en_name"] = theme["en_name"]
        self.target["name"] = theme["name"]
        self.target["story"] = theme["story"]
        self._apply_meta(theme)

    def update(self, dt_sec):
        blend = min(1.0, dt_sec * self.transition_speed)
        for key in ("board_bg", "grid_line", "border", "box_bg", "accent"):
            self.current[key] = lerp_color(self.current[key], self.target[key], blend)
