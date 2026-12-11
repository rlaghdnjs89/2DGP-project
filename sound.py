"""효과음과 배경음. 효과음과 배경음 파일은 tools/make_audio.py가 만든다.
소리 장치가 없으면 load가 아무것도 읽지 않고, 소리를 내는 함수는 모두 아무 일도 하지 않는다."""
import math
import os
import random

import pico2d
from pico2d import (MIX_FADING_OUT, Mix_AllocateChannels, Mix_FadeInMusic, Mix_FadeOutChannel, Mix_FadeOutMusic,
                    Mix_FadingChannel, Mix_FadingMusic, Mix_HaltChannel, Mix_Pause, Mix_PlayChannel, Mix_Playing,
                    Mix_PlayingMusic, Mix_ReserveChannels, Mix_Resume, Mix_SetPanning, Mix_Volume, Mix_VolumeMusic, get_time,
                    load_music, load_wav)

import config
import settings

SOUND_DIR = 'assets/sound'
MUSIC_DIR = 'assets/music'
CHANNELS = 48
# 도중에 끄거나 되풀이하는 소리는 정해 둔 채널에서만 울려, 끌 때 다른 소리를 끊지 않게 한다.
OWN_CHANNELS = ('slide', 'wave_charge', 'rain')
# 이름: (크기 0~1, 같은 소리가 다시 울릴 수 있는 최소 간격 초). 없는 이름은 DEFAULT를 쓴다.
VOLUMES = {
    'jump': (0.5, 0.05), 'jump_air': (0.5, 0.05), 'land': (0.45, 0.1), 'land_heavy': (0.9, 0.1), 'slide': (0.6, 0.1),
    'gravity_flip': (0.85, 0.1), 'swing': (0.45, 0.04), 'hit': (0.7, 0.03), 'kill': (0.75, 0.04), 'kill_spirit': (0.7, 0.04),
    'kill_perfect': (0.95, 0.1), 'dash': (0.65, 0.05), 'blink': (0.55, 0.05), 'guard': (0.4, 0.1), 'block': (0.75, 0.05),
    'hurt': (0.85, 0.1), 'miss': (0.55, 0.05), 'wave_charge': (0.45, 0), 'wave_level': (0.7, 0), 'wave_release': (0.9, 0),
    'iai_draw': (0.85, 0), 'iai_sheathe': (0.9, 0), 'iai_slice': (0.95, 0), 'iai_echo': (0.7, 0), 'shield_on': (0.75, 0),
    'shield_block': (0.65, 0.08), 'shield_off': (0.5, 0), 'revive': (0.9, 0), 'cut_charge': (0.8, 0), 'cut_boom': (1.0, 0),
    'bullet_time': (0.8, 0), 'coin': (0.22, 0.05), 'heal': (0.55, 0.2), 'ui_move': (0.5, 0.03), 'ui_select': (0.6, 0.05),
    'ui_back': (0.5, 0.05), 'ui_deny': (0.6, 0.1), 'ui_start': (0.8, 0), 'upgrade': (0.7, 0.1), 'skill_learn': (0.8, 0.1),
    'thunder': (0.7, 1.0), 'rain': (0.35, 0), 'enemy_swing': (0.55, 0.06), 'plasma_shot': (0.4, 0.08),
    'magic_burst': (0.55, 0.08), 'talisman': (0.5, 0.08), 'foxfire': (0.5, 0.1), 'fox_pounce': (0.5, 0.1), 'streak': (0.45, 0.04),
    'spirit_chime': (0.6, 0.3), 'boss_intro': (1.0, 0), 'final_reveal': (1.0, 0), 'final_ignite': (1.0, 0), 'boss_death': (1.0, 0),
    'beat_don': (0.75, 0.1), 'beat_ka': (0.6, 0.1), 'heartbeat': (0.7, 0.9),
}
DEFAULT = (0.75, 0.05)
# 화면 끝에서 난 소리가 반대쪽 스피커에서 얼마나 줄어드는지(0~1)
PAN_WIDTH = 0.6
MUSIC_FADE_OUT_MS = 900
MUSIC_FADE_IN_MS = 700
PAUSE_MUSIC_RATIO = 0.35
# 설정의 소리 크기 단계(0~VOLUME_STEPS)
VOLUME_STEPS = 10

wavs = {}
# 파일 이름: (크기, 최소 간격)
infos = {}
# 소리 이름: 여러 벌의 파일 이름. jump_1, jump_2는 jump로 묶인다.
groups = {}
last_played = {}
music = None
music_name = None
wanted_music = None
rain_level = 0
paused = False


def load():
    if not pico2d.pico2d.audio_on:
        return
    Mix_AllocateChannels(CHANNELS)
    Mix_ReserveChannels(len(OWN_CHANNELS))
    for file in sorted(os.listdir(SOUND_DIR)):
        name = file[:-len('.ogg')]
        base, _, number = name.rpartition('_')
        group = base if number.isdigit() else name
        groups.setdefault(group, []).append(name)
        wavs[name] = load_wav(f'{SOUND_DIR}/{file}')
        infos[name] = VOLUMES.get(group, DEFAULT)
        wavs[name].set_volume(round(128 * infos[name][0]))
    apply_volume()


def level(key):
    return settings.data[key] / VOLUME_STEPS


def apply_volume():
    Mix_VolumeMusic(round(128 * level('music_volume') * (PAUSE_MUSIC_RATIO if paused else 1)))


def set_volume(key, step):
    settings.data[key] = max(0, min(VOLUME_STEPS, step))
    settings.save()
    apply_volume()


def play(name, x=None, volume=1.0, loops=0):
    """name 소리를 낸다. 여러 벌이 있으면 하나를 고른다. x는 소리가 난 곳의 화면 x 좌표로, 주면 그쪽 스피커에서 더 크게 들린다."""
    if not wavs:
        return
    file = random.choice(groups.get(name, [name]))
    now = get_time()
    if now - last_played.get(name, -math.inf) < infos[file][1]:
        return
    last_played[name] = now
    channel = Mix_PlayChannel(OWN_CHANNELS.index(name) if name in OWN_CHANNELS else -1, wavs[file].wav, loops)
    if channel < 0:
        return
    Mix_Volume(channel, round(128 * level('sfx_volume') * volume))
    pan = 0 if x is None else max(-1, min(1, x / config.SCREEN_W * 2 - 1)) * PAN_WIDTH
    Mix_SetPanning(channel, round(255 * min(1, 1 - pan)), round(255 * min(1, 1 + pan)))


def play_at(name, x, camera, volume=1.0):
    """월드 x 좌표에서 난 소리를 낸다."""
    play(name, x - camera.x, volume)


def stop(name, fade_ms=150):
    """OWN_CHANNELS의 name 소리를 줄이며 끈다."""
    if wavs:
        Mix_FadeOutChannel(OWN_CHANNELS.index(name), fade_ms)


def set_rain(amount):
    """빗소리 크기(0~1)를 정한다. 0이 되면 빗소리를 끈다."""
    global rain_level
    if not wavs or amount == rain_level:
        return
    channel = OWN_CHANNELS.index('rain')
    if amount <= 0:
        stop('rain', 600)
    elif not Mix_Playing(channel) or Mix_FadingChannel(channel) == MIX_FADING_OUT:
        play('rain', volume=amount, loops=-1)
    Mix_Volume(channel, round(128 * level('sfx_volume') * amount))
    rain_level = amount


def play_music(name):
    """name 곡을 되풀이해 튼다. None이면 끈다. 다른 곡이 나오고 있으면 그 곡을 줄여 끈 뒤에 새 곡을 키운다."""
    global wanted_music
    wanted_music = name


def set_paused(flag):
    global paused
    if not wavs or flag == paused:
        return
    paused = flag
    if paused:
        Mix_Pause(-1)
    else:
        Mix_Resume(-1)
    apply_volume()


def end_mode():
    """모드가 바뀔 때 부른다. 되풀이하던 소리를 끄고, 멈춰 둔 소리는 다시 틀지 않고 버린다."""
    global rain_level, paused
    if not wavs:
        return
    rain_level = 0
    for name in OWN_CHANNELS:
        stop(name)
    if paused:
        Mix_HaltChannel(-1)
        paused = False
        apply_volume()


def update():
    """매 프레임 부른다. 바꿀 곡이 있으면 지금 곡을 줄이고, 다 줄어들면 새 곡을 키운다."""
    global music, music_name
    if not wavs or wanted_music == music_name:
        return
    if Mix_PlayingMusic():
        if Mix_FadingMusic() != MIX_FADING_OUT:
            Mix_FadeOutMusic(MUSIC_FADE_OUT_MS)
        return
    music_name = wanted_music
    music = load_music(f'{MUSIC_DIR}/{music_name}.ogg') if music_name else None
    if music:
        Mix_FadeInMusic(music.music, -1, MUSIC_FADE_IN_MS)
