import ctypes
import math
import random

import pico2d
from pico2d import (SDL_Color, SDL_CreateTextureFromSurface, SDL_DestroyTexture, SDL_FRect, SDL_FreeSurface,
                    SDL_RenderCopyF, SDL_ScaleModeLinear, SDL_SetTextureScaleMode, TTF_RenderUTF8_Blended,
                    SDL_KEYDOWN, SDLK_DOWN, SDLK_LEFT, SDLK_RETURN, SDLK_RIGHT, SDLK_SPACE, SDLK_UP, SDLK_a, SDLK_d, SDLK_j,
                    SDLK_s, SDLK_w, TTF_SizeUTF8, draw_rectangle, get_canvas_height, load_font)

import config
import record
import settings
from dialogues import AMBUSH_CLEAR_LINES, AMBUSH_STANDOFF_LINES, WAKEUP_CONTEXT_LINES, pick_line
from sprite import get_image

HP_SIZE = 32
HP_GAP = 10
MARGIN = 20
FONT_PATH = 'assets/fonts/NeoDunggeunmoPro-Regular.ttf'
TITLE_FONT_PATH = 'assets/fonts/ChosunCentennial.ttf'
FALLBACK_FONT_PATH = 'assets/fonts/Galmuri11.ttf'
# NeoDunggeunmo Pro에 없는 기호만 같은 픽셀 계열인 Galmuri11로 보완한다.
FALLBACK_CHARS = frozenset('←→★')
TITLE_FONT_MIN_SIZE = 32
TEXT_SHADOW_COLOR = (14, 8, 22)
TEXT_COLOR = (250, 250, 250)
GOLD_SIZE = 24
GOLD_COLOR = (255, 214, 90)
COMBO_SIZE = 26
DASH_SIZE = 24
SKILL_SLOT_X = 230
SKILL_SLOT_GAP = 170
SKILL_SLOT_SIZE = 20
WAVE_CHARGE_COLOR = (200, 228, 255)
SHIELD_ON_COLOR = (255, 236, 150)
# 부활이 남았는지 하트 오른쪽에 띄운다.
REVIVE_SIZE = 20
REVIVE_COLOR = (255, 226, 140)
GOD_MODE_SIZE = 20
GOD_MODE_COLOR = (120, 235, 255)
DASH_EMPTY_COLOR = (130, 130, 130)
STAGE_SIZE = 24
BOSS_BAR_W = 560
BOSS_BAR_H = 14
BOSS_BAR_TOP = 92
BOSS_BAR_BG = (30, 26, 44)
BOSS_BAR_COLOR = (232, 56, 79)
BOSS_NAME_SIZE = 24
BOSS_INTRO_SIZE = 48
BOSS_INTRO_COLOR = (255, 90, 90)
COUNTER_PIP_SIZE = 18
COUNTER_PIP_SPACE = 10
COUNTER_PIP_GAP = 12
BULLET_DIM = 0.35
BULLET_TEXT_SIZE = 48
BULLET_BAR_W = 420
BULLET_BAR_H = 10
BULLET_BAR_COLOR = (255, 214, 90)
BUTTON_COLOR = (60, 44, 96)
BUTTON_HOVER = (96, 72, 150)
BUTTON_BORDER = (240, 240, 250)
FOCUS_BORDER = (255, 214, 90)
BUTTON_TEXT_SIZE = 24
PROGRESS_BAR_W = 420
PROGRESS_BAR_H = 8
PROGRESS_BAR_TOP = 56
PROGRESS_COLOR = (255, 214, 90)
GAUGE_W = 120
GAUGE_H = 12
# 근접병이 칼을 치켜드는 준비 동작에도 가려지지 않는 높이다.
GAUGE_GAP = 48
GAUGE_ZONE_COLOR = (60, 120, 70)
GAUGE_READY_COLOR = (120, 240, 140)
GAUGE_CURSOR_W = 4
GAUGE_CURSOR_OVER = 5
HEART_SHAKE_TIME = 0.3
HEART_SHAKE = 4
HEAL_NOTICE_TIME = 1.2
HEAL_COLOR = (120, 240, 140)
FLASH_TIME = 0.5
BANNER_HOLD_TIME = 1.0
BANNER_SHRINK_TIME = 0.5
# 배너가 줄어들며 캐시할 글꼴 크기 단계
BANNER_SIZES = (60, 52, 44, 36, 30, 24)
AMBUSH_HELP = 'U I 막기   J 베기   W 점프   A D 이동'
# 화면 맨 아래 검은 띠 위에 프롤로그와 같은 배치로 대사를 그린다.
DIALOGUE_BAR_H = 76
DIALOGUE_ROW_GAP = 30
DIALOGUE_TEXT_COLOR = (245, 241, 232)
DIALOGUE_SPEAKER = '검사'
DIALOGUE_SPEAKER_X = 56
DIALOGUE_TEXT_X = 190
DIALOGUE_TEXT_W = config.SCREEN_W - DIALOGUE_TEXT_X - 60
DIALOGUE_TEXT_SIZE = 24
DIALOGUE_OPEN_TIME = 0.18
DIALOGUE_TYPE_TIME = 0.035
DIALOGUE_HOLD_TIME = 2.4
DIALOGUE_FADE_OUT = 0.35
DIALOGUE_CLOSE_RATIO = 0.45
# 컷신(프롤로그, 최종 보스 등장)에서 아래 검은 띠에 쓰는 두 사람의 대사. 화자 이름표와 색이다.
SPEAKERS = {'최종보스': ('???', (196, 150, 255)), '주인공': ('검사', (255, 214, 90))}
CUTSCENE_TYPE_TIME = 0.04
CUTSCENE_HINT_COLOR = (150, 140, 170)
CUTSCENE_MARK_BLINK = 3
LORD_HINT = '참격은 점프와 슬라이딩으로 피하고, 필살 참격은 SPACE로 맞받아쳐라'

fonts = {}


def get_font(size, bold=None):
    use_bold = size >= TITLE_FONT_MIN_SIZE if bold is None else bold
    key = (size, use_bold)
    if key not in fonts:
        fonts[key] = load_font(TITLE_FONT_PATH if use_bold else FONT_PATH, size)
    return fonts[key]


def get_fallback_font(size):
    key = (size, 'fallback')
    if key not in fonts:
        fonts[key] = load_font(FALLBACK_FONT_PATH, size)
    return fonts[key]


def text_width(font, text):
    w = ctypes.c_int()
    h = ctypes.c_int()
    TTF_SizeUTF8(font.font, text.encode('utf-8'), ctypes.byref(w), ctypes.byref(h))
    return w.value


def _split_fallback_runs(text):
    runs = []
    cur = []
    cur_fb = None
    for ch in text:
        fb = ch in FALLBACK_CHARS
        if cur_fb is None or fb == cur_fb:
            cur.append(ch)
            cur_fb = fb
        else:
            runs.append((''.join(cur), cur_fb))
            cur = [ch]
            cur_fb = fb
    if cur:
        runs.append((''.join(cur), cur_fb))
    return runs


def _draw_scaled(font, x, y, text, color, scale):
    sdl_color = SDL_Color(color[0], color[1], color[2])
    surface = TTF_RenderUTF8_Blended(font.font, text.encode('utf-8'), sdl_color)
    if not surface:
        return 0
    renderer = pico2d.pico2d.renderer
    texture = SDL_CreateTextureFromSurface(renderer, surface)
    w = surface.contents.w / scale
    h = surface.contents.h / scale
    SDL_FreeSurface(surface)
    SDL_SetTextureScaleMode(texture, SDL_ScaleModeLinear)
    rect = SDL_FRect(x, get_canvas_height() - y - h / 2, w, h)
    SDL_RenderCopyF(renderer, texture, None, ctypes.byref(rect))
    SDL_DestroyTexture(texture)
    return w


def draw_text(size, x, y, text, color=TEXT_COLOR, align=0, bold=None, shadow=False):
    """align은 x가 글자의 어디에 놓이는지 나타낸다. 0은 왼쪽 끝, 0.5는 가운데, 1은 오른쪽 끝이다."""
    if not text:
        return
    if shadow:
        offset = 3 if size >= 40 else 2
        draw_text(size, x + offset, y - offset, text, TEXT_SHADOW_COLOR, align=align, bold=bold)
    use_bold = size >= TITLE_FONT_MIN_SIZE if bold is None else bold
    scale = settings.render_scale
    if not use_bold and any(ch in FALLBACK_CHARS for ch in text):
        runs = _split_fallback_runs(text)
        render_size = size if scale <= 1.01 else max(1, round(size * scale))
        parts = [(chunk, get_fallback_font(render_size) if fb else get_font(render_size, bold=False)) for chunk, fb in runs]
        div = 1.0 if scale <= 1.01 else scale
        total_w = sum(text_width(font, chunk) for chunk, font in parts) / div
        cur_x = x - total_w * align
        for chunk, font in parts:
            if scale <= 1.01:
                font.draw(cur_x, y, chunk, color)
                cur_x += text_width(font, chunk)
            else:
                cur_x += _draw_scaled(font, cur_x, y, chunk, color, scale)
        return
    if scale <= 1.01:
        font = get_font(size, bold=use_bold)
        font.draw(x - text_width(font, text) * align, y, text, color)
        return
    # 전체 화면 등 확대 출력 시 실제 출력 배율 크기로 래스터화해 글자 계단 깨짐과 흐림을 없앤다.
    font = get_font(max(1, round(size * scale)), bold=use_bold)
    w = text_width(font, text) / scale
    _draw_scaled(font, x - w * align, y, text, color, scale)


def draw_overlay(path, opacity):
    image = get_image(path)
    image.opacify(opacity)
    image.draw_to_origin(0, 0, config.SCREEN_W, config.SCREEN_H)
    # opacify는 텍스처 자체를 바꾸므로 같은 이미지를 쓰는 다른 곳에 남지 않게 되돌린다.
    image.opacify(1)


# 메뉴와 창은 키보드로만 고른다. W, A, S, D나 화살표로 옮기고 J, SPACE, Enter로 누른다.
NAV_KEYS = {SDLK_a: (-1, 0), SDLK_LEFT: (-1, 0), SDLK_d: (1, 0), SDLK_RIGHT: (1, 0),
            SDLK_w: (0, 1), SDLK_UP: (0, 1), SDLK_s: (0, -1), SDLK_DOWN: (0, -1)}
SELECT_KEYS = (SDLK_j, SDLK_SPACE, SDLK_RETURN)


def nav_direction(event):
    """메뉴를 옮기는 키를 눌렀으면 (가로, 세로) 방향을, 아니면 None을 돌려준다."""
    return NAV_KEYS.get(event.key) if event.type == SDL_KEYDOWN else None


def is_select(event):
    return event.type == SDL_KEYDOWN and event.key in SELECT_KEYS


def next_focus(items, current, direction):
    """화면에서 current의 가운데로부터 direction 쪽에 있는 가장 가까운 항목. 그쪽에 없으면 current다.
    항목은 center()로 화면 가운데 좌표를 알려 준다."""
    dx, dy = direction
    cx, cy = current.center()
    best, best_score = current, math.inf
    for item in items:
        x, y = item.center()
        along = (x - cx) * dx + (y - cy) * dy
        if item is current or along <= 0:
            continue
        # 비스듬히 떨어진 항목보다 곧게 그쪽에 있는 항목을 먼저 고른다.
        score = along + 2 * (abs((x - cx) * dy) + abs((y - cy) * dx))
        if score < best_score:
            best, best_score = item, score
    return best


def draw_focus_border(left, bottom, right, top, focused, color=BUTTON_BORDER):
    """키보드로 고른 항목은 두꺼운 금빛 테두리로 보여 준다."""
    if not focused:
        draw_rectangle(left, bottom, right, top, *color, 255, False)
        return
    for inset in range(3):
        draw_rectangle(left + inset, bottom + inset, right - inset, top - inset, *FOCUS_BORDER, 255, False)


def fade_color(color, alpha):
    return tuple(round(c * alpha) for c in color)


def wrap_dialogue(text):
    font = get_font(DIALOGUE_TEXT_SIZE)
    rows = ['']
    for word in text.split(' '):
        joined = f'{rows[-1]} {word}' if rows[-1] else word
        if text_width(font, joined) <= DIALOGUE_TEXT_W:
            rows[-1] = joined
        else:
            rows.append(word)
    return rows


class Line:
    """컷신 아래 띠에 한 글자씩 나타나는 대사 한 줄. data는 {'speaker', 'text'}다. 다 나온 뒤 넘기면 done이 된다."""

    def __init__(self, data, type_time=CUTSCENE_TYPE_TIME):
        self.name, self.color = SPEAKERS[data['speaker']]
        self.rows = wrap_dialogue(data['text'])
        self.length = sum(len(row) for row in self.rows)
        self.type_time = type_time
        self.shown = 0
        self.time = 0
        self.done = False

    def update(self, dt):
        self.time += dt
        self.shown = min(self.length, self.shown + dt / self.type_time)

    def confirm(self):
        if self.shown < self.length:
            self.shown = self.length
        else:
            self.done = True

    def draw(self):
        mid = DIALOGUE_BAR_H / 2
        draw_text(DIALOGUE_TEXT_SIZE, DIALOGUE_SPEAKER_X, mid, self.name, self.color, bold=True)
        top = mid + DIALOGUE_ROW_GAP * (len(self.rows) - 1) / 2
        left = int(self.shown)
        for i, row in enumerate(self.rows):
            if left <= 0:
                break
            draw_text(DIALOGUE_TEXT_SIZE, DIALOGUE_TEXT_X, top - i * DIALOGUE_ROW_GAP, row[:left], DIALOGUE_TEXT_COLOR)
            left -= len(row)
        if self.shown >= self.length and int(self.time * CUTSCENE_MARK_BLINK) % 2 == 0:
            draw_text(DIALOGUE_TEXT_SIZE, config.SCREEN_W - 40, mid - DIALOGUE_ROW_GAP / 2, '▼', CUTSCENE_HINT_COLOR, align=0.5)


class Button:
    def __init__(self, x, y, w, h, text):
        self.left = x - w / 2
        self.bottom = y - h / 2
        self.right = x + w / 2
        self.top = y + h / 2
        self.text = text
        self.focused = False

    def center(self):
        return (self.left + self.right) / 2, (self.bottom + self.top) / 2

    def draw(self, selected=False):
        fill = BUTTON_HOVER if self.focused or selected else BUTTON_COLOR
        draw_rectangle(self.left, self.bottom, self.right, self.top, *fill, 255, True)
        draw_focus_border(self.left, self.bottom, self.right, self.top, self.focused)
        draw_text(BUTTON_TEXT_SIZE, (self.left + self.right) / 2, (self.bottom + self.top) / 2, self.text, align=0.5)


class HUD:
    def __init__(self, player, chunks, wakeup_line=None):
        self.player = player
        self.chunks = chunks
        self.shown_stage = player.stage
        self.shown_hp = player.hp
        self.time = 0
        self.flash = 0
        self.heart_shake = 0
        self.heal_notice = 0
        self.flip_hint = 0
        self.was_gravity_flip = False
        self.wakeup_line = wakeup_line
        self.dialogue_text = ''
        self.dialogue_rows = None
        self.dialogue_open = 0
        self.dialogue_shown = 0
        self.dialogue_hold = 0
        self.dialogue_fade = 0
        self.last_dialogue = ''
        self.was_ambush_standoff = False
        self.was_ambush_clear = False
        self.was_in_hideout = player.hideout is not None and player.hideout.is_inside()
        # 배너는 스테이지가 바뀔 때만 나오므로 처음에는 이미 끝난 상태로 둔다.
        self.banner_time = BANNER_HOLD_TIME + BANNER_SHRINK_TIME

    def show_dialogue(self, text):
        already_open = self.has_dialogue() and self.dialogue_open >= DIALOGUE_OPEN_TIME and self.dialogue_fade >= DIALOGUE_FADE_OUT * DIALOGUE_CLOSE_RATIO
        self.last_dialogue = text
        self.dialogue_text = text.strip().strip('"')
        self.dialogue_rows = None
        self.dialogue_open = DIALOGUE_OPEN_TIME if already_open else 0
        self.dialogue_shown = 0
        self.dialogue_hold = DIALOGUE_HOLD_TIME
        self.dialogue_fade = DIALOGUE_FADE_OUT

    def has_dialogue(self):
        return bool(self.dialogue_text) and self.dialogue_fade > 0

    def update(self, dt):
        self.time += dt
        self.flash = max(0, self.flash - dt)
        self.heart_shake = max(0, self.heart_shake - dt)
        self.heal_notice = max(0, self.heal_notice - dt)
        self.flip_hint = max(0, self.flip_hint - dt)
        self.banner_time += dt
        if self.player.gravity_flip and not self.was_gravity_flip:
            self.flip_hint = config.GRAVITY_FLIP_HINT_TIME
        self.was_gravity_flip = self.player.gravity_flip
        if self.wakeup_line and (self.player.state is not self.player.wakeup_state
                                 or self.player.wakeup_state.timer >= config.WAKEUP_FADE_TIME):
            self.show_dialogue(self.wakeup_line)
            self.wakeup_line = None
        if self.player.line:
            self.show_dialogue(self.player.line)
            self.player.line = None
        if self.player.just_upgraded and not self.player.window:
            self.player.just_upgraded = False
            self.show_dialogue(pick_line(WAKEUP_CONTEXT_LINES['upgraded'], self.last_dialogue))
        ambush = self.player.ambush
        standoff = ambush is not None and ambush.in_standoff()
        cleared = ambush is not None and ambush.state == 'clear'
        if standoff and not self.was_ambush_standoff:
            self.show_dialogue(pick_line(AMBUSH_STANDOFF_LINES, self.last_dialogue))
        elif cleared and not self.was_ambush_clear:
            self.show_dialogue(pick_line(AMBUSH_CLEAR_LINES, self.last_dialogue))
        self.was_ambush_standoff = standoff
        self.was_ambush_clear = cleared
        if self.dialogue_text:
            length = len(self.dialogue_text)
            if self.dialogue_open < DIALOGUE_OPEN_TIME:
                self.dialogue_open = min(DIALOGUE_OPEN_TIME, self.dialogue_open + dt)
            elif self.dialogue_shown < length:
                self.dialogue_shown = min(length, self.dialogue_shown + dt / DIALOGUE_TYPE_TIME)
            elif self.dialogue_hold > 0:
                self.dialogue_hold = max(0, self.dialogue_hold - dt)
            else:
                self.dialogue_fade = max(0, self.dialogue_fade - dt)
                if self.dialogue_fade <= 0:
                    self.dialogue_text = ''
                    self.dialogue_rows = None
        self.player.dialogue_active = self.has_dialogue()
        if self.player.hp < self.shown_hp:
            self.heart_shake = HEART_SHAKE_TIME
        elif self.player.hp > self.shown_hp:
            self.heal_notice = HEAL_NOTICE_TIME
        self.shown_hp = self.player.hp
        if self.shown_stage != self.player.stage:
            self.shown_stage = self.player.stage
            self.flash = FLASH_TIME
            self.banner_time = 0
        in_hideout = self.player.hideout is not None and self.player.hideout.is_inside()
        if self.was_in_hideout and not in_hideout:
            self.banner_time = 0
        self.was_in_hideout = in_hideout

    def stage_label(self):
        if self.player.hideout and self.player.hideout.is_inside():
            return self.player.hideout.location_name()
        if self.player.route and hasattr(self.player.route, 'location_name'):
            return self.player.route.location_name()
        return f'STAGE {self.player.stage + 1} · {config.STAGES[self.player.stage]["name"]}'

    def draw_stage(self):
        center_x = config.SCREEN_W / 2
        top_y = config.SCREEN_H - MARGIN - STAGE_SIZE / 2
        t = (self.banner_time - BANNER_HOLD_TIME) / BANNER_SHRINK_TIME
        if t >= 1:
            draw_text(STAGE_SIZE, center_x, top_y, self.stage_label(), align=0.5, bold=True, shadow=True)
            return
        t = max(0, t)
        size = BANNER_SIZES[min(len(BANNER_SIZES) - 1, int(t * len(BANNER_SIZES)))]
        y = config.SCREEN_H * 0.72 + (top_y - config.SCREEN_H * 0.72) * t
        draw_text(size, center_x, y, self.stage_label(), align=0.5, bold=True, shadow=True)

    def draw_progress(self):
        left = config.SCREEN_W / 2 - PROGRESS_BAR_W / 2
        right = left + PROGRESS_BAR_W
        bottom = config.SCREEN_H - PROGRESS_BAR_TOP
        draw_rectangle(left, bottom, right, bottom + PROGRESS_BAR_H, *BOSS_BAR_BG, 255, True)
        draw_rectangle(left, bottom, left + PROGRESS_BAR_W * self.chunks.progress(), bottom + PROGRESS_BAR_H, *PROGRESS_COLOR, 255, True)
        draw_rectangle(left, bottom, right, bottom + PROGRESS_BAR_H, *BUTTON_BORDER, 255, False)

    def draw_dash(self):
        if self.player.gravity_flip:
            draw_text(DASH_SIZE, MARGIN, MARGIN + DASH_SIZE / 2, 'SPACE 중력 반전', GOLD_COLOR)
            self.draw_skill_slots()
            return
        charges = self.player.dash_charges
        text = f'일섬 {charges}/{self.player.max_dash_charges()}'
        if charges < self.player.max_dash_charges():
            text += f'  {self.player.dash_recharge:.1f}'
        color = TEXT_COLOR if charges > 0 else DASH_EMPTY_COLOR
        draw_text(DASH_SIZE, MARGIN, MARGIN + DASH_SIZE / 2, text, color)
        self.draw_skill_slots()

    def draw_skill_slots(self):
        """배운 키 스킬의 쿨타임. 참격은 기를 모으는 동안 단을, 방어막은 켜져 있는 동안 남은 시간을 보여 준다."""
        player = self.player
        slots = []
        if record.has_skill('wave'):
            if player.wave_charge is not None:
                slots.append((f'K {player.wave_level()}단', 0, WAVE_CHARGE_COLOR))
            else:
                slots.append(('K 참격', player.wave_cooldown, GOLD_COLOR))
        if record.has_skill('iai'):
            slots.append(('L 발도', player.iai_cooldown, GOLD_COLOR))
        if record.has_skill('shield'):
            if player.shield_timer > 0:
                slots.append((f'방어막 {player.shield_timer:.1f}', 0, SHIELD_ON_COLOR))
            else:
                slots.append(('O 방어막', player.shield_cooldown, GOLD_COLOR))
        x = SKILL_SLOT_X
        y = MARGIN + DASH_SIZE / 2
        for name, cooldown, color in slots:
            text = f'{name} {cooldown:.0f}' if cooldown > 0 else name
            draw_text(SKILL_SLOT_SIZE, x, y, text, DASH_EMPTY_COLOR if cooldown > 0 else color)
            x += SKILL_SLOT_GAP

    def draw_boss(self, boss, ratio, hint):
        """보스 이름과 막대. ratio는 막대가 찬 비율(보스의 남은 HP, 중간 보스의 남은 시간)이다."""
        x = config.SCREEN_W / 2
        left = x - BOSS_BAR_W / 2
        right = left + BOSS_BAR_W
        bottom = config.SCREEN_H - BOSS_BAR_TOP
        draw_text(BOSS_NAME_SIZE, x, bottom + BOSS_BAR_H + 16, boss.NAME, align=0.5, bold=True, shadow=True)
        draw_rectangle(left, bottom, right, bottom + BOSS_BAR_H, *BOSS_BAR_BG, 255, True)
        draw_rectangle(left, bottom, left + BOSS_BAR_W * ratio, bottom + BOSS_BAR_H, *BOSS_BAR_COLOR, 255, True)
        draw_rectangle(left, bottom, right, bottom + BOSS_BAR_H, 240, 240, 250, 255, False)
        if boss.state == 'intro':
            draw_text(BOSS_INTRO_SIZE, x, config.SCREEN_H * 0.66, f'{boss.NAME} 등장', BOSS_INTRO_COLOR, align=0.5, shadow=True)
            draw_text(BOSS_NAME_SIZE, x, config.SCREEN_H * 0.58, hint, align=0.5, shadow=True)

    def draw_letterbox(self, ratio, max_h=config.AMBUSH_LETTERBOX_H):
        bar_h = max_h * ratio
        if bar_h > 0:
            draw_rectangle(0, 0, config.SCREEN_W, bar_h, 0, 0, 0, 255, True)
            draw_rectangle(0, config.SCREEN_H - bar_h, config.SCREEN_W, config.SCREEN_H, 0, 0, 0, 255, True)

    def draw_ambush(self, ambush):
        x = config.SCREEN_W / 2
        if ambush.in_standoff():
            draw_text(BOSS_INTRO_SIZE, x, config.SCREEN_H * 0.66, '포위당했다!', BOSS_INTRO_COLOR, align=0.5, shadow=True)
            draw_text(BOSS_NAME_SIZE, x, config.SCREEN_H * 0.58, 'A, D로 움직이며 양옆의 검사를 모두 처치하라', align=0.5, shadow=True)
        if ambush.state not in ('intro', 'fight'):
            return
        # 매복에서는 W/S가 점프·슬라이딩 대신 막기가 되므로 아래 검은 띠 오른쪽에 알려 준다.
        draw_text(DASH_SIZE, config.SCREEN_W - MARGIN, MARGIN + DASH_SIZE / 2, AMBUSH_HELP, GOLD_COLOR, align=1)
        if ambush.state != 'fight':
            return
        total = len(ambush.enemies)
        alive = ambush.alive_count()
        left = x - BOSS_BAR_W / 2
        right = left + BOSS_BAR_W
        bottom = config.SCREEN_H - BOSS_BAR_TOP
        draw_text(BOSS_NAME_SIZE, x, bottom + BOSS_BAR_H + 16, f'{ambush.NAME}  ({alive}/{total})', align=0.5, bold=True)
        draw_rectangle(left, bottom, right, bottom + BOSS_BAR_H, *BOSS_BAR_BG, 255, True)
        draw_rectangle(left, bottom, left + BOSS_BAR_W * alive / total, bottom + BOSS_BAR_H, *BOSS_BAR_COLOR, 255, True)
        draw_rectangle(left, bottom, right, bottom + BOSS_BAR_H, 240, 240, 250, 255, False)

    def draw_counter(self, midboss):
        """중간 보스의 반격 단계. 막대 아래 칸에 튕겨 낸 탄으로 맞힌 횟수를 채우고, 반격이 시작될 때는 화면 가운데에 알린다."""
        x = config.SCREEN_W / 2
        top = config.SCREEN_H - BOSS_BAR_TOP - COUNTER_PIP_GAP
        count = config.BROOM_STUN_HITS
        for i in range(count):
            left = x + (i - count / 2) * (COUNTER_PIP_SIZE + COUNTER_PIP_SPACE) + COUNTER_PIP_SPACE / 2
            bottom = top - COUNTER_PIP_SIZE
            draw_rectangle(left, bottom, left + COUNTER_PIP_SIZE, top, *(GOLD_COLOR if i < midboss.hits else BOSS_BAR_BG), 255, True)
            draw_rectangle(left, bottom, left + COUNTER_PIP_SIZE, top, *BUTTON_BORDER, 255, False)
        if midboss.timer > 0:
            draw_text(BOSS_INTRO_SIZE, x, config.SCREEN_H * 0.66, '마녀의 반격', BOSS_INTRO_COLOR, align=0.5, shadow=True)
            draw_text(BOSS_NAME_SIZE, x, config.SCREEN_H * 0.58, f'운석을 피하며 반짝이는 탄을 튕겨 마녀를 {count}번 맞혀라', align=0.5, shadow=True)

    def draw_slash_gauge(self, camera):
        """노리는 몬스터 머리 위의 베기 게이지. 다가갈수록 커서가 오른쪽으로 가고, 초록 칸 안에서 베면 맞는다.
        검사처럼 TIMING_GAUGE인 몬스터는 커서가 저절로 왕복하고, 사거리 안에서 커서가 초록 칸에 있을 때 베어야 맞는다."""
        aim = self.player.gauge_target()
        if aim is None:
            return
        monster, gap, reach = aim
        left = monster.x - camera.x - GAUGE_W / 2
        right = left + GAUGE_W
        bottom = monster.get_bb()[3] - camera.y + GAUGE_GAP
        top = bottom + GAUGE_H
        if monster.TIMING_GAUGE:
            # 거리 대신 왕복하는 커서와 무작위 위치의 초록 칸을 보여 준다. 커서가 초록 칸 안일 때 벤 칼만 맞는다.
            zone_left = left + GAUGE_W * monster.zone
            zone_right = zone_left + GAUGE_W * monster.zone_width()
            cursor = left + GAUGE_W * monster.gauge_cursor(monster.gauge_time)
        else:
            span = reach + config.SLASH_GAUGE_LEAD
            # 커서는 플레이어가 다가가는 쪽으로 움직인다. 왼쪽을 보면 게이지를 뒤집는다.
            facing = self.player.facing
            near = right if facing > 0 else left
            zone_edge = near - facing * GAUGE_W * reach / span
            zone_left, zone_right = min(zone_edge, near), max(zone_edge, near)
            cursor = near - facing * GAUGE_W * gap / span
        ready = gap <= reach
        draw_rectangle(left, bottom, right, top, *BOSS_BAR_BG, 255, True)
        draw_rectangle(zone_left, bottom, zone_right, top, *(GAUGE_READY_COLOR if ready else GAUGE_ZONE_COLOR), 255, True)
        draw_rectangle(left, bottom, right, top, *(GOLD_COLOR if ready else BUTTON_BORDER), 255, False)
        draw_rectangle(cursor - GAUGE_CURSOR_W / 2, bottom - GAUGE_CURSOR_OVER, cursor + GAUGE_CURSOR_W / 2, top + GAUGE_CURSOR_OVER,
                       *TEXT_COLOR, 255, True)

    def draw_bullet_time(self):
        draw_overlay('assets/ui/black.png', BULLET_DIM)
        x = config.SCREEN_W / 2
        draw_text(BULLET_TEXT_SIZE, x, config.SCREEN_H * 0.68, 'J + K 동시에!', BULLET_BAR_COLOR, align=0.5, shadow=True)
        left = x - BULLET_BAR_W / 2
        y = config.SCREEN_H * 0.6
        remain = self.player.bullet_timer / config.BULLET_TIME_MAX
        draw_rectangle(left, y, left + BULLET_BAR_W * remain, y + BULLET_BAR_H, *BULLET_BAR_COLOR, 255, True)

    def draw_dialogue(self):
        if not self.has_dialogue() or self.player.window or self.player.bullet_target:
            return
        if self.dialogue_rows is None:
            self.dialogue_rows = wrap_dialogue(self.dialogue_text)
        h = DIALOGUE_BAR_H + DIALOGUE_ROW_GAP * max(0, len(self.dialogue_rows) - 1)
        fade_t = self.dialogue_fade / DIALOGUE_FADE_OUT
        if self.dialogue_open < DIALOGUE_OPEN_TIME:
            bar_h = h * (self.dialogue_open / DIALOGUE_OPEN_TIME)
            draw_rectangle(0, 0, config.SCREEN_W, bar_h, 0, 0, 0, 255, True)
            return
        if fade_t <= DIALOGUE_CLOSE_RATIO:
            bar_h = h * (fade_t / DIALOGUE_CLOSE_RATIO)
            draw_rectangle(0, 0, config.SCREEN_W, bar_h, 0, 0, 0, 255, True)
            return
        draw_rectangle(0, 0, config.SCREEN_W, h, 0, 0, 0, 255, True)
        alpha = min(1, (fade_t - DIALOGUE_CLOSE_RATIO) / (1 - DIALOGUE_CLOSE_RATIO))
        speaker_color = fade_color(GOLD_COLOR, alpha)
        text_color = fade_color(DIALOGUE_TEXT_COLOR, alpha)
        mid = h / 2
        draw_text(DIALOGUE_TEXT_SIZE, DIALOGUE_SPEAKER_X, mid, DIALOGUE_SPEAKER, speaker_color, bold=True)
        top_row = mid + DIALOGUE_ROW_GAP * (len(self.dialogue_rows) - 1) / 2
        left = int(self.dialogue_shown)
        for i, row in enumerate(self.dialogue_rows):
            if left <= 0:
                break
            draw_text(DIALOGUE_TEXT_SIZE, DIALOGUE_TEXT_X, top_row - i * DIALOGUE_ROW_GAP, row[:left], text_color)
            left -= len(row)

    def draw(self, camera):
        # 매복이나 보스 등장 컷신의 검은 띠는 하트와 일섬 표시가 가려지지 않도록 HUD보다 먼저 그린다.
        if self.player.ambush:
            self.draw_letterbox(self.player.ambush.letterbox())
        elif self.player.boss and self.player.boss.letterbox() > 0:
            self.draw_letterbox(self.player.boss.letterbox(), config.WITCH_INTRO_LETTERBOX_H)
        if self.player.bullet_target:
            self.draw_bullet_time()
        self.draw_slash_gauge(camera)

        full = get_image('assets/ui/heart_full.png')
        empty = get_image('assets/ui/heart_empty.png')
        for i in range(self.player.max_hp):
            left = MARGIN + i * (HP_SIZE + HP_GAP)
            bottom = config.SCREEN_H - MARGIN - HP_SIZE
            if self.heart_shake > 0:
                left += random.randint(-HEART_SHAKE, HEART_SHAKE)
                bottom += random.randint(-HEART_SHAKE, HEART_SHAKE)
            image = full if i < self.player.hp else empty
            image.draw_to_origin(left, bottom, HP_SIZE, HP_SIZE)
        if record.has_skill('revive') and not self.player.revived:
            draw_text(REVIVE_SIZE, MARGIN + self.player.max_hp * (HP_SIZE + HP_GAP) + 4, config.SCREEN_H - MARGIN - HP_SIZE / 2,
                      '부활', REVIVE_COLOR)
        if self.player.god_mode:
            draw_text(GOD_MODE_SIZE, MARGIN, config.SCREEN_H - MARGIN - HP_SIZE - 18, '무적 모드 (F2)', GOD_MODE_COLOR)

        # 강화 창이 상단 가운데를 가리므로 창을 연 동안은 그리지 않는다.
        if not self.player.window:
            self.draw_stage()

        right = config.SCREEN_W - MARGIN
        top = config.SCREEN_H - MARGIN - GOLD_SIZE / 2
        draw_text(GOLD_SIZE, right, top, f'골드 {record.data["gold"]:,}', GOLD_COLOR, align=1)
        draw_text(GOLD_SIZE, right, top - GOLD_SIZE - 6, f'이번 런 +{self.player.run_gold:,}', align=1)
        if self.player.combo > 0:
            draw_text(COMBO_SIZE, right, config.SCREEN_H / 2, f'COMBO {self.player.combo}', GOLD_COLOR, align=1, bold=True, shadow=True)
        if self.heal_notice > 0:
            draw_text(COMBO_SIZE, right, config.SCREEN_H / 2 - COMBO_SIZE - 8, 'HP 회복', HEAL_COLOR, align=1)

        self.draw_dash()
        boss = self.player.boss
        midboss = self.player.midboss
        ambush = self.player.ambush
        lord = self.player.lord
        if boss:
            if boss.state != 'cutscene':
                self.draw_boss(boss, boss.hp / boss.MAX_HP, 'A, D로 움직여 베어라')
        elif midboss:
            self.draw_boss(midboss, midboss.remain / config.MIDBOSS_TIME, 'W, A, S, D로 날아 버티고, 반짝이는 탄은 베어 튕겨 내라')
            if midboss.state == 'counter':
                self.draw_counter(midboss)
        elif ambush:
            self.draw_ambush(ambush)
        elif lord and lord.state != 'wait':
            self.draw_boss(lord, 1 - lord.hits / config.LORD_HP, LORD_HINT)
        elif (not self.player.window and not (self.player.hideout and self.player.hideout.is_inside())
              and not (self.player.route and self.player.route.state != 'approach')
              and not self.player.abyss and not self.player.eclipse):
            self.draw_progress()

        if self.player.gravity_flip and self.flip_hint > 0 and not self.player.window and not self.player.climb:
            draw_text(BOSS_NAME_SIZE, config.SCREEN_W / 2, config.SCREEN_H * 0.72,
                      '중력 반전! SPACE 반전 · W 점프 · S 슬라이딩 · J 베기', GOLD_COLOR, align=0.5)

        self.draw_dialogue()

        if self.flash > 0:
            draw_overlay('assets/ui/white.png', self.flash / FLASH_TIME)
