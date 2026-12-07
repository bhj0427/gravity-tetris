import pygame
from 설정 import BASE_DIR, SOLAR_STAGE_THEMES
from 이펙트 import get_korean_font


class IntroCutscene:
    """게임 시작 직후 재생되는 태양계 스토리 오프닝 컷신"""
    SCENES = [
        (
            "SOLAR GRAVITY ANOMALY",
            "태양계 중력장이 반전되며 궤도가 흔들린다.",
            "파일럿, 중력 코어를 복원하기 위해 출격하라!",
            (95, 195, 255),
        ),
        (
            "MERCURY -> NEPTUNE",
            "수성·금성·지구·화성을 지나 거대 행성과 심우주로,",
            "뒤집히는 중력 속에서 블록을 정렬해 에너지를 모아라.",
            (255, 215, 110),
        ),
        (
            "FINAL DESTINATION: THE SUN",
            "모든 궤도를 돌파해 태양 코어에 도달하라.",
            "지금 중력 반전 테트리스 미션을 시작한다!",
            (0, 230, 118),
        ),
    ]

    def __init__(self, scene_duration_ms=2600):
        self.scene_duration_ms = scene_duration_ms
        self.scene_idx = 0
        self.scene_start = pygame.time.get_ticks()
        self.finished = False
        self.art_paths = [BASE_DIR / "컷신그림" / f"{n:02}.png" for n in (10, 11, 12)]
        self.art_cache = {}

        self.head_font = get_korean_font(18, bold=True)
        self.body_font = get_korean_font(15, bold=True)
        self.hint_font = get_korean_font(12, bold=True)

    def advance_or_skip(self, skip_all=False):
        if skip_all:
            self.finished = True
            return True

        self.scene_idx += 1
        self.scene_start = pygame.time.get_ticks()
        if self.scene_idx >= len(self.SCENES):
            self.finished = True
            return True
        return False

    def update(self):
        if self.finished:
            return
        elapsed = pygame.time.get_ticks() - self.scene_start
        if elapsed >= self.scene_duration_ms:
            self.scene_idx += 1
            self.scene_start = pygame.time.get_ticks()
            if self.scene_idx >= len(self.SCENES):
                self.finished = True

    def draw(self, surface, area_w, area_h, offset_x=0):
        if self.finished:
            return

        elapsed = pygame.time.get_ticks() - self.scene_start
        progress = min(1.0, elapsed / self.scene_duration_ms)

        if progress < 0.18:
            alpha = int(255 * (progress / 0.18))
        elif progress > 0.82:
            alpha = int(255 * ((1.0 - progress) / 0.18))
        else:
            alpha = 255

        surface.fill((8, 13, 29))
        panel_w = min(area_w - 40, 660, (area_h - 295) * 780 // 450)
        panel_h = panel_w * 450 // 780
        panel_x = offset_x + (area_w - panel_w) // 2
        art_path = self.art_paths[self.scene_idx]
        key = (art_path, panel_w)
        if key not in self.art_cache and art_path.is_file():
            self.art_cache[key] = pygame.transform.scale(
                pygame.image.load(str(art_path)).convert(), (panel_w, panel_h))
        art = self.art_cache.get(key)
        if art is not None:
            surface.blit(art, (panel_x, 82))
        pygame.draw.rect(surface, (72, 108, 151), (panel_x, 82, panel_w, panel_h), width=2)

        title, line1, line2, accent = self.SCENES[self.scene_idx]
        cx = offset_x + area_w // 2

        bar_w = min(560, area_w - 48)
        bar_x = offset_x + (area_w - bar_w) // 2
        bar_y = 46
        pygame.draw.rect(surface, (45, 50, 68), (bar_x, bar_y, bar_w, 6))
        fill_w = int(bar_w * ((self.scene_idx + progress) / len(self.SCENES)))
        pygame.draw.rect(surface, accent, (bar_x, bar_y, fill_w, 6))

        title_surf = self.head_font.render(title, True, accent)
        title_surf.set_alpha(alpha)

        line1_surf = self.body_font.render(line1, True, (255, 255, 255))
        line1_surf.set_alpha(alpha)

        line2_surf = self.body_font.render(line2, True, (255, 240, 120))
        line2_surf.set_alpha(alpha)

        cy = 82 + panel_h + 82
        surface.blit(title_surf, title_surf.get_rect(center=(cx, cy - 48)))
        surface.blit(line1_surf, line1_surf.get_rect(center=(cx, cy + 4)))
        surface.blit(line2_surf, line2_surf.get_rect(center=(cx, cy + 40)))

        hint1 = self.hint_font.render("SPACE / ENTER : 다음 컷", True, (180, 185, 200))
        hint2 = self.hint_font.render("S / ESC : 컷신 건너뛰기", True, (130, 135, 155))
        surface.blit(hint1, hint1.get_rect(center=(cx, area_h - 68)))
        surface.blit(hint2, hint2.get_rect(center=(cx, area_h - 44)))

# 테마 순서: 수성 → 금성 → 지구 → 화성 → 목성 → 토성 → 천왕성 → 해왕성 → 태양
STAGE_DIALOGUE = (
    "첫 항로에 진입했다. 태양 플레어를 피해 에너지를 모아라.",
    "황금빛 구름 아래서 중력 신호가 뒤집힌다.",
    "지구의 방어망이 흔들린다. 궤도 에너지를 공급하라.",
    "붉은 모래폭풍을 뚫고 화성 전초기지에 도달하라.",
    "목성의 거대한 중력이 블록의 낙하 방향을 흔든다.",
    "얼음 파편이 휘도는 토성의 고리를 통과하라.",
    "기울어진 자전축 너머에서 다음 항로를 찾아라.",
    "푸른 폭풍을 돌파하면 태양으로 향하는 길이 열린다.",
    "태양 코어에 도달했다. 모은 에너지로 중력장을 복원하라!",
)


class StageCutscene(IntroCutscene):
    def __init__(self, stage, mission, player_label=""):
        super().__init__(scene_duration_ms=4200)
        index = (stage - 1) % len(SOLAR_STAGE_THEMES)
        theme = SOLAR_STAGE_THEMES[index]
        prefix = f"{player_label} | " if player_label else ""
        target = mission["target"]
        goal = {
            "lines": f"블록 {target}줄 제거",
            "score": f"이 스테이지에서 {target:,}점 획득",
            "multi": f"한 번에 2줄 이상 제거하기 · {target}회",
            "flips": f"중력 반전 {target}회 버티기",
        }[mission["type"]]
        self.SCENES = [(f"{prefix}STAGE {stage:02d} · {theme['ko_name']}",
                        STAGE_DIALOGUE[index], f"미션: {goal}", theme["accent"])]
        self.art_paths = [BASE_DIR / "컷신그림" / f"{index + 1:02}.png"]
