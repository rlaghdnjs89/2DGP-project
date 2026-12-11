import json
import math
import random

from pico2d import SDL_KEYDOWN, SDLK_f, draw_rectangle

import config
import game_world
import sound
from sprite import Effect, OneShot, Strip, get_image
from ui import Button, draw_text, is_select
from upgrade_window import UpgradeWindow

GATE_FRAME_W = 64
GATE_FPS = 14
PLATFORM_CAP_W = 32
SPIKES_IMAGE = 'assets/map/spikes.png'
BARRICADE_IMAGE = 'assets/map/barricade.png'
BEAM_IMAGE = 'assets/map/beam.png'
BOULDER_IMAGE = 'assets/map/boulder.png'
RUBBLE_IMAGE = 'assets/map/rubble.png'
PORTCULLIS_IMAGE = 'assets/map/portcullis.png'
PENDULUM_IMAGE = 'assets/map/pendulum.png'
PORTCULLIS_RATTLE_SPEED = 60
# 사슬 판정은 축에서 날 윗변까지 이 간격으로 찍은 점이 플레이어 상자 안에 드는지로 본다.
PENDULUM_CHAIN_STEP = 10
WALL_TOP_IMAGE = 'assets/map/wall_top.png'
WALL_BOTTOM_IMAGE = 'assets/map/wall_bottom.png'
WALL_BREAK_IMAGE = 'assets/map/wall_break.png'
WALL_SEAL_IMAGE = 'assets/map/wall_seal.png'
SEAL_PULSE_SPEED = 4
SEAL_BREAK_FX_SCALE = 2
WALL_BREAK_FRAME_W = 60
WALL_BREAK_FPS = 14
# 잘린 윗부분이 날아가는 궤적
FLIGHT_SPEED_X = 500
FLIGHT_SPEED_Y = 700
FLIGHT_GRAVITY = 1200
FLIGHT_SPIN = -5
ALTAR_FRAME_W = 80
ALTAR_FPS = 8
# 허수아비 가슴 높이에서 납작한 타원을 그리며 도는 도깨비불(pixelfx fire/spirit-flame).
# 수, 타원의 가로·세로 반지름과 지면 위 높이(px), 한 바퀴 시간(초). 뒤쪽 반 바퀴는 허수아비 뒤에 그린다.
SPIRIT_COUNT = 3
SPIRIT_ORBIT = (110, 22)
SPIRIT_ORBIT_Y = 110
SPIRIT_ORBIT_TIME = 3.6
CHALLENGE_BUTTON = (config.SCREEN_W / 2, 150, 200, 56)
# 달려오며 누르던 SPACE나 J로 강화를 보지 못하고 도전이 시작되지 않게, 멈춘 뒤 잠깐은 도전 키를 받지 않는다.
CHALLENGE_INPUT_DELAY = 0.6
COUNTDOWN_SIZE = 96
PROMPT_SIZE = 24
WARNING_SIZE = 24
WARNING_COLOR = (255, 90, 90)
READY_COLOR = (255, 214, 90)


def draw_strip(image, left, right, bottom, camera, flip_v=False):
    """가로로 이어지는 이미지를 [left, right] 구간에 깔되 화면에 보이는 부분만 그린다."""
    x = int(max(left, camera.x))
    end = int(min(right, camera.x + config.SCREEN_W))
    while x < end:
        src = x % image.w
        w = min(image.w - src, end - x)
        if flip_v:
            image.clip_composite_draw(src, 0, w, image.h, 0, 'v',
                                      x - camera.x + w / 2, bottom - camera.y + image.h / 2, w, image.h)
        else:
            image.clip_draw_to_origin(src, 0, w, image.h, x - camera.x, bottom - camera.y, w, image.h)
        x += w


class Obstacle:
    def __init__(self, left, bottom, w, h, image_path, flip_v=False):
        self.left = left
        self.bottom = bottom
        self.right = left + w
        self.top = bottom + h
        self.image = get_image(image_path)
        self.flip_v = flip_v

    def update(self, dt):
        pass

    def draw(self, camera):
        # 판정보다 큰 그림(통나무를 매단 사슬)도 있어 판정 크기가 아니라 그림 크기로 그린다.
        scale = config.SPRITE_SCALE
        w, h = self.image.w * scale, self.image.h * scale
        if self.flip_v:
            self.image.composite_draw(0, 'v', self.left + w / 2 - camera.x, self.top - h / 2 - camera.y, w, h)
        else:
            self.image.draw_to_origin(self.left - camera.x, self.bottom - camera.y, w, h)

    def get_bb(self):
        return self.left, self.bottom, self.right, self.top

    def handle_collision(self, group, other):
        pass


# 패턴 조각의 장애물은 모두 (왼쪽 x, 스테이지, 플레이어)로 만든다.

def make_low_obstacle(left, stage, player):
    image = random.choice(config.STAGES[stage]['low'])
    return Obstacle(left, config.GROUND_TOP, *config.STAGES[stage]['low_size'], image)


def make_high_obstacle(left, stage, player):
    bottom = config.GROUND_TOP + config.HIGH_OBSTACLE_CLEARANCE
    # 천장까지 막아 점프로는 넘을 수 없게 한다.
    return Obstacle(left, bottom, config.HIGH_OBSTACLE_W, config.SCREEN_H - bottom, config.STAGES[stage]['high'])


def make_ceiling_low_obstacle(left, top_y, stage):
    """천장에 거꾸로 붙어 아래로 점프(W)해야 넘는 장애물."""
    if random.random() < 0.5:
        w, h = config.STAGES[stage]['low_size']
        return Obstacle(left, top_y - h, w, h, random.choice(config.STAGES[stage]['low']), flip_v=True)
    return Obstacle(left, top_y - config.SPIKES_H, config.SPIKES_W, config.SPIKES_H, SPIKES_IMAGE, flip_v=True)


def make_ceiling_high_obstacle(left, top_y, stage):
    """천장 아래에 슬라이딩 틈(HIGH_OBSTACLE_CLEARANCE)만 남기고 아래쪽을 막는 거꾸로 기둥."""
    top = top_y - config.HIGH_OBSTACLE_CLEARANCE
    return Obstacle(left, 0, config.HIGH_OBSTACLE_W, top, config.STAGES[stage]['high'], flip_v=True)


class PlasmaShot:
    """중력 반전 구간에서 오른쪽에서 날아와 플레이어를 공격하는 플라즈마 불꽃(pixelfx projectiles/plasma-shot).
    발사 전 예고선으로 높이를 알린 뒤 빠르게 날아오며, 점프·슬라이딩·중력 반전으로 피하거나 기본 베기로 튕겨 낼 수 있다."""

    def __init__(self, player, y):
        self.player = player
        self.y = y
        self.x = player.camera.base_x + config.SCREEN_W + config.PLASMA_SHOT_W
        self.warning = config.PLASMA_WARNING_TIME
        self.reflected = False
        self.fx = Effect('plasma-shot', self.x, self.y, scale=config.PLASMA_FX_SCALE, flip=True, loop=True)

    def update(self, dt):
        self.fx.update(dt)
        if self.warning > 0:
            self.warning -= dt
            if self.warning <= 0:
                sound.play('plasma_shot', config.SCREEN_W)
            self.x = self.player.camera.base_x + config.SCREEN_W + config.PLASMA_SHOT_W / 2
            self.fx.x, self.fx.y = self.x, self.y
            return
        if self.reflected:
            self.x += (self.player.run_speed() + config.REFLECTED_SPEED) * dt
            self.fx.x, self.fx.y = self.x, self.y
            if self.x > self.player.camera.base_x + config.SCREEN_W + config.PLASMA_SHOT_W * 4:
                game_world.remove_object(self)
            return
        self.x -= config.PLASMA_SHOT_SPEED * dt
        self.fx.x, self.fx.y = self.x, self.y
        if self.x < self.player.camera.base_x - config.PLASMA_SHOT_W * 4:
            game_world.remove_object(self)

    def reflect(self):
        self.reflected = True
        self.fx.flip = False
        game_world.remove_collision('player:bullet', self)
        game_world.remove_collision('sword:bullet', self)
        game_world.add_collision_pair('shard:monster', self, None)
        self.player.on_parry(self.x, self.y)
        self.player.freeze(config.BOSS_BLOCK_HIT_STOP)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        game_world.add_object(Effect('parry', self.x, self.y), game_world.LAYER_EFFECT)

    def draw(self, camera):
        if self.warning > 0:
            blink = 0.25 + 0.45 * (0.5 + 0.5 * math.sin(self.warning * config.PLASMA_WARNING_BLINK))
            half_h = config.PLASMA_SHOT_H / 2
            img = get_image('assets/ui/warning.png')
            img.opacify(blink)
            img.draw_to_origin(0, self.y - half_h - camera.y, config.SCREEN_W, config.PLASMA_SHOT_H)
            img.opacify(1)
            self.fx.x = camera.base_x + config.SCREEN_W - 24
            self.fx.draw(camera)
            return
        self.fx.draw(camera)

    def get_bb(self):
        if self.warning > 0:
            return -1e9, -1e9, -1e9, -1e9
        hw, hh = config.PLASMA_SHOT_W / 2, config.PLASMA_SHOT_H / 2
        return self.x - hw, self.y - hh, self.x + hw, self.y + hh

    def handle_collision(self, group, other):
        if group == 'sword:bullet':
            self.reflect()
        elif group == 'player:bullet':
            game_world.add_object(Effect('hit-spark', self.x, self.y, scale=2), game_world.LAYER_EFFECT)


def make_spikes(left, stage, player):
    return Obstacle(left, config.GROUND_TOP, config.SPIKES_W, config.SPIKES_H, SPIKES_IMAGE)


def make_barricade(left, stage, player):
    return Obstacle(left, config.GROUND_TOP, config.BARRICADE_W, config.BARRICADE_H, BARRICADE_IMAGE)


def make_beam(left, stage, player):
    return Obstacle(left, config.GROUND_TOP + config.HIGH_OBSTACLE_CLEARANCE, config.BEAM_W, config.BEAM_H, BEAM_IMAGE)


class Boulder(Obstacle):
    def __init__(self, left, stage, player):
        super().__init__(left, config.GROUND_TOP, config.BOULDER_SIZE, config.BOULDER_SIZE, BOULDER_IMAGE)
        self.camera = player.camera
        self.angle = 0
        self.rolling = False

    def update(self, dt):
        # 화면 밖에서부터 굴러오면 조각에 적어 둔 자리와 상관없는 곳에서 만나게 된다.
        if self.left - self.camera.base_x > config.SCREEN_W:
            return
        if not self.rolling:
            self.rolling = True
            sound.play('boulder', config.SCREEN_W)
        step = config.BOULDER_SPEED * dt
        self.left -= step
        self.right -= step
        self.angle += step / (config.BOULDER_SIZE / 2)

    def draw(self, camera):
        size = config.BOULDER_SIZE
        self.image.composite_draw(self.angle, '', self.left + size / 2 - camera.x, self.bottom + size / 2 - camera.y, size, size)


class Rubble(Obstacle):
    def __init__(self, left, stage, player):
        super().__init__(left, config.SCREEN_H, config.RUBBLE_W, config.RUBBLE_H, RUBBLE_IMAGE)
        self.player = player
        # 떨어지기 시작한 뒤 흐른 시간. 아직 천장에 있으면 None이다.
        self.fall_time = None

    def landed(self):
        return self.fall_time is not None and self.fall_time >= config.RUBBLE_FALL_TIME

    def update(self, dt):
        if self.landed():
            return
        if self.fall_time is None:
            if self.left - self.player.x > self.player.run_speed() * config.RUBBLE_TRIGGER_TIME:
                return
            self.fall_time = 0
        self.fall_time = min(config.RUBBLE_FALL_TIME, self.fall_time + dt)
        ratio = self.fall_time / config.RUBBLE_FALL_TIME
        self.bottom = config.SCREEN_H - (config.SCREEN_H - config.GROUND_TOP) * ratio * ratio
        self.top = self.bottom + config.RUBBLE_H
        if self.landed():
            self.player.camera.shake(config.RUBBLE_SHAKE_TIME, config.RUBBLE_SHAKE_AMP)
            sound.play_at('rock_fall', self.left, self.player.camera)

    def draw(self, camera):
        if not self.landed():
            # 보스의 바닥 공격과 같은 표시로 떨어질 자리를 알린다.
            bottom = config.GROUND_TOP - config.RUBBLE_WARNING_H - camera.y
            draw_rectangle(self.left - camera.x, bottom, self.right - camera.x, bottom + config.RUBBLE_WARNING_H,
                           *config.BOSS_STRIKE_WARNING_COLOR, 255, True)
        super().draw(camera)


class Portcullis(Obstacle):
    def __init__(self, left, stage, player):
        bottom = config.GROUND_TOP + config.PORTCULLIS_OPEN_CLEARANCE
        super().__init__(left, bottom, config.PORTCULLIS_W, config.SCREEN_H - bottom, PORTCULLIS_IMAGE)
        self.player = player
        # 떨리기 시작한 뒤 흐른 시간. 아직 열려 있으면 None이다.
        self.time = None

    def update(self, dt):
        end = config.PORTCULLIS_RATTLE_TIME + config.PORTCULLIS_DROP_TIME
        if self.time is None:
            if self.left - self.player.x > self.player.run_speed() * config.PORTCULLIS_TRIGGER_TIME:
                return
            self.time = 0
            sound.play_at('portcullis', self.left, self.player.camera)
        if self.time >= end:
            return
        self.time = min(end, self.time + dt)
        ratio = max(0, self.time - config.PORTCULLIS_RATTLE_TIME) / config.PORTCULLIS_DROP_TIME
        drop = config.PORTCULLIS_OPEN_CLEARANCE - config.HIGH_OBSTACLE_CLEARANCE
        # 윗변(self.top)은 천장에 둔 채 아래 끝만 내려 판정이 화면 위까지 이어지게 한다.
        self.bottom = config.GROUND_TOP + config.PORTCULLIS_OPEN_CLEARANCE - drop * ratio * ratio
        if self.time >= end:
            self.player.camera.shake(config.PORTCULLIS_SHAKE_TIME, config.PORTCULLIS_SHAKE_AMP)

    def draw(self, camera):
        offset = 0
        if self.time is not None and self.time < config.PORTCULLIS_RATTLE_TIME:
            offset = config.PORTCULLIS_RATTLE_AMP * math.sin(self.time * PORTCULLIS_RATTLE_SPEED)
        scale = config.SPRITE_SCALE
        self.image.draw_to_origin(self.left + offset - camera.x, self.bottom - camera.y, self.image.w * scale, self.image.h * scale)


class Pendulum:
    def __init__(self, left, stage, player):
        self.pivot_x = left + config.PENDULUM_W / 2
        self.player = player
        self.image = get_image(PENDULUM_IMAGE)
        self.angle = 0
        self.swing = None

    def blade_center(self):
        return (self.pivot_x + config.PENDULUM_LENGTH * math.sin(self.angle),
                config.PENDULUM_PIVOT_Y - config.PENDULUM_LENGTH * math.cos(self.angle))

    def update(self, dt):
        # 시간이 아니라 플레이어가 축에 닿기까지 남은 시간으로 각도를 정해, 언제 만나도 0도(가장 낮은 곳)에서 만난다.
        # 남은 시간이 양수일 때 날은 오른쪽에 있다가 플레이어 쪽으로 휘둘러 온다.
        remain = (self.pivot_x - self.player.x) / self.player.run_speed()
        self.angle = math.radians(config.PENDULUM_SWING_DEG) * math.sin(2 * math.pi * remain / config.PENDULUM_PERIOD)
        # 날이 끝에 다다라 되돌아 내려오기 시작할 때마다 바람을 가르는 소리를 낸다.
        swing = math.floor(2 * remain / config.PENDULUM_PERIOD - 0.5)
        if swing != self.swing and 0 <= self.pivot_x - self.player.camera.x <= config.SCREEN_W:
            sound.play_at('pendulum', self.pivot_x, self.player.camera, 0.7)
        self.swing = swing
        if self.hits(self.player.get_bb()):
            self.player.take_damage()

    def hits(self, bb):
        left, bottom, right, top = bb
        x, y = self.blade_center()
        half_w, half_h = config.PENDULUM_W / 2, config.PENDULUM_H / 2
        if x - half_w <= right and left <= x + half_w and y - half_h <= top and bottom <= y + half_h:
            return True
        dx, dy = math.sin(self.angle), -math.cos(self.angle)
        for d in range(0, int(config.PENDULUM_LENGTH - half_h), PENDULUM_CHAIN_STEP):
            px, py = self.pivot_x + dx * d, config.PENDULUM_PIVOT_Y + dy * d
            if left <= px <= right and bottom <= py <= top:
                return True
        return False

    def draw(self, camera):
        # 그림의 가운데가 축이라 가운데를 기준으로 돌리면 축에 매달린 채 흔들린다.
        scale = config.SPRITE_SCALE
        self.image.composite_draw(self.angle, '', self.pivot_x - camera.x, config.PENDULUM_PIVOT_Y - camera.y,
                                  self.image.w * scale, self.image.h * scale)

    def get_bb(self):
        # 판정은 update에서 사슬까지 직접 하므로 이 상자는 화면 밖으로 나간 것을 지울 때만 쓴다. 흔들리는 폭 전체다.
        reach = config.PENDULUM_LENGTH * math.sin(math.radians(config.PENDULUM_SWING_DEG)) + config.PENDULUM_W / 2
        return self.pivot_x - reach, config.GROUND_TOP, self.pivot_x + reach, config.SCREEN_H


class StageGate:
    def __init__(self, x, stage):
        self.x = x
        self.stage = stage
        self.time = 0
        self.sprite = Strip(config.STAGES[stage]['gate'], GATE_FRAME_W)

    def update(self, dt):
        self.time += dt

    def draw(self, camera):
        frame = int(self.time * GATE_FPS) % self.sprite.count
        center_y = config.GROUND_TOP + self.sprite.image.h * config.SPRITE_SCALE / 2
        self.sprite.draw(frame, self.x + config.GATE_W / 2 - camera.x, center_y - camera.y)

    def get_bb(self):
        # 2단 점프로 넘어가지 못하도록 화면 위까지 막는다.
        return self.x, config.GROUND_TOP, self.x + config.GATE_W, config.SCREEN_H

    def handle_collision(self, group, other):
        pass


class Wall:
    def __init__(self, x, player):
        self.x = x
        self.player = player
        self.state = 'intact'
        self.sealed = True
        self.time = 0
        self.bullet_time_started = False
        self.flight_time = 0
        self.top_image = get_image(WALL_TOP_IMAGE)
        self.bottom_image = get_image(WALL_BOTTOM_IMAGE)
        self.seal_image = get_image(WALL_SEAL_IMAGE)
        player.next_wall = self

    def update(self, dt):
        self.time += dt
        if self.state == 'cut':
            self.flight_time += dt
            return
        gap = self.x - (self.player.x + config.PLAYER_W / 2)
        # 스테이지 1 보스는 장벽 앞에서 처형되고, 그 뒤 빛을 획득하며 장벽을 무너뜨려 차원 절단 없이 지나간다.
        if not self.sealed and not self.bullet_time_started and not self.player.in_execution() and gap <= self.player.run_speed() * config.WALL_ENTRY_TIME:
            self.bullet_time_started = True
            self.player.enter_bullet_time(self)

    def unseal(self):
        self.sealed = False
        center_y = (config.GROUND_TOP + config.SCREEN_H) / 2
        effect = Effect('plasma-explosion', self.x + config.WALL_W / 2, center_y, scale=SEAL_BREAK_FX_SCALE)
        game_world.add_object(effect, game_world.LAYER_EFFECT)
        sound.play_at('seal_break', self.x, self.player.camera)

    def draw(self, camera):
        scale = config.SPRITE_SCALE
        center_x = self.x + config.WALL_W / 2 - camera.x
        bottom_h = self.bottom_image.h * scale
        top_h = self.top_image.h * scale
        self.bottom_image.draw(center_x, config.GROUND_TOP + bottom_h / 2 - camera.y, config.WALL_W, bottom_h)
        top_y = config.SCREEN_H - top_h / 2 - camera.y
        t = self.flight_time
        if self.state == 'cut':
            x = center_x + FLIGHT_SPEED_X * t
            y = top_y + FLIGHT_SPEED_Y * t - FLIGHT_GRAVITY * t * t / 2
            self.top_image.composite_draw(FLIGHT_SPIN * t, '', x, y, config.WALL_W, top_h)
        else:
            self.top_image.draw(center_x, top_y, config.WALL_W, top_h)
            if self.sealed:
                self.draw_seal(center_x)
            self.draw_warning()

    def draw_seal(self, center_x):
        self.seal_image.opacify(0.75 + 0.25 * math.sin(self.time * SEAL_PULSE_SPEED))
        self.seal_image.draw(center_x, (config.GROUND_TOP + config.SCREEN_H) / 2, config.WALL_W, config.SCREEN_H - config.GROUND_TOP)
        # opacify는 텍스처 자체를 바꾸므로 다음 장벽에 남지 않게 되돌린다.
        self.seal_image.opacify(1)

    def draw_warning(self):
        gap = self.x - self.player.x
        if self.player.boss or self.player.bullet_target or self.player.in_execution() or not 0 < gap <= self.player.run_speed() * config.WALL_WARNING_TIME:
            return
        if self.sealed:
            draw_text(WARNING_SIZE, config.SCREEN_W - 20, config.SCREEN_H * 0.62, '봉인된 장벽! 보스를 베어라', WARNING_COLOR, align=1)
        else:
            draw_text(WARNING_SIZE, config.SCREEN_W - 20, config.SCREEN_H * 0.62, '봉인 해제! 발도술 준비', READY_COLOR, align=1)

    def get_bb(self):
        return self.x, config.GROUND_TOP, self.x + config.WALL_W, config.SCREEN_H

    def handle_collision(self, group, other):
        self.shatter()

    def on_bullet_timeout(self):
        # 입력하지 못하면 불릿 타임만 끝나고, 피해는 장벽에 닿을 때 받는다.
        pass

    def cut_center(self):
        return self.x + config.WALL_W / 2, config.SCREEN_H / 2

    def on_cut(self):
        self.state = 'cut'
        self.player.next_wall = None
        game_world.remove_collision('player:wall', self)

    def shatter(self):
        self.player.next_wall = None
        game_world.remove_object(self)
        strip = Strip(WALL_BREAK_IMAGE, WALL_BREAK_FRAME_W)
        center = (self.x + config.WALL_W / 2, config.GROUND_TOP + strip.image.h * config.SPRITE_SCALE / 2)
        game_world.add_object(OneShot(strip, WALL_BREAK_FPS, *center), game_world.LAYER_EFFECT)
        sound.play_at('rock_fall', self.x, self.player.camera)


class EvolutionAltar:
    def __init__(self, x, player):
        self.x = x
        self.player = player
        self.state = 'far'
        self.timer = 0
        self.time = 0
        self.strip = Strip('assets/map/scarecrow.png', ALTAR_FRAME_W)
        self.button = Button(*CHALLENGE_BUTTON, '도전 (SPACE)')
        self.button.focused = True
        self.ready_time = 0
        self.spirits = [Effect('spirit-flame', x, config.GROUND_TOP, loop=True) for _ in range(SPIRIT_COUNT)]
        # 도깨비불들이 똑같이 일렁이지 않게 시작 프레임을 어긋나게 둔다.
        for i, spirit in enumerate(self.spirits):
            spirit.index = i * len(spirit.frames) // SPIRIT_COUNT

    def stop_x(self):
        return self.x - config.ALTAR_STOP_GAP

    def speed_ratio(self):
        if self.state != 'approach':
            return 0
        # 남은 거리에 맞춰 등감속해 원석 앞에서 멈춘다.
        ratio = math.sqrt(max(0, self.stop_x() - self.player.x) / config.ALTAR_SLOW_DISTANCE)
        return max(config.ALTAR_MIN_SPEED_RATIO, min(1, ratio))

    def update(self, dt):
        self.time += dt
        for i, spirit in enumerate(self.spirits):
            spirit.update(dt)
            angle = 2 * math.pi * (self.time / SPIRIT_ORBIT_TIME + i / SPIRIT_COUNT)
            spirit.x = self.x + SPIRIT_ORBIT[0] * math.cos(angle)
            spirit.y = config.GROUND_TOP + SPIRIT_ORBIT_Y + SPIRIT_ORBIT[1] * math.sin(angle)
        if self.state == 'far':
            if self.x - self.player.camera.x <= config.SCREEN_W:
                self.state = 'approach'
                self.player.altar = self
        elif self.state == 'approach':
            if self.player.x >= self.stop_x():
                self.player.x = self.stop_x()
                self.state = 'ready'
                self.ready_time = self.time
                self.player.arrive_at_altar()
        elif self.state == 'countdown':
            before = self.timer
            self.timer -= dt
            # 셈이 바뀔 때마다 북테를 치고, 0이 되면 북을 친다.
            if math.ceil(self.timer) < math.ceil(before):
                sound.play('beat_don' if self.timer <= 0 else 'beat_ka')
            if self.timer <= 0:
                self.state = 'done'
                self.player.altar = None

    def is_stopped(self):
        return self.state in ('ready', 'countdown')

    def handle_event(self, event):
        if self.state != 'ready':
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_f:
            self.player.window = UpgradeWindow(self.player, self)
        elif is_select(event) and self.time - self.ready_time >= CHALLENGE_INPUT_DELAY:
            self.start_challenge()

    def start_challenge(self):
        self.state = 'countdown'
        self.timer = config.ALTAR_COUNTDOWN
        sound.play('ui_start')

    def draw(self, camera):
        frame = int(self.time * ALTAR_FPS) % self.strip.count
        center_y = config.GROUND_TOP + self.strip.image.h * config.SPRITE_SCALE / 2
        # 타원 위쪽(화면에서 높은 쪽)을 지나는 도깨비불이 뒤쪽이다.
        behind = [spirit for spirit in self.spirits if spirit.y > config.GROUND_TOP + SPIRIT_ORBIT_Y]
        for spirit in behind:
            spirit.draw(camera)
        self.strip.draw(frame, self.x - camera.x, center_y - camera.y)
        for spirit in self.spirits:
            if spirit not in behind:
                spirit.draw(camera)
        if self.state == 'ready':
            top = config.GROUND_TOP + self.strip.image.h * config.SPRITE_SCALE
            draw_text(PROMPT_SIZE, self.x - camera.x, top + 24 - camera.y, 'F 강화', align=0.5)
            self.button.draw()
        elif self.state == 'countdown':
            draw_text(COUNTDOWN_SIZE, config.SCREEN_W / 2, config.SCREEN_H * 0.6, str(math.ceil(self.timer)), align=0.5)

    def get_bb(self):
        half_w = ALTAR_FRAME_W * config.SPRITE_SCALE / 2
        return self.x - half_w, config.GROUND_TOP, self.x + half_w, config.SCREEN_H


class Platform:
    CEILING = False

    def __init__(self, left, right, top, stage):
        self.left = left
        self.right = right
        self.top = top
        self.image = get_image(config.STAGES[stage]['platform'])
        self.cap = get_image(config.STAGES[stage]['platform_cap'])

    def update(self, dt):
        pass

    def draw(self, camera):
        h = self.image.h
        bottom = self.top - h
        draw_strip(self.image, self.left + PLATFORM_CAP_W, self.right - PLATFORM_CAP_W, bottom, camera)
        center_y = bottom + h / 2 - camera.y
        half_cap = PLATFORM_CAP_W / 2
        self.cap.draw(self.left + half_cap - camera.x, center_y, PLATFORM_CAP_W, h)
        self.cap.composite_draw(0, 'h', self.right - half_cap - camera.x, center_y, PLATFORM_CAP_W, h)

    def get_bb(self):
        return self.left, self.top - config.PLATFORM_H, self.right, self.top

    def handle_collision(self, group, other):
        pass


class CeilingPlatform(Platform):
    """중력 반전 구간에서 공중 중간에 떠 있는 작은 천장 조각. 아랫면(bottom)에 거꾸로 착지해 달린다."""
    CEILING = True

    def __init__(self, left, right, bottom, stage):
        super().__init__(left, right, bottom + config.PLATFORM_H, stage)
        self.bottom = bottom

    def draw(self, camera):
        h = self.image.h
        draw_strip(self.image, self.left + PLATFORM_CAP_W, self.right - PLATFORM_CAP_W, self.bottom, camera, flip_v=True)
        center_y = self.bottom + h / 2 - camera.y
        half_cap = PLATFORM_CAP_W / 2
        self.cap.composite_draw(0, 'v', self.left + half_cap - camera.x, center_y, PLATFORM_CAP_W, h)
        self.cap.composite_draw(0, 'hv', self.right - half_cap - camera.x, center_y, PLATFORM_CAP_W, h)

    def get_bb(self):
        return self.left, self.bottom, self.right, self.bottom + config.PLATFORM_H


FLOAT_ROCK_IMAGE = 'assets/map/float_rocks.png'
FLOAT_ROCK_INFO = 'assets/map/float_rocks.json'
float_rock_info = None


def load_float_rocks():
    global float_rock_info
    if float_rock_info is None:
        with open(FLOAT_ROCK_INFO, encoding='utf-8') as f:
            float_rock_info = json.load(f)
    return get_image(FLOAT_ROCK_IMAGE), float_rock_info


class FloatRock(Platform):
    """스테이지 2 등반 구간과 보스방의 중력으로 떠다니는 돌 발판(tools/make_float_rock_art.py). 윗면 석판을 밟는다.
    밑에서 자갈이 둥둥 떠다니고 뾰족한 끝에 보랏빛 중력 빛이 맥박친다."""

    def __init__(self, left, right, top, stage):
        super().__init__(left, right, top, stage)
        self.image, info = load_float_rocks()
        width = right - left
        best = min(abs(rock['w'] * config.SPRITE_SCALE - width) for rock in info['rocks'])
        choices = [rock['rect'] for rock in info['rocks'] if abs(rock['w'] * config.SPRITE_SCALE - width) == best]
        # 같은 폭의 발판이 똑같아 보이지 않게 자리에 따라 다른 바위를 고른다.
        self.rect = choices[int(left) // 7 % len(choices)]
        self.h = self.rect[3] * config.SPRITE_SCALE
        self.time = left / 97
        pebbles = info['pebbles']
        self.pebbles = [(pebbles[(int(left) + i * 3) % len(pebbles)], dx, phase)
                        for i, (dx, phase) in enumerate(((-0.3, 0), (0.22, 2.1), (0.05, 4.2)))]

    def update(self, dt):
        self.time += dt

    def draw_part(self, rect, x, y, w, h, flip_v, opacity=1):
        # sheet JSON의 y는 위에서 센다.
        bottom = self.image.h - rect[1] - rect[3]
        self.image.opacify(opacity)
        self.image.clip_composite_draw(rect[0], bottom, rect[2], rect[3], 0, 'v' if flip_v else '', x, y, w, h)
        self.image.opacify(1)

    def draw_rock(self, camera, surface, flip_v):
        """surface는 밟는 면의 높이다. 거꾸로 뒤집으면 바위가 위로 솟는다."""
        if self.right < camera.x or self.left > camera.x + config.SCREEN_W:
            return
        scale = config.SPRITE_SCALE
        side = -1 if flip_v else 1
        # 발이 석판 윗변보다 조금 안쪽에 닿아 보이게 그림을 밟는 면 너머로 조금 밀어 둔다.
        edge = surface + side * config.FLOAT_ROCK_SINK
        tip = edge - side * self.h
        center_x = (self.left + self.right) / 2 - camera.x
        glow = load_float_rocks()[1]['glow']
        pulse = 0.55 + 0.35 * math.sin(self.time * config.FLOAT_ROCK_GLOW_SPEED)
        self.draw_part(glow, center_x, tip + side * 6 - camera.y, glow[2] * scale, glow[3] * scale, flip_v, pulse)
        self.draw_part(self.rect, center_x, (edge + tip) / 2 - camera.y, self.right - self.left, self.h, flip_v)
        width = self.right - self.left
        for rect, dx, phase in self.pebbles:
            # 바위는 끝으로 갈수록 좁아지므로 가장자리 쪽 자갈은 끝보다 높이 떠 있어도 바위 밑이다.
            rise = width * abs(dx) * 0.35 - 14 + config.FLOAT_ROCK_BOB * math.sin(self.time * config.FLOAT_ROCK_BOB_SPEED + phase)
            self.draw_part(rect, center_x + dx * width, tip + side * rise - camera.y, rect[2] * scale, rect[3] * scale, flip_v)

    def draw(self, camera):
        self.draw_rock(camera, self.top, False)


class CeilingFloatRock(FloatRock):
    """중력 반전 중 아랫면에 거꾸로 착지하는 떠다니는 돌. 석판이 아래를 보고 바위는 위로 솟는다."""
    CEILING = True

    def __init__(self, left, right, bottom, stage):
        super().__init__(left, right, bottom + config.PLATFORM_H, stage)
        self.bottom = bottom

    def draw(self, camera):
        self.draw_rock(camera, self.bottom, True)

    def get_bb(self):
        return self.left, self.bottom, self.right, self.bottom + config.PLATFORM_H


class Ground:
    CEILING = False

    def __init__(self, left, right, stage, top=config.GROUND_TOP):
        self.left = left
        self.right = right
        self.top = top
        self.bottom = top - config.GROUND_TOP
        self.image = get_image(config.STAGES[stage]['ground'])

    def update(self, dt):
        pass

    def draw(self, camera):
        draw_strip(self.image, self.left, self.right, self.top - config.GROUND_TOP, camera)

    def get_bb(self):
        return self.left, self.top - config.GROUND_TOP, self.right, self.top

    def handle_collision(self, group, other):
        pass


class Ceiling(Ground):
    """중력 반전 구간에서 위쪽에 놓이는 천장 바닥. 아래쪽 표면(bottom) 위로 거꾸로 착지해 달린다."""
    CEILING = True

    def __init__(self, left, right, stage):
        super().__init__(left, right, stage, config.SCREEN_H)
        self.bottom = config.CEILING_BOTTOM

    def draw(self, camera):
        draw_strip(self.image, self.left, self.right, self.bottom, camera, flip_v=True)

    def get_bb(self):
        return self.left, self.bottom, self.right, self.top
