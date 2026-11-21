import math
import random

import config
import game_world
import skills
from bullet import Bullet
from sprite import Effect, OneShot, Strip

GRUNT_FRAME_W = 262
GRUNT_FPS = {'run': 5, 'windup': 1, 'attack': 1, 'recover': 1}
DEATH_FPS = 16
GRUNT_NEXT = {
    'windup': ('attack', config.GRUNT_ATTACK_TIME),
    'attack': ('recover', config.GRUNT_RECOVER_TIME),
    'recover': ('run', 0),
}

GOBLIN_FRAME_W = 138
GOBLIN_FPS = {'idle': 1, 'windup': 1, 'charge': 10}

MAGE_FRAME_W = 152
# 시전 시간(0.4초) 동안 지팡이를 들었다가 앞으로 뻗는 두 프레임이 한 번씩 나온다.
MAGE_FPS = {'idle': 3, 'cast': 5}
FAMILIAR_FRAME_W = 158
FAMILIAR_FPS = 10

# 검사는 STYLE.md 기준 그리드(그림 1px = 화면 2px)로 그린 96px 캔버스다.
SWORDSMAN_FRAME_W = 96
# 캔버스 중심보다 몸통 중심이 이만큼(그림 px) 오른쪽에 있다. 앞쪽(왼쪽)은 칼이 뻗을 자리다.
SWORDSMAN_BODY_X = 7
# 발 아래 여백(그림 px)
SWORDSMAN_FOOT_PAD = 1
SWORDSMAN_WALK_FPS = 8
# 걷기 말고는 구간마다 시트를 따로 두고, 구간 시간 동안 한 번 재생한 뒤 마지막 프레임에 머문다.
SWORDSMAN_TIMES = {
    'windup': config.SWORDSMAN_WINDUP_TIME,
    'strike': config.SWORDSMAN_STRIKE_TIME,
    'recover': config.SWORDSMAN_RECOVER_TIME,
}
SWORDSMAN_NEXT = {'windup': 'strike', 'strike': 'recover', 'recover': 'walk'}
# 'high'는 위에서 아래로 내려베기, 'mid'는 가로베기다. 플레이어 막기의 종류 이름과 같다.
SWORDSMAN_ATTACKS = ('high', 'mid')
SWORDSMAN_SHEETS = ('walk',) + tuple(f'{attack}_{phase}' for attack in SWORDSMAN_ATTACKS
                                     for phase in ('windup', 'strike', 'recover'))
SWORDSMAN_BLOCK_FX_SCALE = 2
# parry-red를 렌더링할 때 준 height(그림 px)
SWORDSMAN_CLASH_H = 30
# 튕겨 날아가는 동안 칼이 튕겨 올라간 stagger 그림을 이 속도로 한 번 재생하고 마지막 프레임에 머문다.
SWORDSMAN_KNOCK_FPS = 8
# 땅에 떨어지면 death 시트를 무릎 꿇는 프레임부터 재생한다. 앞 프레임은 선 채로 베이는 그림이다.
SWORDSMAN_LAND_FRAME = 2


def swordsman_anchor(x, y):
    """검사 캔버스 중심의 게임 좌표. 몸통 중심이 x, 발이 y에 오게 한다."""
    scale = config.SPRITE_SCALE
    return x - SWORDSMAN_BODY_X * scale, y + (SWORDSMAN_FRAME_W / 2 - SWORDSMAN_FOOT_PAD) * scale


def monster_strip(name, frame_w):
    """몬스터 그림은 화면 크기 그대로 저장한다. 지상 몬스터는 발이 프레임 맨 아래에 있다."""
    return Strip(f'assets/monster/{name}.png', frame_w, scale=1)


class Monster:
    IS_BOSS = False

    def __init__(self, x, y, player):
        self.x = x
        self.y = y
        self.player = player
        self.dead = False

    def handle_collision(self, group, other):
        if group == 'sword:monster':
            self.kill(perfect=other.perfect_target is self)
        elif group == 'shard:monster':
            self.kill()

    def kill(self, by_dash=False, bonus=0, perfect=False):
        # 한 프레임에 칼과 스킬이 함께 닿아도 한 번만 처치한다.
        if self.dead:
            return
        self.dead = True
        self.die()
        self.player.on_kill(self, by_dash, bonus, perfect)
        skills.on_monster_killed(self.player, self)

    def gold(self, by_dash, bonus):
        base = self.GOLD + bonus + (self.DASH_BONUS if by_dash else 0)
        return base * config.STAGES[self.player.stage]['gold_rate']

    def dash_x(self):
        return self.x

    def on_dash_hit(self):
        self.kill(by_dash=True)

    def on_dive_hit(self):
        self.kill()

    def on_flurry_hit(self):
        self.kill()

    def die(self):
        game_world.remove_object(self)
        game_world.add_object(self.make_death(), game_world.LAYER_EFFECT)


class Grunt(Monster):
    GOLD = config.GRUNT_GOLD
    DASH_BONUS = 0
    AIRBORNE = False

    def __init__(self, x, y, player):
        super().__init__(x, y, player)
        self.state = 'run'
        self.timer = 0
        self.time = 0
        self.sprites = {name: monster_strip(f'grunt_{name}', GRUNT_FRAME_W) for name in GRUNT_FPS}

    def update(self, dt):
        self.time += dt
        gap = self.x - self.player.x
        # 불릿 타임에는 달려오기만 하고 공격 동작은 시작하지도 진행하지도 않는다 (CT-3).
        if self.player.bullet_target:
            if self.state == 'run' and 0 <= gap <= config.GRUNT_SIGHT:
                self.x -= config.GRUNT_SPEED * dt
        elif self.state == 'run':
            if 0 <= gap <= config.GRUNT_ATTACK_RANGE:
                self.state = 'windup'
                self.timer = config.GRUNT_WINDUP_TIME
                self.time = 0
            elif 0 <= gap <= config.GRUNT_SIGHT:
                self.x -= config.GRUNT_SPEED * dt
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.state, self.timer = GRUNT_NEXT[self.state]
                self.time = 0

    def draw(self, camera):
        sprite = self.sprites[self.state]
        frame = int(self.time * GRUNT_FPS[self.state]) % sprite.count
        sprite.draw(frame, self.x - camera.x, self.y + sprite.image.h / 2 - camera.y)

    def make_death(self):
        strip = monster_strip('grunt_death', GRUNT_FRAME_W)
        return OneShot(strip, DEATH_FPS, self.x, self.y + strip.image.h / 2)

    def get_bb(self):
        half_w = config.GRUNT_W / 2
        reach = config.GRUNT_ATTACK_REACH if self.state == 'attack' else 0
        return self.x - half_w - reach, self.y, self.x + half_w, self.y + config.GRUNT_H

    def dash_y(self):
        return self.y


class Goblin(Monster):
    GOLD = config.GOBLIN_GOLD
    DASH_BONUS = 0
    AIRBORNE = False

    def __init__(self, x, y, player):
        super().__init__(x, y, player)
        self.state = 'idle'
        self.timer = 0
        self.time = 0
        self.sprites = {name: monster_strip(f'goblin_{name}', GOBLIN_FRAME_W) for name in GOBLIN_FPS}

    def update(self, dt):
        self.time += dt
        # 불릿 타임에는 달려들지 않는다 (CT-3).
        if self.player.bullet_target:
            return
        if self.state == 'idle':
            if 0 <= self.x - self.player.x <= config.GOBLIN_SIGHT:
                self.state = 'windup'
                self.timer = config.GOBLIN_WINDUP_TIME
                self.time = 0
        elif self.state == 'windup':
            self.timer -= dt
            if self.timer <= 0:
                self.state = 'charge'
                self.time = 0
        else:
            # 피하든 부딪히든 멈추지 않고 화면 왼쪽 밖까지 달려 나간다.
            self.x -= config.GOBLIN_CHARGE_SPEED * dt

    def draw(self, camera):
        sprite = self.sprites[self.state]
        frame = int(self.time * GOBLIN_FPS[self.state]) % sprite.count
        sprite.draw(frame, self.x - camera.x, self.y + sprite.image.h / 2 - camera.y)

    def make_death(self):
        strip = monster_strip('goblin_death', GOBLIN_FRAME_W)
        return OneShot(strip, DEATH_FPS, self.x, self.y + strip.image.h / 2)

    def get_bb(self):
        half_w = config.GOBLIN_W / 2
        return self.x - half_w, self.y, self.x + half_w, self.y + config.GOBLIN_H

    def dash_y(self):
        return self.y


class Swordsman(Monster):
    """다가와서 상단 내려베기나 가로베기 중 하나를 무작위로 휘두른다. 맞는 막기(R 또는 F)로 막으면 튕겨 나가 죽는다."""
    GOLD = config.SWORDSMAN_GOLD
    DASH_BONUS = 0
    AIRBORNE = False

    def __init__(self, x, y, player):
        super().__init__(x, y, player)
        self.state = 'walk'
        self.attack = 'high'
        self.time = 0
        self.knocked = False
        self.sprites = {name: Strip(f'assets/monster/swordsman_{name}.png', SWORDSMAN_FRAME_W) for name in SWORDSMAN_SHEETS}

    def enter(self, state):
        self.state = state
        self.time = 0

    def update(self, dt):
        gap = self.x - self.player.x
        if self.state == 'walk':
            self.time += dt
            # 달려오는 플레이어가 타격 순간 칼끝에 닿도록 예비 동작 동안 좁혀질 거리만큼 일찍 시작한다.
            # 불릿 타임에는 다가오기만 하고 공격은 시작하지 않는다 (CT-3).
            closing = max(0, self.player.speed()) * config.SWORDSMAN_WINDUP_TIME
            if not self.player.bullet_target and 0 <= gap <= config.SWORDSMAN_REACH + closing:
                self.attack = random.choice(SWORDSMAN_ATTACKS)
                self.enter('windup')
            elif 0 <= gap <= config.SWORDSMAN_SIGHT:
                self.x -= config.SWORDSMAN_SPEED * dt
            return
        # 불릿 타임에는 하던 동작도 진행하지 않는다 (CT-3).
        if self.player.bullet_target:
            return
        self.time += dt
        if self.time >= SWORDSMAN_TIMES[self.state]:
            self.enter(SWORDSMAN_NEXT[self.state])
            if self.state == 'strike':
                self.strike()

    def strike(self):
        player = self.player
        gap = self.x - player.x
        # 뒤로 지나간 플레이어나 머리 위로 뛰어넘은 플레이어에게는 닿지 않는다.
        if not -config.SWORDSMAN_W / 2 <= gap <= config.SWORDSMAN_REACH or player.y >= self.y + config.SWORDSMAN_H:
            return
        if player.state is player.guard_state and player.guard_state.kind == self.attack:
            self.blocked()
        else:
            player.take_damage()

    def blocked(self):
        player = self.player
        player.freeze(config.SWORDSMAN_BLOCK_HIT_STOP)
        player.camera.shake(config.SWORDSMAN_BLOCK_SHAKE_TIME, config.SWORDSMAN_BLOCK_SHAKE_AMP)
        # 상단은 머리 위에 가로로 든 칼에서, 중단은 가슴 앞에 세운 칼에서 붉은 불똥이 튄다.
        # 시트의 기준점은 불똥이 떨어지는 바닥이고 칼이 맞부딪힌 점은 그보다 SWORDSMAN_CLASH_H 위에 있다.
        y = player.y + config.PLAYER_H * (1 if self.attack == 'high' else 0.6) - SWORDSMAN_CLASH_H * SWORDSMAN_BLOCK_FX_SCALE
        effect = Effect('parry-red', player.x + config.PLAYER_W / 2, y, scale=SWORDSMAN_BLOCK_FX_SCALE)
        game_world.add_object(effect, game_world.LAYER_EFFECT)
        self.knocked = True
        self.kill(bonus=config.SWORDSMAN_BLOCK_BONUS)

    def draw(self, camera):
        if self.state == 'walk':
            sprite = self.sprites['walk']
            frame = int(self.time * SWORDSMAN_WALK_FPS) % sprite.count
        else:
            sprite = self.sprites[f'{self.attack}_{self.state}']
            frame = min(int(self.time / SWORDSMAN_TIMES[self.state] * sprite.count), sprite.count - 1)
        x, y = swordsman_anchor(self.x, self.y)
        sprite.draw(frame, x - camera.x, y - camera.y)

    def make_death(self):
        if self.knocked:
            return SwordsmanKnockback(self.x, self.y)
        strip = Strip('assets/monster/swordsman_death.png', SWORDSMAN_FRAME_W)
        return OneShot(strip, DEATH_FPS, *swordsman_anchor(self.x, self.y))

    def get_bb(self):
        half_w = config.SWORDSMAN_W / 2
        return self.x - half_w, self.y, self.x + half_w, self.y + config.SWORDSMAN_H

    def dash_y(self):
        return self.y


class SwordsmanKnockback:
    """막혀서 튕겨 나가 죽는 검사. 칼이 튕겨 올라간 자세로 뒤로 날아가다 땅에 떨어지면 쓰러지고 사라진다."""

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.ground_y = y
        self.vx = config.SWORDSMAN_KNOCK_SPEED_X
        self.vy = config.SWORDSMAN_KNOCK_SPEED_Y
        self.time = 0
        self.landed = False
        # 떨어질 때 똑바로 서 있어야 쓰러지는 그림으로 이어지므로, 체공 시간 동안 정확히 KNOCK_TURNS바퀴 돈다.
        self.turn = config.SWORDSMAN_KNOCK_TURNS * 2 * math.pi
        self.spin = self.turn / (2 * self.vy / config.SWORDSMAN_KNOCK_GRAVITY)
        self.fly = Strip('assets/monster/swordsman_stagger.png', SWORDSMAN_FRAME_W)
        self.fall = Strip('assets/monster/swordsman_death.png', SWORDSMAN_FRAME_W)

    def update(self, dt):
        self.time += dt
        if self.landed:
            if SWORDSMAN_LAND_FRAME + self.time * DEATH_FPS >= self.fall.count:
                game_world.remove_object(self)
            return
        self.x += self.vx * dt
        self.vy -= config.SWORDSMAN_KNOCK_GRAVITY * dt
        self.y += self.vy * dt
        # 구덩이 위에서 막혀도 선 자리 높이에 떨어진다. 바로 쓰러져 사라지므로 바닥을 찾지 않는다.
        if self.y <= self.ground_y:
            self.y = self.ground_y
            self.landed = True
            self.time = 0

    def draw(self, camera):
        x, y = swordsman_anchor(self.x, self.y)
        if self.landed:
            self.fall.draw(SWORDSMAN_LAND_FRAME + int(self.time * DEATH_FPS), x - camera.x, y - camera.y)
            return
        # 뒤로 넘어가는 쪽(시계 방향)으로 돈다. 그림은 캔버스 중심을 축으로 돌므로 캔버스 중심도 몸통 중심 둘레로 같이 돌린다.
        rad = -min(self.spin * self.time, self.turn)
        cx, cy = self.x, self.y + config.SWORDSMAN_H / 2
        c, s = math.cos(rad), math.sin(rad)
        x, y = cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c
        frame = min(int(self.time * SWORDSMAN_KNOCK_FPS), self.fly.count - 1)
        self.fly.draw(frame, x - camera.x, y - camera.y, rad=rad)


class Familiar(Monster):
    GOLD = config.FAMILIAR_GOLD
    DASH_BONUS = config.FAMILIAR_DASH_BONUS
    AIRBORNE = True

    def __init__(self, x, y, player):
        super().__init__(x, y, player)
        self.base_y = y
        self.time = 0
        self.sprite = monster_strip('familiar_float', FAMILIAR_FRAME_W)

    def update(self, dt):
        self.time += dt
        self.y = self.base_y + config.FAMILIAR_FLOAT * math.sin(self.time * config.FAMILIAR_FLOAT_SPEED)

    def draw(self, camera):
        frame = int(self.time * FAMILIAR_FPS) % self.sprite.count
        self.sprite.draw(frame, self.x - camera.x, self.y - camera.y)

    def make_death(self):
        strip = monster_strip('familiar_death', FAMILIAR_FRAME_W)
        return OneShot(strip, DEATH_FPS, self.x, self.y)

    def get_bb(self):
        half = config.FAMILIAR_SIZE / 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def dash_y(self):
        return self.y - config.PLAYER_H / 2


class Mage(Monster):
    GOLD = config.MAGE_GOLD
    DASH_BONUS = 0
    AIRBORNE = False

    def __init__(self, x, y, player):
        super().__init__(x, y, player)
        self.state = 'idle'
        self.time = 0
        self.timer = 0
        self.sprites = {name: monster_strip(f'mage_{name}', MAGE_FRAME_W) for name in MAGE_FPS}
        game_world.add_collision_pair('reflected:mage', None, self)

    def muzzle_y(self):
        return self.y + config.MAGE_MUZZLE_Y

    def fire(self):
        bullet = Bullet(self.x - config.MAGE_W / 2, self.muzzle_y(), self.player.x, self.player.y + config.MAGE_MUZZLE_Y, self)
        game_world.add_object(bullet, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:bullet', None, bullet)
        game_world.add_collision_pair('sword:bullet', None, bullet)

    def update(self, dt):
        self.time += dt
        # 불릿 타임에는 공격이 멈춘다 (CT-3).
        if self.player.bullet_target or not 0 < self.x - self.player.x <= config.MAGE_SIGHT:
            return
        self.timer -= dt
        if self.timer > 0:
            return
        if self.state == 'idle':
            self.state = 'cast'
            self.timer = config.MAGE_CAST_TIME
        else:
            self.fire()
            self.state = 'idle'
            self.timer = config.MAGE_FIRE_INTERVAL - config.MAGE_CAST_TIME
        self.time = 0

    def draw(self, camera):
        sprite = self.sprites[self.state]
        frame = int(self.time * MAGE_FPS[self.state]) % sprite.count
        sprite.draw(frame, self.x - camera.x, self.y + sprite.image.h / 2 - camera.y)

    def make_death(self):
        strip = monster_strip('mage_death', MAGE_FRAME_W)
        return OneShot(strip, DEATH_FPS, self.x, self.y + strip.image.h / 2)

    def get_bb(self):
        half_w = config.MAGE_W / 2
        return self.x - half_w, self.y, self.x + half_w, self.y + config.MAGE_H

    def dash_y(self):
        return self.y

    def handle_collision(self, group, other):
        if group == 'reflected:mage':
            self.kill(bonus=config.MAGE_REFLECT_BONUS)
        else:
            super().handle_collision(group, other)
