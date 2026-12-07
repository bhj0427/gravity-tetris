import random
import pygame
from 설정 import (
    BLOCK_SIZE,
    COLORS,
    DIFFICULTY_CONFIGS,
    GRAVITY_WARNING_MS,
    GRID_HEIGHT,
    GRID_WIDTH,
    LOCK_DELAY_MS,
    MAX_LOCK_RESETS,
    OBSTACLE_COLOR,
    SHAPES,
    SOLO_STAGE_MISSIONS,
    DIFFICULTY_ORDER,
)
from 이펙트 import FloatingScore, LineFlashEffect, StageBanner, ThemeToast


class Tetris:
    def __init__(self, theme_ctrl, sounds, difficulty="NORMAL", player_label="1P", solo_missions=False):
        self.theme_ctrl = theme_ctrl
        self.sounds = sounds
        self.player_label = player_label
        self.solo_missions = solo_missions
        self.difficulty = difficulty
        self.diff_cfg = DIFFICULTY_CONFIGS[difficulty]

        self.grid = [[0 for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.score = 0
        self.lines_cleared_total = 0
        self.stage = 1
        if hasattr(self.theme_ctrl, "set_stage"):
            self.theme_ctrl.set_stage(self.stage)
        target_theme = getattr(self.theme_ctrl, "target", None) or getattr(self.theme_ctrl, "current", None) or {
            "ko_name": "수성",
            "en_name": "MERCURY",
            "name": "수성 (MERCURY)",
            "accent": (220, 195, 165),
        }
        self.theme_toast = ThemeToast(
            target_theme["ko_name"],
            target_theme["en_name"],
            accent_color=target_theme["accent"],
        )

        self.stage_start_score = 0
        self.stage_lines = 0
        self.stage_multi_clears = 0
        self.stage_flips = 0

        self.gravity_dir = 1
        now = pygame.time.get_ticks()
        self.last_gravity_switch = now
        self.game_start_time = now

        self.bag = []
        self.shape, self.color = self._draw_piece()
        self.next_shape, self.next_color = self._draw_piece()
        self.hold_shape = None
        self.hold_color = None
        self.can_hold = True

        self.current_x = GRID_WIDTH // 2 - len(self.shape[0]) // 2
        self.current_y = 0 if self.gravity_dir == 1 else GRID_HEIGHT - len(self.shape)

        self.game_over = False
        self.effects = []
        self.floating_scores = []
        self.stage_banner = None
        self.pending_high_tone = None

        self.lock_timer = None
        self.lock_resets = 0
        self.pending_garbage = 0

    def _draw_piece(self):
        if not self.bag:
            self.bag = list(range(len(SHAPES)))
            random.shuffle(self.bag)
        idx = self.bag.pop()
        return [row[:] for row in SHAPES[idx]], COLORS[idx]

    def set_difficulty(self, difficulty):
        self.difficulty = difficulty
        self.diff_cfg = DIFFICULTY_CONFIGS[difficulty]

    def reset_timers(self):
        now = pygame.time.get_ticks()
        self.last_gravity_switch = now
        self.game_start_time = now
        self.lock_timer = None
        self.lock_resets = 0

    def shift_timers(self, delta_ms):
        self.last_gravity_switch += delta_ms
        self.game_start_time += delta_ms
        if self.lock_timer is not None:
            self.lock_timer += delta_ms

    def get_fall_speed_ms(self):
        cfg = self.diff_cfg
        speed = cfg["fall_base_ms"] - (self.stage - 1) * cfg["fall_step_ms"]
        return max(cfg["fall_min_ms"], speed)

    def get_gravity_interval_ms(self):
        cfg = self.diff_cfg
        interval = cfg["gravity_base_ms"] - (self.stage - 1) * cfg["gravity_step_ms"]
        return max(cfg["gravity_min_ms"], interval)

    def get_remaining_ms(self):
        elapsed = pygame.time.get_ticks() - self.last_gravity_switch
        return max(0, self.get_gravity_interval_ms() - elapsed)

    def get_remaining_time(self):
        return (self.get_remaining_ms() + 999) // 1000

    def get_gravity_warning_state(self):
        rem_ms = self.get_remaining_ms()
        warn_window = min(GRAVITY_WARNING_MS, self.get_gravity_interval_ms())
        if warn_window <= 0 or rem_ms > warn_window:
            return None
        urgency = max(0.0, min(1.0, 1.0 - (rem_ms / warn_window)))
        return {
            "rem_ms": rem_ms,
            "rem_sec": (rem_ms + 999) // 1000,
            "urgency": urgency,
            "next_dir": -self.gravity_dir,
        }

    def _format_mission_label(self, kind, target):
        labels = {
            "lines": f"{target}줄 제거하기",
            "score": f"+{target:,}점 획득하기",
            "multi": f"2줄 이상 동시 제거 {target}회",
            "flips": f"중력 반전 {target}회 버티기",
        }
        return labels[kind]

    def get_current_mission(self, stage=None):
        stage = self.stage if stage is None else stage
        if self.solo_missions:
            cycle, index = divmod(stage - 1, len(SOLO_STAGE_MISSIONS))
            kind, *targets = SOLO_STAGE_MISSIONS[index]
            base = targets[DIFFICULTY_ORDER.index(self.difficulty)]
            step = max(1, base // 4)
            target = base + cycle * step
            return {"type": kind, "target": target, "label": self._format_mission_label(kind, target)}
        missions = [
            {"type": "lines", "target": 4},
            {"type": "score", "target": 1200},
            {"type": "multi", "target": 1},
            {"type": "lines", "target": 6},
            {"type": "flips", "target": 1},
            {"type": "score", "target": 2000},
        ]
        m = dict(missions[(stage - 1) % len(missions)])
        m["target"] = int(m["target"] * (1.0 + (stage - 1) * 0.15)) if m["type"] != "flips" else m["target"]
        m["label"] = self._format_mission_label(m["type"], m["target"])
        return m

    def get_mission_status_text(self):
        m = self.get_current_mission()
        if m["type"] == "lines":
            return f"{self.stage_lines} / {m['target']} 줄"
        if m["type"] == "score":
            return f"{max(0, self.score - self.stage_start_score):,} / {m['target']:,} 점"
        if m["type"] == "multi":
            return f"{self.stage_multi_clears} / {m['target']} 회"
        return f"{self.stage_flips} / {m['target']} 회"

    def is_stage_mission_cleared(self):
        m = self.get_current_mission()
        if m["type"] == "lines":
            return self.stage_lines >= m["target"]
        if m["type"] == "score":
            return (self.score - self.stage_start_score) >= m["target"]
        if m["type"] == "multi":
            return self.stage_multi_clears >= m["target"]
        return self.stage_flips >= m["target"]

    def valid_position(self, shape, x, y):
        for r_idx, row in enumerate(shape):
            for c_idx, val in enumerate(row):
                if val:
                    nx = x + c_idx
                    ny = y + r_idx
                    if nx < 0 or nx >= GRID_WIDTH or ny < 0 or ny >= GRID_HEIGHT:
                        return False
                    if self.grid[ny][nx]:
                        return False
        return True

    def _is_supported_on_surface(self):
        return not self.valid_position(self.shape, self.current_x, self.current_y + self.gravity_dir)

    def _refresh_lock_state(self, allow_reset=True):
        if self._is_supported_on_surface():
            now = pygame.time.get_ticks()
            if self.lock_timer is None:
                self.lock_timer = now
            elif allow_reset and self.lock_resets < MAX_LOCK_RESETS:
                self.lock_timer = now
                self.lock_resets += 1
        else:
            self.lock_timer = None

    def move(self, dx, dy):
        if self.game_over:
            return False
        if self.valid_position(self.shape, self.current_x + dx, self.current_y + dy):
            self.current_x += dx
            self.current_y += dy
            self.sounds["move"].play()
            self._refresh_lock_state(allow_reset=True)
            return True
        return False

    def rotate(self):
        if self.game_over:
            return False
        rotated = [list(row) for row in zip(*self.shape[::-1])]
        for kick_x in (0, -1, 1, -2, 2):
            if self.valid_position(rotated, self.current_x + kick_x, self.current_y):
                self.shape = rotated
                self.current_x += kick_x
                self.sounds["rotate"].play()
                self._refresh_lock_state(allow_reset=True)
                return True
        return False

    def soft_drop_step(self):
        if self.game_over:
            return
        if self.valid_position(self.shape, self.current_x, self.current_y + self.gravity_dir):
            self.current_y += self.gravity_dir
            self.score += max(1, int(1 * self.diff_cfg["score_mult"]))
            self._refresh_lock_state(allow_reset=False)
        else:
            self._refresh_lock_state(allow_reset=False)

    def get_ghost_y(self):
        gy = self.current_y
        while self.valid_position(self.shape, self.current_x, gy + self.gravity_dir):
            gy += self.gravity_dir
        return gy

    def hard_drop(self):
        if self.game_over:
            return
        steps = 0
        while self.valid_position(self.shape, self.current_x, self.current_y + self.gravity_dir):
            self.current_y += self.gravity_dir
            steps += 1
        if steps > 0:
            self.score += int(steps * 2 * self.diff_cfg["score_mult"])
        self._lock_piece()

    def hold_piece(self):
        if self.game_over or not self.can_hold:
            return
        if self.hold_shape is None:
            self.hold_shape = [row[:] for row in self.shape]
            self.hold_color = self.color
            self.shape, self.color = self.next_shape, self.next_color
            self.next_shape, self.next_color = self._draw_piece()
        else:
            self.hold_shape, self.shape = [row[:] for row in self.shape], [row[:] for row in self.hold_shape]
            self.hold_color, self.color = self.color, self.hold_color

        self.current_x = GRID_WIDTH // 2 - len(self.shape[0]) // 2
        self.current_y = 0 if self.gravity_dir == 1 else GRID_HEIGHT - len(self.shape)
        self.can_hold = False
        self.lock_timer = None
        self.lock_resets = 0
        self.sounds["rotate"].play()

        if not self.valid_position(self.shape, self.current_x, self.current_y):
            self.game_over = True
            self.sounds["game_over"].play()

    def drop(self):
        if self.game_over:
            return
        if self.valid_position(self.shape, self.current_x, self.current_y + self.gravity_dir):
            self.current_y += self.gravity_dir
            self.lock_timer = None
        else:
            self._refresh_lock_state(allow_reset=False)

    def update_lock_delay(self):
        if self.game_over or self.lock_timer is None:
            return
        if not self._is_supported_on_surface():
            self.lock_timer = None
            return
        if (pygame.time.get_ticks() - self.lock_timer) >= LOCK_DELAY_MS:
            self._lock_piece()

    def add_garbage_lines(self, count):
        if self.game_over or count <= 0:
            return
        for _ in range(count):
            hole = random.randrange(GRID_WIDTH)
            garbage_row = [OBSTACLE_COLOR if c != hole else 0 for c in range(GRID_WIDTH)]
            if self.gravity_dir == 1:
                self.grid.pop(0)
                self.grid.append(garbage_row)
            else:
                self.grid.pop()
                self.grid.insert(0, garbage_row)

    def _clear_completed_rows(self, cleared_rows):
        cleared_set = set(cleared_rows)
        remaining = [row[:] for idx, row in enumerate(self.grid) if idx not in cleared_set]
        empty_rows = [[0 for _ in range(GRID_WIDTH)] for _ in range(len(cleared_rows))]

        if self.gravity_dir == 1:
            self.grid = empty_rows + remaining
        else:
            self.grid = remaining + empty_rows

    def _lock_piece(self):
        for r_idx, row in enumerate(self.shape):
            for c_idx, val in enumerate(row):
                if val:
                    gx = self.current_x + c_idx
                    gy = self.current_y + r_idx
                    if 0 <= gy < GRID_HEIGHT and 0 <= gx < GRID_WIDTH:
                        self.grid[gy][gx] = self.color

        self.sounds["lock"].play()
        self.lock_timer = None
        self.lock_resets = 0
        self.can_hold = True

        cleared_rows = [r for r in range(GRID_HEIGHT) if all(self.grid[r])]
        if cleared_rows:
            count = len(cleared_rows)
            self._clear_completed_rows(cleared_rows)

            base_pts = {1: 100, 2: 300, 3: 500, 4: 800}.get(count, count * 200)
            pts = int(base_pts * self.diff_cfg["score_mult"])
            self.score += pts
            self.lines_cleared_total += count
            self.stage_lines += count
            if count >= 2:
                self.stage_multi_clears += 1
                self.pending_garbage += count - 1

            cx = (self.current_x + len(self.shape[0]) / 2) * BLOCK_SIZE
            cy = (self.current_y + len(self.shape) / 2) * BLOCK_SIZE
            self.effects.append(LineFlashEffect(cleared_rows))
            self.floating_scores.append(FloatingScore(pts, cx, cy))
            self.sounds["clear"].play()

        self.check_stage_up()

        self.shape, self.color = self.next_shape, self.next_color
        self.next_shape, self.next_color = self._draw_piece()
        self.current_x = GRID_WIDTH // 2 - len(self.shape[0]) // 2
        self.current_y = 0 if self.gravity_dir == 1 else GRID_HEIGHT - len(self.shape)

        if not self.valid_position(self.shape, self.current_x, self.current_y):
            self.game_over = True
            self.sounds["game_over"].play()

    def _flip_and_settle_blocks_for_gravity(self):
        self.grid.reverse()

        if self.gravity_dir == 1:
            for c in range(GRID_WIDTH):
                write_r = GRID_HEIGHT - 1
                for r in range(GRID_HEIGHT - 1, -1, -1):
                    if self.grid[r][c]:
                        val = self.grid[r][c]
                        self.grid[r][c] = 0
                        self.grid[write_r][c] = val
                        write_r -= 1
        else:
            for c in range(GRID_WIDTH):
                write_r = 0
                for r in range(GRID_HEIGHT):
                    if self.grid[r][c]:
                        val = self.grid[r][c]
                        self.grid[r][c] = 0
                        self.grid[write_r][c] = val
                        write_r += 1

    def update_gravity(self):
        if self.game_over:
            return
        now = pygame.time.get_ticks()
        if (now - self.last_gravity_switch) >= self.get_gravity_interval_ms():
            self.last_gravity_switch = now
            self.gravity_dir *= -1
            self.stage_flips += 1
            self._flip_and_settle_blocks_for_gravity()

            self.current_y = GRID_HEIGHT - len(self.shape) - self.current_y
            self.current_y = max(0, min(GRID_HEIGHT - len(self.shape), self.current_y))

            if not self.valid_position(self.shape, self.current_x, self.current_y):
                self.current_y = 0 if self.gravity_dir == 1 else GRID_HEIGHT - len(self.shape)
                if not self.valid_position(self.shape, self.current_x, self.current_y):
                    self.game_over = True
                    self.sounds["game_over"].play()
                    return

            self.lock_timer = None
            self.lock_resets = 0
            self.sounds["gravity_flip"].play()
            self.check_stage_up()

    def _add_obstacle_row(self):
        hole = random.randrange(GRID_WIDTH)
        row = [OBSTACLE_COLOR if c != hole else 0 for c in range(GRID_WIDTH)]
        if self.gravity_dir == 1:
            self.grid.pop(0)
            self.grid.append(row)
        else:
            self.grid.pop()
            self.grid.insert(0, row)

    def check_stage_up(self):
        leveled_up = False
        while self.is_stage_mission_cleared() and not self.game_over:
            self.stage += 1
            leveled_up = True

            self.stage_start_score = self.score
            self.stage_lines = 0
            self.stage_multi_clears = 0
            self.stage_flips = 0

            if hasattr(self.theme_ctrl, "set_stage"):
                self.theme_ctrl.set_stage(self.stage)
            target_theme = getattr(self.theme_ctrl, "target", None) or getattr(self.theme_ctrl, "current", None) or {
                "ko_name": "수성",
                "en_name": "MERCURY",
                "name": "수성 (MERCURY)",
                "accent": (220, 195, 165),
            }
            self.theme_toast = ThemeToast(
                target_theme["ko_name"],
                target_theme["en_name"],
                accent_color=target_theme["accent"],
            )
            planet_name = target_theme["name"]
            next_mission = self.get_current_mission()["label"]
            self.stage_banner = StageBanner(
                self.stage,
                planet_name,
                f"목표: {next_mission}",
                accent_color=target_theme["accent"],
            )
            if self.stage >= self.diff_cfg["obstacle_start_stage"]:
                self._add_obstacle_row()

        if leveled_up:
            self.sounds["stage_up"].play()
