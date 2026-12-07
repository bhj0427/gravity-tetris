import sys
import argparse
from 온라인 import OnlineRoom
from collections import deque
import pygame
from 게임로직 import Tetris
from 기록저장소 import load_solo_scoreboard, record_solo_run
from 사운드 import init_audio, sync_bgm
from 설정 import (
    AUDIO_SAMPLE_RATE,
    BLOCK_SIZE,
    DIFFICULTY_ORDER,
    GRID_WIDTH,
    HORIZONTAL_REPEAT_DELAY_MS,
    HORIZONTAL_REPEAT_INTERVAL_MS,
    SCREEN_HEIGHT,
    SINGLE_PLAYER_WIDTH,
    SOFT_DROP_INTERVAL_MS,
    VisualThemeController,
)
from 컷신 import IntroCutscene, StageCutscene
from 화면그리기 import render_game_screen, draw_mode_lobby


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--online', metavar='HTTPS_URL')
    parser.add_argument('--join', metavar='ROOM_CODE')
    args = parser.parse_args()
    if args.join and not args.online:
        parser.error('--join 옵션은 --online 옵션과 함께 사용해야 합니다.')
    if args.online and not args.online.startswith('https://'):
        parser.error('--online 옵션에는 https:// 로 시작하는 서버 주소를 입력해야 합니다.')
    online = None
    modes = ('1P', '2P', 'ONLINE')
    mode_index = 2 if args.online else 0
    lobby = 'mode'
    saved_difficulty = dict.fromkeys(modes, 'NORMAL')
    url, code = args.online or '', (args.join or '').upper()
    field = 0
    connection_error = ''
    pygame.mixer.pre_init(frequency=AUDIO_SAMPLE_RATE, size=-16, channels=2, buffer=512)
    pygame.init()
    audio = init_audio()
    sounds = audio["sounds"]

    clock = pygame.time.Clock()
    theme_ctrl = VisualThemeController()
    selected_difficulty = "NORMAL"
    player_mode = "1P"
    fullscreen = False
    screen = None
    start_screen = True
    title_screen = True
    solo_scoreboard = load_solo_scoreboard()
    solo_result_popup = None
    recorded_game_ids = set()

    def make_games(mode, diff):
        if mode == "2P":
            return [
                Tetris(theme_ctrl, sounds, difficulty=diff, player_label="2P"),
                Tetris(theme_ctrl, sounds, difficulty=diff, player_label="1P"),
            ]
        return [Tetris(theme_ctrl, sounds, difficulty=diff, player_label="1P",
                       solo_missions=(mode == "1P"))]

    def apply_window_mode():
        nonlocal screen
        w = SINGLE_PLAYER_WIDTH * (2 if player_mode == "2P" or online else 1)
        h = SCREEN_HEIGHT
        flags = (pygame.FULLSCREEN | pygame.SCALED) if fullscreen else 0
        screen = pygame.display.set_mode((w, h), flags)

    pygame.display.set_caption("중력 반전 테트리스 - 태양계 에디션")
    apply_window_mode()

    games = make_games(player_mode, selected_difficulty)
    title_screen = True
    start_screen = True
    cutscene = None
    stage_queue = deque()
    stage_seen = {}
    stage_cut_started = 0
    paused = False
    pause_started_at = 0
    bgm_muted = False
    fall_times = [0.0 for _ in games]
    soft_drop_times = [0.0 for _ in games]
    horiz_dirs = [0 for _ in games]
    horiz_hold_ms = [0.0 for _ in games]
    horiz_repeat_ms = [0.0 for _ in games]
    board_width = BLOCK_SIZE * GRID_WIDTH

    def reset_horizontal_repeat():
        for i in range(len(horiz_dirs)):
            horiz_dirs[i] = 0
            horiz_hold_ms[i] = 0.0
            horiz_repeat_ms[i] = 0.0

    def return_to_title_screen():
        nonlocal online, player_mode, selected_difficulty, games, start_screen, title_screen, cutscene, paused, lobby, solo_result_popup, fall_times, soft_drop_times, horiz_dirs, horiz_hold_ms, horiz_repeat_ms
        if online is not None:
            online.closed.set()
            online = None
        pygame.key.stop_text_input()
        player_mode = "1P"
        selected_difficulty = saved_difficulty["1P"]
        games = make_games(player_mode, selected_difficulty)
        fall_times = [0.0 for _ in games]
        soft_drop_times = [0.0 for _ in games]
        horiz_dirs = [0 for _ in games]
        horiz_hold_ms = [0.0 for _ in games]
        horiz_repeat_ms = [0.0 for _ in games]
        start_screen = True
        title_screen = True
        cutscene = None
        solo_result_popup = None
        stage_queue.clear()
        stage_seen.clear()
        paused = False
        lobby = "mode"
        apply_window_mode()
        sounds["move"].play()

    def return_to_mode_lobby():
        nonlocal online, player_mode, selected_difficulty, games, start_screen, title_screen, cutscene, paused, lobby, solo_result_popup, fall_times, soft_drop_times, horiz_dirs, horiz_hold_ms, horiz_repeat_ms
        if online is not None:
            online.closed.set()
            online = None
        pygame.key.stop_text_input()
        player_mode = "1P"
        selected_difficulty = saved_difficulty["1P"]
        games = make_games(player_mode, selected_difficulty)
        fall_times = [0.0 for _ in games]
        soft_drop_times = [0.0 for _ in games]
        horiz_dirs = [0 for _ in games]
        horiz_hold_ms = [0.0 for _ in games]
        horiz_repeat_ms = [0.0 for _ in games]
        start_screen = True
        title_screen = False
        cutscene = None
        solo_result_popup = None
        stage_queue.clear()
        stage_seen.clear()
        paused = False
        lobby = "mode"
        apply_window_mode()

    def set_horizontal_dir(idx, dx):
        if idx is None or idx >= len(horiz_dirs):
            return
        if dx == 0:
            if horiz_dirs[idx] == 0:
                horiz_hold_ms[idx] = 0.0
                horiz_repeat_ms[idx] = 0.0
        else:
            horiz_dirs[idx] = dx
            horiz_hold_ms[idx] = 0.0
            horiz_repeat_ms[idx] = 0.0

    def begin_gameplay():
        nonlocal games, start_screen, cutscene, paused, fall_times, soft_drop_times, horiz_dirs, horiz_hold_ms, horiz_repeat_ms, solo_result_popup
        apply_window_mode()
        games = make_games(player_mode, selected_difficulty)
        fall_times = [0.0 for _ in games]
        soft_drop_times = [0.0 for _ in games]
        horiz_dirs = [0 for _ in games]
        horiz_hold_ms = [0.0 for _ in games]
        horiz_repeat_ms = [0.0 for _ in games]
        solo_result_popup = None
        start_screen = False
        stage_queue.clear()
        stage_seen.clear()
        stage_seen.update((g, 0) for g in games)
        cutscene = None
        paused = False
        for g in games:
            g.reset_timers()
        sounds["start"].play()

    def detect_stage_changes():
        nonlocal cutscene, stage_cut_started
        if start_screen or cutscene is not None:
            return
        for g in games:
            seen = stage_seen.get(g, 0)
            if g.stage > seen:
                stage_seen[g] = g.stage
                if not g.game_over:
                    for stage in range(seen + 1, g.stage + 1):
                        label = g.player_label if len(games) == 2 else ""
                        stage_queue.append((stage, g.get_current_mission(stage), label))
        if stage_queue:
            cutscene = StageCutscene(*stage_queue.popleft())
            stage_cut_started = pygame.time.get_ticks()

    def finish_cutscene():
        nonlocal cutscene
        if start_screen:
            begin_gameplay()
        elif stage_queue:
            cutscene = StageCutscene(*stage_queue.popleft())
        else:
            elapsed = pygame.time.get_ticks() - stage_cut_started
            for g in games:
                g.shift_timers(elapsed)
            cutscene = None

    def toggle_pause():
        nonlocal paused, pause_started_at
        if not paused:
            paused = True
            pause_started_at = pygame.time.get_ticks()
            reset_horizontal_repeat()
            sounds["pause"].play()
        else:
            paused = False
            paused_ms = pygame.time.get_ticks() - pause_started_at
            for g in games:
                g.shift_timers(paused_ms)
            sounds["start"].play()

    def enter_mode():
        nonlocal player_mode, selected_difficulty, games, lobby, fall_times, soft_drop_times, horiz_dirs, horiz_hold_ms, horiz_repeat_ms
        player_mode = modes[mode_index]
        selected_difficulty = saved_difficulty[player_mode]
        apply_window_mode()
        games = make_games(player_mode, selected_difficulty)
        fall_times = [0.0 for _ in games]
        soft_drop_times = [0.0 for _ in games]
        horiz_dirs = [0 for _ in games]
        horiz_hold_ms = [0.0 for _ in games]
        horiz_repeat_ms = [0.0 for _ in games]
        lobby = 'difficulty'

    def get_1p_game():
        if len(games) == 2:
            return games[1], 1
        return games[0], 0

    def get_2p_game():
        if len(games) == 2:
            return games[0], 0
        return None, None

    def check_and_save_solo_gameover():
        nonlocal solo_scoreboard, solo_result_popup
        if player_mode != "1P" or not games or online is not None:
            return
        g = games[0]
        if g.game_over and id(g) not in recorded_game_ids:
            recorded_game_ids.add(id(g))
            solo_scoreboard, run_summary = record_solo_run(
                g.difficulty,
                g.score,
                g.stage,
                g.lines_cleared_total,
            )
            solo_result_popup = run_summary

    running = True
    while running:
        dt = clock.tick(60)
        dt_sec = dt / 1000.0
        theme_ctrl.update(dt_sec)
        t_colors = theme_ctrl.current

        if cutscene is not None and not cutscene.finished:
            cutscene.update()
            if cutscene.finished:
                finish_cutscene()

        detect_stage_changes()

        if not start_screen and not paused and cutscene is None and solo_result_popup is None:
            keys = pygame.key.get_pressed()
            g1, idx1 = get_1p_game()
            g2, idx2 = get_2p_game()

            if g1 is not None and not g1.game_over:
                soft_held_1p = (
                    (g1.gravity_dir == 1 and keys[pygame.K_DOWN]) or
                    (g1.gravity_dir == -1 and keys[pygame.K_UP])
                )
                if soft_held_1p:
                    soft_drop_times[idx1] += dt
                    if soft_drop_times[idx1] >= SOFT_DROP_INTERVAL_MS:
                        g1.soft_drop_step()
                        soft_drop_times[idx1] = 0
                        fall_times[idx1] = 0
                else:
                    soft_drop_times[idx1] = 0
                    fall_times[idx1] += dt
                    if fall_times[idx1] >= g1.get_fall_speed_ms():
                        g1.drop()
                        fall_times[idx1] = 0

                held_dx_1p = (-1 if keys[pygame.K_LEFT] else 0) + (1 if keys[pygame.K_RIGHT] else 0)
                if held_dx_1p == 0:
                    horiz_dirs[idx1] = 0
                    horiz_hold_ms[idx1] = 0.0
                    horiz_repeat_ms[idx1] = 0.0
                else:
                    if horiz_dirs[idx1] != held_dx_1p:
                        horiz_dirs[idx1] = held_dx_1p
                        horiz_hold_ms[idx1] = 0.0
                        horiz_repeat_ms[idx1] = 0.0
                    else:
                        horiz_hold_ms[idx1] += dt
                        if horiz_hold_ms[idx1] >= HORIZONTAL_REPEAT_DELAY_MS:
                            horiz_repeat_ms[idx1] += dt
                            while horiz_repeat_ms[idx1] >= HORIZONTAL_REPEAT_INTERVAL_MS:
                                horiz_repeat_ms[idx1] -= HORIZONTAL_REPEAT_INTERVAL_MS
                                if not g1.move(held_dx_1p, 0):
                                    break

                g1.update_gravity()
                g1.update_lock_delay()

            if g2 is not None and not g2.game_over:
                soft_held_2p = (
                    (g2.gravity_dir == 1 and keys[pygame.K_s]) or
                    (g2.gravity_dir == -1 and keys[pygame.K_w])
                )
                if soft_held_2p:
                    soft_drop_times[idx2] += dt
                    if soft_drop_times[idx2] >= SOFT_DROP_INTERVAL_MS:
                        g2.soft_drop_step()
                        soft_drop_times[idx2] = 0
                        fall_times[idx2] = 0
                else:
                    soft_drop_times[idx2] = 0
                    fall_times[idx2] += dt
                    if fall_times[idx2] >= g2.get_fall_speed_ms():
                        g2.drop()
                        fall_times[idx2] = 0

                held_dx_2p = (-1 if keys[pygame.K_a] else 0) + (1 if keys[pygame.K_d] else 0)
                if held_dx_2p == 0:
                    horiz_dirs[idx2] = 0
                    horiz_hold_ms[idx2] = 0.0
                    horiz_repeat_ms[idx2] = 0.0
                else:
                    if horiz_dirs[idx2] != held_dx_2p:
                        horiz_dirs[idx2] = held_dx_2p
                        horiz_hold_ms[idx2] = 0.0
                        horiz_repeat_ms[idx2] = 0.0
                    else:
                        horiz_hold_ms[idx2] += dt
                        if horiz_hold_ms[idx2] >= HORIZONTAL_REPEAT_DELAY_MS:
                            horiz_repeat_ms[idx2] += dt
                            while horiz_repeat_ms[idx2] >= HORIZONTAL_REPEAT_INTERVAL_MS:
                                horiz_repeat_ms[idx2] -= HORIZONTAL_REPEAT_INTERVAL_MS
                                if not g2.move(held_dx_2p, 0):
                                    break

                g2.update_gravity()
                g2.update_lock_delay()

            if g1 is not None and g2 is not None:
                if g1.pending_garbage > 0:
                    g2.add_garbage_lines(g1.pending_garbage)
                    g1.pending_garbage = 0
                if g2.pending_garbage > 0:
                    g1.add_garbage_lines(g2.pending_garbage)
                    g2.pending_garbage = 0

        detect_stage_changes()
        check_and_save_solo_gameover()

        if not start_screen and not title_screen and cutscene is None and solo_result_popup is None and games:
            if all(g.game_over for g in games):
                return_to_mode_lobby()

        main_grav = games[0].gravity_dir if games else 1
        all_over = all(g.game_over for g in games)
        sync_bgm(audio, start_screen or title_screen, paused, all_over, main_grav, bgm_muted)

        for event in pygame.event.get():
            detect_stage_changes()
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.TEXTINPUT and start_screen and lobby == 'connect':
                if field == 0:
                    url = (url + event.text.strip())[:200]
                else:
                    code = (code + ''.join(c for c in event.text.upper() if c in '0123456789ABCDEF'))[:8]
            elif event.type == pygame.KEYDOWN:
                if start_screen and lobby == 'connect' and event.key == pygame.K_m:
                    continue
                if event.key == pygame.K_F11 or (event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT)):
                    fullscreen = not fullscreen
                    apply_window_mode()
                elif event.key == pygame.K_m:
                    bgm_muted = not bgm_muted
                elif solo_result_popup is not None:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                        sounds["move"].play()
                        return_to_mode_lobby()
                elif cutscene is not None and not cutscene.finished:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        done = cutscene.advance_or_skip(skip_all=False)
                        sounds["move"].play()
                        if done:
                            finish_cutscene()
                        continue
                    elif event.key in (pygame.K_s, pygame.K_ESCAPE):
                        cutscene.advance_or_skip(skip_all=True)
                        finish_cutscene()
                        continue
                elif title_screen:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        title_screen = False
                        sounds["move"].play()
                elif start_screen:
                    key = event.key
                    numbers = (pygame.K_1, pygame.K_2, pygame.K_3)
                    confirm = key in (pygame.K_RETURN, pygame.K_SPACE)
                    if lobby == 'mode':
                        if key in numbers:
                            mode_index = numbers.index(key)
                        elif key in (pygame.K_UP, pygame.K_LEFT):
                            mode_index = (mode_index - 1) % len(modes)
                        elif key in (pygame.K_DOWN, pygame.K_RIGHT):
                            mode_index = (mode_index + 1) % len(modes)
                        elif confirm:
                            enter_mode()
                            sounds['move'].play()
                        elif key == pygame.K_ESCAPE:
                            title_screen = True
                    elif lobby == 'difficulty':
                        if key == pygame.K_ESCAPE:
                            player_mode = '1P'
                            apply_window_mode()
                            games = make_games(player_mode, saved_difficulty[player_mode])
                            fall_times = [0.0 for _ in games]
                            soft_drop_times = [0.0 for _ in games]
                            horiz_dirs = [0 for _ in games]
                            horiz_hold_ms = [0.0 for _ in games]
                            horiz_repeat_ms = [0.0 for _ in games]
                            lobby = 'mode'
                        elif confirm:
                            if player_mode == 'ONLINE':
                                lobby = 'connect'
                                connection_error = ''
                                pygame.key.start_text_input()
                            else:
                                cutscene = IntroCutscene()
                            sounds['move'].play()
                        else:
                            idx = DIFFICULTY_ORDER.index(selected_difficulty)
                            if key in numbers:
                                idx = numbers.index(key)
                            elif key in (pygame.K_LEFT, pygame.K_a):
                                idx = (idx - 1) % len(DIFFICULTY_ORDER)
                            elif key in (pygame.K_RIGHT, pygame.K_d):
                                idx = (idx + 1) % len(DIFFICULTY_ORDER)
                            else:
                                continue
                            selected_difficulty = DIFFICULTY_ORDER[idx]
                            saved_difficulty[player_mode] = selected_difficulty
                            for g in games:
                                g.set_difficulty(selected_difficulty)
                            sounds['move'].play()
                    elif lobby == 'connect':
                        if key == pygame.K_ESCAPE:
                            pygame.key.stop_text_input()
                            lobby = 'difficulty'
                        elif key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
                            field = 1 - field
                        elif key == pygame.K_BACKSPACE:
                            if field == 0:
                                url = url[:-1]
                            else:
                                code = code[:-1]
                        elif key == pygame.K_RETURN:
                            from urllib.parse import urlsplit
                            try:
                                parts = urlsplit(url)
                                valid = parts.scheme == 'https' and bool(parts.hostname) and not (parts.query or parts.fragment)
                            except ValueError:
                                valid = False
                            if not valid or (code and len(code) != 8):
                                connection_error = 'HTTPS 서버 주소와 8자리 방 코드를 입력하세요 (새 방은 코드 비움).'
                            else:
                                pygame.key.stop_text_input()
                                online = OnlineRoom(url, code or None)
                                lobby = 'waiting'
                                apply_window_mode()
                    elif lobby == 'waiting':
                        if key == pygame.K_ESCAPE:
                            online.closed.set()
                            online = None
                            lobby = 'connect'
                            pygame.key.start_text_input()
                            apply_window_mode()
                        elif confirm and online.peer is not None:
                            cutscene = IntroCutscene()
                            sounds['move'].play()
                elif paused:
                    if event.key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN):
                        toggle_pause()
                    elif event.key == pygame.K_t:
                        return_to_title_screen()
                    elif event.key == pygame.K_1:
                        selected_difficulty = "EASY"
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key == pygame.K_2:
                        selected_difficulty = "NORMAL"
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key == pygame.K_3:
                        selected_difficulty = "HARD"
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        idx = (DIFFICULTY_ORDER.index(selected_difficulty) - 1) % len(DIFFICULTY_ORDER)
                        selected_difficulty = DIFFICULTY_ORDER[idx]
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        idx = (DIFFICULTY_ORDER.index(selected_difficulty) + 1) % len(DIFFICULTY_ORDER)
                        selected_difficulty = DIFFICULTY_ORDER[idx]
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key == pygame.K_r and not online:
                        begin_gameplay()
                else:
                    if not online and event.key in (pygame.K_p, pygame.K_ESCAPE):
                        toggle_pause()
                    elif event.key == pygame.K_r and len(games) == 2 and any(g.game_over for g in games):
                        begin_gameplay()

                    g1, idx1 = get_1p_game()
                    g2, idx2 = get_2p_game()

                    if g1 is not None and not g1.game_over:
                        if event.key == pygame.K_LEFT:
                            g1.move(-1, 0)
                            set_horizontal_dir(idx1, -1)
                        elif event.key == pygame.K_RIGHT:
                            g1.move(1, 0)
                            set_horizontal_dir(idx1, 1)
                        elif event.key == pygame.K_DOWN:
                            if g1.gravity_dir == 1:
                                g1.soft_drop_step()
                                fall_times[idx1] = 0
                                soft_drop_times[idx1] = 0
                            else:
                                g1.rotate()
                        elif event.key == pygame.K_UP:
                            if g1.gravity_dir == -1:
                                g1.soft_drop_step()
                                fall_times[idx1] = 0
                                soft_drop_times[idx1] = 0
                            else:
                                g1.rotate()
                        elif event.key == pygame.K_PERIOD:
                            g1.hard_drop()
                        elif event.key in (pygame.K_SLASH, pygame.K_RSHIFT):
                            g1.hold_piece()
                        elif len(games) == 1 and event.key == pygame.K_SPACE:
                            g1.hard_drop()
                        elif len(games) == 1 and event.key in (pygame.K_c, pygame.K_LSHIFT):
                            g1.hold_piece()

                    if g2 is not None and not g2.game_over:
                        if event.key == pygame.K_a:
                            g2.move(-1, 0)
                            set_horizontal_dir(idx2, -1)
                        elif event.key == pygame.K_d:
                            g2.move(1, 0)
                            set_horizontal_dir(idx2, 1)
                        elif event.key == pygame.K_s:
                            if g2.gravity_dir == 1:
                                g2.soft_drop_step()
                                fall_times[idx2] = 0
                                soft_drop_times[idx2] = 0
                            else:
                                g2.rotate()
                        elif event.key == pygame.K_w:
                            if g2.gravity_dir == -1:
                                g2.soft_drop_step()
                                fall_times[idx2] = 0
                                soft_drop_times[idx2] = 0
                            else:
                                g2.rotate()
                        elif event.key == pygame.K_SPACE:
                            g2.hard_drop()
                        elif event.key == pygame.K_e:
                            g2.hold_piece()

        detect_stage_changes()
        check_and_save_solo_gameover()

        if not start_screen and not title_screen and cutscene is None and solo_result_popup is None and games:
            if all(g.game_over for g in games):
                return_to_mode_lobby()

        main_grav = games[0].gravity_dir if games else 1
        all_over = all(g.game_over for g in games)
        sync_bgm(audio, start_screen or title_screen, paused, all_over, main_grav, bgm_muted)

        for event in pygame.event.get():
            detect_stage_changes()
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.TEXTINPUT and start_screen and lobby == 'connect':
                if field == 0:
                    url = (url + event.text.strip())[:200]
                else:
                    code = (code + ''.join(c for c in event.text.upper() if c in '0123456789ABCDEF'))[:8]
            elif event.type == pygame.KEYDOWN:
                if start_screen and lobby == 'connect' and event.key == pygame.K_m:
                    continue
                if event.key == pygame.K_F11 or (event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT)):
                    fullscreen = not fullscreen
                    apply_window_mode()
                elif event.key == pygame.K_m:
                    bgm_muted = not bgm_muted
                elif solo_result_popup is not None:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                        sounds["move"].play()
                        return_to_mode_lobby()
                elif cutscene is not None and not cutscene.finished:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        done = cutscene.advance_or_skip(skip_all=False)
                        sounds["move"].play()
                        if done:
                            finish_cutscene()
                        continue
                    elif event.key in (pygame.K_s, pygame.K_ESCAPE):
                        cutscene.advance_or_skip(skip_all=True)
                        finish_cutscene()
                        continue
                elif title_screen:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        title_screen = False
                        sounds["move"].play()
                elif start_screen:
                    key = event.key
                    numbers = (pygame.K_1, pygame.K_2, pygame.K_3)
                    confirm = key in (pygame.K_RETURN, pygame.K_SPACE)
                    if lobby == 'mode':
                        if key in numbers:
                            mode_index = numbers.index(key)
                        elif key in (pygame.K_UP, pygame.K_LEFT):
                            mode_index = (mode_index - 1) % len(modes)
                        elif key in (pygame.K_DOWN, pygame.K_RIGHT):
                            mode_index = (mode_index + 1) % len(modes)
                        elif confirm:
                            enter_mode()
                            sounds['move'].play()
                        elif key == pygame.K_ESCAPE:
                            title_screen = True
                    elif lobby == 'difficulty':
                        if key == pygame.K_ESCAPE:
                            player_mode = '1P'
                            apply_window_mode()
                            games = make_games(player_mode, saved_difficulty[player_mode])
                            fall_times = [0.0 for _ in games]
                            soft_drop_times = [0.0 for _ in games]
                            horiz_dirs = [0 for _ in games]
                            horiz_hold_ms = [0.0 for _ in games]
                            horiz_repeat_ms = [0.0 for _ in games]
                            lobby = 'mode'
                        elif confirm:
                            if player_mode == 'ONLINE':
                                lobby = 'connect'
                                connection_error = ''
                                pygame.key.start_text_input()
                            else:
                                cutscene = IntroCutscene()
                            sounds['move'].play()
                        else:
                            idx = DIFFICULTY_ORDER.index(selected_difficulty)
                            if key in numbers:
                                idx = numbers.index(key)
                            elif key in (pygame.K_LEFT, pygame.K_a):
                                idx = (idx - 1) % len(DIFFICULTY_ORDER)
                            elif key in (pygame.K_RIGHT, pygame.K_d):
                                idx = (idx + 1) % len(DIFFICULTY_ORDER)
                            else:
                                continue
                            selected_difficulty = DIFFICULTY_ORDER[idx]
                            saved_difficulty[player_mode] = selected_difficulty
                            for g in games:
                                g.set_difficulty(selected_difficulty)
                            sounds['move'].play()
                    elif lobby == 'connect':
                        if key == pygame.K_ESCAPE:
                            pygame.key.stop_text_input()
                            lobby = 'difficulty'
                        elif key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
                            field = 1 - field
                        elif key == pygame.K_BACKSPACE:
                            if field == 0:
                                url = url[:-1]
                            else:
                                code = code[:-1]
                        elif key == pygame.K_RETURN:
                            from urllib.parse import urlsplit
                            try:
                                parts = urlsplit(url)
                                valid = parts.scheme == 'https' and bool(parts.hostname) and not (parts.query or parts.fragment)
                            except ValueError:
                                valid = False
                            if not valid or (code and len(code) != 8):
                                connection_error = 'HTTPS 서버 주소와 8자리 방 코드를 입력하세요 (새 방은 코드 비움).'
                            else:
                                pygame.key.stop_text_input()
                                online = OnlineRoom(url, code or None)
                                lobby = 'waiting'
                                apply_window_mode()
                    elif lobby == 'waiting':
                        if key == pygame.K_ESCAPE:
                            online.closed.set()
                            online = None
                            lobby = 'connect'
                            pygame.key.start_text_input()
                            apply_window_mode()
                        elif confirm and online.peer is not None:
                            cutscene = IntroCutscene()
                            sounds['move'].play()
                elif paused:
                    if event.key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN):
                        toggle_pause()
                    elif event.key == pygame.K_t:
                        return_to_title_screen()
                    elif event.key == pygame.K_1:
                        selected_difficulty = "EASY"
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key == pygame.K_2:
                        selected_difficulty = "NORMAL"
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key == pygame.K_3:
                        selected_difficulty = "HARD"
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        idx = (DIFFICULTY_ORDER.index(selected_difficulty) - 1) % len(DIFFICULTY_ORDER)
                        selected_difficulty = DIFFICULTY_ORDER[idx]
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        idx = (DIFFICULTY_ORDER.index(selected_difficulty) + 1) % len(DIFFICULTY_ORDER)
                        selected_difficulty = DIFFICULTY_ORDER[idx]
                        for g in games:
                            g.set_difficulty(selected_difficulty)
                        sounds["move"].play()
                    elif event.key == pygame.K_r and not online:
                        begin_gameplay()
                else:
                    if not online and event.key in (pygame.K_p, pygame.K_ESCAPE):
                        toggle_pause()
                    elif event.key == pygame.K_r and len(games) == 2 and any(g.game_over for g in games):
                        begin_gameplay()

                    g1, idx1 = get_1p_game()
                    g2, idx2 = get_2p_game()

                    if g1 is not None and not g1.game_over:
                        if event.key == pygame.K_LEFT:
                            g1.move(-1, 0)
                            set_horizontal_dir(idx1, -1)
                        elif event.key == pygame.K_RIGHT:
                            g1.move(1, 0)
                            set_horizontal_dir(idx1, 1)
                        elif event.key == pygame.K_DOWN:
                            if g1.gravity_dir == 1:
                                g1.soft_drop_step()
                                fall_times[idx1] = 0
                                soft_drop_times[idx1] = 0
                            else:
                                g1.rotate()
                        elif event.key == pygame.K_UP:
                            if g1.gravity_dir == -1:
                                g1.soft_drop_step()
                                fall_times[idx1] = 0
                                soft_drop_times[idx1] = 0
                            else:
                                g1.rotate()
                        elif event.key == pygame.K_PERIOD:
                            g1.hard_drop()
                        elif event.key in (pygame.K_SLASH, pygame.K_RSHIFT):
                            g1.hold_piece()
                        elif len(games) == 1 and event.key == pygame.K_SPACE:
                            g1.hard_drop()
                        elif len(games) == 1 and event.key in (pygame.K_c, pygame.K_LSHIFT):
                            g1.hold_piece()

                    if g2 is not None and not g2.game_over:
                        if event.key == pygame.K_a:
                            g2.move(-1, 0)
                            set_horizontal_dir(idx2, -1)
                        elif event.key == pygame.K_d:
                            g2.move(1, 0)
                            set_horizontal_dir(idx2, 1)
                        elif event.key == pygame.K_s:
                            if g2.gravity_dir == 1:
                                g2.soft_drop_step()
                                fall_times[idx2] = 0
                                soft_drop_times[idx2] = 0
                            else:
                                g2.rotate()
                        elif event.key == pygame.K_w:
                            if g2.gravity_dir == -1:
                                g2.soft_drop_step()
                                fall_times[idx2] = 0
                                soft_drop_times[idx2] = 0
                            else:
                                g2.rotate()
                        elif event.key == pygame.K_SPACE:
                            g2.hard_drop()
                        elif event.key == pygame.K_e:
                            g2.hold_piece()

        detect_stage_changes()
        check_and_save_solo_gameover()

        if not start_screen and not title_screen and cutscene is None and solo_result_popup is None and games:
            if all(g.game_over for g in games):
                return_to_mode_lobby()

        main_grav = games[0].gravity_dir if games else 1
        all_over = all(g.game_over for g in games)
        sync_bgm(audio, start_screen or title_screen, paused, all_over, main_grav, bgm_muted)

        render_game_screen(
            screen,
            games,
            t_colors,
            board_width,
            dt_sec,
            start_screen,
            paused,
            selected_difficulty,
            bgm_muted,
            player_mode=player_mode,
            cutscene=cutscene,
            title_screen=title_screen,
            online_mode=online is not None,
            solo_scoreboard=solo_scoreboard,
            solo_result_popup=solo_result_popup,
        )
        if start_screen and not title_screen and cutscene is None and lobby in ('mode', 'connect'):
            draw_mode_lobby(screen, mode_index, lobby, url, code, field, connection_error, solo_scoreboard=solo_scoreboard)
        if online:
            online.update(games[0])
            if cutscene is None:
                online.draw(pygame, screen, SINGLE_PLAYER_WIDTH, games[0])
        pygame.display.flip()

    if online:
        online.closed.set()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
