import math
import random

import config
import game_world
import sound
from sprite import Effect, Strip, get_image, load_fx_sheet
from ui import draw_text

BROOM_FRAME_W = 128
BROOM_FPS = 8
# cast 스트립에서 앞으로 찔러 탄이 나가는 프레임. 앞은 손가락을 모으는 동작, 뒤는 찌른 손을 거두는 동작이다.
CAST_FIRE_FRAME = 4
# 도망 연출에서 바닥에 전기를 거는 동안 찌른 자세로 되풀이하는 프레임 수.
CAST_HOLD_FRAMES = 3
BROOM_START_X = config.SCREEN_W + BROOM_FRAME_W
# 마녀의 탄은 pixelfx projectiles/plasma-shot이다. 못 튕기는 탄은 shadow, 반짝이는(튕길 수 있는) 탄은 volt 색으로 렌더링했다.
SHADOW_SHOT_FX = 'plasma-shot-shadow'
VOLT_SHOT_FX = 'plasma-shot-volt'
ORB_IMAGE = 'assets/monster/rift_orb.png'
ORB_FRAME_W = 24
SHOT_FPS = 12
PARRY_FX_SCALE = 1
BURST_FX_SPEED = 2
HIT_FX_SPEED = 2
# 하늘에서 떨어져 화면 아래로 빠져나가도록 tools/render_sky_fx.mjs로 렌더링한 시트를 쓴다.
STAR_FALL_FX = 'star-fall-sky'
STAR_FALL_SCALE = 3
# 별똥별 마법은 같은 시트 두 장을 좌우로 뒤집어 엇갈리게 겹친다. (구역 가운데에서의 x, 좌우 뒤집기, 늦게 시작하는 시간)
# 두 장의 별이 지나가는 범위를 합치면 구역 가운데에서 좌우 STAR_FALL_HALF_W 안에 든다.
STAR_FALL_PARTS = ((62, False, 0), (-62, True, 0.2))
STAR_FALL_HALF_W = 213
STAR_FALL_ZONE_OPACITY = 0.25
# star-fall-sky(pixelfx arcane/star-fall, seed 13, height 290, slant 0.2, land false)의 별 궤적. star-fall.js의 create()와 같은 순서로 난수를 뽑아 꺼냈다.
# 효과 좌표(기준점에서 오른쪽 +x, 위쪽 -y)로 (sx, sy)에서 떠나 t0초부터 T초 동안 (x, y)까지 떨어진 뒤 땅에 닿지 않고 그대로 빠져나간다.
# 순서는 (x, y, sx, sy, t0, T). 떠나는 높이(-sy)는 250~288이라 STAR_FALL_SCALE배로 그리면 화면 위 밖에서 떨어지기 시작한다.
STARS = (
    (6.312, 0.279, -45.938, -260.973, 0.045, 0.876),
    (15.995, -1.426, -33.655, -249.679, 0.148, 0.769),
    (42.599, 0.624, -8.619, -255.464, 0.268, 0.77),
    (-41.485, -0.351, -91.504, -250.442, 0.365, 0.799),
    (-2.475, -1.689, -59.811, -288.368, 0.466, 0.741),
    (-18.995, -2.47, -70.585, -260.422, 0.61, 0.934),
    (35.314, -1.116, -14.392, -249.645, 0.709, 0.737),
    (-10.688, 0.48, -67.224, -282.2, 0.823, 0.788),
    (-34.157, 1.522, -89.048, -272.934, 0.915, 0.869),
    (-27.246, 0.879, -81.186, -268.825, 1.027, 0.765),
    (25.383, -1.457, -19.92, -275.166, 1.11, 0.728),
)
FLEE_FPS = 14
FLEE_FLASH_HZ = 18
FLEE_SHAKE_AMP = 10
FLEE_SHAKE_SPEED = 70
FLEE_STAGGER_ANGLE = -0.28
FLEE_ESCAPE_ANGLE = 0.55
FLEE_TRAIL_TIME = 0.24
FLEE_TRAIL_OPACITY = 0.45
FLEE_TRAIL_INTERVAL = 0.04
FLEE_CIRCLE_IMAGE = 'assets/monster/witch_circle.png'
FLEE_CIRCLE_FRAME_W = 48
FLEE_CIRCLE_FPS = 12
FLEE_CAST_BOLT_XS = (-260, 0, 260)
FLEE_TEXT_SIZE = 28
FLEE_TEXT_COLOR = (255, 190, 110)
PANIC_IMAGE = 'assets/monster/broom_panic.png'
PANIC_FLASH_TIME = 0.12
# 겁먹은 채 바닥에 전기를 거는 broom_panic_cast에서 찌른 손끝의 위치(마녀 중심 기준).
PANIC_MUZZLE_X = -118
PANIC_MUZZLE_Y = 17
# 격파 직후 화면 아래 띠에 얼굴을 크게 띄워 여유롭던 표정이 겁먹은 표정으로 바뀌는 과정을 보여 준다.
# broom_face 프레임마다 보여 줄 시간. 0: 여유, 1-3: 눈이 커짐, 4-5: 굳음, 6: 손을 듦, 7-8: 비명.
FACE_IMAGE = 'assets/monster/broom_face'
FACE_FRAME_W = 96
FACE_SCALE = 3
FACE_TIMES = (0.4, 0.06, 0.06, 0.06, 0.25, 0.4, 0.12, 0.08, 0.6)
FACE_STARTS = [sum(FACE_TIMES[:i]) for i in range(len(FACE_TIMES))]
FACE_SHOCK_TIME = FACE_STARTS[4]
FACE_PANIC_TIME = FACE_STARTS[7]
FACE_BAND_IMAGE = 'assets/monster/broom_face_band.png'
FACE_BAND_Y = 200
FACE_BAND_H = 250
FACE_BAND_OPACITY = 0.9
FACE_OPEN_TIME = 0.12
FACE_X = config.SCREEN_W * 0.66
FACE_SLIDE = 360
FACE_SHOCK_SHAKE = 6
FACE_PANIC_SHAKE = 16
FACE_SHAKE_TIME = 0.35
FACE_SHAKE_SPEED = 90
FACE_PUNCH = 0.12
FACE_TEXT_X = config.SCREEN_W * 0.4
FACE_SHOCK_TEXT = '...!?'
FACE_PANIC_TEXT = '히, 히이익!!'
# 픽셀 폰트가 깨지지 않는 크기만 쓴다(ui.BANNER_SIZES).
FACE_SHOCK_TEXT_SIZE = 36
FACE_PANIC_TEXT_SIZE = 48
FACE_TEXT_COLOR = (235, 225, 255)
# 등장할 때 같은 띠에 여유롭게 웃던 얼굴이 손등을 입에 대고 폭소하는 얼굴로 바뀌는 과정을 보여 준다.
# broom_laugh 0: 여유, 1-3: 입꼬리가 올라감, 4: 윙크, 5-6: 손으로 가리고 킥킥, 7-8: 폭소, 9-15: 어깨를 들썩이며 웃는 반복.
LAUGH_IMAGE = 'assets/monster/broom_laugh'
LAUGH_LOOP = tuple(range(9, 16))
LAUGH_LOOP_COUNT = 2
LAUGH_LOOP_FRAME_TIME = 0.08
LAUGH_FRAMES = tuple(range(9)) + LAUGH_LOOP * LAUGH_LOOP_COUNT
LAUGH_TIMES = (0.45, 0.07, 0.07, 0.07, 0.35, 0.12, 0.14, 0.07, 0.07) + (LAUGH_LOOP_FRAME_TIME,) * len(LAUGH_LOOP) * LAUGH_LOOP_COUNT
LAUGH_STARTS = [sum(LAUGH_TIMES[:i]) for i in range(len(LAUGH_TIMES))]
LAUGH_WINK_TIME = LAUGH_STARTS[4]
LAUGH_BURST_TIME = LAUGH_STARTS[7]
# midboss_intro 소리에서 북이 울리는 시각(초). 폭소가 터지는 순간에 북이 울리게 앞당겨 튼다.
INTRO_SOUND_DRUM = 1.0
LAUGH_TEXT_COLOR = (230, 160, 255)
# (시각, 얼굴 떨림, 대사). 폭소한 뒤에는 웃음이 한 바퀴 돌 때마다 다시 들썩인다.
LAUGH_BEATS = ((0.2, 0, ('후훗...', FACE_SHOCK_TEXT_SIZE, FACE_TEXT_COLOR)),
               (LAUGH_WINK_TIME, FACE_SHOCK_SHAKE, ('후후훗...', FACE_SHOCK_TEXT_SIZE, FACE_TEXT_COLOR)),
               (LAUGH_BURST_TIME, FACE_PANIC_SHAKE, ('오~호호호호!!', FACE_PANIC_TEXT_SIZE, LAUGH_TEXT_COLOR)),
               *((LAUGH_STARTS[9 + i * len(LAUGH_LOOP)], FACE_SHOCK_SHAKE * 1.5, None) for i in range(1, LAUGH_LOOP_COUNT)))
# 폭소하는 동안 몸(빗자루 비행 그림)도 웃음에 맞춰 들썩인다.
LAUGH_BOB = 10
LAUGH_BOB_SPEED = 22
STUN_IMAGE = 'assets/monster/stun_stars.png'
STUN_FRAME_W = 56
STUN_FPS = 10
# 마녀 중심에서 기절 별까지의 높이. 모자 끝 바로 위다.
STUN_Y = 108
# tools/render_sky_fx.mjs로 pixelfx fire/meteor를 drop 1.8(1.8배 높이), land false(부딪히지 않음)로 렌더링한 시트.
METEOR_FX = 'meteor-sky'
METEOR_SCALE = 3
METEOR_PATH_OPACITY = 0.35
# 바위가 떠나는 자리(기준점 기준, 위쪽 -y)와 기준점(화면 아래 끝)을 지나는 시각. meteor.js의 FROM, HIT에 drop을 곱한 값이다.
# METEOR_SCALE배로 그리면 화면 아래 끝에서 770px쯤, 화면 위 밖에서 떠난다.
METEOR_FROM = (-112 * 1.8, -142 * 1.8)
METEOR_HIT = 0.62 * 1.8
# meteor 소리에서 '쾅' 터지는 시각(초). 바위가 화면 아래 끝을 지나는 순간에 맞춘다.
METEOR_SOUND_HIT = 0.95
METEOR_WARNING_IMAGE = 'assets/ui/warning.png'
BOLT_IMAGE = 'assets/monster/bolt.png'
BOLT_FRAME_W = 32
BOLT_FPS = 14
SHOCK_IMAGE = 'assets/monster/shock.png'
# 전기장 안쪽에 이 간격으로 흐린 번개 줄을 그린다.
PRESS_LINE_GAP = 70
PRESS_LINE_OPACITY = 0.45
# 등장 연출에서 화면을 덮었다 걷는 전환. tools/render_midboss_fx.mjs로 320x180에 렌더링해 화면 크기로 늘려 그린다.
DISSOLVE_FX = 'pixel-dissolve'
DISSOLVE_SCALE = config.SCREEN_W / 320
WAVES = ('swarm', 'fences', 'press')
SHOTS = ('fan', 'aimed', 'scatter')

# 중간 보스전의 탄과 함정은 월드 좌표에 두고, 매 프레임 플레이어가 달리는 만큼 함께 밀어 화면에 붙어 있게 한다.


def draw_bolt(camera, x0, y0, x1, y1, time, opacity=1):
    """(x0, y0)에서 (x1, y1)까지 번개 토막을 이어 그린다."""
    image = get_image(BOLT_IMAGE)
    scale = config.SPRITE_SCALE
    length = math.hypot(x1 - x0, y1 - y0)
    angle = math.atan2(y1 - y0, x1 - x0)
    count = max(1, round(length / (BOLT_FRAME_W * scale)))
    frames = image.w // BOLT_FRAME_W
    frame = int(time * BOLT_FPS)
    image.opacify(opacity)
    for i in range(count):
        t = (i + 0.5) / count
        # 이웃한 토막이 같은 모양으로 늘어서지 않게 토막마다 다른 프레임에서 시작한다.
        image.clip_composite_draw((frame + i * 3) % frames * BOLT_FRAME_W, 0, BOLT_FRAME_W, image.h, angle, '',
                                  x0 + (x1 - x0) * t - camera.x, y0 + (y1 - y0) * t - camera.y, length / count, image.h * scale)
    image.opacify(1)


class Shot:
    """(vx, vy)로 나는 탄. 화면 밖으로 나가거나 플레이어에 맞으면 사라진다."""

    def __init__(self, player, x, y, vx, vy, image, frame_w, size):
        self.player = player
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.time = 0
        self.strip = Strip(image, frame_w)

    def update(self, dt):
        self.time += dt
        self.x += (self.player.speed() + self.vx) * dt
        self.y += self.vy * dt
        screen_x = self.x - self.player.camera.base_x
        if not (-self.size <= screen_x <= config.SCREEN_W + 2 * self.size and config.MIDBOSS_FLOOR_Y - self.size <= self.y <= config.SCREEN_H + self.size):
            game_world.remove_object(self)

    def draw(self, camera):
        self.strip.draw(int(self.time * SHOT_FPS) % self.strip.count, self.x - camera.x, self.y - camera.y)

    def get_bb(self):
        half = self.size / 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def handle_collision(self, group, other):
        pass


class Plasma(Shot):
    """플라즈마 탄. 시트의 머리가 기준점에 있고 꼬리가 왼쪽으로 늘어지므로, 날아가는 쪽으로 기준점을 축 삼아 돌려 그린다."""

    def __init__(self, player, x, y, vx, vy, fx):
        self.player = player
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = config.BULLET_SIZE
        self.time = 0
        self.image, data = load_fx_sheet(fx)
        self.frames = data['frames']
        self.pivot = data['meta']['pixelfx']['pivot']

    def draw(self, camera):
        frame = self.frames[int(self.time * 1000 / self.frames[0]['duration']) % len(self.frames)]
        r = frame['frame']
        scale = config.SPRITE_SCALE
        px, py = self.pivot
        angle = math.atan2(self.vy, self.vx)
        # 기준점에서 그림 가운데까지의 거리를 탄이 도는 만큼 같이 돌린다.
        ox, oy = (r['w'] / 2 - px) * scale, (py - r['h'] / 2) * scale
        cx = self.x + ox * math.cos(angle) - oy * math.sin(angle)
        cy = self.y + ox * math.sin(angle) + oy * math.cos(angle)
        self.image.clip_composite_draw(r['x'], self.image.h - r['y'] - r['h'], r['w'], r['h'], angle, '',
                                       cx - camera.x, cy - camera.y, r['w'] * scale, r['h'] * scale)


class SparkShot(Plasma):
    """반짝이는 탄. 베면 마녀 쪽으로 튕겨 나가고, 튕겨 나간 탄이 못 튕기는 탄에 닿으면 터져 주변의 못 튕기는 탄까지 지운다."""

    def __init__(self, witch, x, y, vx, vy):
        super().__init__(witch.player, x, y, vx, vy, VOLT_SHOT_FX)
        self.witch = witch
        self.reflected = False

    def aim_at_witch(self):
        angle = math.atan2(self.witch.y - self.y, self.witch.x - self.x)
        self.vx = math.cos(angle) * config.REFLECTED_SPEED
        self.vy = math.sin(angle) * config.REFLECTED_SPEED

    def update(self, dt):
        # 반격 단계에서는 위아래로 떠다니는 마녀를 놓치지 않게 매 프레임 마녀를 향한다.
        if self.reflected and self.witch.state == 'counter':
            self.aim_at_witch()
        super().update(dt)

    def reflect(self):
        self.reflected = True
        self.aim_at_witch()
        game_world.remove_collision('player:bullet', self)
        game_world.remove_collision('sword:bullet', self)
        game_world.add_collision_pair('reflected:shot', self, None)
        game_world.add_collision_pair('reflected:witch', self, None)
        self.player.on_parry(self.x, self.y)
        game_world.add_object(Effect('parry', self.x, self.y, scale=PARRY_FX_SCALE), game_world.LAYER_EFFECT)

    def burst(self):
        reflected, shots = game_world.collision_pairs['reflected:shot']
        # 한 프레임에 여러 탄과 겹쳐도 한 번만 터진다.
        if self not in reflected:
            return
        game_world.remove_object(self)

        def distance(shot):
            return math.hypot(shot.x - self.x, shot.y - self.y)

        near = sorted((shot for shot in shots if distance(shot) <= config.SPARK_BURST_RADIUS), key=distance)
        for shot in near[:config.SPARK_BURST_MAX]:
            game_world.remove_object(shot)
            game_world.add_object(Effect('parry', shot.x, shot.y, scale=PARRY_FX_SCALE), game_world.LAYER_EFFECT)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        game_world.add_object(Effect('plasma-explosion', self.x, self.y, speed=BURST_FX_SPEED), game_world.LAYER_EFFECT)
        sound.play_at('magic_burst', self.x, self.player.camera)

    def handle_collision(self, group, other):
        if group == 'sword:bullet':
            self.reflect()
        elif group == 'reflected:shot':
            self.burst()


class Meteor:
    """화면 위 밖 왼쪽 하늘에서 불꼬리를 끌며 비스듬히 떨어져 화면 아래로 빠져나가는 운석(pixelfx fire/meteor). 떨어지기 전에 지나갈 길이 깜빡인다.
    판정은 날아오는 동안 바위를 따라가는 MeteorRock이 맡는다. x는 부딪힐 바닥 자리이고, 카메라가 계속 흘러가므로
    부딪힐 때까지는 화면의 같은 자리를 지키다가 부딪힌 뒤에는 바닥에 남아 함께 흘러간다."""

    def __init__(self, witch, x):
        self.witch = witch
        self.player = witch.player
        self.x = x
        self.time = -config.METEOR_WARNING
        self.image, data = load_fx_sheet(METEOR_FX)
        self.frames = data['frames']
        self.pivot = data['meta']['pixelfx']['pivot']
        self.length = sum(frame['duration'] for frame in self.frames) / 1000

    def frame(self):
        """지금 그릴 시트 프레임과 그 프레임이 찍힌 시각."""
        index, start = 0, 0
        while index < len(self.frames) - 1 and self.time >= start + self.frames[index]['duration'] / 1000:
            start += self.frames[index]['duration'] / 1000
            index += 1
        return index, start

    def head(self):
        """바위 가운데. meteor.js의 pos()를 그대로 옮겼다. 시트가 초당 15장이라 판정도 보이는 프레임의 시각에 맞춘다."""
        c = max(0, min(1, self.frame()[1] / METEOR_HIT))
        k = c * c * 0.35 + c * 0.65
        scale = METEOR_SCALE
        return self.x + METEOR_FROM[0] * (1 - k) * scale, config.MIDBOSS_FLOOR_Y - METEOR_FROM[1] * (1 - k) * scale

    def update(self, dt):
        before = self.time
        self.time += dt
        self.x += self.player.speed() * dt
        if before < 0 <= self.time:
            self.witch.add_hazard(MeteorRock(self), 'player:bullet')
        if before < METEOR_HIT - METEOR_SOUND_HIT <= self.time:
            sound.play_at('meteor', self.x, self.player.camera)
        if self.time >= self.length:
            game_world.remove_object(self)

    def draw_path(self, camera, opacity):
        """바위에서 바닥까지 남은 길을 운석 폭으로 칠한다."""
        x0, y0 = self.head()
        angle = math.atan2(config.MIDBOSS_FLOOR_Y - y0, self.x - x0)
        image = get_image(METEOR_WARNING_IMAGE)
        image.opacify(opacity)
        image.composite_draw(angle, '', (x0 + self.x) / 2 - camera.x, (y0 + config.MIDBOSS_FLOOR_Y) / 2 - camera.y,
                             math.hypot(self.x - x0, config.MIDBOSS_FLOOR_Y - y0), config.METEOR_SIZE)
        image.opacify(1)

    def draw(self, camera):
        if self.time < 0:
            self.draw_path(camera, 0.5 + 0.5 * math.sin(self.time * config.METEOR_WARNING_BLINK))
            return
        if self.time < METEOR_HIT:
            # 바위가 화면 위 밖에 있는 동안에도 어디로 떨어지는지 보이도록 남은 길을 옅게 남긴다.
            self.draw_path(camera, METEOR_PATH_OPACITY)
        r = self.frames[self.frame()[0]]['frame']
        scale = METEOR_SCALE
        px, py = self.pivot
        self.image.clip_draw(r['x'], self.image.h - r['y'] - r['h'], r['w'], r['h'],
                             self.x - camera.x + (r['w'] / 2 - px) * scale, config.MIDBOSS_FLOOR_Y - camera.y + (py - r['h'] / 2) * scale,
                             r['w'] * scale, r['h'] * scale)


class MeteorRock:
    """날아오는 운석 바위의 판정. 화면 아래 끝에 닿거나 플레이어에 맞으면 사라진다. 그림은 Meteor가 그린다."""

    def __init__(self, meteor):
        self.meteor = meteor

    def update(self, dt):
        if self.meteor.time >= METEOR_HIT:
            game_world.remove_object(self)

    def draw(self, camera):
        pass

    def get_bb(self):
        x, y = self.meteor.head()
        half = config.METEOR_SIZE / 2
        return x - half, y - half, x + half, y + half

    def handle_collision(self, group, other):
        pass


class StarFall:
    """반격 단계의 별똥별 마법. 구역을 깜빡여 알린 뒤 별똥별 두 무리가 엇갈려 쏟아진다. 판정은 별마다 FallingStar가 맡는다.
    카메라가 계속 흘러가므로 구역은 화면 좌표(screen_x)로 둔다."""

    def __init__(self, witch, screen_x):
        self.witch = witch
        self.camera = witch.player.camera
        self.screen_x = screen_x
        self.time = 0
        self.image, data = load_fx_sheet(STAR_FALL_FX)
        self.frames = data['frames']
        self.pivot = data['meta']['pixelfx']['pivot']
        self.length = sum(frame['duration'] for frame in self.frames) / 1000
        self.pending = sorted(((delay + star[4], dx, flip, delay, star) for dx, flip, delay in STAR_FALL_PARTS for star in STARS),
                              key=lambda item: item[0])

    def fall_time(self):
        return self.time - config.STAR_FALL_WARNING

    def update(self, dt):
        before = self.fall_time()
        self.time += dt
        t = self.fall_time()
        if before < 0 <= t:
            # 깜빡임이 끝나는 순간 마녀가 손가락으로 찔러 마법을 쏜다.
            self.witch.recover = config.BROOM_CAST_RECOVER
            self.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
            sound.play('magic_burst', self.screen_x)
        while self.pending and t >= self.pending[0][0]:
            _, dx, flip, delay, star = self.pending.pop(0)
            self.witch.add_hazard(FallingStar(self, dx, flip, delay, star), 'player:bullet')
        if t >= max(delay for _, _, delay in STAR_FALL_PARTS) + self.length:
            game_world.remove_object(self)

    def draw_part(self, camera, t, dx, flip):
        elapsed = t * 1000
        index = 0
        while index < len(self.frames) - 1 and elapsed >= self.frames[index]['duration']:
            elapsed -= self.frames[index]['duration']
            index += 1
        r = self.frames[index]['frame']
        scale = STAR_FALL_SCALE
        px, py = self.pivot
        image = self.image
        bottom = image.h - r['y'] - r['h']
        x = self.camera.base_x + self.screen_x + dx - camera.x
        y = config.MIDBOSS_FLOOR_Y - camera.y + (py - r['h'] / 2) * scale
        offset = (r['w'] / 2 - px) * scale
        if flip:
            image.clip_composite_draw(r['x'], bottom, r['w'], r['h'], 0, 'h', x - offset, y, r['w'] * scale, r['h'] * scale)
        else:
            image.clip_draw(r['x'], bottom, r['w'], r['h'], x + offset, y, r['w'] * scale, r['h'] * scale)

    def draw(self, camera):
        t = self.fall_time()
        if t < 0:
            opacity = 0.5 + 0.5 * math.sin(self.time * config.STAR_FALL_WARNING_BLINK)
        else:
            opacity = STAR_FALL_ZONE_OPACITY * max(0, 1 - t / self.length)
        left = self.camera.base_x + self.screen_x - STAR_FALL_HALF_W
        zone = get_image(SHOCK_IMAGE)
        zone.opacify(opacity)
        zone.draw_to_origin(left - camera.x, config.MIDBOSS_FLOOR_Y - camera.y, 2 * STAR_FALL_HALF_W, config.SCREEN_H)
        zone.opacify(1)
        if t < 0:
            # 구역 양쪽 끝에 번개 줄을 세워 경계를 또렷하게 보인다.
            for x in (left, left + 2 * STAR_FALL_HALF_W):
                draw_bolt(camera, x, config.MIDBOSS_FLOOR_Y, x, camera.y + config.SCREEN_H, self.time, opacity)
            return
        for dx, flip, delay in STAR_FALL_PARTS:
            if t >= delay:
                self.draw_part(camera, t - delay, dx, flip)


class FallingStar:
    """별똥별 마법의 별 하나의 판정. 그림은 StarFall이 그리고, 이것은 별의 머리를 따라가다 화면 아래 끝에 닿으면 사라진다."""

    def __init__(self, fall, dx, flip, delay, star):
        self.fall = fall
        self.dx = dx
        self.side = -1 if flip else 1
        self.delay = delay
        self.x1, self.y1, self.x0, self.y0, self.start, self.span = star

    def elapsed(self):
        return self.fall.fall_time() - self.delay - self.start

    def update(self, dt):
        if self.elapsed() >= self.span:
            game_world.remove_object(self)

    def draw(self, camera):
        pass

    def get_bb(self):
        q = min(1, self.elapsed() / self.span)
        # star-fall.js의 at()처럼 내려올수록 빨라진다.
        e = q * (0.35 + 0.65 * q)
        ex = self.x0 + (self.x1 - self.x0) * e
        ey = self.y0 + (self.y1 - self.y0) * e
        x = self.fall.camera.base_x + self.fall.screen_x + self.dx + self.side * ex * STAR_FALL_SCALE
        y = config.MIDBOSS_FLOOR_Y - ey * STAR_FALL_SCALE
        half = config.STAR_HIT_SIZE / 2
        return x - half, y - half, x + half, y + half

    def handle_collision(self, group, other):
        pass


class Fence:
    """오른쪽에서 밀려오는 세로 전기 장벽의 한 토막. 틈의 위아래에 하나씩 놓는다."""

    def __init__(self, player, x, bottom, top, speed):
        self.player = player
        self.x = x
        self.bottom = bottom
        self.top = top
        self.speed = speed
        self.time = 0

    def update(self, dt):
        self.time += dt
        self.x += (self.player.speed() - self.speed) * dt
        if self.x - self.player.camera.base_x < -config.FENCE_W:
            game_world.remove_object(self)

    def draw(self, camera):
        for dx in (-config.FENCE_W / 4, config.FENCE_W / 4):
            draw_bolt(camera, self.x + dx, self.bottom, self.x + dx, self.top, self.time + dx)

    def get_bb(self):
        half_w = config.FENCE_W / 2
        return self.x - half_w, self.bottom, self.x + half_w, self.top

    def handle_collision(self, group, other):
        pass


class Press:
    """화면 위(side 1)나 아래(side -1)에서 밀려 들어와 depth만큼 덮었다가 물러나는 전기장."""

    def __init__(self, player, side, depth):
        self.player = player
        self.side = side
        self.depth = depth
        self.time = 0

    def reach(self):
        time = self.time - config.PRESS_WARNING
        stay = config.PRESS_IN_TIME + config.PRESS_HOLD_TIME
        if time < config.PRESS_IN_TIME:
            return self.depth * max(0, time) / config.PRESS_IN_TIME
        if time < stay:
            return self.depth
        return self.depth * (1 - (time - stay) / config.PRESS_OUT_TIME)

    def edge(self, reach):
        return config.SCREEN_H - reach if self.side > 0 else config.MIDBOSS_FLOOR_Y + reach

    def update(self, dt):
        self.time += dt
        if self.time >= config.PRESS_WARNING + config.PRESS_IN_TIME + config.PRESS_HOLD_TIME + config.PRESS_OUT_TIME:
            game_world.remove_object(self)

    def draw_field(self, camera, reach, opacity):
        image = get_image(SHOCK_IMAGE)
        image.opacify(opacity)
        image.draw_to_origin(0, min(self.edge(0), self.edge(reach)) - camera.y, config.SCREEN_W, reach)
        image.opacify(1)

    def draw(self, camera):
        if self.time < config.PRESS_WARNING:
            blink = 0.5 + 0.5 * math.sin(self.time * config.PRESS_WARNING_BLINK)
            self.draw_field(camera, self.depth, blink)
            y = self.edge(self.depth)
            draw_bolt(camera, camera.x, y, camera.x + config.SCREEN_W, y, self.time, config.PRESS_WARNING_OPACITY)
            return
        reach = self.reach()
        edge = self.edge(reach)
        self.draw_field(camera, reach, 1)
        for i in range(int(reach // PRESS_LINE_GAP) + 1):
            y = edge + self.side * i * PRESS_LINE_GAP
            draw_bolt(camera, camera.x, y, camera.x + config.SCREEN_W, y, self.time + i, 1 if i == 0 else PRESS_LINE_OPACITY)

    def get_bb(self):
        # 가로로는 화면 전체를 덮는다.
        left = self.player.camera.base_x - config.SCREEN_W
        right = left + 3 * config.SCREEN_W
        edge = self.edge(self.reach())
        return (left, edge, right, config.SCREEN_H) if self.side > 0 else (left, config.MIDBOSS_FLOOR_Y, right, edge)

    def handle_collision(self, group, other):
        pass


class FaceCloseup:
    """화면 아래 띠에 마녀 얼굴을 크게 띄워 표정이 바뀌는 과정을 보여 준다. frames는 보여 줄 시트 프레임 번호, times는 프레임마다 보여 줄 시간이다.
    beats의 (시각, 떨림, 대사)마다 얼굴이 튀어나오듯 커졌다 돌아오며 떨리고, 대사((글, 크기, 색), None이면 앞 대사 그대로)가 띠 왼쪽에 뜬다.
    flash_time을 주면 그 순간 얼굴이 잠깐 하얗게 번쩍인다. 하얀 시트는 경로 뒤에 _flash를 붙인 그림이다."""

    def __init__(self, path, frames, times, beats, flash_time=None, text_x=FACE_TEXT_X):
        self.image = get_image(f'{path}.png')
        self.flash = get_image(f'{path}_flash.png') if flash_time is not None else None
        self.frames = tuple(frames)
        self.starts = [sum(times[:i]) for i in range(len(times))]
        self.end = sum(times)
        self.beats = beats
        self.flash_time = flash_time
        self.text_x = text_x

    def done(self, t):
        return t >= self.end + FACE_OPEN_TIME

    def draw(self, t):
        opened = max(0, min(1, t / FACE_OPEN_TIME, 1 - (t - self.end) / FACE_OPEN_TIME))
        if opened <= 0:
            return
        band = get_image(FACE_BAND_IMAGE)
        band.opacify(FACE_BAND_OPACITY)
        band.draw(config.SCREEN_W / 2, FACE_BAND_Y, config.SCREEN_W, FACE_BAND_H * opened)
        band.opacify(1)

        frame = self.frames[sum(1 for start in self.starts[1:] if t >= start)]
        amp = punch = 0
        line = None
        for start, shake, text in self.beats:
            if t >= start and text:
                line = text
            if shake and 0 <= t - start < FACE_SHAKE_TIME:
                k = 1 - (t - start) / FACE_SHAKE_TIME
                amp, punch = shake * k, FACE_PUNCH * k
        dx = amp * math.sin(t * FACE_SHAKE_SPEED)
        dy = amp * 0.6 * math.cos(t * FACE_SHAKE_SPEED * 1.3)
        slide = FACE_SLIDE * (1 - min(1, t / FACE_OPEN_TIME)) ** 3
        flashing = self.flash_time is not None and 0 <= t - self.flash_time < PANIC_FLASH_TIME / 2
        image = self.flash if flashing else self.image
        size = FACE_FRAME_W * FACE_SCALE * (1 + punch)
        image.opacify(opened)
        image.clip_draw(frame * FACE_FRAME_W, 0, FACE_FRAME_W, image.h, FACE_X + slide + dx, FACE_BAND_Y + dy, size, size)
        image.opacify(1)

        if opened < 1 or line is None:
            return
        text, text_size, color = line
        draw_text(text_size, self.text_x + dx, FACE_BAND_Y + dy, text, color, align=0.5)


class BroomFlee:
    """중간 보스 격파 연출. 베인 자리에서 비틀거리는 동안 얼굴을 크게 띄워 겁먹는 표정을 보여 준 뒤,
    겁먹은 모습으로 등반 구간 위로 날아가 바닥에 전기 마법을 걸고 위쪽 하늘로 도망간다."""

    def __init__(self, player, x, y, state='stagger'):
        self.player = player
        self.x = x
        self.y = y
        # 플레이어는 계속 달리므로 비틀거리는 동안 화면의 같은 자리에 머문다.
        self.screen_x = x - player.camera.base_x
        self.state = state
        self.time = 0
        self.trail_timer = 0
        self.trail = []
        self.fly = Strip('assets/monster/broom_fly.png', BROOM_FRAME_W)
        self.fly_flash = Strip('assets/monster/broom_fly_flash.png', BROOM_FRAME_W)
        self.cast = Strip('assets/monster/broom_panic_cast.png', BROOM_FRAME_W)
        self.cast_flash = Strip('assets/monster/broom_panic_cast_flash.png', BROOM_FRAME_W)
        self.panic = Strip(PANIC_IMAGE, BROOM_FRAME_W)
        self.panic_flash = Strip('assets/monster/broom_panic_flash.png', BROOM_FRAME_W)
        self.face = FaceCloseup(FACE_IMAGE, range(len(FACE_TIMES)), FACE_TIMES,
                                ((FACE_SHOCK_TIME, FACE_SHOCK_SHAKE, (FACE_SHOCK_TEXT, FACE_SHOCK_TEXT_SIZE, FACE_TEXT_COLOR)),
                                 (FACE_PANIC_TIME, FACE_PANIC_SHAKE, (FACE_PANIC_TEXT, FACE_PANIC_TEXT_SIZE, FLEE_TEXT_COLOR))),
                                flash_time=FACE_PANIC_TIME)
        self.circle = Strip(FLEE_CIRCLE_IMAGE, FLEE_CIRCLE_FRAME_W)

    def start_cast(self):
        self.state = 'cast'
        self.time = 0
        sound.play_at('zap', self.x, self.player.camera)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)

    def start_escape(self):
        self.state = 'escape'
        self.time = 0
        game_world.add_object(Effect('blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        sound.play_at('blink', self.x, self.player.camera)

    def update(self, dt):
        self.time += dt
        self.trail = [(x, y, age + dt) for x, y, age in self.trail if age + dt < FLEE_TRAIL_TIME]
        climb = self.player.climb
        if climb:
            # 표정 연출 도중에 카메라가 등반 구간에 닿아도 마녀를 새로 만들지 않고 이 마녀가 날아와 시전하기를 기다리게 한다.
            climb.witch = self
        if self.state == 'stagger':
            t = min(1, self.time / config.BROOM_FLEE_STAGGER)
            # 베인 반동으로 살짝 뒤로 밀려나며 흔들린다.
            self.x = self.player.camera.base_x + self.screen_x - config.BROOM_FLEE_RECOIL * (1 - (1 - t) ** 2)
            if self.time - dt < FACE_PANIC_TIME <= self.time:
                self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
            if self.face.done(self.time):
                self.state = 'lead'
                self.time = 0
            return

        if self.state == 'lead':
            if climb:
                tx, ty = climb.witch_pos()
            else:
                tx = self.player.camera.base_x + config.CLIMB_WITCH_POS[0]
                ty = config.CLIMB_WITCH_POS[1]
            dx, dy = tx - self.x, ty - self.y
            dist = math.hypot(dx, dy)
            step = config.BROOM_FLEE_LEAD_SPEED * dt
            if dist <= step:
                self.x, self.y = tx, ty
                if climb and climb.state == 'cast':
                    self.start_cast()
            else:
                self.x += dx / dist * step
                self.y += dy / dist * step
            return

        if self.state == 'cast':
            if not climb or climb.state != 'cast':
                self.start_escape()
            return

        t = min(1, self.time / config.BROOM_FLEE_ESCAPE)
        self.x += 520 * (0.4 + t) * dt
        self.y += config.BROOM_FLEE_ESCAPE_SPEED_Y * (0.5 + 1.4 * t) * dt
        self.trail_timer -= dt
        if self.trail_timer <= 0:
            self.trail_timer = FLEE_TRAIL_INTERVAL
            self.trail.append((self.x, self.y, 0))
        if self.y > self.player.camera.base_y + config.SCREEN_H + BROOM_FRAME_W:
            game_world.add_object(Effect('blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
            game_world.remove_object(self)

    def draw_rotated(self, sprite, frame, x, y, angle, flip, opacity=1):
        w, h = sprite.frame_w, sprite.image.h
        scale = sprite.scale
        sprite.image.opacify(opacity)
        sprite.image.clip_composite_draw(frame * w, 0, w, h, angle, 'h' if flip else '', x, y, w * scale, h * scale)
        sprite.image.opacify(1)

    def draw_stagger(self, camera):
        """얼굴 띠에서 비명을 지르는 순간 몸도 겁먹은 모습으로 바뀐다. 그 전에는 베인 반동으로 번쩍이며 흔들리다 굳는다."""
        since = self.time - FACE_PANIC_TIME
        if since >= 0:
            sprite = self.panic_flash if since < PANIC_FLASH_TIME else self.panic
            frame = int(since * FLEE_FPS) % self.panic.count
            amp, angle = FLEE_SHAKE_AMP * 0.6, 0
        else:
            t = min(1, self.time / config.BROOM_FLEE_STAGGER)
            hit = t < 1 and int(self.time * FLEE_FLASH_HZ) % 2 == 0
            sprite = self.fly_flash if hit else self.fly
            frame = int(self.time * BROOM_FPS) % self.fly.count
            amp, angle = FLEE_SHAKE_AMP * (1 - t * 0.7), FLEE_STAGGER_ANGLE * (1 - t)
        sx = self.x - camera.x + amp * math.sin(self.time * FLEE_SHAKE_SPEED)
        sy = self.y - camera.y + amp * 0.5 * math.cos(self.time * FLEE_SHAKE_SPEED * 1.3)
        self.draw_rotated(sprite, frame, sx, sy, angle, False)

    def draw(self, camera):
        if self.state == 'stagger':
            self.draw_stagger(camera)
            self.face.draw(self.time)
            return

        if self.state == 'lead':
            frame = int(self.time * FLEE_FPS) % self.panic.count
            self.panic.draw(frame, self.x - camera.x, self.y - camera.y)
            return

        if self.state == 'cast':
            hand_x, hand_y = self.x + PANIC_MUZZLE_X, self.y + PANIC_MUZZLE_Y
            for i, dx in enumerate(FLEE_CAST_BOLT_XS):
                draw_bolt(camera, hand_x, hand_y, self.x + dx, config.GROUND_TOP, self.time + i * 0.2)
            self.circle.draw(int(self.time * FLEE_CIRCLE_FPS) % self.circle.count, hand_x - camera.x, hand_y - camera.y)
            frame = int(self.time * FLEE_FPS)
            if frame >= CAST_FIRE_FRAME:
                frame = CAST_FIRE_FRAME + (frame - CAST_FIRE_FRAME) % CAST_HOLD_FRAMES
            sprite = self.cast_flash if int(self.time * 10) % 2 == 0 else self.cast
            sprite.draw(frame, self.x - camera.x, self.y - camera.y)
            return

        frame = int(self.time * FLEE_FPS) % self.panic.count
        for tx, ty, age in self.trail:
            opacity = FLEE_TRAIL_OPACITY * (1 - age / FLEE_TRAIL_TIME)
            self.draw_rotated(self.panic, frame, tx - camera.x, ty - camera.y, FLEE_ESCAPE_ANGLE, True, opacity)
        self.draw_rotated(self.panic, frame, self.x - camera.x, self.y - camera.y, FLEE_ESCAPE_ANGLE, True)
        draw_text(FLEE_TEXT_SIZE, config.SCREEN_W / 2, config.SCREEN_H * 0.72,
                  '빗자루 마녀가 위쪽으로 도망쳤다!', FLEE_TEXT_COLOR, align=0.5)


class BroomWitch:
    """스테이지 2의 중간 보스. 빗자루를 타고 플레이어 앞을 날며 탄을 쏘고, 파편 무리와 전기 함정을 무작위 순서로 불러낸다.
    버틸 시간이 다 지나면 반격 단계에서 운석을 떨어뜨리며 반짝이는 탄만 쏜다. 튕겨 낸 탄에 BROOM_STUN_HITS번 맞으면 기절해 불릿 타임이 열리고,
    그동안 J+K 동시 입력으로 벨 수 있다."""
    NAME = '빗자루 마녀'

    def __init__(self, start_x, player):
        self.player = player
        self.start_x = start_x
        self.state = 'wait'
        self.time = 0
        self.timer = 0
        # 등장 마법의 픽셀 조각이 다 걷히는 때. 마법을 걸기 전에는 정해지지 않는다.
        self.spell_end = math.inf
        self.remain = config.MIDBOSS_TIME
        self.hits = 0
        self.flash = 0
        self.recover = 0
        self.stun_time = 0
        self.meteor_timer = 0
        self.star_timer = 0
        # 마녀는 화면의 같은 자리에 떠 있으므로 화면 좌표로 둔다.
        self.screen_x = BROOM_START_X
        self.y = config.BROOM_HOVER_Y
        self.hazards = []
        self.wave = None
        self.wave_timer = config.MIDBOSS_FIRST_WAVE
        self.shot_timer = config.BROOM_SHOT_INTERVAL[0][1]
        self.orb_time = 0
        self.orb_timer = 0
        self.orb_interval = 0
        self.orb_range = (0, 0)
        self.orb_y = 0
        self.sprites = {name: Strip(f'assets/monster/broom_{name}.png', BROOM_FRAME_W) for name in ('fly', 'cast')}
        self.flash_sprites = {name: Strip(f'assets/monster/broom_{name}_flash.png', BROOM_FRAME_W) for name in ('fly', 'cast')}
        self.stars = Strip(STUN_IMAGE, STUN_FRAME_W)
        self.laugh = FaceCloseup(LAUGH_IMAGE, LAUGH_FRAMES, LAUGH_TIMES, LAUGH_BEATS)

    def rage(self):
        """공격이 거세지는 후반이면 1, 아니면 0. (전반, 후반) 값을 고르는 데 쓴다."""
        return int(self.remain <= config.MIDBOSS_TIME * config.MIDBOSS_RAGE_RATIO)

    def left(self):
        return self.player.camera.base_x

    @property
    def x(self):
        return self.left() + self.screen_x

    def update(self, dt):
        self.flash = max(0, self.flash - dt)
        self.recover = max(0, self.recover - dt)
        if self.state == 'finish':
            # 기절한 동안은 떠다니지 않고 날던 모습 그대로 굳는다. 머리 위의 별만 돈다.
            self.stun_time += dt
            return
        self.time += dt
        if self.state == 'wait':
            # 앞 청크의 낭떠러지와 사역마가 화면 뒤로 다 빠지고, 중력 반전에서 풀려난 플레이어가 땅에 내려선 뒤에 시작한다.
            player = self.player
            # on_ground는 충돌 처리 전까지 False이므로 땅 위의 상태인지로 본다.
            if self.left() >= self.start_x and player.gravity_dir > 0 and player.state in (player.run_state, player.slide_state):
                player.enter_midboss_intro()
                self.state = 'intro'
                self.timer = config.MIDBOSS_INTRO_TIME
                # 웃는 동안 얼굴 띠에 가리지 않게, 웃음의 한가운데에서 가장 높이 떠 있도록 떠다니는 주기를 맞춘다.
                self.time = math.pi / 2 / config.BROOM_HOVER_SPEED - (config.MIDBOSS_INTRO_TIME + self.laugh.end / 2)
            return
        self.y = config.BROOM_HOVER_Y + config.BROOM_HOVER_AMP * math.sin(self.time * config.BROOM_HOVER_SPEED)
        if self.state == 'fight':
            self.fight(dt)
        elif self.state == 'counter':
            self.counter(dt)
        elif self.state == 'intro':
            self.timer -= dt
            t = max(0, self.timer / config.MIDBOSS_INTRO_TIME)
            self.screen_x = config.BROOM_SCREEN_X + (BROOM_START_X - config.BROOM_SCREEN_X) * t * t
            if self.timer <= 0:
                self.state = 'laugh'
                self.timer = 0
        elif self.state == 'laugh':
            before = self.timer
            self.timer += dt
            if before < LAUGH_BURST_TIME - INTRO_SOUND_DRUM <= self.timer:
                sound.play('midboss_intro')
            if before < LAUGH_BURST_TIME <= self.timer:
                self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
            if self.laugh.done(self.timer):
                self.state = 'spell'
                self.timer = 0
        elif self.state == 'spell':
            self.cast_spell(dt)
        elif self.state == 'leave':
            self.timer -= dt
            t = 1 - max(0, self.timer / config.MIDBOSS_LEAVE_TIME)
            self.screen_x = config.BROOM_SCREEN_X + (BROOM_START_X - config.BROOM_SCREEN_X) * t * t
            if self.timer <= 0:
                self.player.end_midboss()
                game_world.remove_object(self)

    def cast_spell(self, dt):
        """등장 연출의 마법. 손가락을 모아 찌르면 화면이 픽셀 조각으로 덮이고, 덮인 동안 플레이어가 날아오르며 배경이 바뀐다.
        조각이 다 걷히면 싸움이 시작된다."""
        before = self.timer
        self.timer += dt
        windup = config.MIDBOSS_SPELL_WINDUP
        if before < windup <= self.timer:
            # 화면에 붙어 있도록 카메라를 따라다니게 한다. 시트의 기준점은 화면 왼쪽 위다.
            dissolve = Effect(DISSOLVE_FX, 0, config.SCREEN_H, anchor=self.player.camera, scale=DISSOLVE_SCALE)
            sound.play('magic_burst')
            game_world.add_object(dissolve, game_world.LAYER_WARNING)
            self.spell_end = windup + sum(frame['duration'] for frame in dissolve.frames) / 1000
        if before < windup + config.MIDBOSS_DISSOLVE_COVER <= self.timer:
            self.player.enter_midboss(self)
            self.recover = config.BROOM_CAST_RECOVER
        if self.timer >= self.spell_end:
            self.state = 'fight'

    def fight(self, dt):
        self.remain -= dt
        if self.remain <= 0:
            self.start_counter()
            return
        self.shot_timer -= dt
        if self.shot_timer <= 0:
            self.fire()
            self.recover = config.BROOM_CAST_RECOVER
            self.shot_timer = random.uniform(*config.BROOM_SHOT_INTERVAL[self.rage()])
        self.wave_timer -= dt
        if self.wave_timer <= 0:
            self.start_wave()
        if self.orb_time > 0:
            self.orb_time -= dt
            self.orb_timer -= dt
            while self.orb_timer <= 0:
                self.orb_timer += self.orb_interval
                self.send_orb()

    def clear_hazards(self):
        for hazard in self.hazards:
            game_world.remove_object(hazard)
        self.hazards.clear()

    def start_counter(self):
        """탄막과 함정을 걷고 반격 단계를 연다. 반격을 알리는 COUNTER_START_DELAY초 동안은 공격하지 않는다."""
        self.clear_hazards()
        self.remain = 0
        self.state = 'counter'
        self.timer = config.COUNTER_START_DELAY
        self.shot_timer = config.COUNTER_START_DELAY
        self.meteor_timer = config.COUNTER_START_DELAY
        self.star_timer = config.STAR_FALL_FIRST_DELAY
        game_world.add_collision_pair('reflected:witch', None, self)
        sound.play('rage')

    def counter(self, dt):
        self.timer -= dt
        self.shot_timer -= dt
        if self.shot_timer <= 0:
            x, y = self.hand()
            self.add_shot(x, y, self.aim_at_player(x, y), config.BROOM_SHOT_SPEED, True)
            sound.play('plasma_shot', self.screen_x)
            self.recover = config.BROOM_CAST_RECOVER
            self.shot_timer = random.uniform(*config.COUNTER_SHOT_INTERVAL)
        self.meteor_timer -= dt
        if self.meteor_timer <= 0:
            self.drop_meteor()
            self.meteor_timer = random.uniform(*config.METEOR_INTERVAL)
        self.star_timer -= dt
        if self.star_timer <= 0:
            self.cast_star_fall()
            self.star_timer = random.uniform(*config.STAR_FALL_INTERVAL)

    def cast_star_fall(self):
        """플레이어 근처에 구역을 잡아 별똥별 마법을 건다. 구역은 화면 밖으로 나가지 않는다."""
        x = self.player.x - self.left() + random.uniform(-config.STAR_FALL_AIM_JITTER, config.STAR_FALL_AIM_JITTER)
        x = max(STAR_FALL_HALF_W, min(config.SCREEN_W - STAR_FALL_HALF_W, x))
        fall = StarFall(self, x)
        self.hazards.append(fall)
        game_world.add_object(fall, game_world.LAYER_EFFECT)

    def drop_meteor(self):
        """플레이어 몸 가운데를 지나도록 화면 아래 끝에서 빠져나갈 자리를 잡는다. 바위는 화면 위 밖에서 떠나므로 어느 높이든 지나간다."""
        left, bottom, right, top = self.player.get_bb()
        x = (left + right) / 2 + ((bottom + top) / 2 - config.MIDBOSS_FLOOR_Y) * METEOR_FROM[0] / METEOR_FROM[1]
        meteor = Meteor(self, x)
        self.hazards.append(meteor)
        game_world.add_object(meteor, game_world.LAYER_EFFECT)

    def get_bb(self):
        half_w = config.BROOM_HIT_W / 2
        half_h = config.BROOM_HIT_H / 2
        return self.x - half_w, self.y - half_h, self.x + half_w, self.y + half_h

    def handle_collision(self, group, other):
        # 반격 단계에서 튕겨 낸 반짝이는 탄에 맞았다.
        game_world.remove_object(other)
        self.hits += 1
        self.flash = config.BOSS_FLASH_TIME
        sound.play('boss_hit', self.screen_x)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        game_world.add_object(Effect('crit-hit', other.x, other.y, speed=HIT_FX_SPEED), game_world.LAYER_EFFECT)
        if self.hits >= config.BROOM_STUN_HITS:
            game_world.remove_collision('reflected:witch', self)
            self.open_finish()

    def open_finish(self):
        """기절한 마녀를 두고 운석과 탄을 걷은 뒤 불릿 타임을 연다. J+K 동시 입력이 들어오면 on_cut, 놓치면 on_bullet_timeout으로 이어진다."""
        self.clear_hazards()
        self.state = 'finish'
        self.player.enter_bullet_time(self)

    def on_bullet_timeout(self):
        self.state = 'leave'
        self.timer = config.MIDBOSS_LEAVE_TIME

    def cut_center(self):
        return self.x, self.y

    def on_cut(self):
        x, y = self.cut_center()
        player = self.player
        player.end_midboss()
        # 모은 힘으로 마녀를 꿰뚫고 지나가 그 뒤에 선다.
        player.streak_to(x + config.BROOM_CUT_PASS, y - config.PLAYER_H / 2)
        game_world.remove_object(self)
        # 절단의 폭발에 묻히지 않게 이펙트보다 위 층에서 비틀거리다 위쪽으로 도망간다.
        game_world.add_object(BroomFlee(player, x, y), game_world.LAYER_WARNING)

    def add_hazard(self, hazard, group):
        self.hazards.append(hazard)
        game_world.add_object(hazard, game_world.LAYER_EFFECT)
        game_world.add_collision_pair(group, None, hazard)

    def add_unparryable(self, shot):
        self.add_hazard(shot, 'player:bullet')
        game_world.add_collision_pair('reflected:shot', None, shot)

    def add_shot(self, x, y, angle, speed, spark=False):
        vx, vy = math.cos(angle) * speed, math.sin(angle) * speed
        if spark:
            shot = SparkShot(self, x, y, vx, vy)
            self.add_hazard(shot, 'player:bullet')
            game_world.add_collision_pair('sword:bullet', None, shot)
        else:
            self.add_unparryable(Plasma(self.player, x, y, vx, vy, SHADOW_SHOT_FX))

    def hand(self):
        return self.x + config.BROOM_MUZZLE_X, self.y + config.BROOM_MUZZLE_Y

    def aim_at_player(self, x, y):
        """(x, y)에서 플레이어 몸 가운데를 향하는 각도."""
        left, bottom, right, top = self.player.get_bb()
        return math.atan2((bottom + top) / 2 - y, (left + right) / 2 - x)

    def fire(self):
        x, y = self.hand()
        sound.play('plasma_shot', self.screen_x)
        aim = self.aim_at_player(x, y)
        kind = random.choice(SHOTS)
        # 어느 묶음이든 반짝이는 탄이 하나 섞인다.
        if kind == 'fan':
            count = config.BROOM_FAN_COUNT[self.rage()]
            # 플레이어를 겨눈 가운데 탄이 반짝인다.
            for i in range(count):
                self.add_shot(x, y, aim + (i - count // 2) * config.BROOM_FAN_SPREAD, config.BROOM_SHOT_SPEED, i == count // 2)
        elif kind == 'aimed':
            # 맨 앞에서 오는 가장 빠른 탄이 반짝여, 튕겨 내면 뒤따르는 탄과 부딪힌다.
            for speed in config.BROOM_AIMED_SPEEDS:
                self.add_shot(x, y, aim, speed, speed == max(config.BROOM_AIMED_SPEEDS))
        else:
            for i in range(config.BROOM_SCATTER_COUNT):
                angle = math.pi + random.uniform(-config.BROOM_SCATTER_ANGLE, config.BROOM_SCATTER_ANGLE)
                self.add_shot(x, y, angle, random.uniform(*config.BROOM_SCATTER_SPEED), i == 0)

    def start_orbs(self, time, interval, low, high):
        self.orb_time = time
        self.orb_interval = interval
        self.orb_timer = 0
        self.orb_range = (low, high)
        self.orb_y = random.uniform(low, high)

    def send_orb(self):
        low, high = self.orb_range
        gap = min(config.ORB_MIN_GAP, (high - low) / 3)
        y = random.uniform(low, high)
        while abs(y - self.orb_y) < gap:
            y = random.uniform(low, high)
        self.orb_y = y
        orb = Shot(self.player, self.left() + config.SCREEN_W + config.ORB_SIZE, y, -random.uniform(*config.ORB_SPEED),
                   random.uniform(-config.ORB_DRIFT, config.ORB_DRIFT), ORB_IMAGE, ORB_FRAME_W, config.ORB_SIZE)
        self.add_unparryable(orb)

    def start_wave(self):
        self.wave = random.choice([wave for wave in WAVES if wave != self.wave])
        if self.wave == 'swarm':
            length = self.start_swarm()
            sound.play('summon')
        elif self.wave == 'fences':
            length = self.start_fences()
            sound.play('zap')
        else:
            length = self.start_press()
            sound.play('summon')
        self.wave_timer = length + config.MIDBOSS_WAVE_REST[self.rage()]

    def start_swarm(self):
        half = config.ORB_SIZE / 2
        self.start_orbs(config.SWARM_TIME, config.SWARM_INTERVAL[self.rage()], config.MIDBOSS_FLOOR_Y + half, config.SCREEN_H - half)
        return config.SWARM_TIME + config.SWARM_CLEAR_TIME

    def start_fences(self):
        rage = self.rage()
        speed = config.FENCE_SPEED[rage]
        half_gap = config.FENCE_GAP / 2
        low, high = config.MIDBOSS_FLOOR_Y + half_gap, config.SCREEN_H - half_gap
        gap_y = random.uniform(low, high)
        x = self.left() + config.SCREEN_W + config.FENCE_W
        for _ in range(config.FENCE_COUNT[rage]):
            self.add_hazard(Fence(self.player, x, config.MIDBOSS_FLOOR_Y, gap_y - half_gap, speed), 'player:strike')
            self.add_hazard(Fence(self.player, x, gap_y + half_gap, config.SCREEN_H, speed), 'player:strike')
            x += config.FENCE_SPACING[rage]
            shift = random.uniform(*config.FENCE_SHIFT) * random.choice((-1, 1))
            # 화면 밖으로 나가는 쪽이면 반대쪽으로 옮기고, 그래도 넘치면 끝에 붙인다.
            if not low <= gap_y + shift <= high:
                shift = -shift
            gap_y = max(low, min(gap_y + shift, high))
        # 마지막 장벽이 화면을 다 지나갈 때까지다.
        return (x - self.left()) / speed

    def start_press(self):
        half = config.PRESS_CORRIDOR[self.rage()] / 2
        center = random.uniform(config.MIDBOSS_FLOOR_Y + half, config.SCREEN_H - half)
        for side, depth in ((1, config.SCREEN_H - center - half), (-1, center - half - config.MIDBOSS_FLOOR_Y)):
            if depth >= config.PRESS_MIN_DEPTH:
                self.add_hazard(Press(self.player, side, depth), 'player:strike')
        stay = config.PRESS_WARNING + config.PRESS_IN_TIME + config.PRESS_HOLD_TIME
        orb_half = config.ORB_SIZE / 2
        self.start_orbs(stay, config.PRESS_ORB_INTERVAL, center - half + orb_half, center + half - orb_half)
        return stay + config.PRESS_OUT_TIME

    def draw(self, camera):
        if self.state == 'wait':
            return
        sprites = self.flash_sprites if self.flash > 0 else self.sprites
        if self.state in ('fight', 'counter') and self.shot_timer <= config.BROOM_CAST_TIME:
            # 탄이 나가는 순간 찌르는 프레임에 닿도록 남은 시간에 맞춰 모으는 동작을 재생한다.
            t = 1 - self.shot_timer / config.BROOM_CAST_TIME
            sprite, frame = sprites['cast'], min(CAST_FIRE_FRAME - 1, int(t * CAST_FIRE_FRAME))
        elif self.state == 'spell' and not self.player.midboss:
            # 손가락을 모은 뒤 화면이 다 덮일 때까지 찌른 자세로 있는다.
            sprite, frame = sprites['cast'], min(CAST_FIRE_FRAME, int(self.timer / config.MIDBOSS_SPELL_WINDUP * CAST_FIRE_FRAME))
        elif self.recover > 0:
            t = 1 - self.recover / config.BROOM_CAST_RECOVER
            after = sprites['cast'].count - CAST_FIRE_FRAME
            sprite, frame = sprites['cast'], CAST_FIRE_FRAME + min(after - 1, int(t * after))
        else:
            sprite = sprites['fly']
            frame = int(self.time * BROOM_FPS) % sprite.count
        # 화면 좌표에도 카메라 흔들림은 그대로 싣는다.
        x = self.screen_x + camera.base_x - camera.x
        y = self.y - camera.y
        if self.state == 'laugh' and self.timer >= LAUGH_BURST_TIME:
            y += LAUGH_BOB * abs(math.sin((self.timer - LAUGH_BURST_TIME) * LAUGH_BOB_SPEED))
        sprite.draw(frame, x, y)
        if self.state == 'finish':
            self.stars.draw(int(self.stun_time * STUN_FPS) % self.stars.count, x, y + STUN_Y)
        elif self.state == 'laugh':
            self.laugh.draw(self.timer)
