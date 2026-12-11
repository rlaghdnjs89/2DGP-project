import math
import random

from pico2d import draw_rectangle

import config
import game_world
import record
import sound
from dimension import SEASONS, Nightmare
from fox_magic import Foxfire, FoxSummon, SpiritFox, Talisman, TalismanSeal, draw_comet
from midboss import (BROOM_FRAME_W, FLEE_ESCAPE_ANGLE, FLEE_FPS, FLEE_TRAIL_INTERVAL,
                     FLEE_TRAIL_OPACITY, FLEE_TRAIL_TIME, PANIC_IMAGE)
from monster import SWORDSMAN_BLOCK_FX_SCALE, SWORDSMAN_CLASH_H, Monster
from player import Flash
from skill_window import SkillGainWindow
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
        if self.hp <= 0:
            return
        if self.state != 'wait':
            self.think(dt * self.time_rate())
        elif self.x - self.player.x <= config.BOSS_ENGAGE_GAP:
            self.player.enter_boss_fight(self)
            self.on_engage()

    def on_engage(self):
        self.enter('intro', config.BOSS_INTRO_TIME)
        sound.play(f'boss_intro_{self.player.stage + 1}')

    def letterbox(self):
        return 0

    def music(self):
        """보스전 배경음. 등장 연출 동안에는 등장음이 들리게 끈다."""
        return None if self.state in ('intro', 'cutscene') else self.MUSIC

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

    def time_rate(self):
        """동작 속도 배율. 분노한 보스가 빨라질 때 바꾼다."""
        return 1

    def damage_rate(self):
        return 1

    def holds_player(self):
        return False

    def hides_player(self):
        """플레이어를 그리지 않는지. 최종 보스의 잔상 섬광전에서 두 검사가 잔상만 남기고 사라질 때 쓴다."""
        return False

    def handle_event(self, event):
        """holds_player 동안 플레이어 대신 키 입력을 받는다."""
        pass

    def can_interact(self):
        """플레이어가 F로 상호작용할 것이 있는지. 마녀가 연 포털에 쓴다."""
        return False

    def on_damaged(self):
        pass

    def take_hit(self, damage, by_dash=False):
        self.hp -= damage * self.damage_rate()
        self.flash = config.BOSS_FLASH_TIME
        if self.hp > 0:
            self.player.play_hit_feedback(self, by_dash)
            self.on_damaged()
        else:
            self.defeat(by_dash)

    def lose_hp(self, amount):
        """방패와 갑옷을 무시하는 피해."""
        self.hp -= amount
        if self.hp > 0:
            self.on_damaged()
        else:
            self.defeat(False)

    def defeat(self, by_dash):
        # 초속발도의 잔상처럼 늦게 닿는 피해가 이미 쓰러진 보스에 다시 닿을 수 있다.
        if self.dead:
            return
        self.dead = True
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
            self.clear_stage()
        self.player.freeze(config.BOSS_DEATH_HIT_STOP)
        self.player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
        sound.play('boss_death')
        self.burst()

    def clear_stage(self):
        self.player.cleared = True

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
        self.take_hit(record.stat('attack'))

    def block_slash(self, x, y):
        """베기를 튕겨내고 (x, y)에 방패를 띄운다."""
        self.player.freeze(config.BOSS_BLOCK_HIT_STOP)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        effect = Effect('shield-block', x, y, scale=config.BOSS_BLOCK_FX_SCALE, flip=self.player.x < self.x)
        sound.play_at('boss_block', x, self.player.camera)
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def on_dash_hit(self):
        self.take_hit(record.stat('attack') * config.DASH_DAMAGE_RATIO, by_dash=True)

    def on_dive_hit(self):
        self.take_hit(record.stat('attack') * config.DIVE_BOSS_DAMAGE_RATIO)

    def on_wave_hit(self, wave):
        self.take_hit(wave.boss_damage)

    def on_iai_hit(self, damage):
        self.take_hit(damage, by_dash=True)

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
    MUSIC = 'boss1'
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

    def music(self):
        # 처형하는 동안은 음악을 끄고 칼과 방패 소리만 들려준다.
        return None if self.dead else super().music()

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
            sound.play('heavy_swing')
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
        sound.play('sword_shatter')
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
        sound.play_at('charge_rush', self.x, self.player.camera)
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
        sound.play_at('land_heavy', self.x, self.player.camera)
        self.charge_box = None
        self.enter('charge_recover', config.BOSS_CHARGE_RECOVER)

    def burst_dust(self, x, scale):
        effect = Effect(WARDEN_CHARGE_FX, x, self.y, scale=scale)
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def next_state(self):
        if self.state == 'windup':
            # 이펙트의 망치가 그림의 망치가 바닥에 닿는 자리에 떨어지게 앞으로 옮긴다. 분노나 둔화에도 타격 시점이 맞게 같은 빠르기로 재생한다.
            fx_x = self.x + self.facing * config.BOSS_SMASH_FX_X
            sound.play_at('heavy_swing', self.x, self.player.camera)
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
        sound.play_at('quake', origin, self.player.camera)
        for x, w, h, t in config.BOSS_THORNS:
            self.add_hazard(GroundHazard(self, origin + self.facing * x * scale, w * scale, h * scale, t))

    def quake(self):
        """방패로 땅을 찍어 플레이어가 선 자리와 양옆에서 바위가 솟게 한다. 바닥이 빛나며 갈라지는 동안 옆으로 비키거나 뛰어넘는다."""
        self.player.camera.shake(config.BOSS_QUAKE_SHAKE_TIME, config.BOSS_QUAKE_SHAKE_AMP)
        sound.play('quake')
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
        sound.play_at('shockwave', front, self.player.camera)
        effect = Effect('ground-slam', front, self.y, speed=config.BOSS_WAVE_FX_SPEED)
        game_world.add_object(effect, game_world.LAYER_EFFECT)
        self.add_attack(FloorWave(front, self.y, config.BOSS_WAVE_SPEED * self.time_rate(), self.facing, self.player.camera))

    def slam(self):
        hit = self.smash['hits'][0]
        self.player.freeze(hit['freeze'] * config.BOSS_HIT_STOP_RATIO)
        self.player.camera.shake(hit['shake'], hit['amp'] * config.SPRITE_SCALE)
        left, right = self.front_span(config.BOSS_STRIKE_REACH)
        self.add_attack(AttackBox(left, self.y, right, self.y + config.BOSS_STRIKE_H))
        sound.play_at('slam', self.x, self.player.camera)

    def time_rate(self):
        return super().time_rate() * (config.BOSS_RAGE_SPEED if self.raging else 1)

    def damage_rate(self):
        if self.state == 'groggy':
            return config.BOSS_GROGGY_DAMAGE_RATE
        return 1 if self.state in ('recover', 'charge_recover') else config.BOSS_ARMOR_DAMAGE_RATE

    def on_damaged(self):
        if not self.raging and self.hp <= self.MAX_HP * config.BOSS_RAGE_HP_RATIO:
            self.raging = True
            sound.play('rage')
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
    """보스를 쓰러뜨린 뒤 이어지는 연출. 쓰러진 몸에서 빛(holy/sunburst)이 떠오르고, 플레이어가 걸어가 F로 획득하면
    빛이 플레이어에게 빨려 들어간 뒤 빛기둥(holy/holy-pillar)이 내리꽂혀 다음 스테이지 모습으로 바뀐다.
    스테이지 1은 그 기세에 장벽이 무너져 차원 절단 없이 다음 스테이지로 간다. 장벽이 없는 스테이지 2는 바뀐 뒤 on_end를 부른다.
    start_time만큼 지난 채로 시작하면 빛이 그만큼 빨리 떠오른다."""

    def __init__(self, player, x, y, wall, on_end=None, start_time=0, end_time=config.ASCEND_END_TIME, flash=True):
        self.player = player
        # 빛을 다 빨아들인 뒤 연출을 마칠 때까지의 시간(초)과, 모습이 바뀌는 순간 화면이 번쩍이는지
        self.end_time = end_time
        self.flash = flash
        self.x = x
        self.y = y
        self.wall = wall
        self.on_end = on_end
        # 'fall'은 몸이 쓰러지는 중, 'ready'는 빛을 획득하기를 기다리는 중, 'rise'는 빛을 빨아들이고 빛기둥 속에서 바뀌는 중이다.
        self.state = 'fall'
        self.time = start_time
        self.light = None

    def in_reach(self):
        return self.state == 'ready' and abs(self.player.x - self.x) <= config.ASCEND_REACH

    def collect(self):
        player = self.player
        player.relic = None
        # 빛을 빨아들이고 빛줄기가 내리꽂힐 때까지 칼을 머리 위로 들어 올린다.
        player.play_execution('charge', player.x, player.y, player.facing, duration=config.ASCEND_ABSORB_TIME + config.ASCEND_PILLAR_HIT)
        sound.play('relic')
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
                sound.play('spirit_chime')
                game_world.add_object(self.light, game_world.LAYER_EFFECT)
                player.relic = self
            if reached(config.ASCEND_FREE_TIME):
                # 처형을 마친 수문장전과 달리 마녀전에서는 플레이어가 이미 자유롭다.
                if player.state is player.execute_state:
                    player.end_execution()
                self.state = 'ready'
        elif self.state == 'rise':
            if self.light:
                self.absorb()
            player.glow = self.glow()
            if reached(config.ASCEND_ABSORB_TIME + config.ASCEND_PILLAR_HIT):
                player.evolve(self.flash)
                player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
                if self.wall:
                    self.wall.shatter()
            if reached(config.ASCEND_ABSORB_TIME + self.end_time):
                player.end_execution()
                game_world.remove_object(self)
                if self.on_end:
                    self.on_end()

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
WITCH_FRAME_W = 384
WITCH_SCALE = 1.5
WITCH_CENTER_Y = 92.25
# 시전은 6프레임을 한 번만 재생하고 마지막 프레임(손을 앞으로 내민 모습)에 멈춰 겨누는 동안 유지한다.
# 첫 등장(꼬리를 펼침), 부적 던지기(부채를 휘두름), 처치(무릎 꿇음)도 한 번 재생하고 마지막 프레임에 멈춘다.
WITCH_FPS = {'float': 8, 'cast': 10, 'appear': 8, 'throw': 12, 'defeat': 8}
WITCH_HOLD = ('cast', 'appear', 'throw', 'defeat')
WITCH_DEATH_FPS = 8
# 도망쳐 숨는 동안 빼 두는 충돌 그룹. 보스는 ChunkManager.add_monster가 이 그룹들에 넣는다.
WITCH_COLLISION_GROUPS = ('player:monster', 'sword:monster', 'shard:monster')


# 검붉은 갑옷 사무라이 그림(tools/make_exec_art.py / tools/make_stage3_art.py).
# 1페이즈(대검)와 2페이즈(검이 부서진 뒤 맨주먹 폭주) 모두 같은 캔버스(298x208, 발 위치 일치)를 쓴다.
EXEC_FRAME_W = 298
EXEC_SCALE = 1.5
EXEC_CENTER_Y = 151
EXEC_FPS = {'idle': 6, 'walk': 12, 'windup': 8, 'low': 8, 'high': 8, 'recover': 5, 'groggy': 3}
EXEC_FIST_FPS = {'idle': 8, 'walk': 11, 'windup': 10, 'punch': 12, 'uppercut': 12, 'slam': 10, 'recover': 6, 'groggy': 4}
EXEC_DEATH_FPS = 8
EXEC_PHASE1_SPRITE = {
    'wait': 'idle', 'intro': 'idle', 'walk': 'walk', 'duel': 'windup',
    'combo_windup': 'windup', 'recover': 'recover', 'groggy': 'groggy',
    'pillar_windup': 'windup', 'pillar_slam': 'groggy', 'pillar_after': 'recover',
    'wave_windup': 'windup', 'wave_gap': 'high', 'wave_recover': 'recover',
    'lunge_windup': 'windup', 'lunge': 'low',
    'shatter_build': 'groggy',
}
EXEC_PHASE2_SPRITE = {
    'wait': 'idle', 'intro': 'idle', 'walk': 'walk', 'duel': 'windup',
    'shatter_roar': 'slam', 'recover': 'recover', 'groggy': 'groggy',
    'fist_windup': 'windup',
    'dive_windup': 'slam', 'dive_rise': 'uppercut', 'dive_track': 'slam',
    'dive_lock': 'slam', 'dive_fall': 'slam', 'dive_recover': 'slam',
    'earth_windup_1': 'windup', 'earth_slam_1': 'slam',
    'earth_windup_2': 'windup', 'earth_slam_2': 'slam',
    'fist_wave_windup': 'windup', 'fist_wave_fire': 'punch',
}
EXEC_COMBO = ('low', 'high', 'cleave')
EXEC_PHASE1_PATTERN = ('pillar_slam', 'sword_combo', 'blade_wave', 'lunge_cleave')
EXEC_PHASE2_PATTERN = ('fist_rush', 'meteor_dive', 'fist_wave', 'earthshaker')
EXEC_RECOVER_STATES = ('recover', 'pillar_after', 'wave_recover', 'dive_recover')
# 처치 연출 그림(tools/make_exec_finale_art.py). 위로 솟는 망토가 들어가게 다른 그림보다 높은 298x256 칸이고 발은 아래에서 8칸 위다.
EXEC_FIN_FRAME_H = 256
EXEC_FIN_CENTER_Y = (EXEC_FIN_FRAME_H / 2 - 8) * EXEC_SCALE + 1
EXEC_FIN_SPRITES = ('dive', 'divebody', 'fall', 'lunge')
# 보스를 오른쪽으로 돌려 세웠을 때 주먹이 있는 자리(발에서 앞으로, 위로 px). 맞부딪히기는 이 자리에서 불꽃이 튄다.
# 높은 주먹(punch)은 플레이어가 베어 올려(cut) 받고, 낮게 내려찍는 주먹(slam)은 가로로 베어(slash) 받는다.
EXEC_FIN_CLASHES = (('punch', 'cut', (94, 139)), ('slam', 'slash', (38, 40)), ('punch', 'guard_high', (94, 139)), ('slam', 'slash', (38, 40)))
# 맞부딪힐 때 플레이어가 주먹 앞에 서는 거리(px)
EXEC_FIN_PLAYER_REACH = 62
# 공중 자세(dive)의 주먹, 잘린 팔 가운데, 어깨 단면의 자리(발에서 앞으로, 위로 px)
EXEC_FIN_DIVE_FIST = (102, 120)
# 공중 자세에서 몸의 가장 낮은 곳이 발 기준점보다 높은 거리(px). 날아가던 몸이 이 높이로 땅에 닿으면 눕는다.
EXEC_FIN_DIVE_BOTTOM = 112
EXEC_FIN_ARM_CENTER = (94, 122)
EXEC_FIN_STUMP = (58, 156)
# 몸통을 가른 베기선 가운데의 높이(px)
EXEC_FIN_CUT_Y = 94
# 갈린 몸이 떨어지는 그림의 칸 너비. 윗몸 첫 프레임이 베기선을 따라 미끄러진 거리(앞이 +, 위가 +, px)와,
# 바닥에 누운 윗몸과 다리의 갈린 면이 발에서 등 쪽으로 떨어진 거리(px)
EXEC_FIN_FALL_FRAME_W = 256
EXEC_FIN_SLIDE = (27, 3)
EXEC_FIN_UPPER_REST_X = 41
EXEC_FIN_LOWER_REST_X = 22
EXEC_BLOOD_COLORS = ((196, 18, 30), (140, 10, 20), (232, 46, 46), (90, 6, 12))
EXEC_BANNER_GOLD = (255, 212, 96)
EXEC_BANNER_CRIMSON = (255, 86, 86)
EXEC_BANNER_SUB = (255, 224, 216)


class AbyssFlamePillar:
    """심연의 집행자가 대검이나 주먹으로 땅을 내리찍어 솟게 하는 붉은 불기둥."""

    def __init__(self, boss, x, delay=0.0):
        self.boss = boss
        self.x = x
        self.warning = config.EXEC_PILLAR_WARNING + delay
        self.time = 0
        self.fx_spawned = False
        self.dead = False

    def update(self, dt):
        self.time += dt
        if not self.fx_spawned and self.time >= max(0, self.warning - 0.52):
            self.fx_spawned = True
            game_world.add_object(Effect('abyss-flame-pillar', self.x, config.GROUND_TOP, speed=1.35), game_world.LAYER_EFFECT)
            sound.play_at('fire_burst', self.x, self.boss.player.camera)
        if self.time >= self.warning:
            self.dead = True
            self.boss.player.camera.shake(0.16, 6)
            hw = config.EXEC_PILLAR_W / 2
            self.boss.add_attack(AttackBox(self.x - hw, config.GROUND_TOP, self.x + hw,
                                           config.GROUND_TOP + config.EXEC_PILLAR_H, config.EXEC_PILLAR_HIT_TIME))
            game_world.remove_object(self)

    def draw(self, camera):
        hw = config.EXEC_PILLAR_W / 2
        sx = self.x - camera.x
        bottom = config.GROUND_TOP - 8 - camera.y
        ratio = min(1, self.time / max(0.01, self.warning))
        warn = get_image('assets/ui/warning.png')
        warn.opacify(0.15 + 0.28 * ratio)
        warn.draw_to_origin(sx - hw, config.GROUND_TOP - camera.y, config.EXEC_PILLAR_W, config.EXEC_PILLAR_H * 0.55)
        warn.opacify(1)
        draw_rectangle(sx - hw, bottom, sx + hw, bottom + 10, *EXEC_BANNER_CRIMSON, 255, True)


class AbyssBossWave:
    """심연의 집행자가 대검으로 날리는 붉은 검기 파동. 'low'는 점프(W), 'high'는 슬라이딩(S)으로 피한다."""

    def __init__(self, x, direction, kind, camera):
        self.x = x
        self.direction = direction
        self.camera = camera
        self.time = 0
        self.w, self.bottom, self.top = config.LORD_WAVE_LOW if kind == 'low' else config.LORD_WAVE_HIGH
        self.strip = Strip('assets/monster/abyss_wave.png', 160, 1.45)
        self.dead = False

    def update(self, dt):
        self.time += dt
        self.x += self.direction * config.EXEC_WAVE_SPEED * dt
        left = self.camera.base_x - self.w
        if not left <= self.x <= left + config.SCREEN_W + 2 * self.w:
            self.dead = True
            game_world.remove_object(self)

    def draw(self, camera):
        y = config.GROUND_TOP + (self.bottom + self.top) / 2
        self.strip.draw(int(self.time * 14) % self.strip.count, self.x - camera.x, y - camera.y, flip=self.direction < 0)

    def get_bb(self):
        return self.x - self.w / 2, config.GROUND_TOP + self.bottom, self.x + self.w / 2, config.GROUND_TOP + self.top

    def handle_collision(self, group, other):
        pass


class FistWave:
    """폭주한 집행자가 맨주먹으로 쏘아 보내는 압축 화염 파동권."""

    def __init__(self, x, y, direction, speed, camera, w=config.EXEC_FIST_WAVE_W, h=config.EXEC_FIST_WAVE_H, scale=2.6):
        self.x = x
        self.y = y
        self.direction = direction
        self.speed = speed
        self.camera = camera
        self.w = w
        self.h = h
        self.fx = Effect('exec-fist-wave', x, y, scale=scale, flip=direction < 0, loop=True)
        self.dead = False

    def update(self, dt):
        self.x += self.direction * self.speed * dt
        self.fx.x, self.fx.y = self.x, self.y
        self.fx.update(dt)
        left = self.camera.base_x - self.w
        if not left <= self.x <= left + config.SCREEN_W + 2 * self.w:
            self.dead = True
            game_world.remove_object(self)

    def draw(self, camera):
        self.fx.draw(camera)

    def get_bb(self):
        return self.x - self.w / 2, self.y - self.h / 2, self.x + self.w / 2, self.y + self.h / 2

    def handle_collision(self, group, other):
        pass


class SwordShard:
    """폭주 전환 시 부서진 대검 파편. 바닥에 튕기며 흩어진다."""

    def __init__(self, x, y):
        self.x = x + random.uniform(-24, 24)
        self.y = y + random.uniform(-16, 48)
        self.vx = random.uniform(-420, 420)
        self.vy = random.uniform(220, 620)
        self.w = random.randint(8, 22)
        self.h = random.randint(5, 12)
        self.life = random.uniform(0.9, 1.45)
        self.color = random.choice(((235, 48, 54), (255, 138, 72), (62, 16, 22), (255, 220, 175)))

    def update(self, dt):
        self.life -= dt
        if self.life <= 0:
            game_world.remove_object(self)
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy -= 1350 * dt
        if self.y < config.GROUND_TOP + 4:
            self.y = config.GROUND_TOP + 4
            self.vy = abs(self.vy) * 0.42
            self.vx *= 0.72

    def draw(self, camera):
        sx, sy = self.x - camera.x, self.y - camera.y
        draw_rectangle(sx - self.w / 2, sy - self.h / 2, sx + self.w / 2, sy + self.h / 2, *self.color, 255, True)


class BloodDrop(SwordShard):
    """처치 연출에서 튀는 핏방울. 부서진 대검 파편처럼 바닥에 튕기며 흩어진다."""

    def __init__(self, x, y, vx=0, vy=0):
        super().__init__(x, y)
        self.vx = self.vx * 0.5 + vx
        self.vy = self.vy * 0.6 + vy
        self.w = self.h = random.randint(3, 7)
        self.color = random.choice(EXEC_BLOOD_COLORS)


def spill_blood(x, y, count, vx=0, vy=0):
    for _ in range(count):
        game_world.add_object(BloodDrop(x, y, vx, vy), game_world.LAYER_EFFECT)


class SeveredArm:
    """처치 연출에서 공중에서 잘려 피를 흩뿌리며 돌다가 바닥에 떨어져 놓이는 집행자의 팔."""

    def __init__(self, x, y, vx, vy, flip):
        self.strip = Strip('assets/monster/exec_fin_arm.png', get_image('assets/monster/exec_fin_arm.png').w, EXEC_SCALE)
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.flip = flip
        self.angle = 0
        self.spin = config.EXEC_FIN_ARM_SPIN * (1 if flip else -1)
        self.landed = False
        self.blood_timer = 0

    def update(self, dt):
        if self.landed:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy -= config.EXEC_FIN_GRAVITY * dt
        self.angle += self.spin * dt
        self.blood_timer -= dt
        if self.blood_timer <= 0:
            self.blood_timer = config.EXEC_FIN_BLOOD_INTERVAL
            spill_blood(self.x, self.y, 2)
        floor = config.GROUND_TOP + self.strip.image.h * EXEC_SCALE / 3
        if self.y <= floor:
            self.y = floor
            self.landed = True
            spill_blood(self.x, floor, 8, vy=120)

    def draw(self, camera):
        self.strip.draw(0, self.x - camera.x, self.y - camera.y, flip=self.flip, angle=self.angle)


class TorsoSplit:
    """초속발도에 몸통이 갈린 집행자. 윗몸은 베기선을 따라 뒤로 미끄러지다 떨어져 바닥에 눕고,
    아랫몸은 잠시 버티다 무릎이 꺾여 뒤로 넘어가 눕는다. (x, y)는 발이다.
    두 그림은 오른쪽을 보는 256 칸이고, 발은 아래에서 8칸 위, 보스의 발은 칸 가운데다."""

    def __init__(self, x, y, facing, camera):
        self.upper = Strip('assets/monster/exec_fin_upper_fall.png', EXEC_FIN_FALL_FRAME_W, EXEC_SCALE)
        self.lower = Strip('assets/monster/exec_fin_lower_fall.png', EXEC_FIN_FALL_FRAME_W, EXEC_SCALE)
        self.x, self.y = x, y
        self.facing = facing
        self.time = 0
        self.camera = camera
        self.upper_landed = self.lower_landed = False
        self.blood_timer = 0

    def frame(self, durations):
        t = self.time
        for i, duration in enumerate(durations):
            if t < duration:
                return i
            t -= duration
        return len(durations)

    def back_x(self, offset):
        """발에서 등 쪽으로 offset만큼 떨어진 x."""
        return self.x - self.facing * offset

    def land(self, offset):
        x = self.back_x(offset)
        game_world.add_object(Effect('heavy-landing', x, self.y, scale=config.EXEC_FIN_LAND_DUST_SCALE), game_world.LAYER_EFFECT)
        sound.play_at('land_heavy', x, self.camera)
        spill_blood(x, self.y + 12, 10, vy=110)
        self.camera.shake(*config.EXEC_FIN_LAND_SHAKE)

    def update(self, dt):
        self.time += dt
        if not self.upper_landed and self.frame(config.EXEC_FIN_UPPER_FALL) >= config.EXEC_FIN_UPPER_LAND_FRAME:
            self.upper_landed = True
            self.land(EXEC_FIN_UPPER_REST_X)
        if not self.lower_landed and self.frame(config.EXEC_FIN_LOWER_FALL) >= config.EXEC_FIN_LOWER_LAND_FRAME:
            self.lower_landed = True
            self.land(EXEC_FIN_LOWER_REST_X)
        # 윗몸이 미끄러지는 동안 베기선에서 피가 쏟아진다.
        self.blood_timer -= dt
        if self.time < config.EXEC_FIN_UPPER_FALL[0] and self.blood_timer <= 0:
            self.blood_timer = config.EXEC_FIN_BLOOD_INTERVAL
            spill_blood(self.x, self.y + EXEC_FIN_CUT_Y, 3, vy=160)

    def slide_offset(self):
        """윗몸 첫 프레임은 다 미끄러진 자리에 그려져 있다. 미끄러지기 전에는 베기선 자리로 되돌려 그린다."""
        rest = max(0, 1 - self.time / config.EXEC_FIN_UPPER_FALL[0])
        return self.facing * EXEC_FIN_SLIDE[0] * rest, EXEC_FIN_SLIDE[1] * rest

    def draw(self, camera):
        flip = self.facing < 0
        x, y = self.x - camera.x, self.y + EXEC_FIN_CENTER_Y - camera.y
        self.lower.draw(self.frame(config.EXEC_FIN_LOWER_FALL), x, y, flip=flip)
        dx, dy = self.slide_offset()
        self.upper.draw(self.frame(config.EXEC_FIN_UPPER_FALL), x + dx, y + dy, flip=flip)


class Executor(Boss):
    """스테이지 3 최종 보스 '심연의 집행자'.
    1페이즈(100~50%): 대검으로 바닥을 내려찍어 불기둥을 생성하고, 대검 3연격·검기 파동·돌진 베기로 압박한다.
    폭주 전환(50%): 심연의 힘에 대검이 산산조각 나고, 불타는 맨주먹 격투 페이즈로 돌입한다!
    2페이즈(50~0%): 질풍 3연권(정권·훅·폭발 어퍼컷), 유성 강하권(도약 후 추적 낙하 충격파),
                    대지 분쇄 연타(양방향 충격파 + 불기둥), 심연 파동권(일섬 파훼 가능!), 15% 최후의 일격(불릿 타임).
    """
    TELEGRAPH_STATES = (
        'combo_windup', 'pillar_windup', 'wave_windup', 'lunge_windup',
        'fist_windup', 'dive_windup', 'earth_windup_1', 'earth_windup_2', 'fist_wave_windup',
    )
    NAME = '심연의 집행자'
    MUSIC = 'boss3'
    MAX_HP = config.EXEC_HP
    W = config.EXEC_W
    H = config.EXEC_H

    def __init__(self, x, y, player, wall):
        super().__init__(x, y, player, wall)
        self.pattern = 0
        self.combo_index = 0
        self.berserk = False
        self.duel_done = False
        self.rage_aura = None
        self.lunge_start_x = x
        self.lunge_end_x = x
        self.lunge_box = None
        self.fist_start_x = x
        self.fist_end_x = x
        self.dive_target_x = x
        self.fist_wave_kind = 'low'
        self.banner_text = ''
        self.banner_sub = ''
        self.banner_timer = 0
        self.sprites = {name: Strip(f'assets/monster/exec_{name}.png', EXEC_FRAME_W, EXEC_SCALE) for name in EXEC_FPS}
        self.flash_sprites = {name: Strip(f'assets/monster/exec_{name}_flash.png', EXEC_FRAME_W, EXEC_SCALE) for name in EXEC_FPS}
        self.fist_sprites = {name: Strip(f'assets/monster/exec_fist_{name}.png', EXEC_FRAME_W, EXEC_SCALE) for name in EXEC_FIST_FPS}
        self.fist_flash_sprites = {name: Strip(f'assets/monster/exec_fist_{name}_flash.png', EXEC_FRAME_W, EXEC_SCALE) for name in EXEC_FIST_FPS}
        self.fin_sprites = {name: Strip(f'assets/monster/exec_fin_{name}.png', EXEC_FRAME_W, EXEC_SCALE) for name in EXEC_FIN_SPRITES}
        # 처치 연출: 지금 맞부딪히는 차례, 보스가 날아가는 속도와 기운 각도, 연출 중에 그릴 그림('fist'면 주먹 격투 그림)과 프레임
        self.fin_clash = 0
        self.fin_vx = self.fin_vy = 0
        self.fin_angle = 0
        self.fin_from = (x, y)
        self.fin_to = (x, y)
        self.fin_sprite = None
        self.fin_frame = 0
        self.fin_name = 'idle'
        # 처치 연출이 바닥에 남긴 잘린 팔과 갈린 몸. 최종 보스가 등장하며 화면이 어두워질 때 치운다.
        self.remains = []

    def clamp_x(self, x):
        left = self.player.camera.base_x + self.W / 2 + 24
        right = self.arena_right() - self.W / 2 - 24
        return max(left, min(right, x))

    def show_banner(self, title, sub, duration=2.0):
        self.banner_text = title
        self.banner_sub = sub
        self.banner_timer = duration

    def time_rate(self):
        # 폭주 중에도 빈틈(recover, groggy)과 낙하 고정 예고(dive_lock)는 원래 길이를 보장해 공정한 회피·반격을 유지한다.
        if self.berserk and self.state not in (*EXEC_RECOVER_STATES, 'groggy', 'dive_lock', 'shatter_build', 'shatter_roar'):
            return super().time_rate() * config.EXEC_RAGE_SPEED
        return super().time_rate()

    def damage_rate(self):
        if self.state == 'groggy':
            return config.EXEC_GROGGY_DAMAGE_RATE
        if self.state in EXEC_RECOVER_STATES:
            return 1
        return config.EXEC_ARMOR_DAMAGE_RATE

    def in_shatter(self):
        return self.state in ('shatter_build', 'shatter_roar')

    def take_hit(self, damage, by_dash=False):
        if self.in_shatter() or self.hidden:
            return
        super().take_hit(damage, by_dash)

    def lose_hp(self, amount):
        if self.in_shatter() or self.hidden:
            return
        super().lose_hp(amount)

    def on_damaged(self):
        if not self.berserk and self.hp <= self.MAX_HP * config.EXEC_RAGE_HP_RATIO:
            self.begin_shatter()

    def on_dash_hit(self):
        # 폭주 파동권 준비 동작 중 일섬으로 꿰뚫으면 파훼 그로기가 터진다!
        if self.state == 'fist_wave_windup':
            self.player.camera.shake(0.3, 10)
            self.player.freeze(0.1)
            game_world.add_object(Effect('parry', self.x, self.y + self.H * 0.55, scale=2.4), game_world.LAYER_EFFECT)
            self.show_banner('파동권 파훼!', '빈틈이 크게 열렸다!', 1.3)
            sound.play_at('parry', self.x, self.player.camera)
            self.enter('groggy', config.EXEC_COUNTER_GROGGY)
        super().on_dash_hit()

    def begin_shatter(self):
        """HP 50%: 대검이 심연의 힘에 부서지며 맨주먹 폭주 페이즈로 전환한다."""
        self.hp = self.MAX_HP * config.EXEC_RAGE_HP_RATIO
        self.hidden = False
        self.y = config.GROUND_TOP
        self.lunge_box = None
        for attack in self.attacks:
            game_world.remove_object(attack)
        self.attacks.clear()
        self.face_player()
        self.player.camera.shake(0.45, 9)
        game_world.add_object(Effect('charge-up', 0, 0, self, scale=2.5), game_world.LAYER_EFFECT)
        self.show_banner('심연 폭주!', '대검이 한계를 넘어 부서지고 있다...', 1.8)
        sound.play('rage')
        self.enter('shatter_build', config.EXEC_SHATTER_BUILD_TIME)

    def shatter_sword(self):
        self.berserk = True
        self.pattern = 0
        self.combo_index = 0
        camera = self.player.camera
        camera.shake(0.55, 14)
        sound.play('sword_shatter')
        self.player.freeze(0.14)
        blade_x = self.x + self.facing * 80
        blade_y = self.y + 80
        game_world.add_object(Effect('abyss-explosion', blade_x, blade_y, scale=2.8), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('impact-frame', camera.base_x + config.SCREEN_W / 2, camera.y + config.SCREEN_H / 2,
                                     speed=config.IMPACT_FRAME_SPEED, scale=config.IMPACT_FRAME_SCALE), game_world.LAYER_EFFECT)
        for _ in range(14):
            game_world.add_object(SwordShard(blade_x, blade_y), game_world.LAYER_EFFECT)
        self.rage_aura = Effect('exec-rage-flames', 0, 0, self, scale=2.0, loop=True)
        self.show_banner('폭주 · 대검 파쇄!', '검을 버리고 맨주먹으로 달려든다!', 2.2)
        self.enter('shatter_roar', config.EXEC_SHATTER_ROAR_TIME)

    def defeat(self, by_dash):
        self.rage_aura = None
        self.hidden = False
        self.y = config.GROUND_TOP
        super().defeat(by_dash)

    # ---- 처치 연출 ----
    # HP를 다 깎으면 바로 쓰러지지 않는다. 주먹과 칼이 몇 번 맞부딪히고(fin_clash), 보스가 왼쪽 위로 뛰어올라(fin_leap)
    # 주먹을 내리꽂으면 오른쪽 아래의 플레이어가 베어 올려 맞받는다(fin_dive, 슬로 모션). 공중에서 팔이 잘려 보스와 팔이 피를 뿌리며
    # 떨어지고(fin_fly, fin_down), 보스가 일어나(fin_rise) 남은 팔로 달려들면(fin_lunge) 플레이어가 초속발도로 몸통을 가른다(fin_iai, fin_split).

    def holds_player(self):
        return self.dead

    def fall(self, by_dash):
        self.kill_by_dash = by_dash
        self.berserk = True
        self.banner_timer = 0
        player = self.player
        player.cancel_wave_charge()
        player.freeze(config.BOSS_DEATH_HIT_STOP)
        player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
        # 왼쪽의 보스와 오른쪽의 플레이어가 마주 서게 한다.
        self.x = player.camera.base_x + config.EXEC_FIN_BOSS_X
        self.y = config.GROUND_TOP
        self.facing = 1
        self.fin_clash = 0
        self.start_clash()

    def finish_fall(self):
        """몸통을 가른 뒤 갈린 몸이 쓰러질 때 보스전을 끝낸다. 갈린 몸(TorsoSplit)은 그대로 남는다.
        플레이어는 보스를 등진 채 칼을 넣은 자세로 남는다(보스전이 끝나면 오른쪽을 보게 되므로 되돌린다)."""
        super().fall(self.kill_by_dash)
        self.player.facing = -1

    def die(self):
        game_world.remove_object(self)

    def clear_stage(self):
        # 집행자 뒤에는 최종 보스가 기다린다.
        self.player.route.start_final(self.remains)

    def burst(self):
        pass

    def fin_point(self, offset):
        """보스의 발에서 보는 쪽으로 offset(앞, 위)만큼 떨어진 자리."""
        return self.x + self.facing * offset[0], self.y + offset[1]

    def start_clash(self):
        name, animation, fist = EXEC_FIN_CLASHES[self.fin_clash]
        self.fin_sprite, self.fin_name = 'fist', name
        fist_x, fist_y = self.fin_point(fist)
        # 주먹이 나가는 순간 플레이어가 잔상을 남기며 주먹 앞으로 파고들어 칼로 받는다.
        self.player.play_execution(animation, fist_x + EXEC_FIN_PLAYER_REACH, config.GROUND_TOP, -1, config.EXEC_FIN_CLASH_TIME)
        self.player.freeze(config.EXEC_FIN_CLASH_HIT_STOP)
        self.player.camera.shake(*config.EXEC_FIN_CLASH_SHAKE)
        sound.play('duel_clash')
        game_world.add_object(Effect('parry-red', fist_x, fist_y - SWORDSMAN_CLASH_H * SWORDSMAN_BLOCK_FX_SCALE,
                                     scale=SWORDSMAN_BLOCK_FX_SCALE, flip=True), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('hit-spark', fist_x, fist_y, speed=2), game_world.LAYER_EFFECT)
        self.enter('fin_clash', config.EXEC_FIN_CLASH_TIME)

    def start_leap(self):
        player = self.player
        self.fin_sprite, self.fin_name = 'fist', 'windup'
        self.fin_from = (self.x, self.y)
        self.fin_to = (self.x - config.EXEC_FIN_LEAP_BACK, self.y + config.EXEC_FIN_LEAP_HEIGHT)
        # 플레이어는 오른쪽 아래에서 낮게 웅크려 칼자루를 잡는다.
        player.play_execution('charge', self.x + config.EXEC_FIN_PLAYER_X, config.GROUND_TOP, -1, config.EXEC_FIN_LEAP_TIME)
        game_world.add_object(Effect('exec-ground-slam', self.x, self.y, speed=1.6, scale=1.6), game_world.LAYER_EFFECT)
        sound.play_at('slam', self.x, self.player.camera)
        self.enter('fin_leap', config.EXEC_FIN_LEAP_TIME)

    def start_dive(self):
        player = self.player
        self.fin_sprite, self.fin_name, self.fin_frame = 'dive', 'dive', 0
        # 주먹 끝이 플레이어가 베어 올린 칼끝에 닿는 자리까지 내리꽂는다.
        impact_x, impact_y = player.x - config.EXEC_FIN_IMPACT_X, config.GROUND_TOP + config.EXEC_FIN_IMPACT_Y
        self.fin_from = (self.x, self.y)
        self.fin_to = (impact_x - EXEC_FIN_DIVE_FIST[0], impact_y - EXEC_FIN_DIVE_FIST[1])
        player.play_execution('cut', player.x, player.y, -1, config.EXEC_FIN_DIVE_TIME)
        player.slow_motion(*config.EXEC_FIN_SLOW)
        self.enter('fin_dive', config.EXEC_FIN_DIVE_TIME)

    def sever_arm(self):
        """공중에서 맞부딪힌 주먹째 팔이 잘린다. 팔은 위로 튀어 돌며 떨어지고, 보스는 피를 뿌리며 뒤로 날아간다."""
        player = self.player
        camera = player.camera
        fist_x, fist_y = self.fin_point(EXEC_FIN_DIVE_FIST)
        player.freeze(config.EXEC_FIN_IMPACT_HIT_STOP)
        camera.shake(*config.EXEC_FIN_IMPACT_SHAKE)
        sound.play('kill_perfect')
        game_world.add_object(Flash(*config.EXEC_FIN_IMPACT_FLASH), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('crit-hit', fist_x, fist_y - config.EXEC_FIN_CRIT_PIVOT * config.EXEC_FIN_CRIT_SCALE,
                                     scale=config.EXEC_FIN_CRIT_SCALE, flip=True), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('impact-frame', camera.base_x + config.SCREEN_W / 2, camera.y + config.SCREEN_H / 2,
                                     speed=config.IMPACT_FRAME_SPEED, scale=config.IMPACT_FRAME_SCALE), game_world.LAYER_EFFECT)
        arm_x, arm_y = self.fin_point(EXEC_FIN_ARM_CENTER)
        arm = SeveredArm(arm_x, arm_y, *config.EXEC_FIN_ARM_VELOCITY, flip=self.facing > 0)
        game_world.add_object(arm, game_world.LAYER_MONSTER)
        self.remains.append(arm)
        stump_x, stump_y = self.fin_point(EXEC_FIN_STUMP)
        game_world.add_object(Effect('blood-spray', stump_x, stump_y, scale=2, flip=True), game_world.LAYER_EFFECT)
        spill_blood(stump_x, stump_y, 14, vy=200)
        self.fin_sprite, self.fin_name, self.fin_frame = 'divebody', 'divebody', 0
        self.fin_vx, self.fin_vy = config.EXEC_FIN_FLY_VELOCITY
        self.fin_angle = 0
        self.enter('fin_fly')

    def land_down(self):
        self.y = config.GROUND_TOP
        self.fin_angle = 0
        self.fin_sprite, self.fin_name, self.fin_frame = 'fall', 'fall', 3
        # 쓰러지는 그림은 왼쪽을 보고 뒤로 넘어가 머리가 왼쪽에 놓이므로, 플레이어 반대쪽으로 날아가 눕도록 뒤집지 않고 그린다.
        # 일어나 달려들 때 다시 플레이어 쪽을 본다.
        self.facing = -1
        self.player.camera.shake(*config.EXEC_FIN_LAND_SHAKE)
        game_world.add_object(Effect('heavy-landing', self.x, self.y, scale=1.6), game_world.LAYER_EFFECT)
        sound.play_at('land_heavy', self.x, self.player.camera)
        stump_x, _ = self.fin_point(EXEC_FIN_STUMP)
        game_world.add_object(Effect('blood-spray', stump_x, self.y + 30, scale=2, flip=True), game_world.LAYER_EFFECT)
        spill_blood(stump_x, self.y + 30, 12, vy=150)
        self.enter('fin_down', config.EXEC_FIN_DOWN_TIME)

    def start_iai(self):
        """남은 팔로 달려드는 보스를 플레이어가 초속발도로 지나치며 벤다. 보스는 그 자리에 굳고, 칼을 다 넣으면 몸통이 갈린다."""
        player = self.player
        cut_y = self.y + EXEC_FIN_CUT_Y
        player.play_execution('sheathe', self.x - config.EXEC_FIN_IAI_PASS, config.GROUND_TOP, -1, config.IAI_SHEATHE_TIME)
        player.freeze(config.IAI_HIT_STOP)
        player.camera.shake(*config.IAI_CLICK_SHAKE)
        game_world.add_object(Effect('skill-iai-cut', self.x, cut_y, scale=config.IAI_CUT_SCALE, flip=True), game_world.LAYER_EFFECT)
        sound.play('iai_draw')
        self.enter('fin_iai', config.IAI_SHEATHE_TIME)

    def split_torso(self):
        player = self.player
        player.freeze(config.IAI_CLICK_HIT_STOP)
        player.camera.shake(*config.EXEC_FIN_SPLIT_SHAKE)
        sound.play('iai_slice')
        game_world.add_object(Flash(*config.IAI_CLICK_FLASH), game_world.LAYER_EFFECT)
        player.slow_motion(*config.EXEC_FIN_SPLIT_SLOW)
        cut_y = self.y + EXEC_FIN_CUT_Y
        for dx in (-30, 0, 30):
            game_world.add_object(Effect('blood-spray', self.x + dx, cut_y, scale=2.2, flip=dx < 0), game_world.LAYER_EFFECT)
        spill_blood(self.x, cut_y, 24, vy=240)
        torso = TorsoSplit(self.x, self.y, self.facing, player.camera)
        game_world.add_object(torso, game_world.LAYER_MONSTER)
        self.remains.append(torso)
        self.hidden = True
        self.enter('fin_split', config.EXEC_FIN_SPLIT_TIME)

    def move_between(self, ease):
        t = min(1, self.time / self.timer)
        k = 1 - (1 - t) ** 2 if ease == 'out' else t * t
        self.x = self.fin_from[0] + (self.fin_to[0] - self.fin_from[0]) * k
        self.y = self.fin_from[1] + (self.fin_to[1] - self.fin_from[1]) * k
        return t >= 1

    def update(self, dt):
        if not self.dead:
            super().update(dt)
            return
        self.time += dt
        self.flash = max(0, self.flash - dt)
        state = self.state
        if state == 'fin_leap':
            if self.move_between('out'):
                self.start_dive()
        elif state == 'fin_dive':
            if self.move_between('in'):
                self.sever_arm()
        elif state == 'fin_fly':
            self.x += self.fin_vx * dt
            self.y += self.fin_vy * dt
            self.fin_vy -= config.EXEC_FIN_GRAVITY * dt
            self.fin_angle += config.EXEC_FIN_FLY_SPIN * dt
            if self.fin_vy < 0 and self.y + EXEC_FIN_DIVE_BOTTOM <= config.GROUND_TOP:
                self.land_down()
        elif state == 'fin_rise':
            # 누운 자세(마지막 프레임)에서 거꾸로 재생해 일어선다.
            self.fin_frame = 3 - min(3, int(self.time / config.EXEC_FIN_RISE_TIME * 4))
            if self.time >= config.EXEC_FIN_RISE_TIME:
                self.fin_sprite, self.fin_name, self.fin_frame = 'lunge', 'lunge', 0
                self.facing = 1
                self.enter('fin_lunge', config.EXEC_FIN_LUNGE_TIME)
        elif state == 'fin_lunge':
            self.x += config.EXEC_FIN_LUNGE_SPEED * dt
            self.fin_frame = min(3, int(self.time / config.EXEC_FIN_LUNGE_TIME * 4))
            if self.time >= config.EXEC_FIN_LUNGE_TIME:
                self.start_iai()
        else:
            self.timer -= dt
            if self.timer > 0:
                return
            if state == 'fin_clash':
                self.fin_clash += 1
                if self.fin_clash < len(EXEC_FIN_CLASHES):
                    self.start_clash()
                else:
                    self.start_leap()
            elif state == 'fin_down':
                self.enter('fin_rise', config.EXEC_FIN_RISE_TIME)
            elif state == 'fin_iai':
                self.split_torso()
            elif state == 'fin_split':
                self.finish_fall()

    def draw_finale(self, camera):
        if self.hidden:
            return
        flip = self.facing > 0
        if self.fin_sprite == 'fist':
            sprite = self.fist_sprites[self.fin_name]
            sprite.draw(min(int(self.time * EXEC_FIST_FPS[self.fin_name]), sprite.count - 1),
                        self.x - camera.x, self.y + EXEC_CENTER_Y - camera.y, flip=flip)
            return
        angle = self.fin_angle * self.facing
        self.fin_sprites[self.fin_name].draw(self.fin_frame, self.x - camera.x, self.y + EXEC_FIN_CENTER_Y - camera.y, flip=flip, angle=angle)

    def think(self, dt):
        self.banner_timer = max(0, self.banner_timer - dt)
        self.attacks = [a for a in self.attacks if not getattr(a, 'dead', False) and getattr(a, 'timer', 1) > 0]
        if self.rage_aura:
            self.rage_aura.update(dt)
        if self.state == 'walk':
            self.walk(dt)
        elif self.state == 'lunge':
            self.update_lunge(dt)
        elif self.state == 'fist_strike':
            self.update_fist_strike(dt)
        elif self.state == 'dive_rise':
            self.update_dive_rise(dt)
        elif self.state == 'dive_track':
            self.update_dive_track(dt)
        elif self.state == 'dive_fall':
            self.update_dive_fall(dt)
        elif self.state != 'duel':
            self.timer -= dt
            if self.timer <= 0:
                self.next_state()

    def start_duel(self):
        """마지막 패턴(HP 15%). 불릿 타임에서 J+K 동시 입력으로 최후의 일격을 맞받아친다."""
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
        if self.berserk and not self.duel_done and self.hp <= self.MAX_HP * config.EXEC_DUEL_HP_RATIO:
            self.start_duel()
            return
        self.face_player()
        dist = abs(self.x - self.player.x)
        if not self.berserk:
            attack = EXEC_PHASE1_PATTERN[self.pattern % len(EXEC_PHASE1_PATTERN)]
            # 너무 멀 때 근접 삼연격 대신 원거리 파동/돌진으로 전환해 지루한 걷기를 줄인다.
            if attack == 'sword_combo' and dist > 560:
                attack = 'blade_wave'
            if attack == 'sword_combo' and dist > config.EXEC_ATTACK_RANGE:
                self.x = self.clamp_x(self.x + self.facing * config.EXEC_WALK_SPEED * dt)
                return
            self.pattern = (self.pattern + 1) % len(EXEC_PHASE1_PATTERN)
            if attack == 'pillar_slam':
                self.enter('pillar_windup', config.EXEC_PILLAR_WINDUP)
            elif attack == 'sword_combo':
                self.combo_index = 0
                self.begin_sword_strike()
            elif attack == 'blade_wave':
                self.enter('wave_windup', config.EXEC_WAVE_WINDUP)
            else:
                self.enter('lunge_windup', config.EXEC_LUNGE_WINDUP)
        else:
            attack = EXEC_PHASE2_PATTERN[self.pattern % len(EXEC_PHASE2_PATTERN)]
            if attack == 'fist_rush' and dist > config.EXEC_FIST_RANGE:
                self.x = self.clamp_x(self.x + self.facing * config.EXEC_RAGE_WALK_SPEED * dt)
                return
            self.pattern = (self.pattern + 1) % len(EXEC_PHASE2_PATTERN)
            if attack == 'fist_rush':
                self.combo_index = 0
                self.begin_fist_strike()
            elif attack == 'meteor_dive':
                self.enter('dive_windup', config.EXEC_DIVE_WINDUP)
            elif attack == 'earthshaker':
                self.enter('earth_windup_1', config.EXEC_EARTH_WINDUP_1)
            else:
                self.fist_wave_kind = random.choice(('low', 'high'))
                game_world.add_object(Effect('charge-up', 0, 0, self, scale=1.8), game_world.LAYER_EFFECT)
                self.enter('fist_wave_windup', config.EXEC_FIST_WAVE_WINDUP)

    # ---- 1페이즈: 대검 스킬 ----

    def sword_strike_range(self, kind):
        if kind == 'low':
            return self.y, self.y + config.EXEC_LOW_H
        if kind == 'high':
            return self.y + config.EXEC_HIGH_BOTTOM, self.y + config.EXEC_HIGH_TOP
        return self.y, self.y + config.EXEC_CLEAVE_H

    def begin_sword_strike(self):
        self.face_player()
        kind = EXEC_COMBO[self.combo_index]
        windup = (config.EXEC_STRIKE_WINDUP, config.EXEC_HIGH_WINDUP, config.EXEC_CLEAVE_WINDUP)[self.combo_index]
        reach = config.EXEC_CLEAVE_REACH if kind == 'cleave' else config.EXEC_STRIKE_REACH
        bottom, top = self.sword_strike_range(kind)
        left, right = self.front_span(reach)
        self.add_hazard(StrikeWarning(left, bottom, right, top, windup))
        self.enter('combo_windup', windup)

    def do_sword_strike(self):
        kind = EXEC_COMBO[self.combo_index]
        reach = config.EXEC_CLEAVE_REACH if kind == 'cleave' else config.EXEC_STRIKE_REACH
        bottom, top = self.sword_strike_range(kind)
        left, right = self.front_span(reach)
        self.add_attack(AttackBox(left, bottom, right, top))
        if kind == 'cleave':
            self.player.camera.shake(0.24, 9)
            fx_x = self.x + self.facing * 90
            sound.play_at('slam', self.x, self.player.camera)
            game_world.add_object(Effect('exec-cleave', fx_x, self.y, speed=1.4, scale=2.6, flip=self.facing < 0), game_world.LAYER_EFFECT)
            game_world.add_object(Effect('exec-ground-slam', self.x + self.facing * 170, self.y, speed=1.6, scale=1.5), game_world.LAYER_EFFECT)
        else:
            fx = Effect('sword-slash-fire', self.x + self.facing * self.W / 2, (bottom + top) / 2,
                        speed=config.EXEC_STRIKE_FX_SPEED, scale=config.EXEC_STRIKE_FX_SCALE, flip=self.facing < 0)
            game_world.add_object(fx, game_world.LAYER_EFFECT)
        self.enter('combo_swing', config.EXEC_SWING_TIME)

    def slam_sword_pillars(self):
        """대검을 바닥으로 내리찍어 근거리 충격과 함께 붉은 불기둥을 차례로 솟게 한다."""
        self.player.camera.shake(0.28, 10)
        sound.play_at('slam', self.x, self.player.camera)
        slam_x = self.x + self.facing * 115
        game_world.add_object(Effect('exec-cleave', self.x + self.facing * 65, self.y, speed=1.4, scale=2.6, flip=self.facing < 0),
                              game_world.LAYER_EFFECT)
        game_world.add_object(Effect('exec-ground-slam', slam_x, self.y, speed=1.5, scale=1.8), game_world.LAYER_EFFECT)
        left, right = self.front_span(config.EXEC_PILLAR_SLAM_REACH)
        self.add_attack(AttackBox(left, self.y, right, self.y + config.EXEC_PILLAR_SLAM_H, 0.14))
        # 칼날 앞쪽에서 아레나 방향으로 불기둥 3개가 순차적으로 솟는다(사이사이에 피할 안전 틈 보장).
        low = self.player.camera.base_x + config.EXEC_PILLAR_W / 2 + 24
        high = self.arena_right() - config.EXEC_PILLAR_W / 2 - 24
        base = self.x + self.facing * 230
        placed = []
        for i in range(config.EXEC_PILLAR_COUNT):
            px = max(low, min(high, base + self.facing * i * config.EXEC_PILLAR_SPREAD))
            # 벽에 몰려 이전 기둥과 겹치지 않게 거리가 너무 가까우면 건너뛴다.
            if all(abs(px - prev) >= config.EXEC_PILLAR_W + 70 for prev in placed):
                placed.append(px)
                self.add_hazard(AbyssFlamePillar(self, px, delay=i * 0.11))
        self.enter('pillar_slam', config.EXEC_PILLAR_SLAM_TIME)

    def send_blade_wave(self, kind):
        self.player.camera.shake(0.16, 6)
        front = self.x + self.facing * 90
        sound.play_at('heavy_swing', front, self.player.camera)
        game_world.add_object(Effect('sword-slash-fire', front, self.y + 85, speed=2.0, scale=3.0, flip=self.facing < 0),
                              game_world.LAYER_EFFECT)
        self.add_attack(AbyssBossWave(front, self.facing, kind, self.player.camera))

    def start_lunge(self):
        self.lunge_start_x = self.x
        self.lunge_end_x = self.clamp_x(self.x + self.facing * config.EXEC_LUNGE_DIST)
        hw = config.EXEC_LUNGE_BOX_W / 2
        self.lunge_box = AttackBox(self.x - hw, self.y, self.x + hw, self.y + config.EXEC_LUNGE_BOX_H, time=math.inf)
        self.add_attack(self.lunge_box)
        sound.play_at('dash', self.x, self.player.camera)
        self.player.camera.shake(0.22, 8)
        game_world.add_object(Effect('sword-slash-fire', self.x + self.facing * 60, self.y + 70,
                                     speed=1.8, scale=3.6, flip=self.facing < 0), game_world.LAYER_EFFECT)
        self.enter('lunge', config.EXEC_LUNGE_TIME)

    def update_lunge(self, dt):
        t = min(1, self.time / config.EXEC_LUNGE_TIME)
        ease = 1 - (1 - t) ** 2
        self.x = self.lunge_start_x + (self.lunge_end_x - self.lunge_start_x) * ease
        if self.lunge_box:
            hw = config.EXEC_LUNGE_BOX_W / 2
            cx = self.x + self.facing * 40
            self.lunge_box.left = cx - hw
            self.lunge_box.right = cx + hw
        if t >= 1:
            if self.lunge_box:
                self.lunge_box.timer = 0
                self.lunge_box = None
            game_world.add_object(Effect('exec-ground-slam', self.x + self.facing * 60, self.y, speed=1.8, scale=1.4),
                                  game_world.LAYER_EFFECT)
            self.enter('recover', config.EXEC_LUNGE_RECOVER)

    # ---- 2페이즈: 폭주 맨주먹 격투 스킬 ----

    def begin_fist_strike(self):
        self.face_player()
        windup = (config.EXEC_FIST_WINDUP_1, config.EXEC_FIST_WINDUP_2, config.EXEC_FIST_WINDUP_3)[self.combo_index]
        step = (config.EXEC_FIST_STEP_1, config.EXEC_FIST_STEP_2, config.EXEC_FIST_STEP_3)[self.combo_index]
        self.fist_start_x = self.x
        self.fist_end_x = self.clamp_x(self.x + self.facing * step)
        upper = self.combo_index == 2
        reach = config.EXEC_UPPERCUT_REACH if upper else config.EXEC_FIST_REACH
        h = config.EXEC_UPPERCUT_H if upper else config.EXEC_FIST_H
        # 실제 전진 뒤 타격 범위 전체를 미리 경고 상자로 정확히 보여 준다.
        left, right = front_span(self.fist_end_x, self.facing, self.W / 2, reach)
        self.add_hazard(StrikeWarning(left, self.y, right, self.y + h, windup))
        self.enter('fist_windup', windup)

    def do_fist_strike(self):
        upper = self.combo_index == 2
        reach = config.EXEC_UPPERCUT_REACH if upper else config.EXEC_FIST_REACH
        h = config.EXEC_UPPERCUT_H if upper else config.EXEC_FIST_H
        left, right = front_span(self.fist_end_x, self.facing, self.W / 2, reach)
        self.add_attack(AttackBox(left, self.y, right, self.y + h, config.EXEC_FIST_STRIKE_TIME))
        if upper:
            self.player.camera.shake(0.28, 11)
            sound.play_at('punch', self.x, self.player.camera)
            game_world.add_object(Effect('exec-uppercut', self.fist_end_x + self.facing * 65, self.y,
                                         speed=1.4, scale=2.8, flip=self.facing < 0), game_world.LAYER_EFFECT)
        else:
            self.player.camera.shake(0.16, 6)
            game_world.add_object(Effect('exec-blunt-hit', self.fist_end_x + self.facing * 95, self.y + 85,
                                         speed=1.6, scale=2.2, flip=self.facing < 0), game_world.LAYER_EFFECT)
        self.enter('fist_strike', config.EXEC_FIST_STRIKE_TIME)

    def update_fist_strike(self, dt):
        t = min(1, self.time / config.EXEC_FIST_STRIKE_TIME)
        self.x = self.fist_start_x + (self.fist_end_x - self.fist_start_x) * t
        self.timer -= dt
        if self.timer <= 0:
            self.combo_index += 1
            if self.combo_index < 3:
                self.begin_fist_strike()
            else:
                self.enter('recover', config.EXEC_FIST_RECOVER)

    def clamp_dive_x(self, x):
        # 구석에 몰아넣어 피할 틈이 사라지지 않도록 양쪽 벽에서 충분한 탈출 공간을 남긴다.
        left = self.player.camera.base_x + 210
        right = self.arena_right() - 210
        return max(left, min(right, x))

    def update_dive_rise(self, dt):
        t = min(1, self.time / config.EXEC_DIVE_RISE_TIME)
        self.y = config.GROUND_TOP + (config.SCREEN_H + 160) * (t * t)
        if t >= 1:
            self.hidden = True
            self.dive_target_x = self.clamp_dive_x(self.player.x)
            self.enter('dive_track', config.EXEC_DIVE_TRACK_TIME)

    def update_dive_track(self, dt):
        target = self.clamp_dive_x(self.player.x)
        self.dive_target_x += (target - self.dive_target_x) * min(1, 7.5 * dt)
        self.timer -= dt
        if self.timer <= 0:
            self.enter('dive_lock', config.EXEC_DIVE_LOCK_TIME)

    def update_dive_fall(self, dt):
        t = min(1, self.time / config.EXEC_DIVE_FALL_TIME)
        self.y = (config.SCREEN_H + 140) * (1 - t * t) + config.GROUND_TOP * (t * t)
        if t >= 1:
            self.y = config.GROUND_TOP
            self.land_meteor_dive()

    def land_meteor_dive(self):
        self.player.camera.shake(0.36, 13)
        sound.play_at('explosion', self.x, self.player.camera)
        self.player.freeze(0.06)
        game_world.add_object(Effect('exec-ground-slam', self.x, self.y, speed=1.4, scale=2.2), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('exec-fire-ring', self.x, self.y, speed=1.6, scale=2.4), game_world.LAYER_EFFECT)
        hw = config.EXEC_DIVE_IMPACT_W / 2
        self.add_attack(AttackBox(self.x - hw, self.y, self.x + hw, self.y + config.EXEC_DIVE_IMPACT_H, 0.16))
        # 착지 지점에서 양쪽으로 퍼지는 저공 바닥 충격파 -> 점프로 회피!
        for d in (-1, 1):
            self.add_attack(FistWave(self.x + d * 75, config.GROUND_TOP + 34, d, config.EXEC_DIVE_SHOCK_SPEED,
                                     self.player.camera, w=76, h=58, scale=1.7))
        self.enter('dive_recover', config.EXEC_DIVE_RECOVER)

    def earthshaker_slam_1(self):
        self.player.camera.shake(0.26, 10)
        sound.play_at('slam', self.x, self.player.camera)
        game_world.add_object(Effect('exec-ground-slam', self.x + self.facing * 50, self.y, speed=1.5, scale=2.0), game_world.LAYER_EFFECT)
        for d in (-1, 1):
            self.add_attack(FistWave(self.x + d * 70, config.GROUND_TOP + 34, d, config.EXEC_DIVE_SHOCK_SPEED,
                                     self.player.camera, w=76, h=58, scale=1.7))
        self.enter('earth_slam_1', 0.18)

    def earthshaker_slam_2(self):
        self.player.camera.shake(0.32, 12)
        sound.play_at('quake', self.x, self.player.camera)
        game_world.add_object(Effect('exec-fire-ring', self.x, self.y, speed=1.6, scale=2.2), game_world.LAYER_EFFECT)
        # 아레나 전역을 훑는 4개 불기둥 (플레이어 자리 포함, 기둥 사이 135px 안전 공간 확보)
        left = self.player.camera.base_x + 120
        right = self.arena_right() - 120
        span = right - left
        offset = random.choice((0, 75))
        for i in range(config.EXEC_EARTH_PILLAR_COUNT):
            px = left + offset + i * (span - 90) / max(1, config.EXEC_EARTH_PILLAR_COUNT - 1)
            px = max(left, min(right, px))
            self.add_hazard(AbyssFlamePillar(self, px, delay=i * 0.09))
        self.enter('earth_slam_2', 0.22)

    def fire_fist_wave(self):
        self.player.camera.shake(0.24, 9)
        y = config.GROUND_TOP + (34 if self.fist_wave_kind == 'low' else 104)
        front = self.x + self.facing * 85
        sound.play_at('punch', front, self.player.camera)
        game_world.add_object(Effect('exec-blunt-hit', front, y, speed=1.6, scale=2.2, flip=self.facing < 0), game_world.LAYER_EFFECT)
        self.add_attack(FistWave(front, y, self.facing, config.EXEC_FIST_WAVE_SPEED, self.player.camera, scale=2.2))
        self.enter('fist_wave_fire', 0.16)

    def next_state(self):
        s = self.state
        if s == 'shatter_build':
            self.shatter_sword()
        elif s == 'shatter_roar':
            self.enter('walk')
        elif s == 'combo_windup':
            self.do_sword_strike()
        elif s == 'combo_swing':
            self.combo_index += 1
            if self.combo_index < len(EXEC_COMBO):
                self.begin_sword_strike()
            else:
                self.enter('recover', config.EXEC_RECOVER_TIME)
        elif s == 'pillar_windup':
            self.slam_sword_pillars()
        elif s == 'pillar_slam':
            self.enter('pillar_after', config.EXEC_PILLAR_AFTER)
        elif s == 'wave_windup':
            self.send_blade_wave('low')
            self.enter('wave_gap', config.EXEC_WAVE_GAP)
        elif s == 'wave_gap':
            self.send_blade_wave('high')
            self.enter('wave_recover', config.EXEC_WAVE_RECOVER)
        elif s == 'lunge_windup':
            self.start_lunge()
        elif s == 'fist_windup':
            self.do_fist_strike()
        elif s == 'dive_windup':
            self.player.camera.shake(0.20, 7)
            sound.play_at('land_heavy', self.x, self.player.camera)
            game_world.add_object(Effect('exec-ground-slam', self.x, self.y, speed=1.8, scale=1.6), game_world.LAYER_EFFECT)
            self.enter('dive_rise', config.EXEC_DIVE_RISE_TIME)
        elif s == 'dive_lock':
            self.hidden = False
            self.x = self.dive_target_x
            self.y = config.SCREEN_H + 140
            self.enter('dive_fall', config.EXEC_DIVE_FALL_TIME)
        elif s == 'earth_windup_1':
            self.earthshaker_slam_1()
        elif s == 'earth_slam_1':
            self.face_player()
            self.enter('earth_windup_2', config.EXEC_EARTH_GAP)
        elif s == 'earth_windup_2':
            self.earthshaker_slam_2()
        elif s == 'earth_slam_2':
            self.enter('recover', config.EXEC_EARTH_RECOVER)
        elif s == 'fist_wave_windup':
            self.fire_fist_wave()
        elif s == 'fist_wave_fire':
            self.enter('recover', config.EXEC_FIST_WAVE_RECOVER)
        else:
            self.enter('walk')

    def sprite_name(self):
        if self.berserk:
            if self.state == 'fist_strike':
                return 'uppercut' if self.combo_index == 2 else 'punch'
            return EXEC_PHASE2_SPRITE.get(self.state, 'idle')
        if self.state == 'combo_swing':
            kind = EXEC_COMBO[self.combo_index]
            return 'low' if kind == 'cleave' else kind
        return EXEC_PHASE1_SPRITE.get(self.state, 'idle')

    def draw_telegraphs(self, camera):
        if self.state == 'pillar_windup':
            left, right = self.front_span(config.EXEC_PILLAR_SLAM_REACH)
            bottom = config.GROUND_TOP - 8 - camera.y
            draw_rectangle(left - camera.x, bottom, right - camera.x, bottom + 10, *EXEC_BANNER_CRIMSON, 255, True)
        elif self.state in ('wave_windup', 'wave_gap'):
            kind = 'low' if self.state == 'wave_windup' else 'high'
            _, b, t = config.LORD_WAVE_LOW if kind == 'low' else config.LORD_WAVE_HIGH
            edge = camera.x + config.SCREEN_W if self.facing > 0 else camera.x
            left, right = sorted((self.x, edge))
            warn = get_image('assets/ui/warning.png')
            warn.opacify(0.28)
            warn.draw_to_origin(left - camera.x, config.GROUND_TOP + b - camera.y, right - left, t - b)
            warn.opacify(1)
        elif self.state == 'lunge_windup':
            end_x = self.clamp_x(self.x + self.facing * config.EXEC_LUNGE_DIST)
            left, right = sorted((self.x, end_x))
            warn = get_image('assets/ui/warning.png')
            warn.opacify(0.32)
            warn.draw_to_origin(left - camera.x, self.y - camera.y, right - left, config.EXEC_LUNGE_BOX_H)
            warn.opacify(1)
            draw_rectangle(left - camera.x, self.y - camera.y, right - camera.x, self.y + config.EXEC_LUNGE_BOX_H - camera.y,
                           *EXEC_BANNER_CRIMSON, 255, False)
        elif self.state in ('dive_track', 'dive_lock', 'dive_fall'):
            hw = config.EXEC_DIVE_IMPACT_W / 2
            sx = self.dive_target_x - camera.x
            locked = self.state != 'dive_track'
            col = EXEC_BANNER_GOLD if locked else EXEC_BANNER_CRIMSON
            warn = get_image('assets/ui/warning.png')
            warn.opacify(0.36 if locked else 0.18)
            warn.draw_to_origin(sx - hw, config.GROUND_TOP - camera.y, config.EXEC_DIVE_IMPACT_W, config.SCREEN_H - config.GROUND_TOP)
            warn.opacify(1)
            draw_rectangle(sx - hw, config.GROUND_TOP - 8 - camera.y, sx + hw, config.GROUND_TOP + 6 - camera.y, *col, 255, True)
            if locked:
                draw_text(22, sx, config.GROUND_TOP + 150 - camera.y, '▼ 강하!', EXEC_BANNER_GOLD, align=0.5)
        elif self.state == 'fist_wave_windup':
            y = config.GROUND_TOP + (34 if self.fist_wave_kind == 'low' else 104)
            hh = config.EXEC_FIST_WAVE_H / 2
            edge = camera.x + config.SCREEN_W if self.facing > 0 else camera.x
            left, right = sorted((self.x, edge))
            warn = get_image('assets/ui/warning.png')
            warn.opacify(0.32)
            warn.draw_to_origin(left - camera.x, y - hh - camera.y, right - left, config.EXEC_FIST_WAVE_H)
            warn.opacify(1)
            draw_text(20, self.x - camera.x, self.y + self.H + 28 - camera.y, 'SPACE 일섬으로 파훼!', EXEC_BANNER_GOLD, align=0.5)

    def draw(self, camera):
        if self.dead:
            self.draw_finale(camera)
            return
        self.draw_telegraphs(camera)
        if not self.hidden:
            if self.rage_aura:
                self.rage_aura.draw(camera)
            name = self.sprite_name()
            jitter = random.randint(-4, 4) if self.state == 'shatter_build' else 0
            old_x = self.x
            self.x += jitter
            if self.berserk:
                body = self.fist_sprites
                old_flash = self.flash_sprites
                self.flash_sprites = self.fist_flash_sprites
                self.draw_body(camera, body, name, EXEC_FIST_FPS[name], EXEC_CENTER_Y)
                self.flash_sprites = old_flash
            else:
                self.draw_body(camera, self.sprites, name, EXEC_FPS[name], EXEC_CENTER_Y)
            self.x = old_x
        if self.banner_timer > 0:
            cx = config.SCREEN_W / 2
            draw_text(44, cx, 495, self.banner_text, EXEC_BANNER_GOLD, align=0.5)
            draw_text(22, cx, 452, self.banner_sub, EXEC_BANNER_SUB, align=0.5)

    def make_death(self):
        path = 'assets/monster/exec_fist_death.png' if self.berserk else 'assets/monster/exec_death.png'
        return self.make_death_shot(path, EXEC_FRAME_W, EXEC_DEATH_FPS, EXEC_CENTER_Y, EXEC_SCALE)


WITCH_INTRO_BROOM_SCALE = 1.5
WITCH_INTRO_PLEAD_FPS = 10
WITCH_INTRO_POINT_FPS = 12
WITCH_INTRO_TEAR_INTERVAL = 0.065
WITCH_INTRO_TEAR_LIFE = 0.55
WITCH_INTRO_TEAR_GRAVITY = 640
WITCH_INTRO_TEAR_COLORS = ((115, 225, 255), (215, 250, 255), (65, 175, 240))
# 첫 등장에서 모여드는 여우불 수와 처음 반지름(px), 나타나기 전 하얀 윤곽이 짙어지는 시간(초)
WITCH_APPEAR_ORBS = 9
WITCH_APPEAR_RADIUS = 520
WITCH_APPEAR_SILHOUETTE = 0.45
WITCH_APPEAR_NAME_SIZE = 48
WITCH_APPEAR_SUB_SIZE = 24
WITCH_APPEAR_NAME_COLOR = (236, 196, 255)
WITCH_APPEAR_SUB_COLOR = (200, 180, 230)


class WitchIntro:
    """스테이지 2 보스 진입 컷신. 도망간 빗자루 마녀가 위에서 날아와 텅 빈 달문을 향해 두 손을 모아 울며 애원하면,
    방 둘레에서 보랏빛 여우불 아홉 개가 휘감아 모여들어 터지고 그 자리에 균열의 마녀가 아홉 꼬리를 펼치며 처음 모습을 드러낸다('summon').
    빗자루 마녀가 플레이어를 손가락질하며 처치해 달라고 호소한 뒤 빠져나가면 보스와의 결투가 시작된다."""

    def __init__(self, boss):
        self.boss = boss
        self.player = boss.player
        self.target_x = boss.x + config.WITCH_INTRO_OFFSET_X
        self.target_y = boss.y + config.WITCH_INTRO_OFFSET_Y
        self.start_x = boss.x + 260
        self.start_y = config.SCREEN_H + 120
        self.x = self.start_x
        self.y = self.start_y
        self.state = 'swoop'
        self.time = 0
        self.total_time = 0
        self.reacted = False
        self.trail_timer = 0
        self.trail = []
        self.tear_timer = 0
        self.tears = []
        # 첫 등장에서 모여드는 여우불의 처음 각도
        self.orb_angles = [2 * math.pi * i / WITCH_APPEAR_ORBS for i in range(WITCH_APPEAR_ORBS)]
        self.revealed = False

        self.panic = Strip(PANIC_IMAGE, BROOM_FRAME_W, WITCH_INTRO_BROOM_SCALE)
        self.plead = Strip('assets/monster/broom_plead.png', BROOM_FRAME_W, WITCH_INTRO_BROOM_SCALE)
        self.point = Strip('assets/monster/broom_cry_point.png', BROOM_FRAME_W, WITCH_INTRO_BROOM_SCALE)

    def boss_ready(self):
        return self.reacted

    def letterbox(self):
        if self.state == 'retreat':
            return max(0, 1 - self.time / config.WITCH_INTRO_LETTERBOX_TIME)
        return min(1, self.total_time / config.WITCH_INTRO_LETTERBOX_TIME)

    def spawn_tears(self, facing):
        # 마녀 얼굴(안경 양옆)에서 양쪽으로 튀어나가는 픽셀 눈물방울을 생성한다.
        ratio = WITCH_INTRO_BROOM_SCALE / config.SPRITE_SCALE
        face_x = self.x + facing * 14 * ratio
        face_y = self.y + 34 * ratio
        for side in (-1, 1):
            vx = side * random.uniform(55, 130) + facing * random.uniform(-15, 25)
            vy = random.uniform(45, 125)
            size = random.choice((4, 5, 6))
            color = random.choice(WITCH_INTRO_TEAR_COLORS)
            self.tears.append([face_x + side * 12 * ratio, face_y, vx, vy, 0, size, color])

    def update_tears(self, dt):
        alive = []
        for drop in self.tears:
            drop[4] += dt
            if drop[4] < WITCH_INTRO_TEAR_LIFE:
                drop[0] += drop[2] * dt
                drop[1] += drop[3] * dt
                drop[3] -= WITCH_INTRO_TEAR_GRAVITY * dt
                alive.append(drop)
        self.tears = alive

    def update(self, dt):
        self.time += dt
        self.total_time += dt
        self.trail = [(x, y, age + dt) for x, y, age in self.trail if age + dt < FLEE_TRAIL_TIME]
        self.update_tears(dt)

        if self.state == 'swoop':
            t = min(1, self.time / config.WITCH_INTRO_SWOOP_TIME)
            e = 1 - (1 - t) ** 2
            self.x = self.start_x + (self.target_x - self.start_x) * e
            self.y = self.start_y + (self.target_y - self.start_y) * e
            self.trail_timer -= dt
            if self.trail_timer <= 0:
                self.trail_timer = FLEE_TRAIL_INTERVAL
                self.trail.append((self.x, self.y, 0))
            if t >= 1:
                self.x, self.y = self.target_x, self.target_y
                self.state = 'plead'
                sound.play_at('blink', self.x, self.player.camera)
                self.time = 0
                self.player.camera.shake(0.12, 4)
                game_world.add_object(Effect('blink-in', self.x, self.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
            return

        if self.state == 'plead':
            self.tear_timer -= dt
            if self.tear_timer <= 0:
                self.tear_timer = WITCH_INTRO_TEAR_INTERVAL
                self.spawn_tears(1)
            if self.time >= config.WITCH_INTRO_PLEAD_TIME:
                self.state = 'summon'
                # 등장음의 북과 징이 여우불이 모여 터지는 순간(WITCH_APPEAR_GATHER 뒤)에 울린다.
                sound.play('boss_intro_2')
                self.time = 0
            return

        if self.state == 'summon':
            self.tear_timer -= dt
            if self.tear_timer <= 0:
                self.tear_timer = WITCH_INTRO_TEAR_INTERVAL * 2
                self.spawn_tears(1)
            if not self.revealed and self.time >= config.WITCH_APPEAR_GATHER:
                self.reveal()
            if self.time >= config.WITCH_APPEAR_GATHER + config.WITCH_APPEAR_HOLD:
                self.state = 'point'
                self.time = 0
                self.player.camera.shake(0.15, 5)
            return

        if self.state == 'point':
            self.tear_timer -= dt
            if self.tear_timer <= 0:
                self.tear_timer = WITCH_INTRO_TEAR_INTERVAL
                self.spawn_tears(-1)
            if not self.reacted and self.time >= config.WITCH_INTRO_BOSS_REACT:
                self.reacted = True
                self.boss.time = 0
                self.player.camera.shake(0.22, 6)
                game_world.add_object(Effect('blink-in', self.boss.x, self.boss.y + WITCH_CENTER_Y, speed=config.BLINK_FX_SPEED),
                                      game_world.LAYER_EFFECT)
            if self.time >= config.WITCH_INTRO_POINT_TIME:
                self.state = 'retreat'
                self.time = 0
                game_world.add_object(Effect('blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
            return

        # 'retreat': 보스가 결투에 나서자 빗자루 마녀가 오른쪽 위 화면 밖으로 재빨리 빠져나간다.
        t = min(1, self.time / config.WITCH_INTRO_RETREAT_TIME)
        self.x += 720 * (0.5 + 1.1 * t) * dt
        self.y += 860 * (0.5 + 1.3 * t) * dt
        self.trail_timer -= dt
        if self.trail_timer <= 0:
            self.trail_timer = FLEE_TRAIL_INTERVAL
            self.trail.append((self.x, self.y, 0))
        if t >= 1:
            game_world.add_object(Effect('blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
            self.boss.finish_intro()
            game_world.remove_object(self)

    def reveal(self):
        """여우불이 한 점에 모여 터지며 마녀가 나타난다."""
        boss = self.boss
        self.revealed = True
        boss.hidden = False
        boss.time = 0
        center_y = boss.y + boss.H / 2
        game_world.add_object(Effect('foxfire-burst', boss.x, center_y - 60, scale=3), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('blink-in', boss.x, boss.y, speed=config.BLINK_FX_SPEED, scale=config.WITCH_BLINK_FX_SCALE),
                              game_world.LAYER_EFFECT)
        game_world.add_object(Flash(config.WITCH_APPEAR_FLASH, config.WITCH_APPEAR_FLASH_TIME), game_world.LAYER_EFFECT)
        self.player.camera.shake(*config.WITCH_APPEAR_SHAKE)

    def orb_positions(self):
        """방 둘레에서 마녀가 나타날 자리로 소용돌이치며 모여드는 여우불 자리."""
        boss = self.boss
        k = min(1, self.time / config.WITCH_APPEAR_GATHER)
        pull = k * k
        radius = WITCH_APPEAR_RADIUS * (1 - pull)
        spin = 4.5 * pull
        center_y = boss.y + boss.H / 2
        # 꼬리는 도는 쪽에서 안쪽으로 조금 꺾여 소용돌이처럼 빨려 드는 것이 보이게 한다.
        return [(boss.x + radius * math.cos(a + spin), center_y + 0.55 * radius * math.sin(a + spin), a + spin + math.pi / 2 + 0.5)
                for a in self.orb_angles]

    def draw_boss(self, camera):
        """첫 등장 동안의 마녀. 나타나기 직전에는 하얀 윤곽이 짙어지고, 나타난 뒤에는 꼬리를 펼치며 하얀빛이 걷힌다."""
        boss = self.boss
        if not self.revealed:
            glow = (self.time - (config.WITCH_APPEAR_GATHER - WITCH_APPEAR_SILHOUETTE)) / WITCH_APPEAR_SILHOUETTE
            if glow > 0:
                sprite = boss.flash_sprites['appear']
                sprite.draw(0, boss.x - camera.x, boss.y + WITCH_CENTER_Y - camera.y, min(1, glow) * 0.85, boss.facing > 0)
            return
        boss.draw_body(camera, boss.sprites, 'appear', WITCH_FPS['appear'], WITCH_CENTER_Y, hold=True)
        fade = 1 - (self.time - config.WITCH_APPEAR_GATHER) / config.WITCH_APPEAR_WHITE_FADE
        if fade > 0:
            frame = min(boss.sprites['appear'].count - 1, int(boss.time * WITCH_FPS['appear']))
            boss.flash_sprites['appear'].draw(frame, boss.x - camera.x, boss.y + WITCH_CENTER_Y - camera.y, fade, boss.facing > 0)

    def draw_banner(self):
        """나타난 뒤 손가락질이 끝날 때까지 화면 위쪽에 이름이 떠오른다."""
        if self.state == 'summon':
            t = self.time - config.WITCH_APPEAR_GATHER - 0.2
        elif self.state == 'point':
            t = config.WITCH_APPEAR_HOLD - 0.2 + self.time
        else:
            return
        if t <= 0:
            return
        alpha = min(1, t / 0.4)
        x = config.SCREEN_W / 2
        y = config.SCREEN_H * 0.8 + 12 * (1 - alpha)
        draw_text(WITCH_APPEAR_SUB_SIZE, x, y + 44, '아홉 꼬리의 무녀', tuple(round(c * alpha) for c in WITCH_APPEAR_SUB_COLOR), align=0.5)
        draw_text(WITCH_APPEAR_NAME_SIZE, x, y, self.boss.NAME, tuple(round(c * alpha) for c in WITCH_APPEAR_NAME_COLOR), align=0.5)

    def draw_rotated(self, sprite, frame, x, y, angle, flip, opacity=1):
        w, h = sprite.frame_w, sprite.image.h
        scale = sprite.scale
        sprite.image.opacify(opacity)
        sprite.image.clip_composite_draw(frame * w, 0, w, h, angle, 'h' if flip else '', x, y, w * scale, h * scale)
        sprite.image.opacify(1)

    def draw_tears(self, camera):
        for x, y, _, _, age, size, color in self.tears:
            half = size / 2
            sx, sy = x - camera.x, y - camera.y
            draw_rectangle(sx - half, sy - half, sx + half, sy + half, *color, 255, True)

    def draw(self, camera):
        if self.state == 'swoop':
            frame = int(self.time * FLEE_FPS) % self.panic.count
            for tx, ty, age in self.trail:
                opacity = FLEE_TRAIL_OPACITY * (1 - age / FLEE_TRAIL_TIME)
                self.draw_rotated(self.panic, frame, tx - camera.x, ty - camera.y, -0.3, False, opacity)
            self.draw_rotated(self.panic, frame, self.x - camera.x, self.y - camera.y, -0.3, False)
            return

        if self.state == 'summon':
            frame = int(self.time * WITCH_INTRO_PLEAD_FPS) % self.plead.count
            self.plead.draw(frame, self.x - camera.x + 3 * math.sin(self.time * 55), self.y - camera.y + 4 * math.sin(self.time * 14), flip=True)
            self.draw_tears(camera)
            if not self.revealed:
                for x, y, angle in self.orb_positions():
                    draw_comet(self.time, x - camera.x, y - camera.y, angle, config.WITCH_FOXFIRE_SCALE)
            self.draw_banner()
            return

        if self.state == 'plead':
            # 텅 빈 달문(오른쪽)을 향해 두 손을 모으고 부들부들 떨며 눈물을 쏟는다.
            frame = int(self.time * WITCH_INTRO_PLEAD_FPS) % self.plead.count
            dx = 4 * math.sin(self.time * 55)
            dy = 6 * math.sin(self.time * 14)
            self.plead.draw(frame, self.x - camera.x + dx, self.y - camera.y + dy, flip=True)
            self.draw_tears(camera)
            return

        if self.state == 'point':
            # 플레이어(왼쪽) 쪽으로 돌아서서 울며 손가락질한다.
            frame = int(self.time * WITCH_INTRO_POINT_FPS) % self.point.count
            dx = 3.5 * math.sin(self.time * 62)
            dy = 5 * math.sin(self.time * 16)
            self.point.draw(frame, self.x - camera.x + dx, self.y - camera.y + dy, flip=False)
            self.draw_tears(camera)
            self.draw_banner()
            return

        frame = int(self.time * FLEE_FPS) % self.panic.count
        for tx, ty, age in self.trail:
            opacity = FLEE_TRAIL_OPACITY * (1 - age / FLEE_TRAIL_TIME)
            self.draw_rotated(self.panic, frame, tx - camera.x, ty - camera.y, FLEE_ESCAPE_ANGLE, True, opacity)
        self.draw_rotated(self.panic, frame, self.x - camera.x, self.y - camera.y, FLEE_ESCAPE_ANGLE, True)
        self.draw_tears(camera)


class Witch(Boss):
    """스테이지 2 보스. 구미호 무녀로, 떠서 부적을 부채로 날리고 여우불을 쏘고 여우 정령을 불러내며, 내리꽂히는 강림과 부적 결계를 쓴다.
    HP가 WITCH_FLEE_HP마다 깎이면 추억의 차원으로 도망치고, 돌아올 때마다 다음 단계(WITCH_PHASES)의 기술을 더 세게 쓴다."""
    TELEGRAPH_STATES = ('descent_aim',)
    # 떠 있는 마녀는 점프 베기로 쳐야 하므로 몸에 닿아도 다치지 않고, 부적과 여우불, 여우, 결계, 강림에만 다친다.
    CONTACT_DAMAGE = False
    NAME = '균열의 마녀'
    MUSIC = 'boss2'
    MAX_HP = config.WITCH_HP
    W = config.WITCH_W
    H = config.WITCH_H

    def __init__(self, x, y, player, wall):
        super().__init__(x, y + config.WITCH_FLOAT_Y, player, wall)
        self.sprites = {name: Strip(f'assets/monster/witch_{name}.png', WITCH_FRAME_W, WITCH_SCALE) for name in WITCH_FPS}
        self.flash_sprites = {name: Strip(f'assets/monster/witch_{name}_flash.png', WITCH_FRAME_W, WITCH_SCALE) for name in WITCH_FPS}
        self.death = Strip('assets/monster/witch_death.png', WITCH_FRAME_W, WITCH_SCALE)
        self.flee_count = 0
        self.nightmare = None
        self.intro_scene = None
        # 개발자 테스트에서 균열의 방 입구부터 시작하면 첫 등장 컷신을 건너뛴다.
        self.skip_intro = False
        # 첫 등장 컷신에서 달문 앞에 나타나기 전까지는 보이지 않는다.
        self.hidden = True
        self.pattern = 0
        self.volleys = 0
        self.released = False
        self.fall_from = 0
        # 부적, 여우불, 여우 정령, 부적 결계. 도망치거나 쓰러지면 모두 거둔다.
        self.minions = []

    def phase(self):
        return config.WITCH_PHASES[self.flee_count]

    def on_engage(self):
        if self.skip_intro:
            self.hidden = False
            self.enter('intro', config.BOSS_INTRO_TIME)
            sound.play('boss_intro_2')
            return
        self.intro_scene = WitchIntro(self)
        game_world.add_object(self.intro_scene, game_world.LAYER_WARNING)
        self.enter('cutscene')

    def finish_intro(self):
        self.intro_scene = None
        self.enter('intro', config.BOSS_INTRO_TIME)

    def letterbox(self):
        return self.intro_scene.letterbox() if self.intro_scene else 0

    @property
    def AIRBORNE(self):
        # 강림으로 내려앉은 동안은 지상 보스처럼 급강하 충격파에 맞고, 일섬 뒤 공중에 머물지 않는다.
        return self.y > config.GROUND_TOP

    def update(self, dt):
        if not self.dead:
            super().update(dt)
            return
        self.time += dt
        self.flash = max(0, self.flash - dt)
        self.collapse()

    def think(self, dt):
        if self.state not in ('throw', 'seal'):
            self.face_player()
        if self.state == 'cutscene':
            return
        self.timer -= dt
        if self.state == 'descent_aim':
            self.y = min(self.y + config.WITCH_DESCENT_RISE_SPEED * dt, config.GROUND_TOP + config.WITCH_DESCENT_Y)
            if self.timer > config.WITCH_DESCENT_LOCK_TIME:
                self.track_player(dt)
        elif self.state == 'descent_fall':
            self.y = max(self.y - config.WITCH_DESCENT_FALL_SPEED * dt, config.GROUND_TOP)
            if self.y == config.GROUND_TOP:
                self.land()
            return
        elif self.state == 'descent_return':
            self.y = min(self.y + config.WITCH_RETURN_SPEED * dt, config.GROUND_TOP + config.WITCH_FLOAT_Y)
            if self.y == config.GROUND_TOP + config.WITCH_FLOAT_Y:
                self.enter('idle', self.phase()['idle'])
            return
        elif self.state == 'flee_open':
            if self.nightmare.portal.ready():
                self.enter('flee_fly')
            return
        elif self.state == 'flee_fly':
            self.fly_to_portal(dt)
            return
        elif self.state == 'gone':
            return
        elif self.state in ('throw', 'seal') and not self.released and self.time >= config.WITCH_THROW_RELEASE:
            self.released = True
            if self.state == 'throw':
                self.throw_talismans()
            else:
                self.place_seals()
        if self.timer <= 0:
            self.next_state()

    def next_state(self):
        if self.state == 'descent_aim':
            self.enter('descent_fall')
        elif self.state == 'descent_land':
            self.enter('descent_return')
        elif self.state == 'throw' and self.volleys > 0:
            self.begin_throw()
        elif self.state in ('intro', 'idle') and self.at_flee_hp():
            # 개발자 테스트의 차원 시작은 HP를 경계에 맞춰 두므로, 등장하자마자 그 차원으로 도망친다.
            self.flee()
        elif self.state in ('intro', 'idle'):
            self.start_skill()
        else:
            self.enter('idle', self.phase()['idle'])

    def start_skill(self):
        pattern = config.WITCH_PATTERNS[self.flee_count]
        skill = pattern[self.pattern % len(pattern)]
        self.pattern += 1
        foxes = sum(1 for minion in self.minions if isinstance(minion, FoxSummon) or isinstance(minion, SpiritFox) and not minion.dead)
        if skill == 'summon' and foxes >= config.WITCH_MAX_FOXES:
            skill = 'throw'
        if skill == 'descent':
            self.enter('descent_aim', config.WITCH_DESCENT_AIM_TIME + config.WITCH_DESCENT_LOCK_TIME)
        elif skill == 'throw':
            self.volleys = self.phase()['volleys']
            self.begin_throw()
        elif skill == 'foxfire':
            self.cast_foxfire()
        elif skill == 'summon':
            self.summon_foxes()
        else:
            # 기둥이 다 솟을 때까지 부채를 든 채 기다려 다음 기술이 겹치지 않게 한다.
            self.released = False
            self.enter('seal', config.WITCH_THROW_RELEASE + config.WITCH_SEAL_WARNING + config.WITCH_SEAL_HIT_TIME)

    def begin_throw(self):
        self.volleys -= 1
        self.released = False
        self.enter('throw', config.WITCH_THROW_TIME)

    def hand(self):
        """부채와 방울을 든 손. 부적과 여우불이 여기서 나온다."""
        return self.x + self.facing * config.WITCH_HAND_X, self.y + config.WITCH_HAND_Y

    def add_minion(self, minion):
        # 이미 사라진 것은 목록에서 빼 둔다.
        alive = game_world.layers[game_world.LAYER_EFFECT] + game_world.layers[game_world.LAYER_MONSTER] + game_world.layers[game_world.LAYER_WARNING]
        self.minions = [m for m in self.minions if m in alive]
        self.minions.append(minion)

    def clear_minions(self):
        for minion in self.minions:
            if isinstance(minion, SpiritFox) and not minion.dead:
                minion.vanish()
            else:
                game_world.remove_object(minion)
        self.minions = []

    def throw_talismans(self):
        """부채를 휘둘러 플레이어 쪽으로 부적을 부챗살처럼 날린다. 가운데 부적이 플레이어를 노린다."""
        x, y = self.hand()
        aim = math.atan2(self.player.y + config.PLAYER_H / 2 - y, self.player.x - x)
        sound.play_at('talisman', x, self.player.camera)
        count = self.phase()['talismans']
        for i in range(count):
            angle = aim + (i - (count - 1) / 2) * config.WITCH_TALISMAN_SPREAD
            self.add_minion(Talisman(self, x, y, angle))
        self.player.camera.shake(0.1, 3)

    def cast_foxfire(self):
        count = self.phase()['foxfire']
        sound.play_at('foxfire', self.x, self.player.camera)
        for i in range(count):
            launch = config.WITCH_FOXFIRE_ORBIT_TIME + i * config.WITCH_FOXFIRE_INTERVAL
            self.add_minion(Foxfire(self, i, count, launch))
        cast_time = config.WITCH_FOXFIRE_ORBIT_TIME + count * config.WITCH_FOXFIRE_INTERVAL + config.WITCH_FOXFIRE_RECOVER
        self.enter('foxfire', cast_time)

    def summon_foxes(self):
        """플레이어 양옆 바닥에 소환진을 그린다. 진은 아레나 안, 플레이어와 조금 떨어진 곳에 놓인다."""
        left = self.player.camera.base_x + config.WITCH_SUMMON_EDGE
        sound.play('summon')
        right = self.arena_right() - config.WITCH_SUMMON_EDGE
        count = self.phase()['foxes']
        sides = (-1, 1) if count > 1 else (random.choice((-1, 1)),)
        for i in range(count):
            side = sides[i % len(sides)]
            x = self.player.x + side * config.WITCH_SUMMON_GAP * (1 + i // 2)
            # 벽 너머로 나가면 반대쪽에 놓는다.
            if not left <= x <= right:
                x = self.player.x - side * config.WITCH_SUMMON_GAP * (1 + i // 2)
            self.add_minion(FoxSummon(self, max(left, min(x, right))))
        self.enter('summon', config.WITCH_SUMMON_TIME)

    def place_seals(self):
        """플레이어가 선 자리와 그 양옆 바닥에 부적을 붙인다. 깜빡이다가 여우불 기둥이 솟는다."""
        left = self.player.camera.base_x + config.WITCH_SEAL_W / 2
        sound.play('talisman')
        right = self.arena_right() - config.WITCH_SEAL_W / 2
        side = random.choice((-1, 1))
        offsets = [0] + [side * (1 if i % 2 == 0 else -1) * config.WITCH_SEAL_SPREAD * (1 + i // 2) for i in range(self.phase()['seals'] - 1)]
        for offset in offsets:
            self.add_minion(TalismanSeal(self, max(left, min(self.player.x + offset, right))))

    def seal_strike(self, x):
        half = config.WITCH_SEAL_W / 2
        self.add_attack(AttackBox(x - half, config.GROUND_TOP, x + half, config.GROUND_TOP + config.WITCH_SEAL_H, config.WITCH_SEAL_HIT_TIME))
        sound.play_at('seal_strike', x, self.player.camera)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)

    def track_player(self, dt):
        half_w = self.W / 2
        target = max(self.player.camera.base_x + half_w, min(self.player.x, self.arena_right() - half_w))
        gap = target - self.x
        self.x += math.copysign(min(abs(gap), config.WITCH_DESCENT_TRACK_SPEED * dt), gap)

    def descent_span(self):
        return self.x - config.WITCH_DESCENT_W / 2, self.x + config.WITCH_DESCENT_W / 2

    def land(self):
        left, right = self.descent_span()
        self.add_attack(AttackBox(left, config.GROUND_TOP, right, config.GROUND_TOP + config.WITCH_DESCENT_H))
        sound.play_at('slam', self.x, self.player.camera)
        self.player.camera.shake(config.WITCH_DESCENT_SHAKE_TIME, config.WITCH_DESCENT_SHAKE_AMP)
        game_world.add_object(Effect('ground-slam', self.x, self.y), game_world.LAYER_EFFECT)
        self.enter('descent_land', config.WITCH_DESCENT_LAND_TIME)

    def arena_right(self):
        if self.nightmare and self.nightmare.inside():
            return self.nightmare.arena_right()
        return super().arena_right()

    def at_flee_hp(self):
        return self.flee_count < len(config.WITCH_FLEE_HP) and self.hp <= self.MAX_HP * config.WITCH_FLEE_HP[self.flee_count]

    def on_damaged(self):
        if self.at_flee_hp():
            self.flee()

    def defeat(self, by_dash):
        # 아직 숨을 차원이 남았으면 쓰러지지 않고 도망친다.
        if self.flee_count < len(config.WITCH_FLEE_HP):
            self.flee()
            return
        super().defeat(by_dash)

    def fall(self, by_dash):
        """마지막 일격을 맞으면 뒤로 젖혀졌다가 꼬리가 늘어지며 바닥에 무릎 꿇고, 보랏빛으로 흩어지며 빛(holy/sunburst)을 남긴다.
        차원 절단으로 부수는 장벽이 없으므로 그 빛을 얻으면 무너진 회랑으로 걸어간다."""
        player = self.player
        player.on_kill(self, by_dash)
        if player.stage not in record.data['bosses']:
            record.data['bosses'].append(player.stage)
        self.clear_minions()
        player.end_boss_fight()
        for group in WITCH_COLLISION_GROUPS:
            game_world.remove_collision(group, self)
        player.freeze(config.BOSS_DEATH_HIT_STOP)
        player.camera.shake(config.BOSS_DEATH_SHAKE_TIME, config.BOSS_DEATH_SHAKE_AMP)
        player.slow_timer = config.WITCH_DEFEAT_SLOW_TIME
        sound.play('boss_death')
        # 마지막 일격은 번쩍이지 않고 흔들림과 느린 시간만으로 보여 준다.
        self.flash = 0
        self.fall_from = self.y
        self.enter('defeat')

    def collapse(self):
        if self.state == 'defeat':
            k = min(1, self.time / config.WITCH_DEFEAT_TIME)
            self.y = self.fall_from + (config.GROUND_TOP + config.WITCH_KNEEL_Y - self.fall_from) * k * k
            if self.time >= config.WITCH_DEFEAT_TIME + config.WITCH_DEFEAT_HOLD:
                self.enter('dissolve')
                route = self.player.route
                ascension = Ascension(self.player, self.x, config.GROUND_TOP, None, on_end=lambda: SkillGainWindow(self.player, route.open_exit),
                                      start_time=config.ASCEND_LIGHT_TIME - config.WITCH_LIGHT_DELAY, end_time=config.WITCH_ASCEND_END_TIME,
                                      flash=False)
                game_world.add_object(ascension, game_world.LAYER_EFFECT)
        elif self.time * WITCH_DEATH_FPS >= self.death.count:
            game_world.remove_object(self)

    def take_hit(self, damage, by_dash=False):
        # 등장 컷신과 도망쳐 숨은 동안에는 검기나 초속발도도 닿지 않는다.
        if self.nightmare is None and self.state != 'cutscene':
            super().take_hit(damage, by_dash)

    def lose_hp(self, amount):
        if self.nightmare is None and self.state != 'cutscene':
            super().lose_hp(amount)

    def flee(self):
        """HP가 다음 경계까지 깎이면 그 자리 바닥에 포털을 열고 그 안으로 도망친다. 한 번에 경계를 넘겨 깎여도 경계에서 멈춰 차원을 건너뛰지 않는다."""
        self.hp = self.MAX_HP * config.WITCH_FLEE_HP[self.flee_count]
        season = SEASONS[self.flee_count]
        self.flee_count += 1
        self.pattern = 0
        for attack in self.attacks:
            game_world.remove_object(attack)
        self.attacks = []
        self.clear_minions()
        for group in WITCH_COLLISION_GROUPS:
            game_world.remove_collision(group, self)
        # 강림 중에 도망치면 바닥에 붙은 채로 포털에 날아가지 않게 띄워 둔다.
        self.y = max(self.y, config.GROUND_TOP + config.WITCH_FLOAT_Y)
        gap = config.RIFT_PORTAL_EDGE_GAP
        left, right = self.player.camera.base_x + gap, self.arena_right() - gap
        x = max(left, min(self.x, right))
        # 떠다니는 돌 발판 밑에 열리면 발판 위에서는 들어갈 수 없으므로 발판 끝 바깥으로 비킨다.
        hall_x = self.player.route.hall_x
        for rock_left, rock_right, _ in config.SANCTUARY_PLATFORMS:
            low, high = hall_x + rock_left - config.RIFT_PORTAL_REACH, hall_x + rock_right + config.RIFT_PORTAL_REACH
            if low < x < high:
                x = low if (x - low < high - x and low >= left) or high > right else high
        self.nightmare = Nightmare(self, x, season)
        sound.play_at('tear', x, self.player.camera)
        game_world.add_object(self.nightmare, game_world.LAYER_UI)
        self.enter('flee_open')

    def fly_to_portal(self, dt):
        portal = self.nightmare.portal
        dx, dy = portal.x - self.x, portal.center_y() - self.H / 2 - self.y
        distance = math.hypot(dx, dy)
        step = config.WITCH_FLEE_SPEED * dt
        if distance > step:
            self.x += dx / distance * step
            self.y += dy / distance * step
            return
        self.x += dx
        self.y += dy
        sound.play_at('blink', self.x, self.player.camera)
        game_world.add_object(Effect('blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED, scale=config.WITCH_BLINK_FX_SCALE),
                              game_world.LAYER_EFFECT)
        self.hidden = True
        self.enter('gone')

    def reappear(self):
        self.hidden = False
        self.x, self.y = self.start_x, config.GROUND_TOP + config.WITCH_FLOAT_Y
        sound.play_at('blink', self.x, self.player.camera)
        game_world.add_object(Effect('blink-in', self.x, self.y, speed=config.BLINK_FX_SPEED, scale=config.WITCH_BLINK_FX_SCALE),
                              game_world.LAYER_EFFECT)
        for group in WITCH_COLLISION_GROUPS:
            game_world.add_collision_pair(group, None, self)
        # 찢긴 차원이 걷히는 동안 플레이어가 묶여 있으므로 그보다 길게 쉰다.
        self.enter('idle', config.WITCH_REAPPEAR_IDLE_TIME)

    def end_nightmare(self):
        self.nightmare = None

    def music(self):
        if self.nightmare and self.nightmare.inside():
            return 'memory'
        return super().music()

    def can_interact(self):
        return self.nightmare is not None and self.nightmare.can_enter()

    def interact(self):
        """도망친 마녀를 쫓아 F로 포털에 들어간다."""
        self.nightmare.enter()

    def holds_player(self):
        return self.state == 'cutscene' or (self.nightmare is not None and self.nightmare.holds_player())

    def knock_back(self):
        pass

    def sprite_name(self):
        if self.state == 'cutscene':
            return 'cast' if self.intro_scene.boss_ready() else 'float'
        if self.state in ('throw', 'seal'):
            return 'throw'
        if self.state == 'defeat':
            return 'defeat'
        if self.state in ('descent_aim', 'flee_open', 'foxfire', 'summon'):
            return 'cast'
        return 'float'

    def draw(self, camera):
        if self.state == 'dissolve':
            frame = min(self.death.count - 1, int(self.time * WITCH_DEATH_FPS))
            self.death.draw(frame, self.x - camera.x, self.y + WITCH_CENTER_Y - camera.y, flip=self.facing > 0)
            return
        if self.state == 'cutscene' and self.intro_scene.state == 'summon':
            self.intro_scene.draw_boss(camera)
            return
        if self.hidden:
            return
        if self.state in ('descent_aim', 'descent_fall'):
            # 쫓는 동안은 테두리만, 자리를 굳힌 뒤에는 채워 그려 이제 피하라고 알린다.
            locked = self.state == 'descent_fall' or self.timer <= config.WITCH_DESCENT_LOCK_TIME
            left, right = self.descent_span()
            bottom = config.GROUND_TOP - 8 - camera.y
            draw_rectangle(left - camera.x, bottom, right - camera.x, bottom + 8, *config.BOSS_STRIKE_WARNING_COLOR, 255, locked)
        name = self.sprite_name()
        self.draw_body(camera, self.sprites, name, WITCH_FPS[name], WITCH_CENTER_Y, hold=name in WITCH_HOLD)
