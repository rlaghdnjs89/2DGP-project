import math

from pico2d import SDL_KEYDOWN, SDLK_ESCAPE, SDLK_F1, SDLK_r, draw_rectangle

import config
import game_framework
import play_mode
import prologue_mode
import record
import settings
import sound
from camera import Camera
from sprite import Effect, get_image
from ui import Button, draw_focus_border, draw_overlay, draw_text, is_select, nav_direction, next_focus

TITLE_BG_IMAGE = 'assets/ui/title_screen_bg.png'
SUNBURST_Y = 468
SUNBURST_SCALE = 1.75

INFO_SIZE = 20
HELP_SIZE = 18
DEV_OPACITY = 0.82
DEV_TITLE_SIZE = 44
DEV_COL_GAP = 250
DEV_COL_W = 240
DEV_COL_BOTTOM = 156
DEV_COL_TOP = 540
DEV_BUTTON_W = 220
DEV_BUTTON_H = 36
DEV_ROW_TOP = 508
DEV_ROW_STEP = 40
DEV_RESET_W = 300
DEV_BOTTOM_Y = 114
DEV_COLUMNS = (
    (0, (
        ('스테이지 1', 'run'),
        ('검사 매복', 'ambush'),
        ('검귀', 'lord'),
        ('번개 질주', 'after_ambush'),
        ('고성 성문', 'gate'),
        ('수문장 처형', 'boss_end'),
        ('보스 1', 'boss'),
        ('스킬 수련장', 'training'),
    )),
    (1, (
        ('스테이지 2', 'run'),
        ('중간 보스 2', 'midboss'),
        ('마녀 격파', 'midboss_end'),
        ('발판 등반', 'climb'),
        ('자동 등반', 'run_climb'),
        ('보스 2', 'boss'),
        ('보스 2 처치', 'witch_end'),
        ('스킬 수련장', 'training'),
    )),
    (2, (
        ('스테이지 3', 'run'),
        ('심연 폭주', 'rampage'),
        ('심연의 눈', 'abyss'),
        ('혈월 강림', 'eclipse'),
        ('성채 입구', 'abyss_gate'),
        ('전초 시련', 'abyss_trial'),
        ('보스 3', 'boss'),
        ('보스 3 폭주', 'boss_rage'),
        ('스킬 수련장', 'training'),
    )),
    # 스테이지 3 보스를 쓰러뜨린 뒤의 최종 보스
    (2, (
        ('보스 3 처치', 'exec_end'),
        ('최종 보스 등장', 'final_intro'),
        ('최종 보스', 'final'),
        ('잔상 섬광전', 'final_duel'),
        ('최후의 일격', 'final_end'),
    )),
    # 스테이지 2 보스가 도망쳐 들어가는 추억의 차원과, 보스 앞의 산정(결계 낙하)과 결계 미궁
    (1, (
        ('봄 차원', 'dim_spring'),
        ('여름 차원', 'dim_summer'),
        ('가을 차원', 'dim_autumn'),
        ('겨울 차원', 'dim_winter'),
        ('결계 낙하', 'summit'),
        ('결계 미궁', 'maze'),
    )),
)

PANEL_OPACITY = 0.68
BAR_H = 104
BAR_BORDER_COLOR = (95, 84, 120)
PANEL_BORDER_COLOR = (95, 84, 120)
START_FILL = (128, 28, 46)
START_HOVER = (180, 40, 62)
START_BORDER = (255, 214, 90)
MENU_FILL = (28, 22, 40)
MENU_HOVER = (58, 46, 82)
MENU_BORDER = (160, 150, 185)
ARMED_FILL = (115, 26, 40)
ARMED_HOVER = (155, 36, 54)

TEXT_COLOR = (245, 241, 232)
ACCENT_COLOR = (255, 90, 110)
GOLD_COLOR = (255, 214, 90)
SUB_COLOR = (195, 190, 212)
HELP = 'A D 이동   W 점프   S 슬라이딩   SPACE 일섬   J 베기   K L O 스킬   U I 막기   F 강화   ESC 일시 정지'
MENU_HELP = 'W A S D 고르기   J · SPACE 결정'

SETTINGS_OPACITY = 0.78
SETTINGS_LEFT = 320
SETTINGS_RIGHT = 960
SETTINGS_BOTTOM = 40
SETTINGS_TOP = 690
# 설정 줄의 세로 위치(화면 모드, 흔들림, 배경음, 효과음)
SETTINGS_ROWS = (566, 494, 422, 350)
VOLUME_BUTTON_X = 781
VOLUME_BUTTON_W = 246
VOLUME_ON = (255, 214, 90)
VOLUME_OFF = (70, 62, 90)
SETTINGS_CONTROLS_LEFT = (
    ('W / S', '점프(2단) · 슬라이딩'),
    ('A / D', '보스전 좌우 이동'),
    ('SPACE', '일섬 · 중력 반전'),
    ('J', '베기 · 탄막 패링'),
)
SETTINGS_CONTROLS_RIGHT = (
    ('K / L / O', '참격 · 발도 · 방어막'),
    ('U / I', '상단 · 중단 막기'),
    ('F', '강화 · 상호작용'),
    ('F11 / ESC', '전체 화면 · 일시 정지'),
)

camera = None
time = 0
sunburst = None
reset_armed = False
dev_open = False
settings_open = False
start_button = None
reset_button = None
settings_button = None
quit_button = None
dev_button = None
windowed_button = None
fullscreen_button = None
shake_on_button = None
shake_off_button = None
music_button = None
sfx_button = None
settings_close_button = None
# 키보드로 고른 버튼. 열린 화면(메인 메뉴, 설정, 개발자 테스트)의 버튼 중 하나다.
focus = None
# (버튼, 시작 스테이지 번호, 원석 다음에 나올 것)
dev_starts = []
dev_reset_button = None
dev_prologue_button = None


def draw_panel(left, bottom, right, top, opacity=PANEL_OPACITY, border=PANEL_BORDER_COLOR):
    image = get_image('assets/ui/black.png')
    image.opacify(opacity)
    image.draw_to_origin(left, bottom, right - left, top - bottom)
    image.opacify(1)
    draw_rectangle(left, bottom, right, top, *border, 255, False)


def draw_menu_button(button, fill, hover, border, text=None, size=INFO_SIZE, text_color=TEXT_COLOR):
    color = hover if button.focused else fill
    draw_rectangle(button.left, button.bottom, button.right, button.top, *color, 255, True)
    draw_focus_border(button.left, button.bottom, button.right, button.top, button.focused, border)
    draw_text(size, (button.left + button.right) / 2, (button.bottom + button.top) / 2, text or button.text, text_color, align=0.5)


def dev_col_x(col):
    """개발자 테스트 칸들을 화면 가운데에 고르게 늘어놓을 때 col번째 칸의 가운데 x."""
    return config.SCREEN_W / 2 + (col - (len(DEV_COLUMNS) - 1) / 2) * DEV_COL_GAP


def init():
    global camera, time, sunburst, reset_armed, dev_open, settings_open
    global start_button, reset_button, settings_button, quit_button, dev_button
    global windowed_button, fullscreen_button, shake_on_button, shake_off_button, music_button, sfx_button, settings_close_button
    global dev_starts, dev_reset_button, dev_prologue_button
    # 개발자 테스트에서 돌아오면 진짜 기록을 다시 보여 준다.
    record.end_dev()
    reset_armed = False
    dev_open = False
    settings_open = False
    center_x = config.SCREEN_W / 2
    menu_y = 66
    reset_button = Button(center_x - 327, menu_y, 200, 44, '기록 초기화 (R)')
    start_button = Button(center_x - 89, menu_y, 240, 44, '게임 시작 (SPACE)')
    settings_button = Button(center_x + 139, menu_y, 180, 44, '설정')
    quit_button = Button(center_x + 337, menu_y, 180, 44, '게임 종료 (ESC)')
    dev_button = Button(config.SCREEN_W - 112, config.SCREEN_H - 38, 184, 36, 'F1 개발자 테스트')

    screen_y, shake_y, music_y, sfx_y = SETTINGS_ROWS
    windowed_button = Button(716, screen_y, 116, 40, '창 모드')
    fullscreen_button = Button(846, screen_y, 116, 40, '전체 화면')
    shake_on_button = Button(716, shake_y, 116, 40, '켜짐')
    shake_off_button = Button(846, shake_y, 116, 40, '꺼짐')
    music_button = Button(VOLUME_BUTTON_X, music_y, VOLUME_BUTTON_W, 40, '')
    sfx_button = Button(VOLUME_BUTTON_X, sfx_y, VOLUME_BUTTON_W, 40, '')
    settings_close_button = Button(center_x, 92, 180, 42, '닫기 (ESC)')

    dev_starts = []
    for col, (stage, items) in enumerate(DEV_COLUMNS):
        x = dev_col_x(col)
        for row, (label, goal) in enumerate(items):
            y = DEV_ROW_TOP - row * DEV_ROW_STEP
            dev_starts.append((Button(x, y, DEV_BUTTON_W, DEV_BUTTON_H, label), stage, goal))
    dev_reset_button = Button(center_x, DEV_BOTTOM_Y, DEV_RESET_W, 46, '테스트 강화 초기화')
    # 스테이지 칸이 다 차서 왼쪽 스테이지 1 칸 아래에 둔다.
    dev_prologue_button = Button(dev_col_x(0), DEV_BOTTOM_Y, DEV_BUTTON_W, 46, '프롤로그')
    set_focus(start_button)
    camera = Camera()
    time = 0
    sunburst = Effect('sunburst', center_x, SUNBURST_Y, scale=SUNBURST_SCALE, loop=True)
    sound.play_music('title')


def start_game():
    sound.play('ui_start')
    play_mode.dev_start = None
    # 프롤로그는 처음 한 번만 보여 준다. 끝나거나 건너뛰면 play_mode로 넘어가 동굴에서 깨어난다.
    game_framework.change_mode(play_mode if record.data['prologue_seen'] else prologue_mode)


def toggle_reset():
    global reset_armed
    # 실수로 지우지 않도록 한 번 더 눌러야 초기화한다.
    if reset_armed:
        record.reset()
    sound.play('ui_select' if reset_armed else 'ui_deny')
    reset_armed = not reset_armed


def set_focus(button):
    global focus
    if focus:
        focus.focused = False
    focus = button
    button.focused = True


def move_focus(buttons, direction):
    button = next_focus(buttons, focus, direction)
    if button is not focus:
        sound.play('ui_move')
        set_focus(button)


def menu_buttons():
    return (reset_button, start_button, settings_button, quit_button, dev_button)


def dev_buttons():
    return [button for button, _, _ in dev_starts] + [dev_reset_button, dev_prologue_button]


def open_dev():
    global dev_open, reset_armed
    sound.play('ui_select')
    dev_open = True
    reset_armed = False
    set_focus(dev_starts[0][0])


def close_dev():
    global dev_open
    sound.play('ui_back')
    dev_open = False
    set_focus(dev_button)


def handle_dev_event(event):
    direction = nav_direction(event)
    if event.type == SDL_KEYDOWN and event.key in (SDLK_F1, SDLK_ESCAPE):
        close_dev()
    elif direction:
        move_focus(dev_buttons(), direction)
    elif is_select(event):
        if focus is dev_reset_button:
            sound.play('ui_select')
            record.reset_dev()
            return
        sound.play('ui_start')
        if focus is dev_prologue_button:
            # 이미 본 기록이어도 바로 프롤로그를 보고, 끝나면 테스트 기록으로 동굴에서 깨어난다.
            record.start_dev()
            play_mode.dev_start = None
            game_framework.change_mode(prologue_mode)
            return
        for button, stage, goal in dev_starts:
            if focus is button:
                record.start_dev()
                play_mode.dev_start = (stage, goal)
                game_framework.change_mode(play_mode)
                return


def settings_buttons():
    return (windowed_button, fullscreen_button, shake_on_button, shake_off_button, music_button, sfx_button, settings_close_button)


def volume_key(button):
    """소리 크기 줄의 버튼이면 그 설정 이름을, 아니면 None을 돌려준다."""
    return {music_button: 'music_volume', sfx_button: 'sfx_volume'}.get(button)


def open_settings():
    global settings_open
    sound.play('ui_select')
    settings_open = True
    set_focus(fullscreen_button if settings.data['fullscreen'] else windowed_button)


def close_settings():
    global settings_open
    sound.play('ui_back')
    settings_open = False
    set_focus(settings_button)


def handle_settings_event(event):
    direction = nav_direction(event)
    if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
        close_settings()
    elif direction and direction[0] and volume_key(focus):
        # 소리 크기 줄에서는 A, D가 옆 버튼으로 옮기지 않고 크기를 바꾼다. 바뀐 효과음 크기를 바로 들려준다.
        sound.set_volume(volume_key(focus), settings.data[volume_key(focus)] + direction[0])
        sound.play('ui_move')
    elif direction:
        move_focus(settings_buttons(), direction)
    elif is_select(event) and not volume_key(focus):
        if focus is not settings_close_button:
            sound.play('ui_select')
        if focus is windowed_button:
            settings.set_fullscreen(False)
        elif focus is fullscreen_button:
            settings.set_fullscreen(True)
        elif focus is shake_on_button:
            settings.set_screen_shake(True)
        elif focus is shake_off_button:
            settings.set_screen_shake(False)
        else:
            close_settings()


def press_menu(button):
    if button is reset_button:
        toggle_reset()
    elif button is start_button:
        start_game()
    elif button is settings_button:
        open_settings()
    elif button is quit_button:
        game_framework.quit()
    else:
        open_dev()


def handle_event(event):
    global reset_armed
    direction = nav_direction(event)
    if dev_open:
        handle_dev_event(event)
    elif settings_open:
        handle_settings_event(event)
    elif event.type == SDL_KEYDOWN and event.key == SDLK_F1:
        open_dev()
    elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
        game_framework.quit()
    elif event.type == SDL_KEYDOWN and event.key == SDLK_r:
        toggle_reset()
    elif direction:
        move_focus(menu_buttons(), direction)
        # 초기화 확인은 초기화 버튼을 고른 채로 한 번 더 눌러야 한다.
        reset_armed = False
    elif is_select(event):
        press_menu(focus)


def update(dt):
    global time
    time += dt
    sunburst.update(dt)


def draw():
    get_image(TITLE_BG_IMAGE).draw_to_origin(0, 0, config.SCREEN_W, config.SCREEN_H)
    sunburst.draw(camera)

    center_x = config.SCREEN_W / 2
    if dev_open:
        draw_dev_panel(center_x)
        return

    data = record.data
    draw_panel(20, config.SCREEN_H - 84, 386, config.SCREEN_H - 18)
    draw_text(INFO_SIZE, 36, config.SCREEN_H - 38, f'보유 골드  {data["gold"]:,} G', GOLD_COLOR)
    draw_text(18, 36, config.SCREEN_H - 66,
              f'처치 보스 {len(data["bosses"])}/{len(config.STAGES)}   ·   최고 스테이지 {data["best_stage"]}', SUB_COLOR)

    draw_menu_button(dev_button, MENU_FILL, MENU_HOVER, PANEL_BORDER_COLOR, size=18, text_color=SUB_COLOR)

    if reset_armed:
        draw_panel(center_x - 290, BAR_H + 10, center_x + 290, BAR_H + 46, opacity=0.82, border=ACCENT_COLOR)
        draw_text(18, center_x, BAR_H + 28, '한 번 더 누르면 골드, 강화, 기록이 모두 초기화됩니다', ACCENT_COLOR, align=0.5)

    draw_panel(-2, -2, config.SCREEN_W + 2, BAR_H, opacity=PANEL_OPACITY, border=BAR_BORDER_COLOR)
    pulse = 0.5 + 0.5 * math.sin(time * 4)
    start_border = (255, int(180 + 45 * pulse), int(75 + 40 * pulse))
    draw_menu_button(start_button, START_FILL, START_HOVER, start_border)
    if reset_armed:
        draw_menu_button(reset_button, ARMED_FILL, ARMED_HOVER, ACCENT_COLOR, text='초기화 확인 (R)')
    else:
        draw_menu_button(reset_button, MENU_FILL, MENU_HOVER, MENU_BORDER)
    draw_menu_button(settings_button, MENU_FILL, MENU_HOVER, MENU_BORDER)
    draw_menu_button(quit_button, MENU_FILL, MENU_HOVER, MENU_BORDER)
    draw_text(HELP_SIZE, center_x, 22, HELP, SUB_COLOR, align=0.5)
    if not reset_armed:
        draw_text(16, center_x, BAR_H + 18, MENU_HELP, SUB_COLOR, align=0.5)

    if settings_open:
        draw_settings_panel(center_x)


def draw_toggle_button(button, active):
    if active:
        draw_menu_button(button, START_FILL, START_HOVER, GOLD_COLOR, size=18, text_color=GOLD_COLOR)
    else:
        draw_menu_button(button, MENU_FILL, MENU_HOVER, MENU_BORDER, size=18, text_color=SUB_COLOR)


def draw_settings_panel(center_x):
    draw_overlay('assets/ui/black.png', SETTINGS_OPACITY)
    draw_panel(SETTINGS_LEFT, SETTINGS_BOTTOM, SETTINGS_RIGHT, SETTINGS_TOP, opacity=0.92, border=MENU_BORDER)
    draw_text(36, center_x, 650, '설정', GOLD_COLOR, align=0.5)
    draw_rectangle(360, 618, 920, 619, *PANEL_BORDER_COLOR, 255, True)

    labels = (('화면 모드', '단축키 F11 또는 Alt+Enter'), ('화면 흔들림', '타격 및 보스 연출 시 화면 진동'),
              ('배경음', '음악 크기 · A D로 조절'), ('효과음', '칼, 스킬, 메뉴 소리 크기 · A D로 조절'))
    for y, (title, sub) in zip(SETTINGS_ROWS, labels):
        draw_text(22, 376, y + 10, title, TEXT_COLOR)
        draw_text(15, 376, y - 16, sub, SUB_COLOR)
    fullscreen = settings.data['fullscreen']
    draw_toggle_button(windowed_button, not fullscreen)
    draw_toggle_button(fullscreen_button, fullscreen)
    shake = settings.data['screen_shake']
    draw_toggle_button(shake_on_button, shake)
    draw_toggle_button(shake_off_button, not shake)
    draw_volume_button(music_button)
    draw_volume_button(sfx_button)

    draw_rectangle(360, 306, 920, 307, *PANEL_BORDER_COLOR, 255, True)
    draw_text(18, 376, 280, '조작법', GOLD_COLOR)
    for i, (key, desc) in enumerate(SETTINGS_CONTROLS_LEFT):
        y = 248 - i * 28
        draw_text(15, 376, y, key, GOLD_COLOR)
        draw_text(15, 448, y, desc, SUB_COLOR)
    for i, (key, desc) in enumerate(SETTINGS_CONTROLS_RIGHT):
        y = 248 - i * 28
        draw_text(15, 646, y, key, GOLD_COLOR)
        draw_text(15, 762, y, desc, SUB_COLOR)

    draw_menu_button(settings_close_button, MENU_FILL, MENU_HOVER, MENU_BORDER)


def draw_volume_button(button):
    """소리 크기를 칸으로 보여 준다. 양 끝의 화살표는 A, D로 줄이고 키운다는 표시다."""
    fill = MENU_HOVER if button.focused else MENU_FILL
    draw_rectangle(button.left, button.bottom, button.right, button.top, *fill, 255, True)
    draw_focus_border(button.left, button.bottom, button.right, button.top, button.focused, MENU_BORDER)
    color = TEXT_COLOR if button.focused else SUB_COLOR
    y = (button.bottom + button.top) / 2
    draw_text(18, button.left + 16, y, '<', color, align=0.5)
    draw_text(18, button.right - 16, y, '>', color, align=0.5)
    steps = sound.VOLUME_STEPS
    width = (button.right - button.left - 64) / steps
    for i in range(steps):
        left = button.left + 32 + i * width
        fill = VOLUME_ON if i < settings.data[volume_key(button)] else VOLUME_OFF
        draw_rectangle(left + 2, y - 8, left + width - 2, y + 8, *fill, 255, True)


def draw_dev_panel(center_x):
    draw_overlay('assets/ui/black.png', DEV_OPACITY)
    draw_text(DEV_TITLE_SIZE, center_x, 646, '개발자 테스트', ACCENT_COLOR, align=0.5)
    draw_text(18, center_x, 596, '골드 무제한 · 스킬트리 3단계까지 모두 열림 · 기록은 저장되지 않음', GOLD_COLOR, align=0.5)
    draw_text(18, center_x, 566, '진화의 허수아비 앞에서 시작합니다. F로 강화 창을 열고, 배운 스킬을 다시 누르면 취소됩니다.', SUB_COLOR, align=0.5)
    for col in range(len(DEV_COLUMNS)):
        x = dev_col_x(col)
        draw_panel(x - DEV_COL_W / 2, DEV_COL_BOTTOM, x + DEV_COL_W / 2, DEV_COL_TOP, opacity=0.55)
    for button, _, goal in dev_starts:
        if goal == 'run':
            draw_menu_button(button, START_FILL, START_HOVER, GOLD_COLOR, text_color=GOLD_COLOR)
        else:
            draw_menu_button(button, MENU_FILL, MENU_HOVER, MENU_BORDER)
    draw_menu_button(dev_reset_button, MENU_FILL, MENU_HOVER, ACCENT_COLOR, text_color=ACCENT_COLOR)
    draw_menu_button(dev_prologue_button, MENU_FILL, MENU_HOVER, MENU_BORDER)
    draw_text(18, center_x, 74, '고른 강화는 게임을 끄기 전까지 다음 테스트에도 남습니다', SUB_COLOR, align=0.5)
    draw_text(18, center_x, 36, 'W A S D 고르기   J · SPACE 시작   F1 또는 ESC 닫기', TEXT_COLOR, align=0.5)
