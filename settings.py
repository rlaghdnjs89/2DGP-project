import ctypes
import json
import os

import pico2d
from pico2d import (SDL_GetRendererOutputSize, SDL_RenderSetLogicalSize, SDL_SetWindowFullscreen,
                    SDL_SetWindowPosition, SDL_SetWindowSize, SDL_WINDOW_FULLSCREEN_DESKTOP, SDL_WINDOWPOS_CENTERED)

import config

PATH = 'settings.json'


def default_data():
    # 소리 크기는 0~sound.VOLUME_STEPS 단계다.
    return {'fullscreen': False, 'screen_shake': True, 'music_volume': 6, 'sfx_volume': 8}


data = default_data()
render_scale = 1.0


def enable_dpi_awareness():
    """Windows 배율(125%·150% 등) 환경에서 창이 강제로 확대돼 흐려지지 않게 한다."""
    if os.name != 'nt':
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()


def load():
    global data
    data = default_data()
    try:
        with open(PATH, encoding='utf-8') as f:
            loaded = json.load(f)
        for key, default in data.items():
            if type(loaded.get(key)) is type(default):
                data[key] = loaded[key]
    except (OSError, ValueError, TypeError, AttributeError):
        pass


def save():
    temp = PATH + '.tmp'
    with open(temp, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    os.replace(temp, PATH)


def apply_display():
    """논리 해상도를 고정해 전체 화면에서도 1280x720 비율과 마우스 좌표를 그대로 유지한다."""
    global render_scale
    window = pico2d.pico2d.window
    renderer = pico2d.pico2d.renderer
    SDL_RenderSetLogicalSize(renderer, config.SCREEN_W, config.SCREEN_H)
    if data['fullscreen']:
        SDL_SetWindowFullscreen(window, SDL_WINDOW_FULLSCREEN_DESKTOP)
    else:
        SDL_SetWindowFullscreen(window, 0)
        SDL_SetWindowSize(window, config.SCREEN_W, config.SCREEN_H)
        SDL_SetWindowPosition(window, SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED)
    ow, oh = ctypes.c_int(), ctypes.c_int()
    SDL_GetRendererOutputSize(renderer, ctypes.byref(ow), ctypes.byref(oh))
    render_scale = min(ow.value / config.SCREEN_W, oh.value / config.SCREEN_H) if ow.value and oh.value else 1.0


def set_fullscreen(enabled):
    enabled = bool(enabled)
    if data['fullscreen'] == enabled:
        return
    data['fullscreen'] = enabled
    apply_display()
    save()


def toggle_fullscreen():
    set_fullscreen(not data['fullscreen'])


def set_screen_shake(enabled):
    enabled = bool(enabled)
    if data['screen_shake'] == enabled:
        return
    data['screen_shake'] = enabled
    save()
