import math
import random

from pico2d import draw_rectangle

import config
import game_world
import sound
from midboss import FACE_PANIC_SHAKE, FACE_PANIC_TEXT_SIZE, FACE_SHOCK_SHAKE, FACE_SHOCK_TEXT_SIZE, FACE_TEXT_COLOR, FaceCloseup
from monster import Footman
from sprite import Effect, Strip
from ui import BOSS_BAR_BG, BOSS_INTRO_COLOR, BOSS_INTRO_SIZE, BOSS_NAME_SIZE, BUTTON_BORDER, GAUGE_READY_COLOR, GOLD_COLOR, TEXT_COLOR, \
    draw_overlay, draw_text

# 검귀 그림(tools/make_lord_art.py)은 128px 캔버스다. 몸 중심이 캔버스 가운데보다 2px 오른쪽, 발이 바닥에서 2px 위에 있다.
LORD_FRAME_W = 128
LORD_BODY_X = 2
LORD_FOOT_PAD = 2
LORD_SHEETS = ('idle', 'hop', 'low_windup', 'low_strike', 'low_recover', 'high_windup', 'high_strike', 'high_recover', 'charge', 'charge_hold',
               'special', 'special_hold', 'special_recover', 'hit', 'death', 'rage', 'aura')
LORD_IDLE_FPS = 8
# 뒤로 뛰기 한 번의 (lord_hop 프레임, 시간(초), 공중인지). 웅크림, 공중 4장, 착지, 일어섬, 선 자세 순서다.
# 땅을 디딘 동안은 발이 바닥에 붙어 흐르는 화면과 함께 왼쪽으로 밀리고, 공중에서 그만큼 뒤로 날아가 한 번 뛸 때마다 제자리로 돌아온다.
HOP_STEPS = ((0, 0.07, False), (1, 0.08, True), (2, 0.08, True), (3, 0.08, True), (4, 0.08, True),
             (5, 0.07, False), (6, 0.05, False), (7, 0.05, False))
HOP_TIME = sum(duration for _, duration, _ in HOP_STEPS)
HOP_GROUND_TIME = sum(duration for _, duration, air in HOP_STEPS if not air)
HOP_AIR_START = HOP_STEPS[0][1]
# 그림에서 몸이 뜨는 높이에 더해 화면에서 더 띄우는 높이(px)
HOP_HEIGHT = 24
LORD_HOLD_FPS = 12
LORD_CHARGE_IN_TIME = 0.4
# 기를 모으는 동안 몸이 떨리는 폭(px)
LORD_TREMBLE = 2
LORD_START_SCREEN_X = config.SCREEN_W + 160
LORD_LAND_SHAKE = (0.3, 9)
# 맞받아치기에서 필살 참격을 휘두르는 시간과, 실패한 뒤 칼을 거두는 시간(초)
LORD_SPECIAL_SWING = 0.15
LORD_RISE_TIME = 0.45
FOOTMAN_MARGIN = 80

# 얼굴 클로즈업. lord_face 0: 차가운 눈빛, 1-3: 눈이 가늘어짐, 4: 눈이 붉게 번쩍, 5: 포효.
FACE_IMAGE = 'assets/monster/lord_face'
FACE_TIMES = (0.6, 0.14, 0.14, 0.4, 0.1, 1.0)
FACE_STARTS = [sum(FACE_TIMES[:i]) for i in range(len(FACE_TIMES))]
FACE_ANGRY_COLOR = (255, 96, 96)
FACE_BEATS = ((0.15, 0, ('......', FACE_SHOCK_TEXT_SIZE, FACE_TEXT_COLOR)),
              (FACE_STARTS[3], FACE_SHOCK_SHAKE, ('감히 내 부하들을...', FACE_SHOCK_TEXT_SIZE, FACE_TEXT_COLOR)),
              (FACE_STARTS[5], FACE_PANIC_SHAKE, ('찢어 주마!!!', FACE_PANIC_TEXT_SIZE, FACE_ANGRY_COLOR)))
FACE_FURY_SHAKE = (0.5, 12)
# 포효할 때 화면이 붉게 번쩍인다.
ROAR_SHAKE = (0.9, 14)
ROAR_FLASH = 0.45
ROAR_FLASH_TIME = 0.5

WAVE_FPS = 14
# 참격 그림(tools/make_lord_art.py의 SLASHES)의 프레임 폭(그림 px)
LORD_SLASH_W = 160
SPECIAL_SLASH_W = 192
PLAYER_SLASH_W = 192
# 검귀의 일반 참격은 이 배율로 그린다. 낮은 참격과 높은 참격은 같은 그림을 높이만 달리해 그린다.
LORD_SLASH_SCALE = 1.5
# 참격은 나온 뒤 LAUNCH_TIME초 동안 LAUNCH_SCALE배에서 제 크기로 커지며 칼끝에서 뿜어져 나간다.
LAUNCH_TIME = 0.08
LAUNCH_SCALE = 0.4
# 필살 참격(2배로 그림)이 검귀 몸 중심에서 나오는 거리, 그림 가운데에서 앞(왼쪽) 끝까지의 거리, 바닥에서 그림 가운데까지의 높이(화면 px)
SPECIAL_START = 170
SPECIAL_FRONT = 140
SPECIAL_Y = 64
# 플레이어 참격 그림 가운데에서 앞(오른쪽) 끝까지의 거리(그림 px)와, 맞받아치기 결과마다 그리는 배율
PLAYER_SLASH_FRONT = 86
PLAYER_SLASH_SCALES = {'counter': 2, 'block': 1.5, 'lost': 1}
PLAYER_SLASH_SOUNDS = {'counter': 'wave_release_3', 'block': 'wave_release_2', 'lost': 'wave_release_1'}
# 2단으로 막을 때 두 참격이 맞닿아 밀어붙이는 동안 겹치는 폭과 함께 떠는 폭(화면 px), 초당 떠는 횟수, 사라지며 커지는 비율
GRIND_OVERLAP = 24
GRIND_JITTER = 6
GRIND_JITTER_HZ = 30
GRIND_RUMBLE = 5
VANISH_GROW = 0.3
# 맞닿은 곳에서 튀는 불티. 왼쪽(플레이어 쪽)으로 튀는 것은 검귀의 붉은 빛, 오른쪽으로 튀는 것은 플레이어의 푸른 빛이다.
# 크기는 그림 2px(화면 4px)이고, 맞부딪는 동안 실제 1초에 SPARK_RATE개씩, 사라질 때 SPARK_BURST개가 한꺼번에 튄다.
SPARK_SIZE = 4
SPARK_RATE = 90
SPARK_BURST = 40
SPARK_SPEED = (150, 520)
SPARK_SPREAD = 1.1
SPARK_GRAVITY = 900
SPARK_LIFE = (0.25, 0.55)
SPARK_HEIGHT = (16, 112)
SPARK_COLORS = {-1: ((232, 38, 61), (255, 110, 110), (255, 232, 232)), 1: ((58, 156, 255), (160, 220, 255), (232, 248, 255))}

# 맞받아치기 게이지. 플레이어 몸 오른쪽에 세로로 선다.
GAUGE_X = 70
GAUGE_W = 18
GAUGE_H = 150
GAUGE_Y = 10
GAUGE_CURSOR_H = 4
GAUGE_CURSOR_OVER = 6
PIP_SIZE = 12
PIP_GAP = 6
MISS_COLOR = (150, 150, 160)
FAIL_COLOR = (200, 60, 70)
POPUP_SIZE = 36
CLASH_START_SHAKE = (0.4, 10)
CLASH_RELEASE_SHAKE = (0.2, 8)


def launch_scale(time):
    """참격이 나오고 time초 뒤의 크기 비율. LAUNCH_TIME 동안 커진 뒤 1이다."""
    return LAUNCH_SCALE + (1 - LAUNCH_SCALE) * min(1, time / LAUNCH_TIME)


class LordWave:
    """검귀가 휘둘러 날리는 가로로 긴 검풍 띠. 'low'는 바닥을 스치고, 'high'는 슬라이딩한 머리 위를 지나간다."""

    def __init__(self, x, kind, player):
        self.x = x
        self.player = player
        self.time = 0
        self.w, self.bottom, self.top = config.LORD_WAVE_LOW if kind == 'low' else config.LORD_WAVE_HIGH
        self.strip = Strip('assets/monster/lord_slash.png', LORD_SLASH_W)

    def update(self, dt):
        self.time += dt
        self.x -= config.LORD_WAVE_SPEED * dt
        if self.x < self.player.camera.x - self.w:
            game_world.remove_object(self)

    def draw(self, camera):
        y = config.GROUND_TOP + (self.bottom + self.top) / 2
        self.strip.scale = LORD_SLASH_SCALE * launch_scale(self.time)
        self.strip.draw(int(self.time * WAVE_FPS) % self.strip.count, self.x - camera.x, y - camera.y)

    def get_bb(self):
        return self.x - self.w / 2, config.GROUND_TOP + self.bottom, self.x + self.w / 2, config.GROUND_TOP + self.top

    def handle_collision(self, group, other):
        pass


class SwordLord:
    """스테이지 1 매복의 우두머리. 부하들이 모두 쓰러지면 오른쪽에서 뛰어들어 분노한 뒤, 화면 오른쪽에서 뒤로 뛰어 물러나며
    점프나 슬라이딩으로 피할 참격을 날린다. 몇 번 휘두르면 기를 모으고(그동안 잡몹 검사가 나온다) 필살 참격을 날리는데,
    맞받아치기(Clash)에서 이겨 되받은 참격에 LORD_HP번 맞으면 쓰러진다."""
    NAME = '검귀'

    def __init__(self, start_x, player):
        self.player = player
        self.start_x = start_x
        self.state = 'wait'
        self.time = 0
        # 상태와 관계없이 흐르는 시간. 서 있는 그림을 되풀이하는 데 쓴다.
        self.idle_time = 0
        self.screen_x = LORD_START_SCREEN_X
        # 쓰러지면 화면을 따라오지 않고 그 자리에 남는다.
        self.world_x = None
        self.y = config.GROUND_TOP
        self.jump_y = 0
        self.hits = 0
        self.attack = 'low'
        self.slashes = 0
        self.footmen = []
        self.sprites = {name: Strip(f'assets/monster/lord_{name}.png', LORD_FRAME_W) for name in LORD_SHEETS}
        self.face = FaceCloseup(FACE_IMAGE, range(len(FACE_TIMES)), FACE_TIMES, FACE_BEATS, flash_time=FACE_STARTS[4])
        player.lord = self

    @property
    def x(self):
        if self.world_x is not None:
            return self.world_x
        return self.player.camera.base_x + self.screen_x

    def enter(self, state):
        self.state = state
        self.time = 0

    def update(self, dt):
        before = self.time
        self.time += dt
        self.idle_time += dt
        player = self.player
        camera = player.camera
        for footman in self.footmen[:]:
            if footman.dead or footman.get_bb()[2] < camera.x:
                self.footmen.remove(footman)
                game_world.remove_object(footman)
        if self.state == 'wait':
            if camera.base_x >= self.start_x and player.state is player.run_state:
                player.enter_midboss_intro()
                self.enter('enter')
        elif self.state == 'enter':
            t = min(1, self.time / config.LORD_ENTER_TIME)
            self.screen_x = LORD_START_SCREEN_X + (config.LORD_SCREEN_X - LORD_START_SCREEN_X) * t
            self.jump_y = 4 * config.LORD_ENTER_HEIGHT * t * (1 - t)
            if t >= 1:
                camera.shake(*LORD_LAND_SHAKE)
                sound.play('lord_intro')
                game_world.add_object(Effect('heavy-landing', self.x, self.y), game_world.LAYER_EFFECT)
                self.enter('glare')
        elif self.state == 'glare':
            if self.time >= config.LORD_GLARE_TIME:
                self.enter('face')
        elif self.state == 'face':
            if before < FACE_STARTS[5] <= self.time:
                camera.shake(*FACE_FURY_SHAKE)
            if self.face.done(self.time):
                camera.shake(*ROAR_SHAKE)
                sound.play('rage')
                self.enter('intro')
        elif self.state == 'intro':
            if self.time >= config.LORD_ROAR_TIME:
                player.midboss_intro = False
                self.start_slashes()
        elif self.state == 'ready':
            # 공격 사이에 한 번 뒤로 뛰고, 땅을 디딘 선 자세에서 다음 공격을 시작한다.
            if self.time >= HOP_TIME:
                if self.slashes > 0:
                    self.attack = random.choice(('low', 'high'))
                    self.enter('windup')
                else:
                    self.enter('charge')
        elif self.state == 'windup':
            if self.time >= config.LORD_WINDUP_TIME:
                self.slash()
                self.enter('strike')
        elif self.state == 'strike':
            if self.time >= config.LORD_STRIKE_TIME:
                self.enter('recover')
        elif self.state == 'recover':
            if self.time >= config.LORD_RECOVER_TIME:
                self.slashes -= 1
                self.enter('ready')
        elif self.state == 'charge':
            for spawn_time in config.LORD_FOOTMAN_TIMES:
                if before < spawn_time <= self.time:
                    self.spawn_footman()
            # 맞받아치기는 그 자리에 서서 힘을 모으므로, 일섬으로 돌진하거나 맞아 휘청이는 중에는 기다렸다가 날린다.
            if self.time >= config.LORD_CHARGE_TIME and player.state in (player.run_state, player.jump_state, player.slide_state,
                                                                          player.slash_state):
                self.unleash()
        elif self.state == 'rise':
            if self.time >= LORD_RISE_TIME:
                self.start_slashes()
        elif self.state == 'hit':
            if self.time >= config.LORD_HIT_TIME:
                self.start_slashes()
        elif self.state == 'death':
            if self.x < camera.x - LORD_FRAME_W * config.SPRITE_SCALE:
                game_world.remove_object(self)

    def start_slashes(self):
        self.slashes = random.randint(*config.LORD_SLASH_COUNT)
        self.enter('ready')

    def hop(self):
        """뒤로 뛰기를 시작하고 self.time초 뒤의 (프레임, 쉬는 자리에서 오른쪽으로 벗어난 거리, 띄운 높이)."""
        run_speed = self.player.run_speed()
        air_speed = run_speed * HOP_GROUND_TIME / (HOP_TIME - HOP_GROUND_TIME)
        t = self.time % HOP_TIME
        lift = 0
        if HOP_AIR_START <= t < HOP_TIME - HOP_GROUND_TIME + HOP_AIR_START:
            u = (t - HOP_AIR_START) / (HOP_TIME - HOP_GROUND_TIME)
            lift = 4 * HOP_HEIGHT * u * (1 - u)
        dx = 0
        for frame, duration, air in HOP_STEPS:
            step = min(t, duration)
            dx += (air_speed if air else -run_speed) * step
            if t < duration:
                return frame, dx, lift
            t -= duration
        return HOP_STEPS[-1][0], dx, lift

    def slash(self):
        sound.play('heavy_swing', self.screen_x)
        wave = LordWave(self.x - config.LORD_WAVE_START, self.attack, self.player)
        game_world.add_object(wave, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:bullet', None, wave)

    def spawn_footman(self):
        footman = Footman(self.player.camera.base_x + config.SCREEN_W + FOOTMAN_MARGIN, config.GROUND_TOP, self.player)
        self.footmen.append(footman)
        game_world.add_object(footman, game_world.LAYER_MONSTER)
        game_world.add_collision_pair('player:monster', None, footman)
        game_world.add_collision_pair('sword:monster', None, footman)
        game_world.add_collision_pair('shard:monster', None, footman)

    def unleash(self):
        """필살 참격을 날린다. 아직 남은 잡몹과 참격은 필살 참격에 휩쓸려 사라진다."""
        for footman in self.footmen:
            footman.dead = True
            footman.die()
        self.footmen.clear()
        for obj in game_world.layers[game_world.LAYER_EFFECT][:]:
            if isinstance(obj, LordWave):
                game_world.remove_object(obj)
        self.enter('special')
        sound.play('heavy_swing', self.screen_x)
        sound.play('bullet_time')
        game_world.add_object(Clash(self, self.player), game_world.LAYER_WARNING)

    def on_clash_hit(self):
        self.hits += 1
        game_world.add_object(Effect('blood-spray', self.x, self.y + config.SWORDSMAN_H / 2, scale=3), game_world.LAYER_EFFECT)
        if self.hits < config.LORD_HP:
            sound.play('boss_hit', self.screen_x)
            self.enter('hit')
            return
        sound.play('kill_perfect', self.screen_x)
        self.world_x = self.x
        self.enter('death')
        self.player.lord = None
        self.player.gain_gold(config.LORD_GOLD, self.x, self.y + config.SWORDSMAN_H)

    def on_clash_lost(self):
        self.enter('rise')

    def timed(self, name, duration):
        count = self.sprites[name].count
        return name, min(int(self.time / duration * count), count - 1)

    def pose(self):
        """지금 그릴 (시트 이름, 프레임)."""
        state = self.state
        if state in ('windup', 'strike', 'recover'):
            duration = {'windup': config.LORD_WINDUP_TIME, 'strike': config.LORD_STRIKE_TIME, 'recover': config.LORD_RECOVER_TIME}[state]
            return self.timed(f'{self.attack}_{state}', duration)
        if state == 'charge':
            if self.time < LORD_CHARGE_IN_TIME:
                return self.timed('charge', LORD_CHARGE_IN_TIME)
            return 'charge_hold', int((self.time - LORD_CHARGE_IN_TIME) * LORD_HOLD_FPS) % self.sprites['charge_hold'].count
        if state == 'special':
            if self.time < LORD_SPECIAL_SWING:
                return self.timed('special', LORD_SPECIAL_SWING)
            hold = self.sprites['special_hold'].count
            return 'special_hold', min(int((self.time - LORD_SPECIAL_SWING) * LORD_HOLD_FPS), hold - 1)
        if state == 'rise':
            return self.timed('special_recover', LORD_RISE_TIME)
        if state == 'hit':
            return self.timed('hit', config.LORD_HIT_TIME)
        if state == 'death':
            return 'death', min(int(self.time * config.LORD_DEATH_FPS), self.sprites['death'].count - 1)
        if state == 'intro':
            return self.timed('rage', config.LORD_ROAR_TIME)
        return 'idle', int(self.idle_time * LORD_IDLE_FPS) % self.sprites['idle'].count

    def draw(self, camera):
        scale = config.SPRITE_SCALE
        x = self.x - LORD_BODY_X * scale - camera.x
        y = self.y + (LORD_FRAME_W / 2 - LORD_FOOT_PAD) * scale + self.jump_y - camera.y
        if self.state == 'ready':
            frame, dx, lift = self.hop()
            self.sprites['hop'].draw(frame, x + dx, y + lift)
            return
        name, frame = self.pose()
        if name == 'charge_hold':
            x += random.randint(-LORD_TREMBLE, LORD_TREMBLE)
            self.sprites['aura'].draw(frame, x, y)
        self.sprites[name].draw(frame, x, y)
        if self.state == 'intro' and self.time < ROAR_FLASH_TIME:
            draw_overlay('assets/ui/warning.png', ROAR_FLASH * (1 - self.time / ROAR_FLASH_TIME))
        if self.state == 'face':
            self.face.draw(self.time)


class Clash:
    """검귀의 필살 참격 맞받아치기. 날아오는 순간부터 시간이 느려지고 플레이어는 그 자리에서 힘을 모은다.
    옆의 게이지 커서가 초록 칸에 있을 때 SPACE를 세 번 누를 기회가 있다. 세 번 다 맞추면 더 큰 참격이 나가 필살 참격을 상쇄하고
    검귀를 베고('counter'), CLASH_BLOCK_HITS번 맞추면 두 참격이 맞부딪혀 함께 사라지며('block'), 그보다 적으면 작은 참격이 밀려
    플레이어가 맞는다('lost'). 시간은 모두 실제 시간으로 잰다."""

    def __init__(self, lord, player):
        self.lord = lord
        self.player = player
        self.phase = 'lead'
        self.clock = 0
        self.time = 0
        self.round = 0
        self.results = []
        self.zone = 0
        self.cursor = 0
        self.outcome = None
        # 두 참격의 가운데 x. 사라졌거나 아직 나가지 않았으면 None이다.
        self.lord_x = lord.x - SPECIAL_START
        self.player_x = None
        nominal = config.CLASH_LEAD_TIME + sum(config.CLASH_SWEEP_TIMES) + len(config.CLASH_SWEEP_TIMES) * config.CLASH_BEAT_TIME
        self.lord_speed = (self.lord_x - (player.x + config.CLASH_STOP_GAP + SPECIAL_FRONT)) / nominal
        self.lord_strip = Strip('assets/monster/lord_special_slash.png', SPECIAL_SLASH_W)
        self.player_strip = None
        # 플레이어 참격 그림 가운데에서 앞 끝까지의 거리(화면 px)와 참격이 나간 시각
        self.player_front = 0
        self.release_time = 0
        self.popup = None
        self.banner = None
        # 2단으로 막을 때 두 참격의 앞 끝이 맞닿은 x와 튀는 불티([x, y, vx, vy, 남은 시간, 색])
        self.meet_x = 0
        self.sparks = []
        self.spark_debt = 0
        player.start_gather(self)
        player.camera.shake(*CLASH_START_SHAKE)

    def update(self, dt):
        # 느려진 시간과 관계없이 tick이 실제 시간으로 움직인다.
        pass

    def tick(self, real_dt):
        """실제 시간으로 맞받아치기를 진행하고 이번 프레임의 시간 배율을 돌려준다."""
        self.clock += real_dt
        self.time += real_dt
        self.update_sparks(real_dt)
        if self.phase == 'recover':
            t = self.clock / config.CLASH_RECOVER_TIME
            if t >= 1:
                self.player.clash = None
                game_world.remove_object(self)
                return 1
            return config.CLASH_SCALE + (1 - config.CLASH_SCALE) * t * t
        if self.phase == 'lead':
            if self.clock >= config.CLASH_LEAD_TIME:
                self.start_round()
        elif self.phase == 'round':
            self.cursor = self.clock / config.CLASH_SWEEP_TIMES[self.round]
            if self.cursor >= 1:
                self.cursor = 1
                self.judge(False)
        elif self.phase == 'beat':
            if self.clock >= config.CLASH_BEAT_TIME:
                self.round += 1
                if self.round < len(config.CLASH_SWEEP_TIMES):
                    self.start_round()
                else:
                    self.release()
        elif self.phase == 'release':
            self.player_x += config.CLASH_PLAYER_WAVE_SPEED * real_dt
            if self.player_x + self.player_front >= self.lord_x - SPECIAL_FRONT:
                self.impact()
        elif self.phase == 'follow':
            self.follow(real_dt)
        elif self.phase == 'grind':
            self.grind(real_dt)
        elif self.phase == 'vanish':
            if self.clock >= config.CLASH_VANISH_TIME:
                self.lord_x = None
                self.player_x = None
                self.lord.on_clash_lost()
                self.start_recover()
        if self.phase in ('lead', 'round', 'beat', 'release'):
            self.lord_x -= self.lord_speed * real_dt
        # 플레이어와 검귀의 동작은 느려지지 않게 남은 만큼 더 흘려 준다.
        extra = real_dt * (1 - config.CLASH_SCALE)
        self.player.animation_time += extra
        self.lord.time += extra
        return config.CLASH_SCALE

    def start_round(self):
        self.phase = 'round'
        self.clock = 0
        self.cursor = 0
        low, high = config.CLASH_ZONE_RANGE
        self.zone = random.uniform(low, high - config.CLASH_ZONES[self.round])

    def press(self):
        if self.phase == 'round':
            self.judge(self.zone <= self.cursor <= self.zone + config.CLASH_ZONES[self.round])

    def judge(self, ok):
        self.results.append(ok)
        self.phase = 'beat'
        self.clock = 0
        if ok:
            self.player.camera.shake(*config.CLASH_SHAKES[self.round])
            self.popup = (f'{self.round + 1}단!', GOLD_COLOR)
            sound.play(f'clash_hit_{self.round + 1}')
        else:
            self.popup = ('MISS', MISS_COLOR)
            sound.play('miss')

    def release(self):
        self.phase = 'release'
        self.clock = 0
        hits = sum(self.results)
        if hits == len(self.results):
            self.outcome = 'counter'
        elif hits >= config.CLASH_BLOCK_HITS:
            self.outcome = 'block'
        else:
            self.outcome = 'lost'
        scale = PLAYER_SLASH_SCALES[self.outcome]
        self.player_strip = Strip('assets/monster/player_slash.png', PLAYER_SLASH_W, scale)
        self.player_front = PLAYER_SLASH_FRONT * scale
        # 꼬리를 플레이어 뒤로 끌며 칼끝에서 뿜어져 나간다.
        self.player_x = self.player.x
        self.release_time = self.time
        self.player.release_gather()
        self.player.camera.shake(*CLASH_RELEASE_SHAKE)
        sound.play(PLAYER_SLASH_SOUNDS[self.outcome])

    def impact(self):
        self.phase = 'follow'
        self.clock = 0
        self.player.camera.shake(*config.CLASH_IMPACT_SHAKE)
        sound.play('clash_hit_4' if self.outcome == 'counter' else 'duel_clash')
        if self.outcome == 'counter':
            self.lord_x = None
            self.banner = ('참격 상쇄!', GOLD_COLOR)
        elif self.outcome == 'block':
            # 두 참격이 맞닿은 자리에서 밀어붙이며 불티를 튀기다(grind) 함께 사라진다(vanish).
            # 검귀는 칼을 거두고 다시 참격부터 시작한다.
            self.phase = 'grind'
            self.meet_x = (self.player_x + self.player_front + self.lord_x - SPECIAL_FRONT) / 2
        else:
            self.player_x = None
            self.banner = ('밀렸다!', FAIL_COLOR)

    def follow(self, real_dt):
        if self.outcome == 'counter':
            self.player_x += config.CLASH_WIN_SPEED * real_dt
            if self.player_x + self.player_front >= self.lord.x:
                self.player_x = None
                self.lord.on_clash_hit()
                if self.lord.state == 'death':
                    self.banner = ('검귀 격파!', GOLD_COLOR)
                self.start_recover()
            return
        self.lord_x -= config.CLASH_WIN_SPEED * real_dt
        if self.lord_x - SPECIAL_FRONT <= self.player.x:
            self.lord_x = None
            self.lord.on_clash_lost()
            self.start_recover()
            self.player.take_damage()

    def grind(self, real_dt):
        """맞닿은 자리에서 두 참격이 서로 밀어붙이며 함께 떨리고 불티가 튄다."""
        shake = GRIND_JITTER * math.sin(self.time * GRIND_JITTER_HZ * 2 * math.pi)
        self.player_x = self.meet_x + GRIND_OVERLAP / 2 - self.player_front + shake
        self.lord_x = self.meet_x - GRIND_OVERLAP / 2 + SPECIAL_FRONT + shake
        self.player.camera.shake(real_dt * 2, GRIND_RUMBLE)
        self.spark_debt += SPARK_RATE * real_dt
        while self.spark_debt >= 1:
            self.spark_debt -= 1
            self.add_spark(1)
        if self.clock >= config.CLASH_GRIND_TIME:
            self.phase = 'vanish'
            self.clock = 0
            self.banner = ('막아 냈다!', TEXT_COLOR)
            self.player.camera.shake(*config.CLASH_VANISH_SHAKE)
            sound.play('magic_burst')
            for _ in range(SPARK_BURST):
                self.add_spark(1.5)

    def add_spark(self, power):
        side = random.choice((-1, 1))
        speed = random.uniform(*SPARK_SPEED) * power
        angle = random.uniform(-SPARK_SPREAD, SPARK_SPREAD)
        life = random.uniform(*SPARK_LIFE)
        y = config.GROUND_TOP + random.uniform(*SPARK_HEIGHT)
        self.sparks.append([self.meet_x, y, side * speed * math.cos(angle), speed * math.sin(angle), life,
                            random.choice(SPARK_COLORS[side])])

    def update_sparks(self, real_dt):
        for spark in self.sparks:
            spark[0] += spark[2] * real_dt
            spark[1] += spark[3] * real_dt
            spark[3] -= SPARK_GRAVITY * real_dt
            spark[4] -= real_dt
        self.sparks = [spark for spark in self.sparks if spark[4] > 0]

    def start_recover(self):
        self.phase = 'recover'
        self.clock = 0
        self.player.end_gather()

    def draw(self, camera):
        dim = config.CLASH_DIM_OPACITY
        if self.phase == 'recover':
            dim *= max(0, 1 - self.clock / config.CLASH_RECOVER_TIME)
        draw_overlay('assets/ui/black.png', dim)
        # 어두워진 화면 위에 두 사람과 참격만 밝게 보이도록 다시 그린다.
        self.lord.draw(camera)
        self.player.draw(camera)
        frame = int(self.time * WAVE_FPS)
        # 2단으로 막아 사라지는 동안 두 참격이 커지며 흐려진다.
        fade, grow = 1, 1
        if self.phase == 'vanish':
            t = min(1, self.clock / config.CLASH_VANISH_TIME)
            fade, grow = 1 - t, 1 + VANISH_GROW * t
        if self.lord_x is not None:
            self.lord_strip.scale = config.SPRITE_SCALE * launch_scale(self.time) * grow
            self.lord_strip.draw(frame % self.lord_strip.count, self.lord_x - camera.x, config.GROUND_TOP + SPECIAL_Y - camera.y, fade)
        if self.player_x is not None:
            # 플레이어 참격은 가슴 높이로 나간다.
            self.player_strip.scale = PLAYER_SLASH_SCALES[self.outcome] * launch_scale(self.time - self.release_time) * grow
            y = self.player.y + config.PLAYER_H / 2
            self.player_strip.draw(frame % self.player_strip.count, self.player_x - camera.x, y - camera.y, fade)
        for x, y, _, _, _, color in self.sparks:
            # 불티도 그림 2px 칸에 맞춰 찍는다.
            left = int((x - camera.x) / 2) * 2 - SPARK_SIZE / 2
            bottom = int((y - camera.y) / 2) * 2 - SPARK_SIZE / 2
            draw_rectangle(left, bottom, left + SPARK_SIZE, bottom + SPARK_SIZE, *color, 255, True)
        if self.phase in ('lead', 'round', 'beat'):
            self.draw_gauge(camera)
            x = config.SCREEN_W / 2
            draw_text(BOSS_INTRO_SIZE, x, config.SCREEN_H * 0.8, '필살 참격!', BOSS_INTRO_COLOR, align=0.5)
            draw_text(BOSS_NAME_SIZE, x, config.SCREEN_H * 0.73, '초록 칸에서 SPACE! 두 번 맞추면 막고, 세 번 다 맞추면 되받아친다', align=0.5)
        if self.banner:
            text, color = self.banner
            draw_text(BOSS_INTRO_SIZE, config.SCREEN_W / 2, config.SCREEN_H * 0.78, text, color, align=0.5)

    def draw_gauge(self, camera):
        x = self.player.x + GAUGE_X - camera.x
        left, right = x - GAUGE_W / 2, x + GAUGE_W / 2
        bottom = self.player.y + GAUGE_Y - camera.y
        top = bottom + GAUGE_H
        draw_rectangle(left, bottom, right, top, *BOSS_BAR_BG, 255, True)
        if self.phase != 'lead':
            zone_bottom = bottom + GAUGE_H * self.zone
            zone_top = zone_bottom + GAUGE_H * config.CLASH_ZONES[self.round]
            draw_rectangle(left, zone_bottom, right, zone_top, *GAUGE_READY_COLOR, 255, True)
            cursor_y = bottom + GAUGE_H * self.cursor
            draw_rectangle(left - GAUGE_CURSOR_OVER, cursor_y - GAUGE_CURSOR_H / 2, right + GAUGE_CURSOR_OVER, cursor_y + GAUGE_CURSOR_H / 2,
                           *TEXT_COLOR, 255, True)
        draw_rectangle(left, bottom, right, top, *BUTTON_BORDER, 255, False)
        # 아래에 세 번의 결과를 칸으로 보여 준다.
        count = len(config.CLASH_SWEEP_TIMES)
        for i in range(count):
            pip_left = x - (count * PIP_SIZE + (count - 1) * PIP_GAP) / 2 + i * (PIP_SIZE + PIP_GAP)
            pip_top = bottom - PIP_GAP
            fill = BOSS_BAR_BG
            if i < len(self.results):
                fill = GOLD_COLOR if self.results[i] else FAIL_COLOR
            draw_rectangle(pip_left, pip_top - PIP_SIZE, pip_left + PIP_SIZE, pip_top, *fill, 255, True)
            draw_rectangle(pip_left, pip_top - PIP_SIZE, pip_left + PIP_SIZE, pip_top, *BUTTON_BORDER, 255, False)
        if self.popup and self.phase == 'beat':
            text, color = self.popup
            draw_text(POPUP_SIZE, x + GAUGE_W, top + POPUP_SIZE, text, color, align=0.5)

