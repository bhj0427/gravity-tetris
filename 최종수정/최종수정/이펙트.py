import random
import pygame
from 설정 import BLOCK_SIZE, GRID_WIDTH, SCREEN_HEIGHT, WHITE, YELLOW_GLOW, GREEN_GLOW


def get_korean_font(size: int, bold: bool = True):
    for name in ("malgun gothic", "맑은 고딕", "nanumgothic", "arial"):
        font = pygame.font.SysFont(name, size, bold=bold)
        if font is not None:
            return font
    return pygame.font.Font(None, size)


class LineFlashEffect:
    def __init__(self, rows, duration_ms=260):
        self.rows = rows
        self.start_time = pygame.time.get_ticks()
        self.duration_ms = duration_ms
        self.sparks = []

        for r in rows:
            y_center = r * BLOCK_SIZE + BLOCK_SIZE // 2
            for _ in range(28):
                self.sparks.append({
                    "x": random.uniform(0, GRID_WIDTH * BLOCK_SIZE),
                    "y": y_center + random.uniform(-10, 10),
                    "vx": random.uniform(-180, 180),
                    "vy": random.uniform(-140, 140),
                    "size": random.randint(2, 5),
                    "color": random.choice([(255, 255, 255), (255, 245, 150), (0, 245, 255)])
                })

    def is_done(self):
        return (pygame.time.get_ticks() - self.start_time) >= self.duration_ms

    def update_and_draw(self, surface, dt_sec, offset_x=0):
        elapsed = pygame.time.get_ticks() - self.start_time
        progress = min(1.0, elapsed / self.duration_ms)
        alpha = int(255 * (1.0 - progress))

        for r in self.rows:
            y = r * BLOCK_SIZE
            flash_surf = pygame.Surface((GRID_WIDTH * BLOCK_SIZE, BLOCK_SIZE), pygame.SRCALPHA)
            flash_surf.fill((255, 255, 240, min(230, int(alpha * 0.95))))
            surface.blit(flash_surf, (offset_x, y))

            core_h = max(4, int(BLOCK_SIZE * 0.45 * (1.0 - progress * 0.7)))
            core_y = y + (BLOCK_SIZE - core_h) // 2
            pygame.draw.rect(surface, (255, 255, 255), (offset_x, core_y, GRID_WIDTH * BLOCK_SIZE, core_h))

        for sp in self.sparks:
            sp["x"] += sp["vx"] * dt_sec
            sp["y"] += sp["vy"] * dt_sec
            if 0 <= sp["x"] <= GRID_WIDTH * BLOCK_SIZE and 0 <= sp["y"] <= SCREEN_HEIGHT:
                pygame.draw.circle(surface, sp["color"], (int(offset_x + sp["x"]), int(sp["y"])), sp["size"])


class FloatingScore:
    def __init__(self, points, center_x, center_y, duration_ms=850):
        self.text = f"+{points}"
        self.x = center_x
        self.y = center_y
        self.start_time = pygame.time.get_ticks()
        self.duration_ms = duration_ms
        self.font = get_korean_font(24, bold=True)
        self.outline_font = get_korean_font(24, bold=True)

    def is_done(self):
        return (pygame.time.get_ticks() - self.start_time) >= self.duration_ms

    def update_and_draw(self, surface, dt_sec, offset_x=0):
        elapsed = pygame.time.get_ticks() - self.start_time
        progress = min(1.0, elapsed / self.duration_ms)

        self.y -= 36 * dt_sec
        alpha = int(255 * (1.0 - progress ** 1.3))

        outline_surf = self.outline_font.render(self.text, True, (0, 0, 0))
        outline_surf.set_alpha(alpha)

        text_surf = self.font.render(self.text, True, YELLOW_GLOW)
        text_surf.set_alpha(alpha)

        rect = text_surf.get_rect(center=(int(offset_x + self.x), int(self.y)))

        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            surface.blit(outline_surf, (rect.x + dx, rect.y + dy))
        surface.blit(text_surf, rect)


class ThemeToast:
    """테마 전환 시 반투명 글씨로 행성 이름을 살짝 띄우는 연출"""
    def __init__(self, ko_name, en_name, accent_color=WHITE, duration_ms=1500):
        self.ko_name = ko_name
        self.en_name = en_name
        self.accent_color = accent_color
        self.start_time = pygame.time.get_ticks()
        self.duration_ms = duration_ms
        self.ko_font = get_korean_font(36, bold=True)
        self.en_font = get_korean_font(14, bold=True)

    def is_done(self):
        return (pygame.time.get_ticks() - self.start_time) >= self.duration_ms

    def draw(self, surface, board_w, board_h, offset_x=0):
        elapsed = pygame.time.get_ticks() - self.start_time
        progress = min(1.0, elapsed / self.duration_ms)

        if progress < 0.2:
            factor = progress / 0.2
        elif progress > 0.7:
            factor = (1.0 - progress) / 0.3
        else:
            factor = 1.0

        text_alpha = max(0, min(155, int(155 * factor)))
        sub_alpha = max(0, min(130, int(130 * factor)))

        ko_surf = self.ko_font.render(self.ko_name, True, WHITE)
        ko_surf.set_alpha(text_alpha)

        en_surf = self.en_font.render(self.en_name, True, self.accent_color)
        en_surf.set_alpha(sub_alpha)

        cy = int(board_h * 0.36 - (1.0 - factor) * 10)
        cx = offset_x + board_w // 2
        ko_rect = ko_surf.get_rect(center=(cx, cy))
        en_rect = en_surf.get_rect(center=(cx, cy + 28))

        surface.blit(ko_surf, ko_rect)
        surface.blit(en_surf, en_rect)


class StageBanner:
    def __init__(self, stage_num, planet_title, mission_text, accent_color=GREEN_GLOW, duration_ms=2100):
        self.title = f"STAGE {stage_num} - {planet_title}"
        self.subtitle = mission_text
        self.accent_color = accent_color
        self.start_time = pygame.time.get_ticks()
        self.duration_ms = duration_ms
        self.title_font = get_korean_font(20, bold=True)
        self.sub_font = get_korean_font(13, bold=True)

    def is_done(self):
        return (pygame.time.get_ticks() - self.start_time) >= self.duration_ms

    def draw(self, surface, board_w, board_h, offset_x=0):
        elapsed = pygame.time.get_ticks() - self.start_time
        progress = min(1.0, elapsed / self.duration_ms)

        if progress < 0.18:
            alpha = int(255 * (progress / 0.18))
        elif progress > 0.78:
            alpha = int(255 * ((1.0 - progress) / 0.22))
        else:
            alpha = 255

        banner_w = board_w - 16
        banner_h = 84
        bx = offset_x + 8
        by = board_h // 2 - banner_h // 2

        box_surf = pygame.Surface((banner_w, banner_h), pygame.SRCALPHA)
        box_surf.fill((12, 14, 22, min(220, int(alpha * 0.9))))
        pygame.draw.rect(box_surf, (*self.accent_color, alpha), (0, 0, banner_w, banner_h), 2)
        surface.blit(box_surf, (bx, by))

        cx = offset_x + board_w // 2
        t_surf = self.title_font.render(self.title, True, YELLOW_GLOW)
        t_surf.set_alpha(alpha)
        s_surf = self.sub_font.render(self.subtitle, True, WHITE)
        s_surf.set_alpha(alpha)

        surface.blit(t_surf, t_surf.get_rect(center=(cx, by + 27)))
        surface.blit(s_surf, s_surf.get_rect(center=(cx, by + 58)))
