import math

import config
import game_world
import record
from monster import MissText
from sprite import get_image
from ui import draw_text
from upgrade_window import UpgradeWindow

DUMMY_IMAGE = 'assets/map/training_dummy.png'
# 그림의 말뚝 끝은 맨 아래에서 3칸 위에 있다.
DUMMY_FOOT_PAD = 3
DUMMY_X = config.SCREEN_W * 0.62
DUMMY_W = 70
DUMMY_H = 190
# 맞으면 맞은 반대쪽으로 기울었다가 흔들리며 멈춘다(라디안, 초당 감쇠, 초당 흔들림).
WOBBLE_ANGLE = 0.22
WOBBLE_DAMPING = 5
WOBBLE_SPEED = 22
DAMAGE_COLOR = (255, 214, 90)
DAMAGE_ABOVE = 56
# 이 시간 동안 때리지 않으면 누적 피해를 지운다.
TOTAL_RESET_TIME = 3
TOTAL_SIZE = 20
TOTAL_COLOR = (245, 241, 232)
TOTAL_ABOVE = 16
HINT_SIZE = 20
HINT_COLOR = (210, 205, 225)
HINT_Y = config.SCREEN_H - 96


class TrainingDummy:
    """스킬 수련장의 허수아비. 보스처럼 피해를 받아 검기와 초속발도의 보스 피해를 그대로 재고, 쓰러지지 않는다.
    맞을 때마다 피해를 머리 위에 띄우고, 잠시 때리지 않으면 누적 피해를 지운다."""
    IS_BOSS = True
    hidden = False
    AIRBORNE = False
    CONTACT_DAMAGE = False
    BLEEDS = False
    TIMING_GAUGE = False
    dead = False

    def __init__(self, x, player):
        self.x = x
        self.y = config.GROUND_TOP
        self.player = player
        self.image = get_image(DUMMY_IMAGE)
        self.total = 0
        self.hits = 0
        self.idle = 0
        self.wobble_time = None
        self.wobble_dir = 1

    def take_hit(self, damage, by_dash=False):
        self.player.play_hit_feedback(self, by_dash)
        self.total += damage
        self.hits += 1
        self.idle = 0
        self.wobble_time = 0
        self.wobble_dir = 1 if self.player.x < self.x else -1
        game_world.add_object(MissText(self.x, self.y + DUMMY_H + DAMAGE_ABOVE, f'{round(damage, 1):g}', DAMAGE_COLOR), game_world.LAYER_EFFECT)

    def handle_collision(self, group, other):
        # 칼 판정은 여러 프레임 살아 있으므로 칼마다 한 번만 맞는다.
        if group == 'sword:monster' and not other.hit_boss:
            other.hit_boss = True
            self.take_hit(record.stat('attack'))

    def on_dash_hit(self):
        self.take_hit(record.stat('attack') * config.DASH_DAMAGE_RATIO, by_dash=True)

    def on_dive_hit(self):
        self.take_hit(record.stat('attack') * config.DIVE_BOSS_DAMAGE_RATIO)

    def on_wave_hit(self, wave):
        self.take_hit(wave.boss_damage)

    def on_iai_hit(self, damage):
        self.take_hit(damage, by_dash=True)

    def on_slash_out_of_reach(self):
        pass

    def update(self, dt):
        self.idle += dt
        if self.idle >= TOTAL_RESET_TIME:
            self.total = 0
            self.hits = 0
        if self.wobble_time is not None:
            self.wobble_time += dt

    def tilt(self):
        if self.wobble_time is None:
            return 0
        # pico2d는 양의 각도로 시계 반대 방향으로 돌리므로, 오른쪽으로 기울이려면 음수다.
        return -self.wobble_dir * WOBBLE_ANGLE * math.exp(-WOBBLE_DAMPING * self.wobble_time) * math.cos(WOBBLE_SPEED * self.wobble_time)

    def draw(self, camera):
        scale = config.SPRITE_SCALE
        w, h = self.image.w * scale, self.image.h * scale
        angle = self.tilt()
        # 말뚝 끝을 축으로 기울도록 그림 가운데를 옮긴다.
        foot_y = self.y - DUMMY_FOOT_PAD * scale
        x = self.x - math.sin(angle) * h / 2
        y = foot_y + math.cos(angle) * h / 2
        self.image.composite_draw(angle, '', x - camera.x, y - camera.y, w, h)
        if self.hits:
            draw_text(TOTAL_SIZE, self.x - camera.x, self.y + DUMMY_H + TOTAL_ABOVE - camera.y,
                      f'누적 {round(self.total, 1):g}  ·  {self.hits}타', TOTAL_COLOR, align=0.5)

    def get_bb(self):
        return self.x - DUMMY_W / 2, self.y, self.x + DUMMY_W / 2, self.y + DUMMY_H

    def dash_x(self):
        """일섬으로 다가가면 플레이어 쪽 몸 바로 옆에 선다."""
        gap = DUMMY_W / 2 + config.PLAYER_W / 2 + config.BOSS_CONTACT_GAP
        return self.x + gap if self.player.x > self.x else self.x - gap

    def dash_y(self):
        return self.y


class TrainingGround:
    """개발자 테스트의 스킬 수련장. 멈춘 화면 한 칸에서 A, D로 걸으며 허수아비에게 스킬을 써 보고, 어디서나 F로 강화 창을 연다."""
    state = 'training'

    def __init__(self, player, chunks):
        self.player = player
        player.route = self
        chunks.add_ground(0, config.SCREEN_W)
        chunks.add_monster(TrainingDummy(DUMMY_X, player))

    @property
    def x(self):
        # 강화 창이 배운 순간의 빛을 이 자리에 띄운다.
        return self.player.x

    def start_challenge(self):
        """강화 창의 '도전' 버튼은 창만 닫는다."""

    def location_name(self):
        return '스킬 수련장'

    def music(self):
        return 'calm'

    def manual(self):
        return True

    def holds_player(self):
        return False

    def indoors(self):
        return False

    def camera_limit(self):
        return 0

    def camera_floor(self):
        return 0

    def left_limit(self):
        return config.PLAYER_W / 2

    def right_limit(self):
        return config.SCREEN_W - config.PLAYER_W / 2

    def can_interact(self):
        return True

    def interact(self):
        self.player.window = UpgradeWindow(self.player, self)

    def draw_scenery(self, camera):
        pass

    def update(self, dt):
        pass

    def draw(self, camera):
        if not self.player.window:
            draw_text(HINT_SIZE, config.SCREEN_W / 2, HINT_Y, 'F 강화 창   ·   허수아비는 보스와 같은 피해를 받습니다', HINT_COLOR, align=0.5)
