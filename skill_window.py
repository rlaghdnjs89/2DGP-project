from pico2d import SDL_KEYDOWN, SDLK_SPACE, draw_rectangle, get_time

import config
import game_world
from sprite import load_fx_sheet
from ui import draw_overlay, draw_text, get_font, text_width

PANEL_W = 820
PANEL_H = 430
PANEL_COLOR = (20, 12, 30)
BORDER_COLOR = (236, 120, 140)
INNER_BORDER = (120, 40, 70)
TITLE_SIZE = 48
TITLE_COLOR = (255, 214, 90)
NAME_SIZE = 32
NAME_COLOR = (255, 120, 130)
TAG_SIZE = 20
TAG_COLOR = (236, 196, 255)
TEXT_SIZE = 20
TEXT_COLOR = (238, 232, 244)
HINT_SIZE = 22
HINT_COLOR = (200, 190, 220)
TEXT_W = 540
LINE_GAP = 30
DIM = 0.72
# 창이 열리자마자 누른 SPACE로 설명을 못 보고 넘기지 않게 잠깐 입력을 받지 않는다.
INPUT_DELAY = 0.6
# 창이 펼쳐지는 시간(초)
OPEN_TIME = 0.25
FIGURE_FX = 'burning'
# 심연 폭주 중 플레이어를 감싸는 불길(abyss.Rampage)과 같은 크기로 그린다.
FIGURE_FLAME_SCALE = 3


def wrap(size, text, width):
    """낱말 사이에서 줄을 바꾼다."""
    font = get_font(size)
    lines = ['']
    for word in text.split(' '):
        joined = f'{lines[-1]} {word}' if lines[-1] else word
        if text_width(font, joined) > width:
            lines.append(word)
        else:
            lines[-1] = joined
    return lines


class SkillGainWindow:
    """스테이지 2 보스를 쓰러뜨리고 빛을 얻어 스테이지 3 모습이 되면 뜨는 고유 스킬 획득 창. 스테이지 3의 심연 폭주를 알려 준다.
    SPACE로 닫으면 on_close를 부른다. 창이 열린 동안은 게임이 멈춘다(play_mode)."""

    def __init__(self, player, on_close):
        self.player = player
        self.on_close = on_close
        self.opened = get_time()
        self.lines = []
        for paragraph in ('스테이지 3 달리기 구간에서 적을 처치할 때마다 폭주 게이지가 찬다. 일섬이나 베기 게이지로 처치하면 두 칸이 찬다.',
                          f'게이지 {config.RAMPAGE_GOAL}칸이 가득 차면 {config.RAMPAGE_TIME:g}초 동안 폭주한다.',
                          f'폭주하는 동안에는 {config.RAMPAGE_SPEED:g}배 빨리 달리며 부딪히는 장애물과 적, 탄을 모두 부수고 다치지 않는다.',
                          '단, 낭떠러지에 떨어지면 그대로 쓰러진다.'):
            self.lines += wrap(TEXT_SIZE, paragraph, TEXT_W)
        player.window = self
        game_world.add_object(self, game_world.LAYER_UI)

    def handle_event(self, event):
        if event.type == SDL_KEYDOWN and event.key == SDLK_SPACE and get_time() - self.opened >= INPUT_DELAY:
            self.player.window = None
            game_world.remove_object(self)
            self.on_close()

    def update(self, dt):
        pass

    def draw_figure(self, x, y, time):
        """폭주하는 모습처럼 불길에 휩싸인 스테이지 3 검사. 발이 (x, y)에 닿는다."""
        image, data = load_fx_sheet(FIGURE_FX)
        frames = data['frames']
        r = frames[int(time * 1000 / frames[0]['duration']) % len(frames)]['frame']
        px, py = data['meta']['pixelfx']['pivot']
        scale = FIGURE_FLAME_SCALE
        image.clip_draw(r['x'], image.h - r['y'] - r['h'], r['w'], r['h'],
                        x + (r['w'] / 2 - px) * scale, y + (py - r['h'] / 2) * scale, r['w'] * scale, r['h'] * scale)
        self.player.art.draw('idle', time, x, y)

    def draw(self, camera):
        time = get_time() - self.opened
        open_k = min(1, time / OPEN_TIME)
        draw_overlay('assets/ui/black.png', DIM * open_k)
        cx, cy = config.SCREEN_W / 2, config.SCREEN_H / 2
        half_w, half_h = PANEL_W / 2, PANEL_H / 2 * open_k
        draw_rectangle(cx - half_w, cy - half_h, cx + half_w, cy + half_h, *PANEL_COLOR, 255, True)
        draw_rectangle(cx - half_w, cy - half_h, cx + half_w, cy + half_h, *BORDER_COLOR, 255, False)
        draw_rectangle(cx - half_w + 6, cy - half_h + 6, cx + half_w - 6, cy + half_h - 6, *INNER_BORDER, 255, False)
        if open_k < 1:
            return
        top = cy + PANEL_H / 2
        draw_text(TITLE_SIZE, cx, top - 50, '스킬을 얻었다!', TITLE_COLOR, align=0.5)
        self.draw_figure(cx - PANEL_W / 2 + 130, cy - 150, time)
        left = cx - PANEL_W / 2 + 250
        draw_text(TAG_SIZE, left, top - 116, '고유 스킬', TAG_COLOR)
        draw_text(NAME_SIZE, left, top - 152, '심연 폭주', NAME_COLOR)
        y = top - 206
        for line in self.lines:
            draw_text(TEXT_SIZE, left, y, line, TEXT_COLOR)
            y -= LINE_GAP
        if time >= INPUT_DELAY and int(time * 2) % 2 == 0:
            draw_text(HINT_SIZE, cx, cy - PANEL_H / 2 + 30, 'SPACE 계속', HINT_COLOR, align=0.5)
