"""스테이지 3 · 폭주하는 심연의 기믹.

심연 폭주(Rampage): 달리는 동안 적을 처치하면 폭주 게이지가 차고, 다 차면 잠깐 빨라지며 장애물과 적, 탄을 부수고 지나간다.
폭주하는 동안 등 뒤에서 진홍 불길이 솟고 몸을 진홍 테두리가 감싸며 눈에서 빛이 흐른다(tools/make_skill_fx_art.py).
심연의 눈 추격전(AbyssChase): 달리기 절반 지점에서 화면 왼쪽의 어둠이 깨어나 쫓아온다. 촉수 물결과 바닥 촉수를 피하다가,
앞질러 와 다가오는 거대한 눈을 물리기 전에 베거나 일섬으로 꿰뚫는다. 세 번 맞히면 어둠이 물러난다.
"""
import math
import random

from pico2d import draw_rectangle

import config
import game_world
import sound
from memories import ShadowHands, draw_sheet
from monster import Monster
from sprite import Effect, Strip, get_image, load_fx_sheet
from ui import draw_overlay, draw_text

# 폭주 중에 부딪히면 부수는 것들. 공격 판정(player:strike)은 무적이라 그냥 지나간다.
SMASH_GROUPS = ('player:obstacle', 'player:monster', 'player:bullet')
# 등 뒤에서 솟는 불길(PixelLab aura_flames). 스테이지 3 그림과 같은 밀도라 늘리지 않고 그린다. 뒤의 몸이 비치도록 조금 옅게 그린다.
FLAMES_FX = 'rampage-flames'
FLAMES_OPACITY = 0.85
# 몸 테두리가 숨 쉬듯 짙어졌다 옅어지는 범위와 빠르기
AURA_OPACITY = (0.55, 1.0)
AURA_PULSE_SPEED = 7
# 폭주가 시작되면 불길과 테두리가 이 시간(초) 동안 짙어진다.
RAGE_FADE_IN = 0.3
GAUGE_X = 20
GAUGE_Y = 62
GAUGE_W = 180
GAUGE_H = 10
GAUGE_TEXT_SIZE = 18
GAUGE_BG = (40, 28, 36)
GAUGE_FILL = (255, 140, 40)
GAUGE_ACTIVE = (255, 214, 90)
GAUGE_BORDER = (150, 110, 90)
BANNER_SIZE = 44
BANNER_Y = 470
BANNER_COLOR = (255, 196, 90)

WALL_FRAME_W = 360
WALL_FPS = 6
# 어둠 그림의 오른쪽 가장자리가 프레임 왼쪽에서 이만큼(px) 들어와 있다.
WALL_EDGE_IN_IMAGE = 281
WAVE_FRAME_W = 160
WAVE_FPS = 14
WAVE_SCALE = 1.5
EYE_FX = 'abyss-eye'
# abyss-eye 시트에서 눈동자 가운데가 기준점보다 이만큼(그림 px) 위에 있다.
EYE_CENTER = 62
EYE_WALL_SCALE = 2.6
CHASE_NAME_SIZE = 22
CHASE_BAR_W = 300
CHASE_BAR_H = 10
CHASE_BAR_Y = config.SCREEN_H - 112
CHASE_HINT_SIZE = 20
CHASE_TEXT_COLOR = (255, 218, 212)
CHASE_BAR_FILL = (212, 40, 52)
CHASE_BAR_BG = (38, 12, 16)
CHASE_WARN_COLOR = (255, 200, 96)


def draw_raging(art, name, time, x, y, flip, duration=None, opacity=1, fx_time=0, rage=1):
    """심연 폭주하는 모습을 발이 (x, y)에 닿게 그린다. 등 뒤의 불길, 몸을 감싸는 진홍 테두리, 몸, 눈에서 흐르는 빛 순서다.
    time과 duration은 art.draw와 같고, fx_time은 불길이 일렁이는 시각, rage(0~1)는 불길과 테두리의 짙기다."""
    image, data = load_fx_sheet(FLAMES_FX)
    frames = data['frames']
    r = frames[int(fx_time * 1000 / frames[0]['duration']) % len(frames)]['frame']
    px, py = data['meta']['pixelfx']['pivot']
    bottom = image.h - r['y'] - r['h']
    center_y = y + py - r['h'] / 2
    image.opacify(FLAMES_OPACITY * rage)
    if flip:
        image.clip_composite_draw(r['x'], bottom, r['w'], r['h'], 0, 'h', x - r['w'] / 2 + px, center_y, r['w'], r['h'])
    else:
        image.clip_draw(r['x'], bottom, r['w'], r['h'], x + r['w'] / 2 - px, center_y, r['w'], r['h'])
    image.opacify(1)
    low, high = AURA_OPACITY
    pulse = low + (high - low) * (0.5 + 0.5 * math.sin(fx_time * AURA_PULSE_SPEED))
    art.draw_rage('aura', name, time, x, y, pulse * rage * opacity, flip, duration)
    art.draw(name, time, x, y, opacity, flip, duration)
    art.draw_rage('eyes', name, time, x, y, opacity, flip, duration)


class Rampage:
    """스테이지 3 달리기 구간의 심연 폭주. 처치할 때마다 게이지가 차고(일섬이나 게이지 처치는 두 칸), 다 차면 RAMPAGE_TIME 동안
    빨라지며 부딪힌 장애물과 적, 탄을 부수고 지나간다. 그동안 다치지 않지만 낭떠러지에 떨어지면 그대로 죽는다."""

    def __init__(self, player):
        self.player = player
        self.gauge = 0
        self.timer = 0
        self.time = 0

    def available(self):
        in_route = self.player.route is not None and self.player.route.indoors()
        return self.player.stage == config.RAMPAGE_STAGE and self.player.boss is None and not in_route

    def active(self):
        return self.timer > 0

    def on_kill(self, strong):
        if self.active() or not self.available():
            return
        self.gauge = min(config.RAMPAGE_GOAL, self.gauge + (2 if strong else 1))
        if self.gauge >= config.RAMPAGE_GOAL:
            self.start()

    def start(self):
        player = self.player
        self.gauge = 0
        self.timer = config.RAMPAGE_TIME
        self.time = 0
        player.camera.shake(*config.RAMPAGE_START_SHAKE)
        sound.play('rage')

    def rage(self):
        """불길과 테두리의 짙기(0~1). 폭주가 시작되면 RAGE_FADE_IN 동안 짙어진다."""
        return min(1, self.time / RAGE_FADE_IN)

    def end(self):
        self.timer = 0
        # 부수던 장애물 속에서 끝나도 바로 맞지 않게 잠깐 무적을 남긴다.
        self.player.invincible_timer = max(self.player.invincible_timer, config.RAMPAGE_END_INVINCIBLE)

    def update(self, dt):
        self.time += dt
        if self.active():
            self.timer -= dt
            if self.timer <= 0 or not self.available():
                self.end()

    def smash(self, group, other):
        """폭주 중에 부딪힌 것을 부순다. 적은 일섬에 베인 것처럼 처치하고, 장애물과 탄은 터뜨려 없앤다. 공격 판정은 그냥 지나간다."""
        if group == 'player:monster':
            other.on_dash_hit()
        elif group in ('player:obstacle', 'player:bullet'):
            left, bottom, right, top = other.get_bb()
            game_world.remove_object(other)
            game_world.add_object(Effect('dirt-explosion', (left + right) / 2, bottom), game_world.LAYER_EFFECT)
            self.player.camera.shake(*config.RAMPAGE_SMASH_SHAKE)
            sound.play_at('rock_fall', (left + right) / 2, self.player.camera)

    def draw(self, camera):
        if not self.available():
            return
        if self.active():
            pulse = 0.5 + 0.5 * math.sin(self.time * config.RAMPAGE_PULSE_SPEED)
            draw_overlay('assets/ui/rampage_vignette.png', config.RAMPAGE_VIGNETTE * (0.6 + 0.4 * pulse))
            if self.time < config.RAMPAGE_BANNER_TIME:
                draw_text(BANNER_SIZE, config.SCREEN_W / 2, BANNER_Y, '심연 폭주!', BANNER_COLOR, align=0.5)
            ratio = self.timer / config.RAMPAGE_TIME
            fill = GAUGE_ACTIVE
        else:
            ratio = self.gauge / config.RAMPAGE_GOAL
            fill = GAUGE_FILL
        draw_text(GAUGE_TEXT_SIZE, GAUGE_X, GAUGE_Y + GAUGE_H + 12, '폭주', fill)
        left = GAUGE_X + 48
        draw_rectangle(left, GAUGE_Y + 6, left + GAUGE_W, GAUGE_Y + 6 + GAUGE_H, *GAUGE_BG, 255, True)
        draw_rectangle(left, GAUGE_Y + 6, left + GAUGE_W * ratio, GAUGE_Y + 6 + GAUGE_H, *fill, 255, True)
        draw_rectangle(left, GAUGE_Y + 6, left + GAUGE_W, GAUGE_Y + 6 + GAUGE_H, *GAUGE_BORDER, 255, False)


class AbyssWave:
    """심연의 어둠이 뒤에서 날리는 촉수 물결. 'low'는 바닥을 스쳐 점프로, 'high'는 머리 높이로 와 슬라이딩으로 피한다."""

    def __init__(self, x, kind, player):
        self.x = x
        self.player = player
        self.time = 0
        self.w, self.bottom, self.top = config.LORD_WAVE_LOW if kind == 'low' else config.LORD_WAVE_HIGH
        self.strip = Strip('assets/monster/abyss_wave.png', WAVE_FRAME_W, WAVE_SCALE)

    def update(self, dt):
        self.time += dt
        self.x += (self.player.run_speed() + config.ABYSS_WAVE_SPEED) * dt
        if self.x - self.w > self.player.camera.x + config.SCREEN_W:
            game_world.remove_object(self)

    def draw(self, camera):
        y = config.GROUND_TOP + (self.bottom + self.top) / 2
        self.strip.draw(int(self.time * WAVE_FPS) % self.strip.count, self.x - camera.x, y - camera.y)

    def get_bb(self):
        return self.x - self.w / 2, config.GROUND_TOP + self.bottom, self.x + self.w / 2, config.GROUND_TOP + self.top

    def handle_collision(self, group, other):
        pass


class AbyssTendrils(ShadowHands):
    """어둠이 플레이어 앞 바닥에서 솟게 하는 촉수. 다가가는 동안 솟아 있으므로 점프로 넘는다."""
    FX = 'abyss-tendrils'
    WARNING = config.ABYSS_TENDRIL_WARNING
    HIT = config.ABYSS_TENDRIL_HIT
    W = config.ABYSS_TENDRIL_W
    H = config.ABYSS_TENDRIL_H


class AbyssEye(Monster):
    """앞질러 와 다가오는 심연의 눈. 베기, 일섬, 각인 효과에 맞으면 처치되는 대신 추격전에 알린다."""
    KILL_SOUND = 'kill_spirit'
    GOLD = 0
    DASH_BONUS = 0
    AIRBORNE = True
    CONTACT_DAMAGE = False

    def __init__(self, chase, screen_x):
        player = chase.player
        super().__init__(player.camera.base_x + screen_x, config.GROUND_TOP + config.ABYSS_EYE_Y, player)
        self.chase = chase
        self.screen_x = screen_x
        self.time = 0

    def update(self, dt):
        self.time += dt
        self.x = self.player.camera.base_x + self.screen_x
        self.y = config.GROUND_TOP + config.ABYSS_EYE_Y + config.ABYSS_EYE_BOB * math.sin(self.time * config.ABYSS_EYE_BOB_SPEED)

    def kill(self, by_dash=False, bonus=0, perfect=False):
        if self.dead:
            return
        self.dead = True
        game_world.remove_object(self)
        self.chase.eye_hit(self, by_dash, perfect)

    def draw(self, camera):
        draw_sheet(EYE_FX, self.time, self.x - camera.x, self.y - EYE_CENTER * config.ABYSS_EYE_SCALE - camera.y, config.ABYSS_EYE_SCALE)

    def get_bb(self):
        r = config.ABYSS_EYE_R
        return self.x - r, self.y - r, self.x + r, self.y + r

    def dash_y(self):
        return self.y - config.PLAYER_H / 2


class AbyssChase:
    """스테이지 3 중반의 추격전. 카메라가 start_x에 닿으면 화면 왼쪽에서 어둠이 깨어나 쫓아온다.
    촉수 물결(낮게, 높게)과 바닥 촉수를 몇 번 날린 뒤, 눈이 앞질러 나타나 다가온다. 물리기 전에 맞히면 한 번 맞은 것이고,
    ABYSS_HITS번 맞으면 어둠이 물러난다. 쫓기는 동안은 평지만 이어지고 달린 시간을 세지 않는다."""
    NAME = '심연의 눈'

    def __init__(self, start_x, player):
        self.player = player
        self.start_x = start_x
        self.state = 'wait'
        self.time = 0
        self.clock = 0
        self.hits = 0
        self.advance = 0
        self.attacks_left = 0
        self.attack = 'low'
        self.eye = None
        self.wall = Strip('assets/monster/abyss_wall.png', WALL_FRAME_W, 1)
        player.abyss = self

    def enter(self, state):
        self.state = state
        self.time = 0

    def edge_x(self):
        """화면에서 어둠의 오른쪽 가장자리. 공격을 준비하는 동안 조금 더 밀고 들어온다."""
        lunge = config.ABYSS_WALL_LUNGE if self.state in ('wave', 'tendrils') else 0
        return config.ABYSS_WALL_EDGE * self.advance + lunge * min(1, self.time / config.ABYSS_WAVE_WINDUP)

    def update(self, dt):
        self.time += dt
        self.clock += dt
        player = self.player
        camera = player.camera
        if self.state == 'wait':
            if camera.base_x >= self.start_x:
                camera.shake(*config.ABYSS_RISE_SHAKE)
                sound.play('abyss_rise')
                self.enter('rise')
        elif self.state == 'rise':
            self.advance = min(1, self.time / config.ABYSS_RISE_TIME)
            if self.time >= config.ABYSS_INTRO_TIME:
                self.start_attacks()
        elif self.state == 'ready':
            if self.time >= config.ABYSS_GAP:
                if self.attacks_left > 0:
                    self.attacks_left -= 1
                    self.attack = random.choice(('low', 'high', 'tendrils'))
                    self.enter('tendrils' if self.attack == 'tendrils' else 'wave')
                    if self.attack == 'tendrils':
                        self.raise_tendrils()
                else:
                    self.show_eye()
        elif self.state == 'wave':
            if self.time >= config.ABYSS_WAVE_WINDUP:
                wave = AbyssWave(camera.x + config.ABYSS_WAVE_START_X, self.attack, player)
                game_world.add_object(wave, game_world.LAYER_EFFECT)
                game_world.add_collision_pair('player:strike', None, wave)
                sound.play('shockwave', config.ABYSS_WAVE_START_X)
                self.enter('ready')
        elif self.state == 'tendrils':
            if self.time >= config.ABYSS_TENDRIL_STATE_TIME:
                self.enter('ready')
        elif self.state == 'eye':
            self.eye.screen_x -= config.ABYSS_EYE_APPROACH * dt
            if self.eye.screen_x <= config.ABYSS_EYE_BITE_X:
                self.bite()
        elif self.state == 'retreat':
            self.advance = max(0, 1 - self.time / config.ABYSS_RETREAT_TIME)
            if self.time >= config.ABYSS_RETREAT_TIME + config.ABYSS_CLEAR_TEXT_TIME:
                player.abyss = None
                game_world.remove_object(self)

    def start_attacks(self):
        self.attacks_left = random.randint(*config.ABYSS_ATTACKS)
        self.enter('ready')

    def raise_tendrils(self):
        player = self.player
        x = player.x + player.run_speed() * config.ABYSS_TENDRIL_LEAD
        for i in range(config.ABYSS_TENDRIL_COUNT):
            game_world.add_object(AbyssTendrils(x + i * config.ABYSS_TENDRIL_GAP), game_world.LAYER_EFFECT)

    def eye_wall_pos(self):
        return self.edge_x() - config.ABYSS_EYE_WALL_IN, config.GROUND_TOP + config.ABYSS_EYE_WALL_Y

    def show_eye(self):
        # 어둠 속의 눈이 감기고 플레이어 앞에 나타난다.
        x, y = self.eye_wall_pos()
        camera = self.player.camera
        game_world.add_object(Effect('abyss-blink-out', camera.base_x + x, y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        self.eye = AbyssEye(self, config.ABYSS_EYE_SPAWN_X)
        game_world.add_object(self.eye, game_world.LAYER_MONSTER)
        for group in ('player:monster', 'sword:monster', 'shard:monster'):
            game_world.add_collision_pair(group, None, self.eye)
        game_world.add_object(Effect('abyss-blink-in', self.eye.x, self.eye.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED),
                              game_world.LAYER_EFFECT)
        sound.play_at('blink', self.eye.x, camera)
        self.enter('eye')

    def eye_hit(self, eye, by_dash, perfect):
        self.player.play_hit_feedback(eye, by_dash, perfect)
        self.hits += 1
        self.eye = None
        if self.hits >= config.ABYSS_HITS:
            self.defeat(eye)
        else:
            self.start_attacks()

    def bite(self):
        """맞히지 못한 눈이 플레이어를 물고 어둠으로 돌아간다."""
        eye = self.eye
        self.eye = None
        game_world.remove_object(eye)
        game_world.add_object(Effect('abyss-blink-out', eye.x, eye.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        self.player.take_damage()
        self.start_attacks()

    def defeat(self, eye):
        player = self.player
        player.camera.shake(*config.ABYSS_DEFEAT_SHAKE)
        sound.play('explosion')
        game_world.add_object(Effect('abyss-explosion', eye.x, eye.y), game_world.LAYER_EFFECT)
        player.gain_gold(config.ABYSS_GOLD, eye.x, eye.y)
        self.enter('retreat')

    def draw(self, camera):
        if self.state == 'wait':
            return
        edge = self.edge_x()
        frame = int(self.clock * WALL_FPS) % self.wall.count
        self.wall.draw(frame, edge - WALL_EDGE_IN_IMAGE + WALL_FRAME_W / 2, config.SCREEN_H / 2)
        if self.state not in ('eye', 'retreat'):
            x, y = self.eye_wall_pos()
            draw_sheet(EYE_FX, self.clock, x, y - EYE_CENTER * EYE_WALL_SCALE - camera.y, EYE_WALL_SCALE)
        if self.state == 'wave':
            # 물결이 지나갈 높이를 먼저 붉게 깔아 점프할지 슬라이딩할지 알린다.
            _, bottom, top = config.LORD_WAVE_LOW if self.attack == 'low' else config.LORD_WAVE_HIGH
            get_image('assets/ui/warning.png').draw_to_origin(edge, config.GROUND_TOP + bottom - camera.y, config.ABYSS_WARN_W, top - bottom)
        self.draw_ui()

    def draw_ui(self):
        center = config.SCREEN_W / 2
        draw_text(CHASE_NAME_SIZE, center, CHASE_BAR_Y + 24, self.NAME, CHASE_TEXT_COLOR, align=0.5)
        left = center - CHASE_BAR_W / 2
        ratio = 1 - self.hits / config.ABYSS_HITS
        draw_rectangle(left, CHASE_BAR_Y, left + CHASE_BAR_W, CHASE_BAR_Y + CHASE_BAR_H, *CHASE_BAR_BG, 255, True)
        draw_rectangle(left, CHASE_BAR_Y, left + CHASE_BAR_W * ratio, CHASE_BAR_Y + CHASE_BAR_H, *CHASE_BAR_FILL, 255, True)
        if self.state == 'rise':
            draw_text(BANNER_SIZE, center, BANNER_Y, '심연이 깨어났다!', CHASE_TEXT_COLOR, align=0.5)
            draw_text(CHASE_HINT_SIZE, center, BANNER_Y - 44, '물결은 점프·슬라이딩, 바닥 촉수는 점프로 피하고 다가오는 눈을 베어라',
                      CHASE_TEXT_COLOR, align=0.5)
        elif self.state == 'eye':
            draw_text(CHASE_HINT_SIZE, center, CHASE_BAR_Y - 30, '눈이 다가온다! 물리기 전에 베거나 일섬으로 꿰뚫어라', CHASE_WARN_COLOR, align=0.5)
        elif self.state == 'retreat':
            draw_text(BANNER_SIZE, center, BANNER_Y, '심연이 물러났다', CHASE_TEXT_COLOR, align=0.5)


ECLIPSE_FX = 'blood-eclipse'
ECLIPSE_SCALE = 2.8
ECLIPSE_SCREEN_X = config.SCREEN_W * 0.72
ECLIPSE_SCREEN_Y = config.SCREEN_H - 138
SIGIL_FX = 'blood-sigil'
SIGIL_CENTER = 52
ECLIPSE_BAR_FILL = (232, 64, 52)
ECLIPSE_BAR_GOLD = (255, 198, 92)


class BloodSigil(Monster):
    """혈월 강림 중 공중과 지상에 나타나는 붉은 혈인 구체.
    베거나 일섬으로 깨뜨리면 일섬이 1회 즉시 충전되고, 폭주 게이지가 오르며, 낙하 중인 붉은 운석을 모두 쳐낸다."""
    KILL_SOUND = 'kill_spirit'
    GOLD = 0
    DASH_BONUS = 0
    AIRBORNE = True
    CONTACT_DAMAGE = False

    def __init__(self, eclipse, x, height):
        super().__init__(x, config.GROUND_TOP + height, eclipse.player)
        self.eclipse = eclipse
        self.base_y = self.y
        self.time = random.uniform(0, 4)

    def update(self, dt):
        self.time += dt
        self.y = self.base_y + 10 * math.sin(self.time * 4.2)
        if self.x < self.player.camera.x - 100:
            self.dead = True
            game_world.remove_object(self)

    def kill(self, by_dash=False, bonus=0, perfect=False):
        if self.dead:
            return
        self.dead = True
        game_world.remove_object(self)
        self.eclipse.on_sigil_shattered(self, by_dash, perfect)

    def draw(self, camera):
        sx = self.x - camera.x
        sy = self.y - camera.y
        draw_sheet(SIGIL_FX, self.time, sx, sy - SIGIL_CENTER * config.ECLIPSE_SIGIL_SCALE, config.ECLIPSE_SIGIL_SCALE)

    def get_bb(self):
        r = config.ECLIPSE_SIGIL_R
        return self.x - r, self.y - r, self.x + r, self.y + r

    def dash_y(self):
        return self.y - config.PLAYER_H / 2


class EclipseMeteor:
    """혈월이 떨어뜨리는 붉은 운석. 비스듬한 경고선과 바닥 낙하 지점을 예고한 뒤 내리꽂힌다.
    혈인을 깨뜨리면 낙하 도중 산산조각 난다."""

    def __init__(self, target_x, player):
        self.x = target_x
        self.player = player
        self.time = 0
        self.state = 'warn'
        self.fx_spawned = False
        self.dead = False

    def vaporize(self):
        if self.dead:
            return
        self.dead = True
        game_world.remove_object(self)
        game_world.add_object(Effect('crit-hit', self.x, config.GROUND_TOP + 160, scale=2.5), game_world.LAYER_EFFECT)
        sound.play_at('magic_burst', self.x, self.player.camera)

    def update(self, dt):
        self.time += dt
        if self.state == 'warn':
            if not self.fx_spawned and self.time >= config.ECLIPSE_METEOR_WARNING - 0.55:
                self.fx_spawned = True
                game_world.add_object(Effect('crimson-meteor', self.x, config.GROUND_TOP, speed=1.35), game_world.LAYER_EFFECT)
            if self.time >= config.ECLIPSE_METEOR_WARNING:
                self.state = 'hit'
                self.time = 0
                self.player.camera.shake(0.22, 8)
                game_world.add_object(Effect('exec-ground-slam', self.x, config.GROUND_TOP, speed=1.5, scale=1.5), game_world.LAYER_EFFECT)
                game_world.add_collision_pair('player:strike', None, self)
        else:
            if self.time >= config.ECLIPSE_METEOR_HIT_TIME:
                self.dead = True
                game_world.remove_object(self)

    def draw(self, camera):
        if self.state != 'warn':
            return
        hw = config.ECLIPSE_METEOR_W / 2
        sx = self.x - camera.x
        bottom = config.GROUND_TOP - 8 - camera.y
        blink = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self.time * 24))
        warn = get_image('assets/ui/warning.png')
        warn.opacify(0.32 * blink)
        warn.draw_to_origin(sx - hw, config.GROUND_TOP - camera.y, config.ECLIPSE_METEOR_W, config.SCREEN_H - config.GROUND_TOP)
        warn.opacify(1)
        draw_rectangle(sx - hw, bottom, sx + hw, bottom + 10, 255, 86, 68, 255, True)

    def get_bb(self):
        if self.state != 'hit':
            return -1e9, -1e9, -1e9, -1e9
        hw = config.ECLIPSE_METEOR_W / 2
        return self.x - hw, config.GROUND_TOP, self.x + hw, config.GROUND_TOP + config.ECLIPSE_METEOR_H

    def handle_collision(self, group, other):
        pass


class EclipseGeyser:
    """혈월 강림 중 플레이어 앞 바닥이 갈라지며 솟아오르는 붉은 화염 균열."""

    def __init__(self, x, player):
        self.x = x
        self.player = player
        self.time = 0
        self.state = 'warn'
        self.fx_spawned = False
        self.dead = False

    def update(self, dt):
        self.time += dt
        if self.state == 'warn':
            if not self.fx_spawned and self.time >= config.ECLIPSE_GEYSER_WARNING - 0.52:
                self.fx_spawned = True
                game_world.add_object(Effect('abyss-flame-pillar', self.x, config.GROUND_TOP, speed=1.3), game_world.LAYER_EFFECT)
            if self.time >= config.ECLIPSE_GEYSER_WARNING:
                self.state = 'hit'
                self.time = 0
                self.player.camera.shake(0.16, 5)
                sound.play_at('fire_burst', self.x, self.player.camera, 0.7)
                game_world.add_collision_pair('player:strike', None, self)
        else:
            if self.time >= config.ECLIPSE_GEYSER_HIT_TIME:
                self.dead = True
                game_world.remove_object(self)

    def draw(self, camera):
        if self.state != 'warn':
            return
        hw = config.ECLIPSE_GEYSER_W / 2
        sx = self.x - camera.x
        bottom = config.GROUND_TOP - 8 - camera.y
        draw_rectangle(sx - hw, bottom, sx + hw, bottom + 8, 255, 110, 60, 255, True)

    def get_bb(self):
        if self.state != 'hit':
            return -1e9, -1e9, -1e9, -1e9
        hw = config.ECLIPSE_GEYSER_W / 2
        return self.x - hw, config.GROUND_TOP, self.x + hw, config.GROUND_TOP + config.ECLIPSE_GEYSER_H

    def handle_collision(self, group, other):
        pass


class BloodEclipse:
    """스테이지 3 후반 기믹(심연의 눈 추격전 이후). 하늘에 붉은 일식이 열리며 붉은 운석과 용암 균열이 쏟아진다.
    앞에 떠 있는 붉은 혈인 구체를 베거나 일섬으로 깨뜨리면 일섬이 즉시 돌아오고 낙하 중인 운석이 산산조각 난다.
    혈인을 ECLIPSE_GOAL개 깨뜨리거나 끝까지 버티면 혈월이 부서지며 심연 폭주가 즉시 발동한다."""
    NAME = '혈월 강림'

    def __init__(self, start_x, player):
        self.player = player
        self.start_x = start_x
        self.state = 'wait'
        self.time = 0
        self.clock = 0
        self.elapsed = 0
        self.shattered = 0
        self.shattered_all = False
        self.sigil_timer = 0.6
        self.meteor_timer = 1.2
        self.geyser_timer = 2.2
        self.last_height = -1
        self.meteors = []
        self.geysers = []
        self.sigils = []
        player.eclipse = self

    def enter(self, state):
        self.state = state
        self.time = 0

    def update(self, dt):
        self.time += dt
        self.clock += dt
        camera = self.player.camera
        self.meteors = [m for m in self.meteors if not m.dead]
        self.geysers = [g for g in self.geysers if not g.dead]
        self.sigils = [s for s in self.sigils if not s.dead]

        if self.state == 'wait':
            if camera.base_x >= self.start_x:
                camera.shake(0.6, 8)
                sound.play('abyss_rise')
                self.enter('rise')
        elif self.state == 'rise':
            if self.time >= config.ECLIPSE_RISE_TIME:
                self.enter('active')
        elif self.state == 'active':
            self.elapsed += dt
            self.sigil_timer -= dt
            self.meteor_timer -= dt
            self.geyser_timer -= dt
            if self.sigil_timer <= 0:
                self.spawn_sigil()
                self.sigil_timer = config.ECLIPSE_SIGIL_INTERVAL
            if self.meteor_timer <= 0:
                self.spawn_meteor()
                self.meteor_timer = config.ECLIPSE_METEOR_INTERVAL
            if self.geyser_timer <= 0:
                self.spawn_geyser()
                self.geyser_timer = config.ECLIPSE_GEYSER_INTERVAL
            if self.elapsed >= config.ECLIPSE_DURATION:
                self.finish(False)
        elif self.state == 'clear':
            if self.time >= config.ECLIPSE_CLEAR_TIME:
                self.player.eclipse = None
                game_world.remove_object(self)

    def spawn_sigil(self):
        choices = [i for i in range(len(config.ECLIPSE_SIGIL_HEIGHTS)) if i != self.last_height]
        idx = random.choice(choices)
        self.last_height = idx
        x = self.player.camera.base_x + config.SCREEN_W + 90
        sigil = BloodSigil(self, x, config.ECLIPSE_SIGIL_HEIGHTS[idx])
        self.sigils.append(sigil)
        game_world.add_object(sigil, game_world.LAYER_MONSTER)
        for group in ('player:monster', 'sword:monster', 'shard:monster'):
            game_world.add_collision_pair(group, None, sigil)
        game_world.add_object(Effect('abyss-blink-in', sigil.x, sigil.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED),
                              game_world.LAYER_EFFECT)

    def spawn_meteor(self):
        target_x = self.player.x + self.player.run_speed() * config.ECLIPSE_METEOR_LEAD
        meteor = EclipseMeteor(target_x, self.player)
        # 경고 시간이 소리의 '쾅'까지보다 조금 짧아 낼 수 있는 가장 이른 때인 지금 낸다.
        sound.play_at('meteor', target_x, self.player.camera, 0.8)
        self.meteors.append(meteor)
        game_world.add_object(meteor, game_world.LAYER_WARNING)

    def spawn_geyser(self):
        target_x = self.player.x + self.player.run_speed() * config.ECLIPSE_GEYSER_LEAD
        geyser = EclipseGeyser(target_x, self.player)
        self.geysers.append(geyser)
        game_world.add_object(geyser, game_world.LAYER_WARNING)

    def on_sigil_shattered(self, sigil, by_dash, perfect):
        player = self.player
        player.play_hit_feedback(sigil, by_dash, perfect)
        # 혈인을 부수면 일섬 충전이 1칸 돌아오고, 폭주 게이지가 차며, 떨어지던 운석을 쳐낸다.
        player.dash_charges = min(player.max_dash_charges(), player.dash_charges + 1)
        player.rampage.on_kill(True)
        for meteor in self.meteors[:]:
            meteor.vaporize()
        self.meteors.clear()
        self.shattered += 1
        if self.shattered >= config.ECLIPSE_GOAL:
            self.finish(True)

    def finish(self, shattered_all):
        self.shattered_all = shattered_all
        for obj in self.meteors + self.geysers + self.sigils:
            obj.dead = True
            game_world.remove_object(obj)
        self.meteors.clear()
        self.geysers.clear()
        self.sigils.clear()
        player = self.player
        camera = player.camera
        camera.shake(0.65, 14)
        sound.play('explosion')
        game_world.add_object(Effect('abyss-explosion', camera.base_x + ECLIPSE_SCREEN_X, ECLIPSE_SCREEN_Y, scale=3.2),
                              game_world.LAYER_EFFECT)
        player.gain_gold(config.ECLIPSE_GOLD, player.x + 80, player.y + 120)
        if not player.rampage.active() and player.rampage.available():
            player.rampage.start()
        self.enter('clear')

    def draw(self, camera):
        if self.state == 'wait':
            return
        if self.state in ('rise', 'active'):
            alpha = min(1, self.time / config.ECLIPSE_RISE_TIME) if self.state == 'rise' else 1
            # 하늘이 붉은 혈월 빛으로 은은하게 물든다.
            pulse = 0.5 + 0.5 * math.sin(self.clock * 4)
            draw_overlay('assets/ui/warning.png', 0.14 * alpha * (0.75 + 0.25 * pulse))
            ey = ECLIPSE_SCREEN_Y + (1 - alpha) * 140
            draw_sheet(ECLIPSE_FX, self.clock, ECLIPSE_SCREEN_X, ey, ECLIPSE_SCALE, opacity=alpha)
        self.draw_ui()

    def draw_ui(self):
        center = config.SCREEN_W / 2
        draw_text(CHASE_NAME_SIZE, center, CHASE_BAR_Y + 24,
                  f'{self.NAME}   혈인 {self.shattered} / {config.ECLIPSE_GOAL}', CHASE_TEXT_COLOR, align=0.5)
        left = center - CHASE_BAR_W / 2
        ratio = max(0, 1 - self.shattered / config.ECLIPSE_GOAL)
        draw_rectangle(left, CHASE_BAR_Y, left + CHASE_BAR_W, CHASE_BAR_Y + CHASE_BAR_H, *CHASE_BAR_BG, 255, True)
        draw_rectangle(left, CHASE_BAR_Y, left + CHASE_BAR_W * ratio, CHASE_BAR_Y + CHASE_BAR_H, *ECLIPSE_BAR_FILL, 255, True)
        draw_rectangle(left, CHASE_BAR_Y, left + CHASE_BAR_W, CHASE_BAR_Y + CHASE_BAR_H, *ECLIPSE_BAR_GOLD, 255, False)
        if self.state == 'rise':
            draw_text(BANNER_SIZE, center, BANNER_Y, '혈월이 떠올랐다!', ECLIPSE_BAR_GOLD, align=0.5)
            draw_text(CHASE_HINT_SIZE, center, BANNER_Y - 44,
                      '붉은 혈인을 베거나 일섬(SPACE)으로 깨뜨려 운석을 쳐내라!', CHASE_TEXT_COLOR, align=0.5)
        elif self.state == 'clear':
            msg = '혈월이 산산조각 났다!' if self.shattered_all else '혈월을 버텨 냈다!'
            draw_text(BANNER_SIZE, center, BANNER_Y, msg, ECLIPSE_BAR_GOLD, align=0.5)
