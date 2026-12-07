import math
import pygame
from 설정 import (
    BLOCK_SIZE,
    BLUE,
    BORDER_COLOR,
    DIFFICULTY_CONFIGS,
    DIFFICULTY_ORDER,
    GRAY,
    GREEN_GLOW,
    GRID_HEIGHT,
    GRID_WIDTH,
    LIGHT_GRAY,
    RED,
    SCREEN_HEIGHT,
    SINGLE_PLAYER_WIDTH,
    WHITE,
    YELLOW_GLOW,
)
from 이펙트 import get_korean_font


def draw_board_background(surface, board_w, board_h, t_colors, offset_x=0):
    bg_img = t_colors.get("bg_image")
    if bg_img is not None:
        surface.blit(bg_img, (offset_x, 0))
        dim_overlay = pygame.Surface((board_w, board_h), pygame.SRCALPHA)
        dim_overlay.fill((0, 0, 0, 75))
        surface.blit(dim_overlay, (offset_x, 0))
    else:
        pygame.draw.rect(surface, t_colors["board_bg"], (offset_x, 0, board_w, board_h))


def draw_block(surface, color, x, y, locking=False, offset_x=0):
    rect = (offset_x + x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
    pygame.draw.rect(surface, color, rect)
    pygame.draw.rect(surface, BORDER_COLOR, rect, 2)
    inner_rect = (rect[0] + 3, rect[1] + 3, BLOCK_SIZE - 6, BLOCK_SIZE - 6)
    pygame.draw.rect(
        surface,
        (min(255, color[0] + 40), min(255, color[1] + 40), min(255, color[2] + 40)),
        inner_rect,
        1
    )
    if locking:
        pygame.draw.rect(surface, YELLOW_GLOW, (rect[0] + 1, rect[1] + 1, rect[2] - 2, rect[3] - 2), 2)


def draw_ghost_block(surface, color, x, y, offset_x=0):
    ghost_surf = pygame.Surface((BLOCK_SIZE, BLOCK_SIZE), pygame.SRCALPHA)
    ghost_surf.fill((color[0], color[1], color[2], 55))
    surface.blit(ghost_surf, (offset_x + x * BLOCK_SIZE, y * BLOCK_SIZE))

    rect = (offset_x + x * BLOCK_SIZE + 1, y * BLOCK_SIZE + 1, BLOCK_SIZE - 2, BLOCK_SIZE - 2)
    pygame.draw.rect(
        surface,
        (min(255, color[0] + 50), min(255, color[1] + 50), min(255, color[2] + 50)),
        rect,
        2
    )


def draw_gravity_warning_overlay(surface, game, board_width, offset_x=0):
    warn = game.get_gravity_warning_state()
    if warn is None or game.game_over:
        return

    urgency = warn["urgency"]
    rem_sec = warn["rem_sec"]
    next_dir = warn["next_dir"]
    t_sec = pygame.time.get_ticks() / 1000.0
    pulse_freq = 5.0 + urgency * 10.0
    pulse = 0.5 + 0.5 * math.sin(t_sec * math.pi * 2.0 * pulse_freq)

    warn_color = (255, 95, 70) if next_dir == -1 else (90, 195, 255)
    border_alpha = int(85 + pulse * (135 + urgency * 35))

    border_surf = pygame.Surface((board_width, SCREEN_HEIGHT), pygame.SRCALPHA)
    thickness = 4 if urgency < 0.65 else 6
    pygame.draw.rect(border_surf, (*warn_color, border_alpha), (0, 0, board_width, SCREEN_HEIGHT), thickness)

    edge_h = 18
    edge_alpha = int(35 + pulse * (75 + urgency * 45))
    if next_dir == -1:
        pygame.draw.rect(border_surf, (*warn_color, edge_alpha), (0, 0, board_width, edge_h))
    else:
        pygame.draw.rect(border_surf, (*warn_color, edge_alpha), (0, SCREEN_HEIGHT - edge_h, board_width, edge_h))

    surface.blit(border_surf, (offset_x, 0))

    badge_w = board_width - 28
    badge_h = 34
    bx = offset_x + 14
    by = 12 if next_dir == 1 else SCREEN_HEIGHT - badge_h - 12

    badge_surf = pygame.Surface((badge_w, badge_h), pygame.SRCALPHA)
    bg_alpha = int(155 + pulse * 55)
    badge_surf.fill((16, 18, 28, bg_alpha))
    pygame.draw.rect(badge_surf, (*warn_color, min(255, border_alpha + 30)), (0, 0, badge_w, badge_h), 2, border_radius=6)

    gauge_pad = 5
    gauge_h = 4
    gauge_w = int((badge_w - gauge_pad * 2) * (1.0 - urgency))
    pygame.draw.rect(
        badge_surf,
        (*warn_color, min(255, border_alpha + 40)),
        (gauge_pad, badge_h - gauge_h - 3, max(0, gauge_w), gauge_h),
        border_radius=2,
    )
    surface.blit(badge_surf, (bx, by))

    dir_txt = "역중력 (↑) 반전 예고!" if next_dir == -1 else "정중력 (↓) 복귀 예고!"
    warn_font = get_korean_font(13, bold=True)
    label_surf = warn_font.render(f"{dir_txt}  {rem_sec}초", True, YELLOW_GLOW if pulse > 0.5 else WHITE)
    surface.blit(label_surf, label_surf.get_rect(center=(bx + badge_w // 2, by + 13)))


def draw_preview_box(surface, font, title, box_x, box_y, shape, color, theme_colors, dimmed=False):
    title_surf = font.render(title, True, LIGHT_GRAY)
    surface.blit(title_surf, (box_x, box_y - 21))

    box_rect = pygame.Rect(box_x, box_y, 150, 62)
    pygame.draw.rect(surface, theme_colors["box_bg"], box_rect)
    pygame.draw.rect(surface, theme_colors["border"], box_rect, 1)

    if shape is not None and color is not None:
        draw_color = (color[0] // 2, color[1] // 2, color[2] // 2) if dimmed else color
        shape_w = len(shape[0])
        shape_h = len(shape)
        p_x = box_x + (150 - shape_w * 17) // 2
        p_y = box_y + (62 - shape_h * 17) // 2

        for r_idx, row in enumerate(shape):
            for c_idx, val in enumerate(row):
                if val:
                    rect = (p_x + c_idx * 17, p_y + r_idx * 17, 16, 16)
                    pygame.draw.rect(surface, draw_color, rect)
                    pygame.draw.rect(surface, BORDER_COLOR, rect, 2)


def draw_difficulty_selector(surface, area_w, center_y, selected_diff, offset_x=0, solo_scoreboard=None):
    diff_font = get_korean_font(14, bold=True)
    info_font = get_korean_font(13, bold=True)
    best_font = get_korean_font(12, bold=True)
    cx = offset_x + area_w // 2

    header = diff_font.render("난이도 선택 (1~3 또는 좌우 방향키 / A, D)", True, LIGHT_GRAY)
    surface.blit(header, header.get_rect(center=(cx, center_y)))

    btn_w = 96
    btn_h = 32
    gap = 8
    total_w = btn_w * 3 + gap * 2
    start_x = offset_x + (area_w - total_w) // 2
    btn_y = center_y + 18

    for idx, key in enumerate(DIFFICULTY_ORDER):
        cfg = DIFFICULTY_CONFIGS[key]
        bx = start_x + idx * (btn_w + gap)
        rect = pygame.Rect(bx, btn_y, btn_w, btn_h)
        is_selected = (key == selected_diff)

        pygame.draw.rect(surface, (36, 42, 58) if is_selected else (24, 26, 34), rect)
        pygame.draw.rect(surface, cfg["color"] if is_selected else GRAY, rect, 2 if is_selected else 1)

        label_surf = diff_font.render(f"{idx + 1}. {cfg['label']}", True, cfg["color"] if is_selected else LIGHT_GRAY)
        surface.blit(label_surf, label_surf.get_rect(center=rect.center))

    desc_txt = info_font.render(
        DIFFICULTY_CONFIGS[selected_diff]["desc"],
        True,
        DIFFICULTY_CONFIGS[selected_diff]["color"]
    )
    surface.blit(desc_txt, desc_txt.get_rect(center=(cx, btn_y + 46)))

    if solo_scoreboard is not None:
        sec = solo_scoreboard.get(selected_diff, {})
        best_score = int(sec.get("best_score", 0))
        best_stage = int(sec.get("best_stage", 1))
        best_surf = best_font.render(
            f"1인 최고 기록 ({DIFFICULTY_CONFIGS[selected_diff]['label']}): {best_score:,}점  ·  최고 {best_stage}스테이지",
            True,
            YELLOW_GLOW,
        )
        surface.blit(best_surf, best_surf.get_rect(center=(cx, btn_y + 66)))


def draw_start_overlay(surface, area_w, area_h, selected_diff, player_mode="1P", offset_x=0, solo_scoreboard=None):
    overlay = pygame.Surface((area_w, area_h), pygame.SRCALPHA)
    overlay.fill((10, 10, 14, 222))
    surface.blit(overlay, (offset_x, 0))

    cx = offset_x + area_w // 2
    title_font = get_korean_font(25, bold=True)
    sub_font = get_korean_font(13, bold=True)
    info_font = get_korean_font(13, bold=True)
    blink_font = get_korean_font(15, bold=True)

    mode_names = {"1P": "1인 플레이", "2P": "로컬 2인 대전", "ONLINE": "온라인 대결"}
    title_1 = title_font.render("중력 반전 테트리스", True, BLUE)
    mode_txt = sub_font.render(f"모드: {mode_names.get(player_mode, player_mode)}   |   난이도를 선택하세요", True, YELLOW_GLOW)
    surface.blit(title_1, title_1.get_rect(center=(cx, 34)))
    surface.blit(mode_txt, mode_txt.get_rect(center=(cx, 62)))

    sb = solo_scoreboard if player_mode == "1P" else None
    draw_difficulty_selector(surface, area_w, 88, selected_diff, offset_x=offset_x, solo_scoreboard=sb)

    if player_mode == "2P":
        lines = [
            "1P: 방향키 + / 또는 RShift(홀드) + .(하드드롭)",
            "2P: WASD + E(홀드) + Space(하드드롭)",
            "P / ESC : 일시정지   |   M : 배경음 켜기/끄기",
            "ESC : 모드 선택으로 돌아가기   |   F11 : 전체화면",
        ]
        for idx, line in enumerate(lines):
            txt = info_font.render(line, True, WHITE)
            surface.blit(txt, txt.get_rect(center=(cx, 214 + idx * 25)))
    else:
        lines = [
            "좌 / 우 방향키 : 블록 이동 (꾹 누르면 연속 이동)",
            "아래 / 위 방향키 : 빠른 낙하 / 회전 (역중력 시 반대)",
            "Space : 즉시 낙하 (하드 드롭)   |   C / Shift : 홀드",
            "P / ESC : 일시정지   |   F11 : 전체화면   |   M : 배경음",
        ]
        for idx, line in enumerate(lines):
            txt = info_font.render(line, True, WHITE)
            surface.blit(txt, txt.get_rect(center=(cx, 212 + idx * 24)))

    if (pygame.time.get_ticks() // 500) % 2 == 0:
        start_txt = blink_font.render("ENTER: 게임 시작    /    ESC: 이전 화면", True, GREEN_GLOW)
        surface.blit(start_txt, start_txt.get_rect(center=(cx, 376)))


def draw_pause_overlay(surface, area_w, area_h, selected_diff, t_colors, offset_x=0):
    overlay = pygame.Surface((area_w, area_h), pygame.SRCALPHA)
    overlay.fill((8, 10, 16, 210))
    surface.blit(overlay, (offset_x, 0))

    cx = offset_x + area_w // 2
    title_font = get_korean_font(28, bold=True)
    info_font = get_korean_font(15, bold=True)

    pause_txt = title_font.render("일시정지", True, YELLOW_GLOW)
    planet_txt = info_font.render(t_colors["name"], True, t_colors["accent"])

    surface.blit(pause_txt, pause_txt.get_rect(center=(cx, 106)))
    surface.blit(planet_txt, planet_txt.get_rect(center=(cx, 144)))

    draw_difficulty_selector(surface, area_w, 192, selected_diff, offset_x=offset_x)

    resume_txt = info_font.render("P / ESC / ENTER : 게임 계속하기", True, GREEN_GLOW)
    restart_txt = info_font.render("R : 처음부터 다시 시작", True, WHITE)
    title_ret_txt = info_font.render("T : 첫 화면으로 이동", True, YELLOW_GLOW)
    surface.blit(resume_txt, resume_txt.get_rect(center=(cx, 312)))
    surface.blit(restart_txt, restart_txt.get_rect(center=(cx, 342)))
    surface.blit(title_ret_txt, title_ret_txt.get_rect(center=(cx, 372)))


def draw_solo_gameover_scoreboard(surface, area_w, area_h, run_summary, scoreboard):
    overlay = pygame.Surface((area_w, area_h), pygame.SRCALPHA)
    overlay.fill((8, 11, 20, 232))
    surface.blit(overlay, (0, 0))

    cx = area_w // 2
    diff_key = run_summary.get("difficulty", "NORMAL")
    diff_cfg = DIFFICULTY_CONFIGS.get(diff_key, DIFFICULTY_CONFIGS["NORMAL"])
    section = scoreboard.get(diff_key, {"best_score": 0, "best_stage": 1, "records": []})

    title_font = get_korean_font(24, bold=True)
    sub_font = get_korean_font(14, bold=True)
    row_font = get_korean_font(13, bold=True)
    hint_font = get_korean_font(14, bold=True)

    pygame.draw.rect(surface, (18, 25, 42), (cx - 230, 34, 460, 526), border_radius=10)
    pygame.draw.rect(surface, diff_cfg["color"], (cx - 230, 34, 460, 526), 2, border_radius=10)

    go_surf = title_font.render(f"1인 모드 게임 오버 · {diff_cfg['label']}", True, RED)
    surface.blit(go_surf, go_surf.get_rect(center=(cx, 66)))

    cur_surf = sub_font.render(
        f"이번 기록: {run_summary.get('score', 0):,}점  |  {run_summary.get('stage', 1)}스테이지  |  {run_summary.get('lines', 0)}줄",
        True,
        WHITE,
    )
    surface.blit(cur_surf, cur_surf.get_rect(center=(cx, 98)))

    badges = []
    if run_summary.get("new_best_score"):
        badges.append("최고 점수 갱신!")
    if run_summary.get("new_best_stage"):
        badges.append("최고 스테이지 갱신!")
    badge_txt = "  ★  ".join(badges) if badges else f"최고 점수 {section.get('best_score', 0):,}점  ·  최고 {section.get('best_stage', 1)}스테이지"
    badge_surf = row_font.render(badge_txt, True, YELLOW_GLOW)
    surface.blit(badge_surf, badge_surf.get_rect(center=(cx, 126)))

    header_surf = row_font.render(f"[{diff_cfg['label']} 난이도 TOP 기록]", True, diff_cfg["color"])
    surface.blit(header_surf, header_surf.get_rect(center=(cx, 162)))

    records = section.get("records", [])[:5]
    for idx in range(5):
        ry = 192 + idx * 44
        box_rect = pygame.Rect(cx - 202, ry - 14, 404, 36)
        is_current = (
            idx < len(records)
            and records[idx]["score"] == run_summary.get("score")
            and records[idx]["stage"] == run_summary.get("stage")
            and records[idx]["lines"] == run_summary.get("lines")
        )
        pygame.draw.rect(surface, (34, 46, 72) if is_current else (24, 32, 52), box_rect, border_radius=6)
        pygame.draw.rect(surface, YELLOW_GLOW if is_current else GRAY, box_rect, 1, border_radius=6)

        if idx < len(records):
            rec = records[idx]
            line = f"{idx + 1}위   {rec['score']:,}점   ·   {rec['stage']}스테이지   ·   {rec['lines']}줄   ({rec['date']})"
            col = YELLOW_GLOW if is_current else WHITE
        else:
            line = f"{idx + 1}위   --- 기록 없음 ---"
            col = LIGHT_GRAY

        r_surf = row_font.render(line, True, col)
        surface.blit(r_surf, r_surf.get_rect(center=(cx, ry + 4)))

    if (pygame.time.get_ticks() // 500) % 2 == 0:
        hint_surf = hint_font.render("ENTER / SPACE / ESC : 모드 선택 화면으로 이동", True, GREEN_GLOW)
        surface.blit(hint_surf, hint_surf.get_rect(center=(cx, 446)))


def _draw_single_player_panel(surface, game, t_colors, board_width, dt_sec, start_screen, paused, bgm_muted, offset_x=0):
    draw_board_background(surface, board_width, SCREEN_HEIGHT, t_colors, offset_x=offset_x)

    for r in range(GRID_HEIGHT):
        for c in range(GRID_WIDTH):
            rect = (offset_x + c * BLOCK_SIZE, r * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
            pygame.draw.rect(surface, t_colors["grid_line"], rect, 1)

    pygame.draw.rect(surface, t_colors["border"], (offset_x, 0, board_width, SCREEN_HEIGHT), 2)

    for r in range(GRID_HEIGHT):
        for c in range(GRID_WIDTH):
            if game.grid[r][c]:
                draw_block(surface, game.grid[r][c], c, r, offset_x=offset_x)

    if not start_screen and not game.game_over:
        ghost_y = game.get_ghost_y()
        if ghost_y != game.current_y:
            for r_idx, row in enumerate(game.shape):
                for c_idx, val in enumerate(row):
                    if val:
                        draw_ghost_block(surface, game.color, game.current_x + c_idx, ghost_y + r_idx, offset_x=offset_x)

    is_locking = (not start_screen and not paused and not game.game_over and game.lock_timer is not None)
    for r_idx, row in enumerate(game.shape):
        for c_idx, val in enumerate(row):
            if val:
                draw_block(surface, game.color, game.current_x + c_idx, game.current_y + r_idx, locking=is_locking, offset_x=offset_x)

    if not start_screen and not paused and not game.game_over:
        draw_gravity_warning_overlay(surface, game, board_width, offset_x=offset_x)

    if not start_screen and not paused and getattr(game, "theme_toast", None) is not None:
        game.theme_toast.draw(surface, board_width, SCREEN_HEIGHT, offset_x=offset_x)
        if game.theme_toast.is_done():
            game.theme_toast = None

    if not paused:
        for effect in game.effects[:]:
            effect.update_and_draw(surface, dt_sec, offset_x=offset_x)
            if effect.is_done():
                game.effects.remove(effect)

        for popup in game.floating_scores[:]:
            popup.update_and_draw(surface, dt_sec, offset_x=offset_x)
            if popup.is_done():
                game.floating_scores.remove(popup)

        if game.stage_banner is not None:
            game.stage_banner.draw(surface, board_width, SCREEN_HEIGHT, offset_x=offset_x)
            if game.stage_banner.is_done():
                game.stage_banner = None

    font = get_korean_font(14, bold=True)
    small_font = get_korean_font(12, bold=True)
    ui_x = offset_x + board_width + 16

    p_tag = font.render(f"[{game.player_label}] 난이도: {game.diff_cfg['label']}", True, game.diff_cfg["color"])
    surface.blit(p_tag, (ui_x, 12))

    stage_title = small_font.render("스테이지 / 행성 테마", True, LIGHT_GRAY)
    stage_text = font.render(f"STG {game.stage} · {t_colors['ko_name']}", True, t_colors["accent"])
    surface.blit(stage_title, (ui_x, 42))
    surface.blit(stage_text, (ui_x, 59))

    mission_title = small_font.render("다음 스테이지 목표", True, LIGHT_GRAY)
    mission_desc = small_font.render(game.get_current_mission()["label"], True, YELLOW_GLOW)
    mission_prog = font.render(game.get_mission_status_text(), True, WHITE)
    surface.blit(mission_title, (ui_x, 88))
    surface.blit(mission_desc, (ui_x, 105))
    surface.blit(mission_prog, (ui_x, 122))

    score_title = small_font.render("현재 점수", True, LIGHT_GRAY)
    score_text = font.render(f"{game.score:,} 점", True, WHITE)
    surface.blit(score_title, (ui_x, 152))
    surface.blit(score_text, (ui_x, 169))

    grav_title = small_font.render("중력 방향 및 반전 카운트", True, LIGHT_GRAY)
    warn = None if start_screen else game.get_gravity_warning_state()
    grav_status = "정중력 (↓)" if game.gravity_dir == 1 else "역중력 (↑)"
    grav_color = YELLOW_GLOW if warn else (BLUE if game.gravity_dir == 1 else RED)
    rem_time = (game.get_gravity_interval_ms() // 1000) if start_screen else game.get_remaining_time()
    grav_text = font.render(f"{grav_status} | {rem_time}초", True, grav_color)
    surface.blit(grav_title, (ui_x, 198))
    surface.blit(grav_text, (ui_x, 215))

    draw_preview_box(surface, font, "다음 블록", ui_x, 266, game.next_shape, game.next_color, t_colors)
    draw_preview_box(
        surface,
        font,
        "보관 (홀드)",
        ui_x,
        358,
        game.hold_shape,
        game.hold_color,
        t_colors,
        dimmed=not game.can_hold
    )

    bgm_label = "끔" if bgm_muted else "켬"
    key_hint = small_font.render(f"F11:전체 | P:정지 | BGM(M):{bgm_label}", True, LIGHT_GRAY)
    surface.blit(key_hint, (ui_x, 574))

    if game.game_over:
        overlay = pygame.Surface((board_width, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        surface.blit(overlay, (offset_x, 0))

        go_font = get_korean_font(24, bold=True)
        go_text = go_font.render(f"{game.player_label} 게임 오버", True, RED)
        stage_res = font.render(f"스테이지 {game.stage} | 점수 {game.score:,}점", True, WHITE)
        sub_text = font.render("기록 저장 및 스코어보드 표시 중...", True, YELLOW_GLOW)
        cx = offset_x + board_width // 2
        surface.blit(go_text, go_text.get_rect(center=(cx, SCREEN_HEIGHT // 2 - 36)))
        surface.blit(stage_res, stage_res.get_rect(center=(cx, SCREEN_HEIGHT // 2 + 2)))
        surface.blit(sub_text, sub_text.get_rect(center=(cx, SCREEN_HEIGHT // 2 + 36)))


def draw_title_screen(surface, area_w, area_h, t_colors, offset_x=0):
    bg_img = t_colors.get("bg_image")
    if bg_img is not None:
        scaled_bg = pygame.transform.smoothscale(bg_img, (area_w, area_h))
        surface.blit(scaled_bg, (offset_x, 0))
    else:
        pygame.draw.rect(surface, (10, 12, 22), (offset_x, 0, area_w, area_h))

    overlay = pygame.Surface((area_w, area_h), pygame.SRCALPHA)
    overlay.fill((6, 8, 18, 155))
    surface.blit(overlay, (offset_x, 0))

    cx = offset_x + area_w // 2
    title_big = get_korean_font(32, bold=True)
    title_sub = get_korean_font(15, bold=True)
    blink_font = get_korean_font(16, bold=True)
    hint_font = get_korean_font(12, bold=True)

    pad = 18
    frame_rect = pygame.Rect(offset_x + pad, pad, area_w - pad * 2, area_h - pad * 2)
    pygame.draw.rect(surface, t_colors["accent"], frame_rect, 2)

    badge_surf = title_sub.render("SOLAR SYSTEM EDITION · 태양계 에디션", True, t_colors["accent"])
    main_1 = title_big.render("중력 반전", True, BLUE)
    main_2 = title_big.render("테트리스", True, YELLOW_GLOW)
    tagline = title_sub.render("중력 반전  •  태양계 9개 테마  •  1P / 2P / 온라인", True, WHITE)

    base_y = area_h // 2 - 115
    surface.blit(badge_surf, badge_surf.get_rect(center=(cx, base_y)))
    surface.blit(main_1, main_1.get_rect(center=(cx, base_y + 42)))
    surface.blit(main_2, main_2.get_rect(center=(cx, base_y + 84)))
    surface.blit(tagline, tagline.get_rect(center=(cx, base_y + 130)))

    if (pygame.time.get_ticks() // 500) % 2 == 0:
        press_surf = blink_font.render("ENTER 또는 SPACE 키를 눌러 시작", True, GREEN_GLOW)
        surface.blit(press_surf, press_surf.get_rect(center=(cx, area_h - 115)))

    bottom_hint = hint_font.render("F11 : 전체화면 전환   |   M : 배경음 켜기/끄기", True, LIGHT_GRAY)
    surface.blit(bottom_hint, bottom_hint.get_rect(center=(cx, area_h - 46)))


def render_game_screen(
    surface,
    games,
    t_colors,
    board_width,
    dt_sec,
    start_screen,
    paused,
    selected_difficulty,
    bgm_muted,
    player_mode="1P",
    cutscene=None,
    title_screen=False,
    online_mode=False,
    solo_scoreboard=None,
    solo_result_popup=None,
):
    if surface is None:
        return

    side_bg = (
        max(0, t_colors["board_bg"][0] - 6),
        max(0, t_colors["board_bg"][1] - 6),
        max(0, t_colors["board_bg"][2] - 6),
    )
    surface.fill(side_bg)

    for idx, g in enumerate(games):
        offset_x = idx * SINGLE_PLAYER_WIDTH
        _draw_single_player_panel(
            surface,
            g,
            t_colors,
            board_width,
            dt_sec,
            start_screen or title_screen,
            paused,
            bgm_muted,
            offset_x=offset_x,
        )

    total_w = surface.get_width()
    menu_w = SINGLE_PLAYER_WIDTH if online_mode else total_w
    if title_screen:
        draw_title_screen(surface, menu_w, SCREEN_HEIGHT, t_colors, offset_x=0)
    elif solo_result_popup is not None:
        draw_solo_gameover_scoreboard(surface, total_w, SCREEN_HEIGHT, solo_result_popup, solo_scoreboard or {})
    elif cutscene is not None and not cutscene.finished:
        cutscene.draw(surface, total_w, SCREEN_HEIGHT, offset_x=0)
    elif start_screen and online_mode:
        font = get_korean_font(20, bold=True)
        diff_label = DIFFICULTY_CONFIGS[selected_difficulty]["label"]
        for message, y in [(f"온라인 점수 대결  /  난이도: {diff_label}", 260), ("두 플레이어가 모두 연결되면 ENTER를 누르세요", 310)]:
            label = font.render(message, True, WHITE)
            surface.blit(label, label.get_rect(center=(menu_w // 2, y)))
    elif start_screen:
        draw_start_overlay(
            surface,
            menu_w,
            SCREEN_HEIGHT,
            selected_difficulty,
            player_mode=player_mode,
            offset_x=0,
            solo_scoreboard=solo_scoreboard,
        )
    elif paused and not all(g.game_over for g in games):
        draw_pause_overlay(surface, total_w, SCREEN_HEIGHT, selected_difficulty, t_colors, offset_x=0)


def draw_mode_lobby(surface, selected, lobby, url, code, field, error, solo_scoreboard=None):
    if surface is None:
        return

    surface.fill((12, 19, 36))
    w = surface.get_width()
    heading = get_korean_font(28, bold=True)
    body = get_korean_font(18, bold=True)
    small = get_korean_font(13, bold=True)

    def text(value, y, font, color=WHITE):
        label = font.render(value, True, color)
        surface.blit(label, label.get_rect(center=(w // 2, y)))

    text('중력 반전 테트리스', 64, heading, BLUE)
    if lobby == 'mode':
        text('1단계 / 게임 모드 선택', 108, body)
        for idx, title in enumerate(('1   싱글 플레이 (1인)', '2   로컬 2인 대전', '3   온라인 점수 대결')):
            y = 182 + idx * 58
            rect = pygame.Rect(w // 2 - 184, y - 22, 368, 44)
            pygame.draw.rect(surface, (26, 43, 68), rect, border_radius=8)
            pygame.draw.rect(surface, GREEN_GLOW if idx == selected else GRAY, rect, width=2, border_radius=8)
            text(title, y, body, GREEN_GLOW if idx == selected else WHITE)

        if solo_scoreboard:
            sb_y = 374
            pygame.draw.rect(surface, (18, 28, 48), (w // 2 - 225, sb_y - 16, 450, 96), border_radius=8)
            pygame.draw.rect(surface, (52, 78, 118), (w // 2 - 225, sb_y - 16, 450, 96), 1, border_radius=8)
            text('1인 모드 난이도별 최고 기록', sb_y + 2, small, YELLOW_GLOW)
            for d_idx, d_key in enumerate(DIFFICULTY_ORDER):
                cfg = DIFFICULTY_CONFIGS[d_key]
                sec = solo_scoreboard.get(d_key, {})
                b_score = int(sec.get("best_score", 0))
                b_stage = int(sec.get("best_stage", 1))
                line = f"{cfg['label']}: {b_score:,}점 (최고 {b_stage}STG)"
                text(line, sb_y + 26 + d_idx * 18, small, cfg["color"])

        text('방향키 / 1~3: 선택    ENTER: 다음    ESC: 뒤로', 514, small)
    else:
        text('온라인 방 생성 또는 참가', 132, body)
        for idx, (label, value) in enumerate((('HTTPS 서버 주소', url), ('방 코드 (새 방을 만들려면 비워두세요)', code))):
            y = 205 + idx * 90
            text(label, y, small)
            rect = pygame.Rect(w // 2 - 209, y + 12, 418, 42)
            pygame.draw.rect(surface, (26, 43, 68), rect, border_radius=6)
            pygame.draw.rect(surface, GREEN_GLOW if idx == field else GRAY, rect, width=2, border_radius=6)
            text(value[-43:] + ('|' if idx == field else ''), y + 33, small)
        if error:
            text(error, 404, small, YELLOW_GLOW)
        text('TAB: 입력칸 전환    ENTER: 연결    ESC: 뒤로', 468, small)
