import math
import random

from pico2d import draw_rectangle

import config
import game_world
import record
from bullet import Bullet
from monster import Familiar, Monster
from sprite import Effect, OneShot, Strip, get_image, load_fx_sheet
from ui import draw_text


WAVE_FRAME_W = 48
WAVE_FPS = 14


def front_span(x, facing, half_w, reach):
    """x에 선 몸이 facing(-1 왼쪽, 1 오른쪽)을 볼 때 몸 앞에서 reach까지의 가로 범위 (왼쪽, 오른쪽)."""
    if facing < 0:
        return x - reach, x - half_w
    return x + half_w, x + reach


class AttackBox:
    """보스의 몸통과 따로 두는 공격 판정. 점프나 후퇴로 피할 수 있게 한다."""

    def __init__(self, left, bottom, right, top, time=config.BOSS_STRIKE_TIME):
        self.left = left
        self.bottom = bottom
        self.right = right
        self.top = top
        self.timer = time

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            game_world.remove_object(self)

    def draw(self, camera):
        pass

    def get_bb(self):
        return self.left, self.bottom, self.right, self.top

    def handle_collision(self, group, other):
        pass


class FloorWave:
    """바닥을 따라 direction(-1 왼쪽, 1 오른쪽)으로 달리는 충격파. 화면 밖으로 나가면 사라진다."""

    def __init__(self, x, y, speed, direction, camera):
        self.x = x
        self.y = y
        self.speed = speed
        self.direction = direction
        self.camera = camera
        self.time = 0
        self.strip = Strip('assets/monster/boss_wave.png', WAVE_FRAME_W)

    def update(self, dt):
        self.time += dt
        self.x += self.direction * self.speed * dt
        left = self.camera.base_x - config.BOSS_WAVE_W
        if not left <= self.x <= left + config.SCREEN_W + 2 * config.BOSS_WAVE_W:
            game_world.remove_object(self)

    def draw(self, camera):
        frame = int(self.time * WAVE_FPS) % self.strip.count
        self.strip.draw(frame, self.x - camera.x, self.y + self.strip.image.h - camera.y, flip=self.direction > 0)

    def get_bb(self):
        half_w = config.BOSS_WAVE_W / 2
        return self.x - half_w, self.y, self.x + half_w, self.y + config.BOSS_WAVE_H

    def handle_collision(self, group, other):
        pass


class GroundHazard:
    """바닥에 범위를 표시했다가 정해진 시간 뒤 판정을 내는 공격."""

    def __init__(self, boss, x, w, h, warning_time, hit_time=config.BOSS_STRIKE_TIME):
        self.boss = boss
        self.hit_time = hit_time
        self.left = x - w / 2
        self.right = x + w / 2
        self.h = h
        self.timer = warning_time

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self.boss.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
            self.boss.add_attack(AttackBox(self.left, config.GROUND_TOP, self.right, config.GROUND_TOP + self.h, self.hit_time))
            game_world.remove_object(self)

    def draw(self, camera):
        bottom = config.GROUND_TOP - 8 - camera.y
        draw_rectangle(self.left - camera.x, bottom, self.right - camera.x, bottom + 8, *config.BOSS_STRIKE_WARNING_COLOR, 255, True)


class StrikeWarning:
    """곧 판정이 나올 범위를 보여 준다."""

    def __init__(self, left, bottom, right, top, time):
        self.left = left
        self.bottom = bottom
        self.right = right
        self.top = top
        self.timer = time

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            game_world.remove_object(self)

    def draw(self, camera):
        left, right = self.left - camera.x, self.right - camera.x
        bottom, top = self.bottom - camera.y, self.top - camera.y
        # draw_rectangle은 반투명으로 칠하지 못해 플레이어를 가리므로 반투명 이미지를 늘려 그린다.
        get_image('assets/ui/warning.png').draw_to_origin(left, bottom, right - left, top - bottom)
        draw_rectangle(left, bottom, right, top, *config.BOSS_STRIKE_WARNING_COLOR, 255, False)


class Boss(Monster):
    """스테이지 끝을 지키는 보스의 공통 동작. 상태별 행동은 think에서 정한다."""
    AIRBORNE = False
    IS_BOSS = True
    hidden = False

    def __init__(self, x, y, player, wall):
        super().__init__(x, y, player)
        self.wall = wall
        self.start_x = x
        # 스프라이트는 왼쪽을 본다. 플레이어가 뒤로 넘어가면 돌아선다.
        self.facing = -1
        self.hp = self.MAX_HP
        self.state = 'wait'
        self.timer = 0
        self.time = 0
        self.flash = 0
        self.attacks = []
        self.burn_timer = 0
        self.slow_timer = 0
        self.frost_hits = 0
        self.freeze_timer = 0
        self.status_fx = {}

    def enter(self, state, timer=0):
        self.state = state
        self.timer = timer
        self.time = 0

    def update(self, dt):
        self.time += dt
        self.flash = max(0, self.flash - dt)
        # 불릿 타임에는 적의 공격이 멈춘다 (CT-3).
        if self.player.bullet_target:
            return
        self.tick_status(dt)
        if self.hp <= 0:
            return
        if self.state != 'wait':
            self.think(dt * self.time_rate())
        elif self.x - self.player.x <= config.BOSS_ENGAGE_GAP:
            self.player.enter_boss_fight(self)
            self.enter('intro', config.BOSS_INTRO_TIME)

    def face_player(self):
        self.facing = 1 if self.player.x > self.x else -1

    def front_span(self, reach):
        return front_span(self.x, self.facing, self.W / 2, reach)

    def arena_right(self):
        """아레나 오른쪽 끝. 봉인된 장벽이 있으면 장벽 앞, 없으면 화면 오른쪽 끝이다."""
        return self.wall.x if self.wall else self.player.camera.base_x + config.SCREEN_W

    def add_hazard(self, hazard):
        self.attacks.append(hazard)
        game_world.add_object(hazard, game_world.LAYER_WARNING)

    def add_attack(self, attack):
        self.attacks.append(attack)
        game_world.add_object(attack, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:strike', None, attack)

    def gold(self, by_dash, bonus):
        stage = self.player.stage
        return config.BOSS_REPEAT_GOLD[stage] if stage in record.data['bosses'] else config.BOSS_FIRST_GOLD[stage]

    def tick_status(self, dt):
        if self.burn_timer > 0:
            self.burn_timer -= dt
            self.lose_hp(record.stat('attack') * config.BURN_DAMAGE_RATIO * dt)
            # 화상으로 쓰러지면 defeat가 상태 이펙트를 이미 모두 지웠다.
            if self.dead:
                return
            if self.burn_timer <= 0:
                self.hide_status('burning')
        if self.slow_timer > 0:
            self.slow_timer -= dt
            if self.slow_timer <= 0:
                self.hide_status('slowed')
        self.freeze_timer = max(0, self.freeze_timer - dt)

    def show_status(self, name):
        if name not in self.status_fx:
            info = config.STATUS_FX[name]
            self.status_fx[name] = Effect(name, 0, info['y'], self, scale=info['scale'], loop=True)
            game_world.add_object(self.status_fx[name], game_world.LAYER_EFFECT)

    def hide_status(self, name):
        game_world.remove_object(self.status_fx.pop(name))

    def freeze(self):
        self.freeze_timer = config.FREEZE_TIME
        effect = Effect('freeze', 0, 0, self, config.FREEZE_FX_SPEED, config.STATUS_FX['burning']['scale'])
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def time_rate(self):
        if self.freeze_timer > 0:
            return 0
        return config.FROST_SLOW_RATE if self.slow_timer > 0 else 1

    def damage_rate(self):
        return 1

    def on_damaged(self):
        pass

    def take_hit(self, damage, by_dash=False):
        frozen_rate = config.FREEZE_DAMAGE_RATE if self.freeze_timer > 0 else 1
        self.hp -= damage * self.damage_rate() * frozen_rate
        self.flash = config.BOSS_FLASH_TIME
        if self.hp > 0:
            self.player.play_hit_feedback(self, by_dash)
            self.on_damaged()
        else:
            self.defeat(by_dash)

    def lose_hp(self, amount):
        """화상과 감전처럼 방패와 갑옷을 무시하는 피해."""
        self.hp -= amount
        if self.hp > 0:
            self.on_damaged()
        else:
            self.defeat(False)

    def ignite(self):
        self.burn_timer = config.BURN_TIME
        self.show_status('burning')

    def apply_element(self):
        """베기가 들어갔을 때 각인의 효과를 준다."""
        if record.has_skill('fire1'):
            self.ignite()
        elif record.has_skill('ice1'):
            self.frost_hits += 1
            if self.frost_hits >= config.FROST_HITS:
                self.frost_hits = 0
                self.slow_timer = config.FROST_SLOW_TIME
                self.show_status('slowed')
        elif record.has_skill('bolt1') and random.random() < config.ZAP_CHANCE:
            effect = Effect('zap-hit', self.x, self.y + self.H / 2)
            game_world.add_object(effect, game_world.LAYER_EFFECT)
            self.lose_hp(record.stat('attack') * config.ZAP_DAMAGE_RATIO)

    def defeat(self, by_dash):
        # 일섬으로 돌진하는 사이 화상이나 번개로 먼저 쓰러질 수 있다.
        if self.dead:
            return
        self.dead = True
        for name in list(self.status_fx):
            self.hide_status(name)
        for attack in self.attacks:
            game_world.remove_object(attack)
        self.fall(by_dash)

    def fall(self, by_dash):
        self.player.on_kill(self, by_dash)
        if self.player.stage not in record.data['bosses']:
            record.data['bosses'].append(self.player.stage)
        self.die()
        self.player.end_boss_fight()
        if self.wall:
            self.wall.unseal()
        else:
            self.player.cleared = True
        self.player.freeze(config.BOSS_DEATH_HIT_STOP)
        self.player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
        self.burst()

    def burst(self):
        center_y = self.y + self.H / 2
        game_world.add_object(Effect('plasma-explosion', self.x, center_y, scale=config.BOSS_DEATH_FX_SCALE), game_world.LAYER_EFFECT)

    def handle_collision(self, group, other):
        # 칼 판정은 여러 프레임 살아 있고 점프나 착지로 후딜레이가 끊기면 두 칼이 겹치므로, 맞았는지를 칼마다 기억한다.
        if group == 'sword:monster' and not other.hit_boss:
            other.hit_boss = True
            self.on_slash(other)

    def on_slash(self, sword):
        # 머리 위에서는 보스의 공격이 거의 닿지 않아 그 자리에서 베기만 되풀이할 수 있으므로 막는다. 그로기 중에는 막지 못한다.
        if self.player.on_boss_head and self.state != 'groggy':
            self.block_slash(self.x, self.y + self.H)
            return
        ratio = config.TRIPLE_DAMAGE_RATIO if sword.finisher else 1
        self.take_hit(record.stat('attack') * ratio)
        if self.hp > 0:
            self.apply_element()
            if sword.finisher:
                self.knock_back()

    def block_slash(self, x, y):
        """베기를 튕겨내고 (x, y)에 방패를 띄운다. 화상은 방패를 무시한다."""
        if record.has_skill('fire1'):
            self.ignite()
        self.player.freeze(config.BOSS_BLOCK_HIT_STOP)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        effect = Effect('shield-block', x, y, scale=config.BOSS_BLOCK_FX_SCALE, flip=self.player.x < self.x)
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def knock_back(self):
        # 플레이어 반대쪽으로 민다. 오른쪽으로는 시작 자리 뒤로, 왼쪽으로는 화면 밖으로 밀리지 않는다.
        if self.player.x < self.x:
            self.x = max(self.x, min(self.x + config.TRIPLE_KNOCKBACK, self.start_x))
        else:
            self.x = max(self.x - config.TRIPLE_KNOCKBACK, self.player.camera.base_x + self.W / 2)

    def on_dash_hit(self):
        self.take_hit(record.stat('attack') * config.DASH_DAMAGE_RATIO, by_dash=True)

    def on_dive_hit(self):
        self.take_hit(record.stat('attack') * config.DIVE_BOSS_DAMAGE_RATIO)

    def on_flurry_hit(self):
        self.take_hit(record.stat('attack'))

    def on_pierce_hit(self):
        self.take_hit(record.stat('attack') * config.DASH_DAMAGE_RATIO * config.PIERCE_DAMAGE_RATIO, by_dash=True)

    def draw_body(self, camera, body_sprites, name, fps, center_y, hold=False):
        """hold면 한 번 재생하고 마지막 프레임에 멈춘다."""
        sprite = (self.flash_sprites if self.flash > 0 else body_sprites)[name]
        frame = int(self.time * fps)
        frame = min(frame, sprite.count - 1) if hold else frame % sprite.count
        x, y = self.x - camera.x, self.y + center_y - camera.y
        flip = self.facing > 0
        sprite.draw(frame, x, y, flip=flip)
        # 공격이 나가기 전에 몸이 빛나 다음에 피할 수 있다고 느끼게 한다.
        if self.state in self.TELEGRAPH_STATES:
            glow = config.BOSS_GLOW_OPACITY * (0.5 + 0.5 * math.sin(self.time * config.BOSS_GLOW_SPEED))
            self.flash_sprites[name].draw(frame, x, y, glow, flip)

    def make_death_shot(self, path, frame_w, fps, center_y, scale=config.SPRITE_SCALE):
        return OneShot(Strip(path, frame_w, scale), fps, self.x, self.y + center_y, flip=self.facing > 0)

    def get_bb(self):
        half_w = self.W / 2
        return self.x - half_w, self.y, self.x + half_w, self.y + self.H

    def dash_x(self):
        """플레이어가 있는 쪽 몸통 바로 옆. 일섬과 스킬로 다가가도 몸통에 닿지 않는 자리다."""
        left, _, right, _ = self.get_bb()
        gap = config.PLAYER_W / 2 + config.BOSS_CONTACT_GAP
        return right + gap if self.player.x > self.x else left - gap

    def dash_y(self):
        return self.y


WARDEN_FRAME_W = 224
WARDEN_FRAME_H = 256
# PixelLab 그림은 다른 몬스터보다 촘촘해 2배로 그리면 몸이 판정보다 커진다. 판정(BOSS_W, BOSS_H)을 키우면 2단 점프로 넘지 못한다.
WARDEN_SCALE = 1.5
# 발바닥은 아래에서 4칸 위에 있다. 발 위치에서 그림 중심까지의 높이다.
WARDEN_CENTER_Y = (WARDEN_FRAME_H / 2 - 4) * WARDEN_SCALE
WARDEN_FPS = {'idle': 6, 'walk': 8, 'windup': 10, 'attack': 1, 'recover': 8, 'guard': 10, 'groggy': 8, 'charge': 14, 'charge_stop': 8,
              'quake_windup': 10, 'quake_recover': 8, 'break': 12}
# 망치를 머리 위로 든 채, 바닥에 박은 채, 방패를 내민 채, 무릎을 꿇은 채, 돌진을 멈춘 채 서 있어 다음 공격과 빈틈이 보인다.
WARDEN_HOLD = ('windup', 'recover', 'guard', 'groggy', 'charge_stop', 'quake_windup', 'quake_recover', 'break')
WARDEN_CHARGE_FX = 'dirt-explosion'
WARDEN_QUAKE_FX = 'earth-spike'
WARDEN_THORN_FX = 'thorns'
# 목이 잘려 쓰러진 뒤 누워 있다가 흩어진다. 머리가 뒤로 멀리 날아가 다른 그림보다 넓다.
WARDEN_DEATH_FPS = 12
WARDEN_DEATH_FRAME_W = 272
WARDEN_ATTACK_FX = 'hammer-smash'
WARDEN_STATE_SPRITE = {'wait': 'idle', 'intro': 'idle', 'walk': 'walk', 'windup': 'windup', 'strike': 'attack', 'recover': 'recover',
                       'guard': 'guard', 'groggy': 'groggy', 'wave_windup': 'windup', 'wave_gap': 'recover', 'wave_recover': 'recover',
                       'charge_windup': 'guard', 'charge': 'charge', 'charge_recover': 'charge_stop',
                       'quake_windup': 'quake_windup', 'quake_recover': 'quake_recover',
                       'exec_start': 'groggy', 'exec_kneel': 'groggy', 'exec_break': 'break'}
# 이 순서대로 공격을 돌린다. 내려찍기는 플레이어가 사거리에 들어올 때까지 걸어간다. 분노하면 돌진부터 시작한다.
WARDEN_PATTERN = ('slam', 'wave', 'slam', 'quake', 'guard')
WARDEN_RAGE_PATTERN = ('charge', 'slam', 'quake', 'wave', 'charge', 'slam', 'guard')


class Warden(Boss):
    TELEGRAPH_STATES = ('windup', 'strike', 'wave_windup', 'charge_windup', 'quake_windup')
    NAME = '봉인의 수문장'
    MAX_HP = config.BOSS_HP
    W = config.BOSS_W
    H = config.BOSS_H

    def __init__(self, x, y, player, wall):
        super().__init__(x, y, player, wall)
        self.pattern = 0
        self.raging = False
        self.charge_box = None
        self.dust_timer = 0
        self.kill_by_dash = False
        self.smash = load_fx_sheet(WARDEN_ATTACK_FX)[1]['meta']['pixelfx']['act']
        self.sprites = {name: Strip(f'assets/monster/boss_{name}.png', WARDEN_FRAME_W, WARDEN_SCALE) for name in WARDEN_FPS}
        self.flash_sprites = {name: Strip(f'assets/monster/boss_{name}_flash.png', WARDEN_FRAME_W, WARDEN_SCALE) for name in WARDEN_FPS}
        self.rage_sprites = {name: Strip(f'assets/monster/boss_{name}_rage.png', WARDEN_FRAME_W, WARDEN_SCALE) for name in WARDEN_FPS}

    def update(self, dt):
        if not self.dead:
            super().update(dt)
            return
        self.time += dt
        self.flash = max(0, self.flash - dt)
        self.execute(dt)

    def fall(self, by_dash):
        """HP가 다 닳으면 바로 쓰러지지 않고 처형 연출을 한다. 분노는 꺼진다."""
        self.kill_by_dash = by_dash
        self.raging = False
        self.face_player()
        # 플레이어가 보스 앞에 설 자리가 화면이나 장벽 밖으로 나가지 않게 한다.
        margin = config.BOSS_EXEC_MARGIN
        self.x = max(self.player.camera.base_x + margin, min(self.x, self.arena_right() - margin))
        self.player.play_hit_feedback(self, by_dash)
        self.player.freeze(config.BOSS_DEATH_HIT_STOP)
        self.player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
        # 일섬이나 관통으로 쓰러뜨리면 그 동작이 끝나며 플레이어 상태를 바꾸므로, 플레이어는 다음 프레임에 처형으로 넘긴다.
        self.enter('exec_start')

    def execute(self, dt):
        """플레이어가 방패 앞에 나타나 칼을 내려쳐 방패를 반으로 가르고, 무릎 꿇고 고개 숙인 보스를 꿰뚫고 뒤로 지나가며 목을 벤다."""
        player = self.player
        self.timer -= dt
        # 플레이어는 보스를 보고 선다. 목을 베면 보스전이 끝나 플레이어가 오른쪽을 보게 되므로 늘 정해 준다.
        facing = -self.facing
        if self.state == 'exec_kneel' and self.timer <= config.BOSS_EXEC_SWING_TIME < self.timer + dt:
            # 무릎을 다 꿇는 순간 칼이 방패에 닿게 내려치기 시작한다.
            player.play_execution('cut', player.x, player.y, facing)
        if self.timer > 0:
            return
        if self.state == 'exec_start':
            raise_time = config.BOSS_EXEC_KNEEL_TIME - config.BOSS_EXEC_SWING_TIME
            player.play_execution('charge', self.x + self.facing * config.BOSS_EXEC_CUT_X, self.y, facing, duration=raise_time)
            self.enter('exec_kneel', config.BOSS_EXEC_KNEEL_TIME)
        elif self.state == 'exec_kneel':
            self.split_shield()
            self.enter('exec_break', config.BOSS_EXEC_BREAK_TIME)
        else:
            super().fall(self.kill_by_dash)
            # 머리가 날아가고 피가 솟는 동안 시간이 느려진다. 멈춤(히트 스톱)이 끝난 뒤부터 잰다.
            player.slow_timer = config.BOSS_EXEC_SLOW_TIME
            # 방패를 가른 자리에서 잔상을 남기며 보스 뒤로 곧장 지나가, 등을 돌린 채 벤 자세로 선다.
            player.play_execution('finish_neck', self.x - self.facing * config.BOSS_EXEC_LAND_X, self.y, facing)
            # 몸은 앞으로 엎어지므로 엎어진 몸통에서 빛과 기운이 나온다.
            ascension = Ascension(player, self.x + self.facing * config.ASCEND_BODY_X, self.y, self.wall)
            game_world.add_object(ascension, game_world.LAYER_EFFECT)

    def split_shield(self):
        self.player.freeze(config.BOSS_EXEC_BREAK_HIT_STOP)
        self.player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_EXEC_BREAK_SHAKE_AMP)
        x = self.x + self.facing * config.BOSS_EXEC_SHIELD_X
        effect = Effect('crit-hit', x, self.y + config.BOSS_H / 2, speed=config.BOSS_EXEC_FX_SPEED, scale=config.BOSS_EXEC_FX_SCALE,
                        flip=self.facing > 0)
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def burst(self):
        # 목을 벤 순간 화면 가득 집중선이 터진다. 피와 날아가는 머리는 사망 그림에 있다.
        camera = self.player.camera
        effect = Effect('impact-frame', camera.base_x + config.SCREEN_W / 2, camera.y + config.SCREEN_H / 2, speed=config.IMPACT_FRAME_SPEED,
                        scale=config.IMPACT_FRAME_SCALE)
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def think(self, dt):
        # 공격을 준비하거나 휘두르는 중에는 방향을 바꾸지 않아 넘어가면 피할 수 있다. 방패는 플레이어 쪽으로 돌려 든다.
        if self.state in ('walk', 'guard'):
            self.face_player()
        if self.state == 'walk':
            self.walk(dt)
        elif self.state == 'charge':
            self.charge(dt)
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.next_state()

    def walk(self, dt):
        pattern = WARDEN_RAGE_PATTERN if self.raging else WARDEN_PATTERN
        attack = pattern[self.pattern % len(pattern)]
        if attack == 'slam' and abs(self.x - self.player.x) > config.BOSS_ATTACK_RANGE:
            self.x += self.facing * config.BOSS_WALK_SPEED * dt
            return
        self.pattern = (self.pattern + 1) % len(pattern)
        if attack == 'slam':
            self.enter('windup', self.smash['windup'])
        elif attack == 'wave':
            self.enter('wave_windup', config.BOSS_WAVE_WINDUP)
        elif attack == 'charge':
            self.enter('charge_windup', config.BOSS_CHARGE_WINDUP)
        elif attack == 'quake':
            self.enter('quake_windup', config.BOSS_QUAKE_WINDUP + config.BOSS_QUAKE_STOMP)
        else:
            self.enter('guard', config.BOSS_GUARD_TIME)

    def charge_limits(self):
        """돌진이 멈추는 양쪽 끝. 멈춘 그림의 방패 앞면이 화면 끝이나 장벽에 닿는 자리다."""
        front = config.BOSS_CHARGE_STOP_FRONT
        return self.player.camera.base_x + front, self.arena_right() - front

    def charge_bb(self):
        """몸통보다 앞으로 나온 방패 앞면까지가 돌진 판정이다."""
        _, bottom, _, top = self.get_bb()
        left, right = sorted((self.x - self.facing * self.W / 2, self.x + self.facing * config.BOSS_CHARGE_FRONT))
        return left, bottom, right, top

    def start_charge(self):
        self.charge_box = AttackBox(*self.charge_bb(), time=math.inf)
        self.add_attack(self.charge_box)
        self.dust_timer = 0
        self.burst_dust(self.x - self.facing * self.W / 2, config.BOSS_CHARGE_BURST_SCALE)
        self.enter('charge')

    def charge(self, dt):
        """보는 쪽 아레나 끝까지 달린다. 앞을 막은 플레이어에 부딪히면 그 자리에 멈추고, 머리 위로 넘은 플레이어는 그대로 지나친다."""
        left, right = self.charge_limits()
        self.x = max(left, min(self.x + self.facing * config.BOSS_CHARGE_SPEED * dt, right))
        box = self.charge_box
        box.left, box.bottom, box.right, box.top = self.charge_bb()
        self.dust_timer -= dt
        if self.dust_timer <= 0:
            self.dust_timer = config.BOSS_CHARGE_DUST_INTERVAL
            effect = Effect(WARDEN_CHARGE_FX, self.x - self.facing * self.W / 2, self.y, speed=config.BOSS_CHARGE_DUST_SPEED,
                            scale=config.BOSS_CHARGE_DUST_SCALE)
            game_world.add_object(effect, game_world.LAYER_EFFECT)
            self.player.camera.shake(config.BOSS_CHARGE_DUST_INTERVAL * 2, config.BOSS_CHARGE_SHAKE_AMP)
        player = self.player
        ahead = (player.x - self.x) * self.facing
        if 0 < ahead < config.BOSS_CHARGE_FRONT + config.PLAYER_W / 2 and player.y < self.y + self.H:
            # 판정은 이번 프레임의 충돌 처리까지 남겨 두고, 멈춘 그림의 방패 앞면이 플레이어 바로 앞에 오게 반동으로 물러선다.
            box.timer = config.BOSS_STRIKE_TIME
            self.x = player.x - self.facing * (config.BOSS_CHARGE_STOP_FRONT + config.PLAYER_W / 2 + config.BOSS_CONTACT_GAP)
            self.stop_charge()
        elif self.x in (left, right):
            box.timer = 0
            self.stop_charge()

    def stop_charge(self):
        # 멈추는 자리의 흙먼지는 발밑에 작게 터뜨린다. 앞에 크게 터뜨리면 방금 맞은 플레이어가 먼지에 가려 보이지 않는다.
        self.burst_dust(self.x, config.BOSS_CHARGE_DUST_SCALE)
        self.player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_CHARGE_STOP_SHAKE_AMP)
        self.charge_box = None
        self.enter('charge_recover', config.BOSS_CHARGE_RECOVER)

    def burst_dust(self, x, scale):
        effect = Effect(WARDEN_CHARGE_FX, x, self.y, scale=scale)
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def next_state(self):
        if self.state == 'windup':
            # 이펙트의 망치가 그림의 망치가 바닥에 닿는 자리에 떨어지게 앞으로 옮긴다. 분노나 둔화에도 타격 시점이 맞게 같은 빠르기로 재생한다.
            fx_x = self.x + self.facing * config.BOSS_SMASH_FX_X
            effect = Effect(WARDEN_ATTACK_FX, fx_x, self.y, speed=self.time_rate(), scale=config.BOSS_FX_SCALE, flip=self.facing < 0)
            game_world.add_object(effect, game_world.LAYER_EFFECT)
            self.enter('strike', self.smash['hits'][0]['t'])
        elif self.state == 'strike':
            self.slam()
            if self.raging:
                self.raise_thorns()
            self.enter('recover', config.BOSS_RECOVER_TIME)
        elif self.state == 'wave_windup':
            self.send_wave()
            self.enter('wave_gap', config.BOSS_WAVE_INTERVAL)
        elif self.state == 'wave_gap':
            self.send_wave()
            self.enter('wave_recover', config.BOSS_WAVE_RECOVER)
        elif self.state == 'charge_windup':
            self.start_charge()
        elif self.state == 'quake_windup':
            self.quake()
            self.enter('quake_recover', config.BOSS_QUAKE_RECOVER)
        else:
            self.enter('walk')

    def raise_thorns(self):
        """분노 중에는 망치가 떨어진 자리에서 앞으로 가시가 하나씩, 갈수록 크게 솟는다. 가시마다 솟는 순간 그 자리에 판정을 낸다."""
        scale = config.BOSS_THORN_SCALE
        origin = self.x + self.facing * config.BOSS_THORN_ORIGIN
        game_world.add_object(Effect(WARDEN_THORN_FX, origin, self.y, scale=scale, flip=self.facing < 0), game_world.LAYER_EFFECT)
        for x, w, h, t in config.BOSS_THORNS:
            self.add_hazard(GroundHazard(self, origin + self.facing * x * scale, w * scale, h * scale, t))

    def quake(self):
        """방패로 땅을 찍어 플레이어가 선 자리와 양옆에서 바위가 솟게 한다. 바닥이 빛나며 갈라지는 동안 옆으로 비키거나 뛰어넘는다."""
        self.player.camera.shake(config.BOSS_QUAKE_SHAKE_TIME, config.BOSS_QUAKE_SHAKE_AMP)
        # earth-spike는 시작 뒤 (RAM - STOMP)초에 바위가 솟으므로, 경고가 더 길면 그만큼 늦게 시작한다.
        # 늦추는 동안은 첫 프레임(아무것도 없는 바닥)에 머문다.
        delay = config.BOSS_QUAKE_WARNING - (config.BOSS_QUAKE_RAM - config.BOSS_QUAKE_STOMP)
        for offset in (-config.BOSS_QUAKE_SPREAD, 0, config.BOSS_QUAKE_SPREAD):
            x = self.player.x + offset
            self.add_hazard(GroundHazard(self, x, config.BOSS_QUAKE_W, config.BOSS_QUAKE_H, config.BOSS_QUAKE_WARNING))
            effect = Effect(WARDEN_QUAKE_FX, x, self.y)
            effect.elapsed = -delay * 1000
            game_world.add_object(effect, game_world.LAYER_EFFECT)

    def send_wave(self):
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        front = self.x + self.facing * config.BOSS_W / 2
        effect = Effect('ground-slam', front, self.y, speed=config.BOSS_WAVE_FX_SPEED)
        game_world.add_object(effect, game_world.LAYER_EFFECT)
        self.add_attack(FloorWave(front, self.y, config.BOSS_WAVE_SPEED * self.time_rate(), self.facing, self.player.camera))

    def slam(self):
        hit = self.smash['hits'][0]
        self.player.freeze(hit['freeze'] * config.BOSS_HIT_STOP_RATIO)
        self.player.camera.shake(hit['shake'], hit['amp'] * config.SPRITE_SCALE)
        left, right = self.front_span(config.BOSS_STRIKE_REACH)
        self.add_attack(AttackBox(left, self.y, right, self.y + config.BOSS_STRIKE_H))

    def time_rate(self):
        return super().time_rate() * (config.BOSS_RAGE_SPEED if self.raging else 1)

    def damage_rate(self):
        if self.state == 'groggy':
            return config.BOSS_GROGGY_DAMAGE_RATE
        return 1 if self.state in ('recover', 'charge_recover') else config.BOSS_ARMOR_DAMAGE_RATE

    def on_damaged(self):
        if not self.raging and self.hp <= self.MAX_HP * config.BOSS_RAGE_HP_RATIO:
            self.raging = True
            self.pattern = 0
            self.player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)

    def on_slash(self, sword):
        if self.state != 'guard':
            super().on_slash(sword)
            return
        # 방패는 일섬만 깰 수 있다.
        self.block_slash(self.x + self.facing * config.BOSS_W / 2, self.y + config.BOSS_H / 2)

    def on_dash_hit(self):
        if self.state == 'guard':
            self.enter('groggy', config.BOSS_GROGGY_TIME)
        super().on_dash_hit()

    def draw(self, camera):
        # 공격이 나가기 전에 맞을 범위를 바닥에 보여 준다.
        if self.state in ('windup', 'strike', 'wave_windup', 'charge_windup'):
            if self.state == 'wave_windup':
                # 충격파는 보는 쪽 화면 끝까지 간다.
                edge = camera.x + config.SCREEN_W if self.facing > 0 else camera.x
                reach = abs(edge - self.x)
            elif self.state == 'charge_windup':
                # 돌진은 보는 쪽 아레나 끝까지 간다.
                left, right = self.charge_limits()
                reach = abs((right if self.facing > 0 else left) - self.x) + config.BOSS_CHARGE_FRONT
            else:
                reach = config.BOSS_STRIKE_REACH
            left, right = self.front_span(reach)
            bottom = config.GROUND_TOP - 8 - camera.y
            draw_rectangle(left - camera.x, bottom, right - camera.x, bottom + 8, *config.BOSS_STRIKE_WARNING_COLOR, 255, True)
        name = WARDEN_STATE_SPRITE[self.state]
        self.draw_body(camera, self.rage_sprites if self.raging else self.sprites, name, WARDEN_FPS[name], WARDEN_CENTER_Y, name in WARDEN_HOLD)

    def make_death(self):
        return self.make_death_shot('assets/monster/boss_death.png', WARDEN_DEATH_FRAME_W, WARDEN_DEATH_FPS, WARDEN_CENTER_Y, WARDEN_SCALE)


class Ascension:
    """수문장의 목을 벤 뒤 이어지는 연출. 엎어진 몸에서 빛(holy/sunburst)이 떠오르고, 플레이어가 걸어가 F로 획득하면
    빛이 플레이어에게 빨려 들어간 뒤 빛기둥(holy/holy-pillar)이 내리꽂혀 다음 스테이지 모습으로 바뀐다. 그 기세에 장벽이 무너져 차원 절단 없이 다음 스테이지로 간다."""

    def __init__(self, player, x, y, wall):
        self.player = player
        self.x = x
        self.y = y
        self.wall = wall
        # 'fall'은 몸이 엎어지는 중, 'ready'는 빛을 획득하기를 기다리는 중, 'rise'는 빛을 빨아들이고 빛기둥 속에서 바뀌는 중이다.
        self.state = 'fall'
        self.time = 0
        self.light = None

    def in_reach(self):
        return self.state == 'ready' and abs(self.player.x - self.x) <= config.ASCEND_REACH

    def collect(self):
        player = self.player
        player.relic = None
        # 빛을 빨아들이고 빛줄기가 내리꽂힐 때까지 칼을 머리 위로 들어 올린다.
        player.play_execution('charge', player.x, player.y, player.facing, duration=config.ASCEND_ABSORB_TIME + config.ASCEND_PILLAR_HIT)
        self.state = 'rise'
        self.time = 0

    def absorb(self):
        """빛이 작아지며 점점 빨라져 플레이어 가슴으로 빨려 들어간다. 다 들어가면 빛기둥이 열린다."""
        player = self.player
        k = min(1, self.time / config.ASCEND_ABSORB_TIME)
        pull = k * k
        start_y = self.y + config.ASCEND_LIGHT_Y
        self.light.x = self.x + (player.x - self.x) * pull
        self.light.y = start_y + (player.y + config.PLAYER_H / 2 - start_y) * pull
        self.light.scale = config.ASCEND_LIGHT_SCALE + (config.ASCEND_ABSORB_SCALE - config.ASCEND_LIGHT_SCALE) * pull
        if k >= 1:
            game_world.remove_object(self.light)
            self.light = None
            game_world.add_object(Effect('holy-pillar', player.x, player.y), game_world.LAYER_EFFECT)

    def update(self, dt):
        before = self.time
        self.time += dt

        def reached(at):
            return before < at <= self.time

        player = self.player
        if self.state == 'fall':
            if reached(config.ASCEND_LIGHT_TIME):
                self.light = Effect('sunburst', self.x, self.y + config.ASCEND_LIGHT_Y, scale=config.ASCEND_LIGHT_SCALE, loop=True)
                game_world.add_object(self.light, game_world.LAYER_EFFECT)
                player.relic = self
            if reached(config.ASCEND_FREE_TIME):
                player.end_execution()
                self.state = 'ready'
        elif self.state == 'rise':
            if self.light:
                self.absorb()
            player.glow = self.glow()
            if reached(config.ASCEND_ABSORB_TIME + config.ASCEND_PILLAR_HIT):
                player.evolve()
                player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
                self.wall.shatter()
            if reached(config.ASCEND_ABSORB_TIME + config.ASCEND_END_TIME):
                player.end_execution()
                game_world.remove_object(self)

    def glow(self):
        """플레이어 몸이 빛나는 세기. 빛이 다가오며 빛나기 시작해 빛줄기가 내리꽂힐 때까지 밝아지고, 모습이 바뀐 뒤 사그라든다."""
        t = self.time
        hit = config.ASCEND_ABSORB_TIME + config.ASCEND_PILLAR_HIT
        if t < config.ASCEND_ABSORB_TIME:
            level = config.ASCEND_GLOW_START * (t / config.ASCEND_ABSORB_TIME) ** 2
        elif t < hit:
            level = config.ASCEND_GLOW_START + (1 - config.ASCEND_GLOW_START) * (t - config.ASCEND_ABSORB_TIME) / config.ASCEND_PILLAR_HIT
        else:
            level = max(0, 1 - (t - hit) / config.ASCEND_GLOW_FADE)
        return level * (1 - config.ASCEND_GLOW_PULSE * (0.5 + 0.5 * math.sin(t * config.ASCEND_GLOW_PULSE_SPEED)))

    def draw(self, camera):
        if self.in_reach():
            draw_text(config.ASCEND_PROMPT_SIZE, self.x - camera.x, self.y + config.ASCEND_PROMPT_Y - camera.y, 'F 획득', align=0.5)


# 구미호 무녀 그림(tools/make_fox_boss_art.py). 꼬리가 뒤로 길어 몸통이 가운데에 오도록 프레임을 넓게 잘랐다.
WITCH_FRAME_W = 382
WITCH_SCALE = 1.5
WITCH_CENTER_Y = 96
# 시전은 6프레임을 한 번만 재생해 0.6초 예비 동작이 끝나 탄이 나갈 때 방울을 앞으로 겨누게 한다.
WITCH_FPS = {'float': 8, 'cast': 10}
WITCH_DEATH_FPS = 8
WITCH_CIRCLE_FRAME_W = 48
WITCH_CIRCLE_FPS = 12
WITCH_CAST_STATES = ('fan_windup', 'summon_windup', 'hole_windup')
WITCH_PATTERN = ('fan', 'teleport', 'summon', 'fan', 'teleport')
WITCH_RAGE_PATTERN = ('fan', 'teleport', 'hole', 'summon', 'fan', 'teleport')
# 가운데가 조준 방향이다. 검은 탄은 패링할 수 없다.
WITCH_FAN = ('black', 'purple', 'black', 'purple', 'black')
WITCH_COLLISION_GROUPS = ('player:monster', 'sword:monster', 'reflected:mage', 'shard:monster')


# 검붉은 갑옷 사무라이 그림(tools/make_exec_art.py). 대검이 앞으로 길어 몸통이 가운데에 오도록 프레임을 넓게 잘랐다.
EXEC_FRAME_W = 298
EXEC_SCALE = 1.5
EXEC_CENTER_Y = 151
EXEC_FPS = {'idle': 6, 'walk': 12, 'windup': 8, 'low': 8, 'high': 8, 'throw': 8, 'recover': 5, 'groggy': 3}
EXEC_DEATH_FPS = 8
EXEC_STATE_SPRITE = {'wait': 'idle', 'intro': 'idle', 'walk': 'walk', 'duel': 'windup', 'combo_windup': 'windup', 'recover': 'recover', 'groggy': 'groggy',
                     'throw_windup': 'windup', 'throw_after': 'throw', 'pillar_windup': 'windup', 'pillar_after': 'recover'}
EXEC_COMBO = ('low', 'high', 'low')
EXEC_PATTERN = ('combo', 'throw', 'combo', 'pillar')
EXEC_SWORD_FRAME_W = 95
# 던진 대검은 손에 든 것보다 작게 그려 작은 탄 판정과 크게 어긋나지 않게 한다.
EXEC_SWORD_SCALE = 1
DARKNESS_W = 2560
DARKNESS_H = 1440


class Darkness:
    """플레이어 주변만 보이게 화면을 어둡게 한다. 경고는 위 레이어라 어두워도 보인다."""

    def __init__(self, player):
        self.player = player
        self.image = get_image('assets/ui/darkness.png')

    def update(self, dt):
        pass

    def draw(self, camera):
        self.image.draw(self.player.x - camera.x, self.player.y + config.PLAYER_H / 2 - camera.y, DARKNESS_W, DARKNESS_H)


class EclipseClone:
    """플레이어 쪽 화면 끝에서 집행자와 마주 보고 동작을 그대로 따라 하는 분신. 맞지 않는다."""

    def __init__(self, boss):
        self.boss = boss
        self.facing = 1
        self.x = 0
        self.follow()

    def follow(self):
        """플레이어가 집행자를 넘어가면 반대쪽 화면 끝으로 옮겨 다시 사이에 둔다."""
        self.facing = -self.boss.facing
        base_x = self.boss.player.camera.base_x
        self.x = base_x + config.EXEC_CLONE_X if self.facing > 0 else base_x + config.SCREEN_W - config.EXEC_CLONE_X

    def front_span(self, reach):
        return front_span(self.x, self.facing, self.boss.W / 2, reach)

    def update(self, dt):
        pass

    def draw(self, camera):
        boss = self.boss
        name = boss.sprite_name()
        sprite = boss.sprites[name]
        frame = int(boss.time * EXEC_FPS[name]) % sprite.count
        sprite.draw(frame, self.x - camera.x, boss.y + EXEC_CENTER_Y - camera.y, config.EXEC_CLONE_OPACITY, flip=self.facing > 0)


class Executor(Boss):
    TELEGRAPH_STATES = ('combo_windup', 'throw_windup', 'pillar_windup')
    NAME = '심연의 집행자'
    MAX_HP = config.EXEC_HP
    W = config.EXEC_W
    H = config.EXEC_H

    def __init__(self, x, y, player, wall):
        super().__init__(x, y, player, wall)
        self.pattern = 0
        self.combo_index = 0
        self.clone = None
        self.duel_done = False
        self.sprites = {name: Strip(f'assets/monster/exec_{name}.png', EXEC_FRAME_W, EXEC_SCALE) for name in EXEC_FPS}
        self.flash_sprites = {name: Strip(f'assets/monster/exec_{name}_flash.png', EXEC_FRAME_W, EXEC_SCALE) for name in EXEC_FPS}
        game_world.add_collision_pair('reflected:mage', None, self)

    def muzzle_y(self):
        return self.y + config.EXEC_MUZZLE_Y

    def on_damaged(self):
        if not self.clone and self.hp <= self.MAX_HP * config.EXEC_ECLIPSE_HP_RATIO:
            self.start_eclipse()

    def start_eclipse(self):
        self.clone = EclipseClone(self)
        for layer, obj in ((game_world.LAYER_EFFECT, self.clone), (game_world.LAYER_EFFECT, Darkness(self.player)),
                           (game_world.LAYER_WARNING, Effect('eclipse', self.player.camera.base_x + config.SCREEN_W / 2, config.SCREEN_H * 0.62, loop=True))):
            self.attacks.append(obj)
            game_world.add_object(obj, layer)

    def damage_rate(self):
        return 1 if self.state in ('recover', 'groggy') else config.EXEC_ARMOR_DAMAGE_RATE

    def think(self, dt):
        if self.state == 'walk':
            self.walk(dt)
        elif self.state != 'duel':
            self.timer -= dt
            if self.timer <= 0:
                self.next_state()

    def start_duel(self):
        """마지막 패턴. 불릿 타임에서 좌+우 동시 클릭으로 승부한다."""
        self.duel_done = True
        self.enter('duel')
        self.player.enter_bullet_time(self)

    def on_cut(self):
        self.enter('groggy', config.EXEC_GROGGY_TIME)
        self.lose_hp(self.MAX_HP * config.EXEC_DUEL_DAMAGE_RATIO)

    def cut_center(self):
        return self.x, self.y + self.H / 2

    def on_bullet_timeout(self):
        self.player.take_damage()
        self.enter('walk')

    def walk(self, dt):
        if not self.duel_done and self.hp <= self.MAX_HP * config.EXEC_DUEL_HP_RATIO:
            self.start_duel()
            return
        self.face_player()
        attack = EXEC_PATTERN[self.pattern]
        if attack == 'combo' and abs(self.x - self.player.x) > config.EXEC_ATTACK_RANGE:
            self.x += self.facing * config.EXEC_WALK_SPEED * dt
            return
        self.pattern = (self.pattern + 1) % len(EXEC_PATTERN)
        if attack == 'combo':
            self.combo_index = 0
            self.begin_strike()
        elif attack == 'throw':
            self.enter('throw_windup', config.EXEC_THROW_WINDUP)
        else:
            self.enter('pillar_windup', config.EXEC_PILLAR_WINDUP)

    def strike_range(self, kind):
        if kind == 'low':
            return self.y, self.y + config.EXEC_LOW_H
        return self.y + config.EXEC_HIGH_BOTTOM, self.y + config.EXEC_HIGH_TOP

    def begin_strike(self):
        # 3연격은 한 번 벨 때마다 플레이어 쪽으로 돌아서므로 넘어가도 같은 순서로 피해야 한다.
        self.face_player()
        bottom, top = self.strike_range(EXEC_COMBO[self.combo_index])
        left, right = self.front_span(config.EXEC_STRIKE_REACH)
        self.add_hazard(StrikeWarning(left, bottom, right, top, config.EXEC_STRIKE_WINDUP))
        if self.clone:
            self.clone.follow()
            left, right = self.clone.front_span(config.EXEC_STRIKE_REACH)
            self.add_hazard(StrikeWarning(left, bottom, right, top, config.EXEC_STRIKE_WINDUP))
        self.enter('combo_windup', config.EXEC_STRIKE_WINDUP)

    def strike(self):
        kind = EXEC_COMBO[self.combo_index]
        bottom, top = self.strike_range(kind)
        for body in (self, self.clone) if self.clone else (self,):
            left, right = body.front_span(config.EXEC_STRIKE_REACH)
            self.add_attack(AttackBox(left, bottom, right, top))
        effect = Effect('sword-slash-fire', self.x + self.facing * self.W / 2, (bottom + top) / 2, speed=config.EXEC_STRIKE_FX_SPEED,
                        scale=config.EXEC_STRIKE_FX_SCALE, flip=self.facing < 0)
        game_world.add_object(effect, game_world.LAYER_EFFECT)
        self.enter('combo_swing', config.EXEC_SWING_TIME)

    def next_state(self):
        if self.state == 'combo_windup':
            self.strike()
        elif self.state == 'combo_swing':
            self.combo_index += 1
            if self.combo_index < len(EXEC_COMBO):
                self.begin_strike()
            else:
                self.enter('recover', config.EXEC_RECOVER_TIME)
        elif self.state == 'throw_windup':
            self.throw_sword()
            self.enter('throw_after', config.EXEC_THROW_AFTER)
        elif self.state == 'pillar_windup':
            self.raise_pillars()
            self.enter('pillar_after', config.EXEC_PILLAR_AFTER)
        else:
            self.enter('walk')

    def raise_pillars(self):
        # 플레이어가 선 자리와 한쪽 옆, 그리고 더 먼 자리에 솟아 경고 없는 쪽으로 움직여야 한다.
        # 기둥은 집행자를 사이에 두지 않고 플레이어가 있는 쪽에만 솟는다.
        side = random.choice((-1, 1))
        if self.player.x < self.x:
            low, high = self.player.camera.base_x + config.EXEC_PILLAR_W / 2, self.x - self.W
        else:
            low, high = self.x + self.W, self.arena_right() - config.EXEC_PILLAR_W / 2
        for offset in (0, side * config.EXEC_PILLAR_SPREAD, -side * config.EXEC_PILLAR_SPREAD * 2):
            x = max(low, min(self.player.x + offset, high))
            self.add_hazard(GroundHazard(self, x, config.EXEC_PILLAR_W, config.EXEC_PILLAR_H, config.EXEC_PILLAR_WARNING, config.EXEC_PILLAR_HIT_TIME))
            game_world.add_object(Effect('flame-pillar', x, self.y), game_world.LAYER_EFFECT)

    def throw_sword(self):
        x, y = self.x + self.facing * self.W / 2, self.muzzle_y()
        sword = Bullet(x, y, self.player.x, self.player.y + config.PLAYER_H / 2, self, 'assets/monster/exec_sword.png', config.EXEC_SWORD_SPEED, EXEC_SWORD_FRAME_W,
                       EXEC_SWORD_SCALE)
        self.attacks.append(sword)
        game_world.add_object(sword, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:bullet', None, sword)
        game_world.add_collision_pair('sword:bullet', None, sword)

    def handle_collision(self, group, other):
        if group == 'reflected:mage':
            self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
            self.enter('groggy', config.EXEC_GROGGY_TIME)
        else:
            super().handle_collision(group, other)

    def sprite_name(self):
        if self.state == 'combo_swing':
            return EXEC_COMBO[self.combo_index]
        return EXEC_STATE_SPRITE[self.state]

    def draw(self, camera):
        name = self.sprite_name()
        self.draw_body(camera, self.sprites, name, EXEC_FPS[name], EXEC_CENTER_Y)

    def make_death(self):
        return self.make_death_shot('assets/monster/exec_death.png', EXEC_FRAME_W, EXEC_DEATH_FPS, EXEC_CENTER_Y, EXEC_SCALE)


class SummonedFamiliar(Familiar):
    """보스전이 늘어져도 골드를 벌 수 없도록 골드를 주지 않는다."""
    GOLD = 0
    DASH_BONUS = 0


class BlackHole:
    """아레나 가운데로 플레이어를 끌어당긴다. 중심에 닿으면 HP가 준다."""

    def __init__(self, player, x, y):
        self.player = player
        self.x = x
        self.y = y
        self.timer = config.WITCH_HOLE_TIME
        self.effect = Effect('black-hole', x, y, loop=True)
        game_world.add_object(self.effect, game_world.LAYER_EFFECT)

    def update(self, dt):
        self.timer -= dt
        gap = self.x - self.player.x
        self.player.x += math.copysign(min(abs(gap), config.WITCH_HOLE_PULL * dt), gap)
        if self.timer <= 0:
            self.close()

    def close(self):
        game_world.remove_object(self.effect)
        game_world.remove_object(self)

    def draw(self, camera):
        pass

    def get_bb(self):
        return self.x - config.WITCH_HOLE_RADIUS, self.y, self.x + config.WITCH_HOLE_RADIUS, self.y + config.WITCH_HOLE_H

    def handle_collision(self, group, other):
        pass


class Witch(Boss):
    TELEGRAPH_STATES = WITCH_CAST_STATES
    NAME = '균열의 마녀'
    MAX_HP = config.WITCH_HP
    W = config.WITCH_W
    H = config.WITCH_H
    AIRBORNE = True

    def __init__(self, x, y, player, wall):
        super().__init__(x, y + config.WITCH_ANCHOR_Y[0], player, wall)
        self.pattern = 0
        self.hidden = False
        self.familiars = []
        self.hole = None
        self.slash_hits = 0
        self.sprites = {name: Strip(f'assets/monster/witch_{name}.png', WITCH_FRAME_W, WITCH_SCALE) for name in WITCH_FPS}
        self.flash_sprites = {name: Strip(f'assets/monster/witch_{name}_flash.png', WITCH_FRAME_W, WITCH_SCALE) for name in WITCH_FPS}
        game_world.add_collision_pair('reflected:mage', None, self)

    def muzzle_y(self):
        return self.y + config.WITCH_MUZZLE_Y

    def think(self, dt):
        self.face_player()
        self.timer -= dt
        if self.timer <= 0:
            self.next_state()

    def next_state(self):
        if self.state == 'idle':
            self.start_pattern()
        elif self.state == 'fan_windup':
            self.fire_fan()
            self.enter('idle', config.WITCH_IDLE_TIME)
        elif self.state == 'vanish':
            self.reappear()
            self.enter('idle', config.WITCH_IDLE_TIME)
        elif self.state == 'summon_windup':
            self.summon()
            self.enter('idle', config.WITCH_IDLE_TIME)
        elif self.state == 'hole_windup':
            self.open_hole()
            self.enter('idle', config.WITCH_IDLE_TIME)
        else:
            self.start_pattern()

    def start_pattern(self):
        if self.slash_hits >= config.WITCH_ESCAPE_HITS:
            self.slash_hits = 0
            self.vanish()
            return
        low_hp = self.hp <= self.MAX_HP * config.WITCH_HOLE_HP_RATIO
        pattern = WITCH_RAGE_PATTERN if low_hp else WITCH_PATTERN
        # 패턴이 바뀌는 순간 자리가 어긋나지 않게 길이에 맞춰 돌린다.
        attack = pattern[self.pattern % len(pattern)]
        self.pattern = (self.pattern + 1) % len(pattern)
        if attack == 'fan':
            self.enter('fan_windup', config.WITCH_FAN_WINDUP)
        elif attack == 'teleport':
            self.vanish()
        elif attack == 'summon':
            self.enter('summon_windup', config.WITCH_SUMMON_WINDUP)
        else:
            self.enter('hole_windup', config.WITCH_HOLE_WINDUP)

    def fire_fan(self):
        muzzle_y = self.muzzle_y()
        aim = math.atan2(self.player.y + config.PLAYER_H / 2 - muzzle_y, self.player.x - self.x)
        for i, kind in enumerate(WITCH_FAN):
            angle = aim + (i - len(WITCH_FAN) // 2) * config.WITCH_FAN_SPREAD
            bullet = Bullet(self.x, muzzle_y, self.x + math.cos(angle), muzzle_y + math.sin(angle), self, f'assets/monster/bullet_{kind}.png', config.WITCH_BULLET_SPEED)
            self.attacks.append(bullet)
            game_world.add_object(bullet, game_world.LAYER_EFFECT)
            game_world.add_collision_pair('player:bullet', None, bullet)
            if kind == 'purple':
                game_world.add_collision_pair('sword:bullet', None, bullet)

    def summon(self):
        group = game_world.collision_pairs['player:monster'][1]
        self.familiars = [familiar for familiar in self.familiars if familiar in group]
        # 이미 떠 있는 사역마가 있으면 그만큼 덜 불러 3마리를 넘지 않게 한다.
        # 계단은 플레이어가 있는 쪽으로 놓고, 장벽이나 화면 밖으로 나가지 않게 한다.
        half = config.FAMILIAR_SIZE / 2
        for dx, height in config.WITCH_SUMMON_SPOTS[len(self.familiars):]:
            x = max(self.player.camera.base_x + half, min(self.x - self.facing * dx, self.arena_right() - half))
            familiar = SummonedFamiliar(x, config.GROUND_TOP + height, self.player)
            self.familiars.append(familiar)
            self.attacks.append(familiar)
            game_world.add_object(familiar, game_world.LAYER_MONSTER)
            game_world.add_collision_pair('player:monster', None, familiar)
            game_world.add_collision_pair('sword:monster', None, familiar)
            game_world.add_collision_pair('shard:monster', None, familiar)

    def open_hole(self):
        self.hole = BlackHole(self.player, self.player.camera.base_x + config.SCREEN_W / 2, config.GROUND_TOP)
        self.attacks.append(self.hole)
        game_world.add_object(self.hole, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:strike', None, self.hole)

    def defeat(self, by_dash):
        if self.hole:
            game_world.remove_object(self.hole.effect)
        super().defeat(by_dash)

    def pick_destination(self):
        spots = [(self.start_x + dx, config.GROUND_TOP + height) for dx in config.WITCH_ANCHOR_X for height in config.WITCH_ANCHOR_Y
                 if not (self.start_x + dx == self.x and config.GROUND_TOP + height == self.y)]
        far = [spot for spot in spots if abs(spot[0] - self.player.x) >= config.WITCH_TELEPORT_GAP]
        if not far:
            # 플레이어가 순간이동 자리 한가운데 있으면 가로로 가장 먼 자리 중 하나로 간다.
            farthest = max(abs(x - self.player.x) for x, _ in spots)
            far = [spot for spot in spots if abs(spot[0] - self.player.x) == farthest]
        return random.choice(far)

    def vanish(self):
        game_world.add_object(Effect('blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED, scale=config.BLINK_FX_SCALE), game_world.LAYER_EFFECT)
        self.hidden = True
        for group in WITCH_COLLISION_GROUPS:
            game_world.remove_collision(group, self)
        # 나타날 자리를 미리 보여 준다. 반사 탄이 따라가도록 위치도 먼저 옮겨 둔다.
        self.x, self.y = self.pick_destination()
        circle = OneShot(Strip('assets/monster/witch_circle.png', WITCH_CIRCLE_FRAME_W), WITCH_CIRCLE_FPS, self.x, self.y + self.H / 2)
        self.attacks.append(circle)
        game_world.add_object(circle, game_world.LAYER_EFFECT)
        self.enter('vanish', config.WITCH_TELEPORT_TIME)

    def reappear(self):
        self.hidden = False
        game_world.add_object(Effect('blink-in', self.x, self.y, speed=config.BLINK_FX_SPEED, scale=config.BLINK_FX_SCALE), game_world.LAYER_EFFECT)
        for group in WITCH_COLLISION_GROUPS:
            game_world.add_collision_pair(group, None, self)

    def handle_collision(self, group, other):
        if group == 'reflected:mage':
            self.take_hit(record.stat('attack') * config.WITCH_REFLECT_DAMAGE_RATIO)
        else:
            super().handle_collision(group, other)

    def knock_back(self):
        pass

    def on_slash(self, sword):
        self.slash_hits += 1
        ratio = config.TRIPLE_DAMAGE_RATIO if sword.finisher else 1
        self.take_hit(record.stat('attack') * ratio * config.WITCH_SLASH_DAMAGE_RATE)
        if self.hp > 0:
            self.apply_element()

    def on_dash_hit(self):
        # 돌진하는 사이 사라졌으면 빗나간다.
        if not self.hidden:
            super().on_dash_hit()

    def draw(self, camera):
        if self.hidden:
            return
        name = 'cast' if self.state in WITCH_CAST_STATES else 'float'
        self.draw_body(camera, self.sprites, name, WITCH_FPS[name], WITCH_CENTER_Y, hold=name == 'cast')

    def make_death(self):
        return self.make_death_shot('assets/monster/witch_death.png', WITCH_FRAME_W, WITCH_DEATH_FPS, WITCH_CENTER_Y, WITCH_SCALE)
