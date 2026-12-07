import array
import math
import pygame
from 설정 import AUDIO_SAMPLE_RATE


def _synth_tone(freq_hz: float, duration_sec: float, volume: float = 0.22, wave: str = "square") -> pygame.mixer.Sound:
    sample_rate = AUDIO_SAMPLE_RATE
    total_samples = max(1, int(sample_rate * duration_sec))
    buf = array.array("h")
    max_amp = int(32767 * max(0.0, min(1.0, volume)))

    fade_samples = min(total_samples // 4, int(sample_rate * 0.012))

    for i in range(total_samples):
        t = i / sample_rate
        phase = (t * freq_hz) % 1.0
        if wave == "sine":
            val = math.sin(2.0 * math.pi * freq_hz * t)
        elif wave == "triangle":
            val = 4.0 * abs(phase - 0.5) - 1.0
        else:
            val = 1.0 if phase < 0.5 else -1.0

        env = 1.0
        if fade_samples > 0:
            if i < fade_samples:
                env = i / fade_samples
            elif i > total_samples - fade_samples:
                env = (total_samples - i) / fade_samples

        sample = int(max_amp * val * env)
        buf.append(sample)
        buf.append(sample)

    return pygame.mixer.Sound(buffer=buf.tobytes())


def _build_bgm_loop(notes, bpm: float = 112.0, volume: float = 0.14, wave: str = "triangle") -> pygame.mixer.Sound:
    """BPM(분당 비트 수) 기준으로 음표 길이를 정확히 계산해 루프용 사운드 생성"""
    sample_rate = AUDIO_SAMPLE_RATE
    beat_sec = 60.0 / max(40.0, bpm)
    buf = array.array("h")
    max_amp = int(32767 * max(0.0, min(1.0, volume)))

    for freq, beats in notes:
        dur = max(0.02, beats * beat_sec)
        n = int(sample_rate * dur)
        gate = int(n * 0.85)
        for i in range(n):
            if freq <= 0 or i >= gate:
                s = 0
            else:
                t = i / sample_rate
                phase = (t * freq) % 1.0
                if wave == "sine":
                    raw = math.sin(2.0 * math.pi * freq * t)
                elif wave == "square":
                    raw = 0.7 if phase < 0.5 else -0.7
                else:
                    raw = 4.0 * abs(phase - 0.5) - 1.0
                s = int(max_amp * raw)
            buf.append(s)
            buf.append(s)

    return pygame.mixer.Sound(buffer=buf.tobytes())


def init_audio():
    pygame.mixer.pre_init(frequency=AUDIO_SAMPLE_RATE, size=-16, channels=2, buffer=512)
    if not pygame.mixer.get_init():
        pygame.mixer.init(frequency=AUDIO_SAMPLE_RATE, size=-16, channels=2, buffer=512)

    pygame.mixer.set_num_channels(16)
    bgm_channel = pygame.mixer.Channel(0)

    sounds = {
        "move": _synth_tone(520, 0.045, 0.14, "triangle"),
        "rotate": _synth_tone(680, 0.055, 0.16, "square"),
        "lock": _synth_tone(240, 0.08, 0.20, "triangle"),
        "clear": _synth_tone(880, 0.14, 0.22, "square"),
        "stage_up": _synth_tone(1046, 0.22, 0.24, "triangle"),
        "gravity_flip": _synth_tone(330, 0.18, 0.22, "sine"),
        "game_over": _synth_tone(175, 0.35, 0.25, "triangle"),
        "start": _synth_tone(784, 0.12, 0.20, "triangle"),
        "pause": _synth_tone(440, 0.08, 0.16, "sine"),
    }

    normal_notes = [
        (261.63, 0.5), (329.63, 0.5), (392.00, 0.5), (523.25, 0.5),
        (440.00, 0.5), (392.00, 0.5), (329.63, 1.0),
        (293.66, 0.5), (349.23, 0.5), (440.00, 0.5), (392.00, 0.5),
        (329.63, 0.5), (293.66, 0.5), (261.63, 1.0),
    ]
    rev_notes = [
        (392.00, 0.5), (466.16, 0.5), (587.33, 0.5), (523.25, 0.5),
        (440.00, 0.5), (349.23, 0.5), (392.00, 1.0),
        (523.25, 0.5), (493.88, 0.5), (440.00, 0.5), (392.00, 0.5),
        (329.63, 0.5), (293.66, 0.5), (261.63, 1.0),
    ]

    bgm_tracks = {
        "normal": _build_bgm_loop(normal_notes, bpm=108.0, volume=0.13, wave="triangle"),
        "reverse": _build_bgm_loop(rev_notes, bpm=118.0, volume=0.14, wave="sine"),
    }

    return {
        "sounds": sounds,
        "bgm_channel": bgm_channel,
        "bgm_tracks": bgm_tracks,
        "last_state": None,
    }


def sync_bgm(audio, start_screen: bool, paused: bool, game_over: bool, gravity_dir: int, muted: bool):
    """상태가 실제로 변경되었을 때만 BGM을 재생/정지해 중복 재생 및 속도 꼬임을 방지"""
    channel = audio["bgm_channel"]
    tracks = audio["bgm_tracks"]

    if muted or start_screen or paused or game_over:
        target_key = None
    else:
        target_key = "normal" if gravity_dir == 1 else "reverse"

    prev_key = audio.get("last_state")
    if target_key == prev_key:
        if target_key is not None and not channel.get_busy():
            channel.play(tracks[target_key], loops=-1)
        return

    audio["last_state"] = target_key
    channel.stop()
    if target_key is not None:
        channel.play(tracks[target_key], loops=-1)