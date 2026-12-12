import math
import random

import config
import game_world
import record
import sound
from bullet import Bullet
from sprite import Effect, OneShot, Strip
from ui import draw_overlay, draw_text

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
# 매복 등장에서 빠르게 걸어 들어와도 다리가 걷기 속도의 이 배수보다 빨리 움직이지 않게 한다.
AMBUSH_MAX_STRIDE = 2.5
# 검사들이 나오기 시작하고 이만큼(초) 뒤에 플레이어가 그쪽을 돌아본다.
AMBUSH_LOOK_DELAY = 0.15
# standoff 소리에서 북이 울리는 시각(초). 맞선 끝에 싸움이 시작되는 순간 북이 울리게 앞당겨 튼다.
STANDOFF_SOUND_DRUM = 1.1
# 걷기 말고는 구간마다 시트를 따로 두고, 구간 시간 동안 한 번 재생한 뒤 마지막 프레임에 머문다.
SWORDSMAN_TIMES = {
    'windup': config.SWORDSMAN_WINDUP_TIME,
    'strike': config.SWORDSMAN_STRIKE_TIME,
    'recover': config.SWORDSMAN_RECOVER_TIME,
    'stun': config.SWORDSMAN_STUN_TIME,
}
SWORDSMAN_NEXT = {'windup': 'strike', 'strike': 'recover', 'recover': 'walk', 'stun': 'walk'}
# 'high'는 위에서 아래로 내려베기, 'mid'는 가로베기다. 플레이어 막기의 종류 이름과 같다.
SWORDSMAN_ATTACKS = ('high', 'mid')
SWORDSMAN_SHEETS = ('walk', 'stagger') + tuple(f'{attack}_{phase}' for attack in SWORDSMAN_ATTACKS
                                               for phase in ('windup', 'strike', 'recover'))
SWORDSMAN_BLOCK_FX_SCALE = 2
# 베기로 처치하면 목을 치거나('neck') 허리를 베는('torso') 마무리 중 하나가 나온다. 머리와 상체가 멀리 날아가 캔버스가 더 크다.
SWORDSMAN_FINISHES = ('neck', 'torso')
SWORDSMAN_FINISH_FRAME_W = 128
SWORDSMAN_FINISH_FPS = 12
# parry-red를 렌더링할 때 준 height(그림 px)
SWORDSMAN_CLASH_H = 30
# 기절하면 칼이 튕겨 올라간 stagger 그림을 이 속도로 한 번 재생하고 마지막 프레임에 머문다.
SWORDSMAN_STAGGER_FPS = 8
# 기절한 동안 머리 위에서 도는 별. 중간 보스의 기절 별과 같은 그림이다.
SWORDSMAN_STARS_W = 56
SWORDSMAN_STARS_FPS = 10
SWORDSMAN_STARS_Y = config.SWORDSMAN_H + 12
# 참격의 불길에 기절한 적은 몸 위 이만큼에 별이 돈다.
STUN_STARS_ABOVE = 12
MISS_SIZE = 28
MISS_COLOR = (245, 241, 232)
# 밝은 안개 배경에서도 읽히도록 글자 아래에 어두운 그림자를 깐다.
MISS_SHADOW_COLOR = (13, 10, 18)
MISS_SHADOW = 2
# 머리 위 베기 게이지(몸 위 48~60px)보다 위에 띄운다.
MISS_ABOVE = 80
MISS_RISE = 24


def random_zone(width=config.SWORDSMAN_GAUGE_ZONE):
    """검사 타이밍 게이지에서 폭이 width인 초록 칸의 왼쪽 끝(0~1)을 무작위로 고른다."""
    return random.uniform(0, 1 - width)


def gauge_zone(width):
    """타이밍 게이지 초록 칸의 폭. 심안을 배웠으면 넓어진다."""
    return min(1, width * config.INSIGHT_ZONE_RATE) if record.has_skill('insight') else width


def swordsman_anchor(x, y, frame_w=SWORDSMAN_FRAME_W, facing=-1):
    """검사 캔버스 중심의 게임 좌표. 몸통 중심이 x, 발이 y에 오게 한다.
    마무리 죽음의 128px 캔버스도 몸을 같은 자리(가운데에서 BODY_X 오른쪽, 바닥 FOOT_PAD 위)에 그렸다."""
    scale = config.SPRITE_SCALE
    return x + facing * SWORDSMAN_BODY_X * scale, y + (frame_w / 2 - SWORDSMAN_FOOT_PAD) * scale


def monster_strip(name, frame_w):
    """몬스터 그림은 화면 크기 그대로 저장한다. 지상 몬스터는 발이 프레임 맨 아래에 있다."""
    return Strip(f'assets/monster/{name}.png', frame_w, scale=1)


class Monster:
    IS_BOSS = False
    # True면 베기 게이지가 거리 대신 타이밍(gauge_time, zone, gauge_cursor)을 보여 준다.
    TIMING_GAUGE = False
    # False면 플레이어가 몸에 부딪혀도 피해를 입지 않는다. 칼로만 공격하는 적이다.
    CONTACT_DAMAGE = True
    # True면 베였을 때 불꽃 대신 피가 튄다(blood-spray).
    BLEEDS = False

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

    def gold(self, by_dash, bonus):
        base = self.GOLD + bonus + (self.DASH_BONUS if by_dash else 0)
        return base * config.STAGES[self.player.stage]['gold_rate']

    def dash_x(self):
        return self.x

    def on_dash_hit(self):
        self.kill(by_dash=True)

    def on_slash_out_of_reach(self):
        """베기 게이지로 노리던 중 사거리 밖에서 벴을 때 불린다."""

    def on_dive_hit(self):
        self.kill()

    def on_wave_hit(self, wave):
        """참격의 불길이 처음 닿은 적이다."""
        self.kill()

    def on_wave_stun(self, time):
        """참격의 불길이 다른 적을 쓰러뜨린 뒤 닿았다. time초 동안 기절해 움직이지도 공격하지도 못한다.
        몬스터마다 update가 달라 인스턴스의 update와 draw를 기절용으로 잠시 덮어쓰고, 다 풀리면 지워 클래스의 것으로 돌린다."""
        self.stun_time = time
        if 'update' not in self.__dict__:
            self.stun_frame = 0
            self.stun_stars = Strip('assets/monster/stun_stars.png', SWORDSMAN_STARS_W)
            self.update = self.update_stunned
            self.draw = self.draw_stunned

    def update_stunned(self, dt):
        self.stun_time -= dt
        self.stun_frame += dt * SWORDSMAN_STARS_FPS
        if self.stun_time <= 0:
            del self.update
            del self.draw

    def draw_stunned(self, camera):
        type(self).draw(self, camera)
        stars = self.stun_stars
        stars.draw(int(self.stun_frame) % stars.count, self.x - camera.x, self.get_bb()[3] + STUN_STARS_ABOVE - camera.y)

    def on_iai_hit(self):
        """초속발도로 베였다. 칼을 칼집에 넣는 순간 쓰러진다."""
        self.kill(by_dash=True)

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


class TimingGauge:
    """머리 위 타이밍 게이지로만 벨 수 있는 적. 커서가 저절로 왕복하고, 커서가 초록 칸 안에 있을 때 벤 칼만 맞아 hp가 깎인다.
    gauge_time(게이지가 흐른 시간), zone(초록 칸 왼쪽 끝), last_sword, hp가 있어야 한다."""
    TIMING_GAUGE = True

    def miss(self):
        """빗나간 베기. MISS를 띄우고 초록 칸을 새 자리로 옮긴다."""
        game_world.add_object(MissText(self.x, self.get_bb()[3] + MISS_ABOVE), game_world.LAYER_EFFECT)
        sound.play_at('miss', self.x, self.player.camera)
        self.zone = random_zone(self.zone_width())

    def on_slash_out_of_reach(self):
        self.miss()

    def zone_width(self):
        """타이밍 게이지 초록 칸의 폭(게이지 전체가 1)."""
        return gauge_zone(config.SWORDSMAN_GAUGE_ZONE)

    def on_wave_hit(self, wave):
        # 검기는 게이지와 상관없이 단 수만큼 HP를 깎는다.
        self.hp -= wave.level
        if self.hp > 0:
            self.player.play_hit_feedback(self, False)
        else:
            self.kill()

    def gauge_cursor(self, time):
        """타이밍 게이지 커서의 위치(0~1). 끝에 닿으면 되돌아온다."""
        phase = time / config.SWORDSMAN_GAUGE_SWEEP_TIME % 2
        return phase if phase < 1 else 2 - phase

    def gauge_hit(self, sword):
        """sword가 게이지에 맞춰 베었으면 hp를 1 깎고 True를 돌려준다. 빗나가면 MISS를 띄운다."""
        # 칼은 SWORD_TIME 동안 매 프레임 닿으므로 한 번 휘두른 칼은 한 번만 판정한다.
        if sword is self.last_sword:
            return False
        self.last_sword = sword
        # 닿은 순간이 아니라 J를 누른 순간의 커서로 판정한다. 칼이 나온 뒤 흐른 시간과, 눌러 둔 베기가 나오기까지 기다린 시간만큼 거슬러 올라간다.
        cursor = self.gauge_cursor(self.gauge_time - (config.SWORD_TIME - sword.timer) - sword.click_age)
        # 화면 표시와 손의 지연을 감안해 초록 칸 앞뒤로 GAUGE_GRACE초 동안 커서가 움직이는 만큼 더 봐준다.
        grace = config.SWORDSMAN_GAUGE_GRACE / config.SWORDSMAN_GAUGE_SWEEP_TIME
        if not self.zone - grace <= cursor <= self.zone + self.zone_width() + grace:
            self.miss()
            return False
        self.hp -= 1
        # 남은 HP에 따라 칸 폭이 바뀌는 검사도 있어 HP를 깎은 뒤에 새 칸을 고른다.
        self.zone = random_zone(self.zone_width())
        return True


class Swordsman(TimingGauge, Monster):
    """다가와서 상단 내려베기나 가로베기 중 하나를 무작위로 휘두른다. 맞는 막기(U 또는 I)로 막으면 잠시 기절한다."""
    GOLD = config.SWORDSMAN_GOLD
    DASH_BONUS = 0
    AIRBORNE = False
    CONTACT_DAMAGE = False
    BLEEDS = True
    # 칼끝이 닿는 거리. 다가오는 플레이어가 이 거리에 닿는 순간 칼이 떨어지게 휘두른다.
    REACH = config.SWORDSMAN_REACH
    OPACITY = 1
    # 그림 파일 이름 앞부분(assets/monster/<ART>_<시트>.png)과, 땅에서 베어 처치할 때 고르는 마무리 죽음
    ART = 'swordsman'
    FINISHES = SWORDSMAN_FINISHES
    # 쓰러질 때 비명을 지른다.
    SCREAM = True

    def __init__(self, x, y, player, facing=-1, ambush=None):
        super().__init__(x, y, player)
        self.facing = facing
        self.ambush = ambush
        self.state = 'walk'
        self.attack = 'high'
        self.time = 0
        self.hp = config.SWORDSMAN_HP
        # 일섬에 맞아 밀려나야 하는 거리(px). 오른쪽이 +다.
        self.push = 0
        # 베기로 처치할 때 고른 마무리('neck', 'torso'). 그 밖의 방법으로 죽으면 None이다.
        self.finish = None
        self.gauge_time = 0
        self.zone = random_zone()
        self.last_sword = None
        self.sprites = {name: Strip(f'assets/monster/{self.ART}_{name}.png', SWORDSMAN_FRAME_W) for name in SWORDSMAN_SHEETS}
        self.stars = Strip('assets/monster/stun_stars.png', SWORDSMAN_STARS_W)

    def enter(self, state):
        self.state = state
        self.time = 0

    def clamp_to_ambush(self):
        if self.ambush and self.ambush.state == 'fight':
            half_w = config.SWORDSMAN_W / 2
            self.x = max(self.ambush.left + half_w, min(self.x, self.ambush.right - half_w))

    def update(self, dt):
        # 매복 등장 연출 동안은 SwordsmanAmbush가 위치를 옮긴다.
        if self.ambush and self.ambush.state != 'fight':
            return
        self.gauge_time += dt
        if self.state == 'walk':
            if self.ambush and self.player.x != self.x:
                self.facing = 1 if self.player.x > self.x else -1
            gap = (self.player.x - self.x) * self.facing
            # 다가오는 플레이어가 타격 순간 칼끝에 닿도록 예비 동작 동안 좁혀질 거리만큼 일찍 시작한다.
            # 불릿 타임에는 다가오기만 하고 공격은 시작하지 않는다 (CT-3).
            closing = max(0, -self.player.speed() * self.facing) * config.SWORDSMAN_WINDUP_TIME
            if (not self.player.bullet_target and 0 <= gap <= self.REACH + closing
                    and (not self.ambush or self.ambush.can_attack(self))):
                self.attack = random.choice(SWORDSMAN_ATTACKS)
                self.enter('windup')
            elif (0 <= gap <= config.SWORDSMAN_SIGHT or self.ambush) and (
                    not self.ambush or (gap > self.REACH and not self.ambush.is_blocked_ahead(self))):
                self.time += dt
                self.x += self.facing * config.SWORDSMAN_SPEED * dt
            elif self.ambush:
                self.time = 0
            else:
                self.time += dt
            self.clamp_to_ambush()
            return
        # 불릿 타임에는 하던 동작도 진행하지 않는다 (CT-3).
        if self.player.bullet_target:
            return
        if self.push:
            step = math.copysign(min(abs(self.push), config.SWORDSMAN_PUSH_SPEED * dt), self.push)
            self.x += step
            self.push -= step
            self.clamp_to_ambush()
        self.time += dt
        if self.time >= SWORDSMAN_TIMES[self.state]:
            self.enter(SWORDSMAN_NEXT[self.state])
            if self.state == 'strike':
                self.strike()

    def strike(self):
        player = self.player
        sound.play_at('enemy_swing', self.x, player.camera)
        gap = (player.x - self.x) * self.facing
        # 뒤로 지나간 플레이어나 머리 위로 뛰어넘은 플레이어에게는 닿지 않는다.
        if not -config.SWORDSMAN_W / 2 <= gap <= self.REACH or player.y >= self.y + config.SWORDSMAN_H:
            return
        guard = player.guard_state
        if player.state is guard and (guard.auto or guard.kind == self.attack):
            guard.kind = self.attack
            self.blocked()
        else:
            player.take_damage()

    def blocked(self):
        player = self.player
        if self.ambush:
            player.facing = -self.facing
        player.freeze(config.SWORDSMAN_BLOCK_HIT_STOP)
        player.camera.shake(config.SWORDSMAN_BLOCK_SHAKE_TIME, config.SWORDSMAN_BLOCK_SHAKE_AMP)
        sound.play_at('block', player.x, player.camera)
        # 상단은 머리 위에 가로로 든 칼에서, 중단은 가슴 앞에 세운 칼에서 붉은 불똥이 튄다.
        # 시트의 기준점은 불똥이 떨어지는 바닥이고 칼이 맞부딪힌 점은 그보다 SWORDSMAN_CLASH_H 위에 있다.
        y = player.y + config.PLAYER_H * (1 if self.attack == 'high' else 0.6) - SWORDSMAN_CLASH_H * SWORDSMAN_BLOCK_FX_SCALE
        effect = Effect('parry-red', player.x - self.facing * config.PLAYER_W / 2, y,
                        scale=SWORDSMAN_BLOCK_FX_SCALE, flip=self.facing > 0)
        game_world.add_object(effect, game_world.LAYER_EFFECT)
        # 막힌 칼에 밀려 물러서므로, 달려오던 플레이어가 기절한 몸에 바로 부딪히지 않는다.
        self.x -= self.facing * config.SWORDSMAN_BLOCK_PUSH
        self.clamp_to_ambush()
        self.enter('stun')

    def on_wave_stun(self, time):
        self.enter('stun')

    def on_dash_hit(self):
        # 일섬으로는 베이지 않고 기절한다. 일섬은 검사 몸 한가운데에서 끝나므로 바로 벨 수 있게 플레이어 앞으로 밀어낸다.
        player = self.player
        player.freeze(config.DASH_HIT_STOP)
        player.camera.shake(config.DASH_SHAKE_TIME, config.DASH_SHAKE_AMP)
        sound.play_at('block', self.x, player.camera)
        target_x = player.x + player.facing * config.SWORDSMAN_DASH_STUN_GAP
        if self.ambush:
            half_w = config.SWORDSMAN_W / 2
            target_x = max(self.ambush.left + half_w, min(target_x, self.ambush.right - half_w))
        self.push = target_x - self.x
        self.enter('stun')

    def handle_collision(self, group, other):
        if group != 'sword:monster':
            super().handle_collision(group, other)
            return
        if not self.gauge_hit(other):
            return
        if self.hp > 0:
            self.player.play_hit_feedback(self, False)
            return
        bonus = config.SWORDSMAN_STUN_BONUS if self.state == 'stun' else 0
        # 마무리 동작은 두 발로 서서 베는 그림이라 공중에서 벤 경우는 그냥 쓰러진다.
        if self.player.on_ground and self.FINISHES:
            self.finish = random.choice(self.FINISHES)
        self.kill(bonus=bonus, perfect=other.perfect_target is self)
        if self.finish:
            self.player.start_finish(self.finish)

    def draw(self, camera):
        x, y = swordsman_anchor(self.x, self.y, facing=self.facing)
        flip = self.facing > 0
        if self.state == 'stun':
            sprite = self.sprites['stagger']
            sprite.draw(min(int(self.time * SWORDSMAN_STAGGER_FPS), sprite.count - 1), x - camera.x, y - camera.y, self.OPACITY, flip)
            stars = int(self.time * SWORDSMAN_STARS_FPS) % self.stars.count
            self.stars.draw(stars, self.x - camera.x, self.y + SWORDSMAN_STARS_Y - camera.y)
            return
        if self.state == 'walk':
            sprite = self.sprites['walk']
            frame = int(self.time * SWORDSMAN_WALK_FPS) % sprite.count
        else:
            sprite = self.sprites[f'{self.attack}_{self.state}']
            frame = min(int(self.time / SWORDSMAN_TIMES[self.state] * sprite.count), sprite.count - 1)
        sprite.draw(frame, x - camera.x, y - camera.y, self.OPACITY, flip)

    def die(self):
        super().die()
        if self.SCREAM:
            sound.play_at('scream', self.x, self.player.camera)

    def make_death(self):
        flip = self.facing > 0
        if self.finish:
            strip = Strip(f'assets/monster/swordsman_death_{self.finish}.png', SWORDSMAN_FINISH_FRAME_W)
            return OneShot(strip, SWORDSMAN_FINISH_FPS, *swordsman_anchor(self.x, self.y, SWORDSMAN_FINISH_FRAME_W, self.facing), flip=flip)
        strip = Strip(f'assets/monster/{self.ART}_death.png', SWORDSMAN_FRAME_W)
        return OneShot(strip, DEATH_FPS, *swordsman_anchor(self.x, self.y, facing=self.facing), flip=flip)

    def get_bb(self):
        half_w = config.SWORDSMAN_W / 2
        return self.x - half_w, self.y, self.x + half_w, self.y + config.SWORDSMAN_H

    def dash_y(self):
        return self.y


class Footman(Swordsman):
    """검귀가 필살기를 모으는 동안 앞에 나타나는 잡몹 검사. 매복 검사와 같이 휘두르지만 타이밍 게이지 없이 한 번 베면 쓰러진다.
    달려오며 쉽게 베도록 바짝 다가와서야 칼이 떨어지고, 베기가 맞는 몸은 플레이어 쪽으로 넓다."""
    GOLD = config.LORD_FOOTMAN_GOLD
    TIMING_GAUGE = False
    REACH = config.LORD_FOOTMAN_REACH

    def handle_collision(self, group, other):
        Monster.handle_collision(self, group, other)

    def on_dash_hit(self):
        Monster.on_dash_hit(self)

    def on_slash_out_of_reach(self):
        Monster.on_slash_out_of_reach(self)

    def on_wave_hit(self, wave):
        Monster.on_wave_hit(self, wave)

    def get_bb(self):
        left, bottom, right, top = super().get_bb()
        return left - config.LORD_FOOTMAN_HIT_BONUS, bottom, right, top


class SwordsmanPack:
    """여러 검사가 한 화면에서 함께 싸울 때 앞 검사에 막히면 기다리고, 한 번에 한 명만 휘두르게 한다.
    검사들(enemies)과 플레이어(player), 검사가 움직일 수 있는 범위(left, right), 싸우는 중이면 'fight'인 state가 있어야 한다."""

    def is_blocked_ahead(self, enemy):
        index = self.enemies.index(enemy)
        for i, other in enumerate(self.enemies):
            if other is enemy or other.dead:
                continue
            # 플레이어 반대쪽에 있는 검사는 길을 막지 않는다.
            if (self.player.x - other.x) * enemy.facing < 0:
                continue
            dist = (other.x - enemy.x) * enemy.facing
            if 0 < dist < config.AMBUSH_ENEMY_SPACING or (dist == 0 and i < index):
                return True
        return False

    def can_attack(self, enemy):
        return not any(other is not enemy and not other.dead and other.state in ('windup', 'strike')
                       for other in self.enemies)


class SwordsmanAmbush(SwordsmanPack):
    """스테이지 1 중간 매복. 카메라가 멈추고 플레이어가 화면 가운데에 선 뒤, 양옆에서 검사 3명씩 걸어 나와 모두 처치할 때까지 싸운다."""
    NAME = '검사의 매복'

    def __init__(self, start_x, player):
        self.start_x = start_x
        self.player = player
        self.state = 'wait'
        self.timer = 0
        self.left = 0
        self.right = 0
        self.center_x = 0
        self.approach_dir = 1
        self.enemies = []
        self.entries = []

    def approach_speed(self):
        if (self.center_x - self.player.x) * self.approach_dir <= 0:
            return 0
        return self.approach_dir * self.player.run_speed()

    def alive_count(self):
        return sum(not enemy.dead for enemy in self.enemies)

    def start_intro(self):
        self.state = 'intro'
        self.timer = 0
        self.player.facing = 1
        self.player.camera.shake(*config.AMBUSH_THUNDER_SHAKE)
        sound.play('thunder')
        entry_dist = config.AMBUSH_STOP_X[-1] + config.AMBUSH_SPAWN_MARGIN
        for side_index, side in enumerate((-1, 1)):
            # 플레이어에게 가장 가까이 설 검사가 앞장서고 나머지가 뒤따른다.
            for row, stop_x in enumerate(reversed(config.AMBUSH_STOP_X)):
                target_x = self.left + stop_x if side < 0 else self.right - stop_x
                start_x = target_x + side * entry_dist
                delay = config.AMBUSH_ENTER_START + side_index * config.AMBUSH_SIDE_GAP + row * config.AMBUSH_ROW_GAP
                enemy = Swordsman(start_x, config.GROUND_TOP, self.player, facing=-side, ambush=self)
                self.enemies.append(enemy)
                self.entries.append((enemy, start_x, target_x, delay))
                game_world.add_object(enemy, game_world.LAYER_MONSTER)

    def standoff_start(self):
        return max(delay for *_, delay in self.entries) + config.AMBUSH_ENTER_TIME

    def in_standoff(self):
        return self.state == 'intro' and self.timer >= self.standoff_start()

    def start_fight(self):
        for enemy, _, target_x, _ in self.entries:
            enemy.x = target_x
            enemy.time = 0
            game_world.add_collision_pair('player:monster', None, enemy)
            game_world.add_collision_pair('sword:monster', None, enemy)
            game_world.add_collision_pair('shard:monster', None, enemy)
        self.player.facing = 1
        self.state = 'fight'

    def update_intro(self, dt):
        was_standoff = self.in_standoff()
        drum = self.standoff_start() + config.AMBUSH_STANDOFF_TIME - STANDOFF_SOUND_DRUM
        if self.timer < drum <= self.timer + dt:
            sound.play('standoff')
        self.timer += dt
        for enemy, start_x, target_x, delay in self.entries:
            u = min(1, max(0, (self.timer - delay) / config.AMBUSH_ENTER_TIME))
            # 빠르게 다가와 설 자리에서 느려지며 멈춘다. 다리는 움직이는 속도에 맞춰 놀린다.
            enemy.x = start_x + (target_x - start_x) * (1 - (1 - u) ** 2)
            if 0 < u < 1:
                speed = 2 * (1 - u) * abs(target_x - start_x) / config.AMBUSH_ENTER_TIME
                enemy.time += dt * min(AMBUSH_MAX_STRIDE, speed / config.SWORDSMAN_SPEED)
            else:
                enemy.time = 0
        # 검사가 나오는 쪽을 차례로 돌아본다.
        left_seen = config.AMBUSH_ENTER_START + AMBUSH_LOOK_DELAY
        right_seen = left_seen + config.AMBUSH_SIDE_GAP
        self.player.facing = -1 if left_seen <= self.timer < right_seen else 1
        if not was_standoff and self.in_standoff():
            self.player.camera.shake(*config.AMBUSH_STANDOFF_SHAKE)
        if self.timer >= self.standoff_start() + config.AMBUSH_STANDOFF_TIME:
            self.start_fight()

    def update(self, dt):
        if self.state == 'wait':
            if self.player.camera.base_x >= self.start_x:
                self.left = self.player.camera.base_x
                self.right = self.left + config.SCREEN_W
                self.center_x = self.left + config.SCREEN_W / 2
                self.approach_dir = 1 if self.player.x <= self.center_x else -1
                self.state = 'approach'
                self.timer = 0
                self.player.enter_ambush(self)
        elif self.state == 'approach':
            self.timer += dt
            if (self.player.x - self.center_x) * self.approach_dir >= 0:
                self.player.x = self.center_x
                if self.player.state is self.player.run_state and self.player.y <= config.GROUND_TOP:
                    self.start_intro()
        elif self.state == 'intro':
            self.update_intro(dt)
        elif self.state == 'fight':
            if self.alive_count() == 0 and self.player.state is not self.player.finish_state:
                self.state = 'clear'
                self.timer = 0
        elif self.state == 'clear':
            # 검은 띠가 다 빠진 뒤에 다시 달린다.
            self.timer += dt
            if self.timer >= config.AMBUSH_LETTERBOX_TIME:
                self.player.end_ambush()
                game_world.remove_object(self)

    def letterbox(self):
        """위아래 검은 띠가 들어온 비율. 가운데로 가는 동안 들어와 검사를 모두 처치할 때까지 남는다."""
        if self.state == 'approach':
            return min(1, self.timer / config.AMBUSH_LETTERBOX_TIME)
        if self.state in ('intro', 'fight'):
            return 1
        if self.state == 'clear':
            return max(0, 1 - self.timer / config.AMBUSH_LETTERBOX_TIME)
        return 0

    def flash_opacity(self):
        if self.state != 'intro':
            return 0
        for end, opacity in config.AMBUSH_FLASH:
            if self.timer < end:
                return opacity
        last_end, last_opacity = config.AMBUSH_FLASH[-1]
        return max(0, last_opacity * (1 - (self.timer - last_end) / config.AMBUSH_FLASH_FADE))

    def draw(self, camera):
        opacity = self.flash_opacity()
        if opacity > 0:
            draw_overlay('assets/ui/white.png', opacity)


class MissText:
    """빗나간 베기 위로 잠깐 떠오르는 MISS 글자. 수련장 허수아비는 같은 모양으로 입은 피해를 띄운다."""

    def __init__(self, x, y, text='MISS', color=MISS_COLOR):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.time = 0

    def update(self, dt):
        self.time += dt
        if self.time >= config.SWORDSMAN_MISS_TIME:
            game_world.remove_object(self)

    def draw(self, camera):
        y = self.y + MISS_RISE * self.time / config.SWORDSMAN_MISS_TIME
        x, y = self.x - camera.x, y - camera.y
        draw_text(MISS_SIZE, x + MISS_SHADOW, y - MISS_SHADOW, self.text, MISS_SHADOW_COLOR, align=0.5)
        draw_text(MISS_SIZE, x, y, self.text, self.color, align=0.5)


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
        sound.play_at('plasma_shot', self.x, self.player.camera, 0.8)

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


SKELETON_FRAME_W = 96
SKELETON_FPS = {'walk': 9, 'death': 12}
# 내려베기 시트(tools/make_skeleton_art.py)에서 구간마다 쓰는 프레임. 들어 올리고, 내려베고, 돌아온다.
SKELETON_FRAMES = {'windup': (0, 1, 2, 3), 'strike': (4,), 'recover': (5, 6)}
SKELETON_TIMES = {'windup': config.SKELETON_WINDUP_TIME, 'strike': config.SKELETON_STRIKE_TIME, 'recover': config.SKELETON_RECOVER_TIME}
SKELETON_NEXT = {'windup': 'strike', 'strike': 'recover', 'recover': 'walk'}
# 그림의 발 아래 여백(그림 px). 발이 바닥에 닿게 이만큼 내려 그린다.
SKELETON_FOOT_PAD = 1
SKELETON_COLLISION_GROUPS = ('player:monster', 'sword:monster', 'shard:monster')


class Skeleton(TimingGauge, Monster):
    """결계 미궁의 방 바닥에서 흙먼지와 함께 솟아오르는 해골. 방 안에 플레이어가 있으면 다가와 녹슨 칼을 내려벤다.
    몸에 닿아서는 다치지 않고 내려베는 칼끝에만 다친다. 솟는 동안은 칼에 맞지 않는다. room은 (왼쪽 x, 오른쪽 x)다.
    검사처럼 머리 위 타이밍 게이지의 초록 칸에 맞춰 SKELETON_HP번 베어야 쓰러진다."""
    GOLD = config.SKELETON_GOLD
    DASH_BONUS = 0
    AIRBORNE = False
    CONTACT_DAMAGE = False

    def __init__(self, x, y, player, room):
        super().__init__(x, y, player)
        self.room = room
        self.state = 'rise'
        self.time = 0
        self.hp = config.SKELETON_HP
        self.gauge_time = 0
        self.zone = random_zone()
        self.last_sword = None
        self.facing = -1 if player.x < x else 1
        self.sprites = {name: Strip(f'assets/monster/skeleton_{name}.png', SKELETON_FRAME_W) for name in ('walk', 'attack')}
        game_world.add_object(Effect('maze-skeleton-rise', x, y, scale=1), game_world.LAYER_EFFECT)

    def player_in_room(self):
        return self.room[0] <= self.player.x <= self.room[1]

    def enter(self, state):
        self.state = state
        self.time = 0
        if state == 'strike':
            self.strike()

    def strike(self):
        left = self.x if self.facing > 0 else self.x - config.SKELETON_REACH
        box = (left, self.y, left + config.SKELETON_REACH, self.y + config.SKELETON_H)
        sound.play_at('enemy_swing', self.x, self.player.camera, 0.8)
        p_left, p_bottom, p_right, p_top = self.player.get_bb()
        if p_left < box[2] and p_right > box[0] and p_bottom < box[3] and p_top > box[1]:
            self.player.take_damage()

    def update(self, dt):
        self.time += dt
        self.gauge_time += dt
        if self.state == 'rise':
            if self.time >= config.SKELETON_RISE_TIME:
                for group in SKELETON_COLLISION_GROUPS:
                    game_world.add_collision_pair(group, None, self)
                self.enter('walk')
        elif self.state == 'walk':
            if not self.player_in_room():
                return
            gap = self.player.x - self.x
            self.facing = 1 if gap > 0 else -1
            if abs(gap) <= config.SKELETON_ATTACK_RANGE:
                self.enter('windup')
            else:
                self.x += self.facing * config.SKELETON_SPEED * dt
        elif self.time >= SKELETON_TIMES[self.state]:
            self.enter(SKELETON_NEXT[self.state])

    def draw(self, camera):
        scale = config.SPRITE_SCALE
        x = self.x - camera.x
        if self.state == 'rise':
            # 땅 위로 올라온 만큼(윗부분)만 그려 바닥에서 솟아나는 것처럼 보이게 한다.
            image = self.sprites['walk'].image
            h = int(image.h * min(1, self.time / config.SKELETON_RISE_TIME))
            if h > 0:
                image.clip_composite_draw(0, image.h - h, SKELETON_FRAME_W, h, 0, 'h' if self.facing > 0 else '',
                                          x, self.y - SKELETON_FOOT_PAD * scale + h * scale / 2 - camera.y, SKELETON_FRAME_W * scale, h * scale)
            return
        if self.state == 'walk':
            sprite = self.sprites['walk']
            frame = int(self.time * SKELETON_FPS['walk']) % sprite.count if self.player_in_room() else 0
        else:
            sprite = self.sprites['attack']
            frames = SKELETON_FRAMES[self.state]
            frame = frames[min(len(frames) - 1, int(self.time / SKELETON_TIMES[self.state] * len(frames)))]
        sprite.draw(frame, x, self.y + (SKELETON_FRAME_W / 2 - SKELETON_FOOT_PAD) * scale - camera.y, flip=self.facing > 0)

    def handle_collision(self, group, other):
        if group != 'sword:monster':
            super().handle_collision(group, other)
            return
        if not self.gauge_hit(other):
            return
        if self.hp > 0:
            self.player.play_hit_feedback(self, False)
        else:
            self.kill(perfect=other.perfect_target is self)

    def make_death(self):
        strip = Strip('assets/monster/skeleton_death.png', SKELETON_FRAME_W)
        return OneShot(strip, SKELETON_FPS['death'], self.x, self.y + (SKELETON_FRAME_W / 2 - SKELETON_FOOT_PAD) * config.SPRITE_SCALE,
                       flip=self.facing > 0)

    def get_bb(self):
        half_w = config.SKELETON_W / 2
        return self.x - half_w, self.y, self.x + half_w, self.y + config.SKELETON_H

    def dash_y(self):
        return self.y
