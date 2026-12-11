import pico2d
from pico2d import (KMOD_ALT, SDL_GetModState, SDL_KEYDOWN, SDL_QUIT, SDL_RenderClear, SDL_SetRenderDrawColor,
                    SDLK_F11, SDLK_RETURN, get_events, get_time, update_canvas)

import config
import settings
import sound


current_mode = None
running = True


def change_mode(mode):
    global current_mode
    sound.end_mode()
    current_mode = mode
    mode.init()


def quit():
    global running
    running = False


def run(mode):
    global running
    change_mode(mode)
    last = get_time()
    while running:
        now = get_time()
        # 창을 드래그하는 동안 루프가 멈추면 dt가 커져 지면을 통과할 수 있다.
        dt = min(now - last, config.MAX_DT)
        last = now

        for event in get_events():
            if event.type == SDL_QUIT:
                running = False
            elif event.type == SDL_KEYDOWN and (
                event.key == SDLK_F11 or (event.key == SDLK_RETURN and SDL_GetModState() & KMOD_ALT)
            ):
                settings.toggle_fullscreen()
            else:
                current_mode.handle_event(event)

        current_mode.update(dt)
        sound.update()
        # 전체 화면에서 16:9가 아닌 모니터의 여백(레터박스)이 검은색으로 채워지게 한다.
        SDL_SetRenderDrawColor(pico2d.pico2d.renderer, 0, 0, 0, 255)
        SDL_RenderClear(pico2d.pico2d.renderer)
        current_mode.draw()
        update_canvas()
