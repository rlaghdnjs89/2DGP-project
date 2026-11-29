import json
import math
import os

from pico2d import (SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT, SDL_KEYDOWN, SDL_KEYUP, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_MOUSEMOTION,
                    SDLK_SPACE, SDLK_a, SDLK_d, SDLK_e, SDLK_f, SDLK_q, SDLK_r, SDLK_s, SDLK_w, get_time)

import config
import game_world
import record
import skills
from abyss import SMASH_GROUPS, Rampage, draw_raging
from coin import Coin
from sprite import Effect, Strip, load_fx_sheet
from ui import draw_overlay, mouse_pos

ANIMATION_FPS = {'run': 16, 'idle': 6, 'wakeup': 5, 'rise': 8, 'fall': 8, 'slide': 10, 'slash': 16, 'dash': 16, 'hit': 16, 'charge': 10, 'cut': 16,
                 'guard_high': 20, 'guard_mid': 20, 'finish_neck': 14, 'finish_torso': 12}
OTHER_BUTTON = {SDL_BUTTON_LEFT: SDL_BUTTON_RIGHT, SDL_BUTTON_RIGHT: SDL_BUTTON_LEFT}
MOVE_KEYS = {SDLK_a: -1, SDLK_d: 1}
GUARD_KEYS = {SDLK_r: 'high', SDLK_f: 'mid'}
ULTIMATES = ('fire3', 'ice3', 'bolt3')
# 연달아 벨 때 차례로 나오는 기본 베기 동작
SLASH_COMBO = ('slash', 'charge', 'cut')
CHARGE_FX = 'charge-up'
IMPLOSION_FX = 'implosion'
BURST_FX = 'plasma-explosion'
KILL_FX_SPEED = 1.5
KILL_FX_SCALE = 2
DASH_KILL_FX_SPEED = 2
STREAK_TRAILS = 8
# 검귀의 필살 참격을 맞받아치며 기를 모을 때 charge 뒤에 그리는 푸른 기운(tools/make_lord_art.py의 make_player_aura).
# 초록 칸을 맞춘 횟수(0~3단)마다 그림이 따로 있어 맞출수록 커진다.
# 위로 솟는 기운이 들어가게 charge보다 위로 AURA_PAD만큼 크고, charge 프레임마다 AURA_FLICKER장이 번갈아 일렁인다.
AURA_LEVELS = 4
AURA_PAD = 72
AURA_FLICKER = 4
AURA_FPS = 14


class PlayerArt:
    """스테이지마다 바뀌는 플레이어 그림. tools/make_player_art.py가 만든 그림이 없는 애니메이션은 스테이지 1 그림을 쓴다."""

    def __init__(self, stage):
        base = 'assets/player/stage1'
        folder = f'assets/player/stage{stage + 1}'
        if not os.path.exists(f'{folder}/meta.json'):
            folder = base
        metas = {}
        for path in {base, folder}:
            with open(f'{path}/meta.json', encoding='utf-8') as f:
                metas[path] = json.load(f)
        self.sprites, self.center_y, self.fps = {}, {}, {}
        # 몸이 빛날 때 겹쳐 그리는 금빛 실루엣. tools/make_player_glow.py가 만든 애니메이션에만 있다.
        self.glow = {}
        # 심연 폭주 중 몸을 감싸는 테두리('aura')와 눈빛('eyes'). tools/make_skill_fx_art.py가 만든 스테이지 3 애니메이션에만 있다.
        self.rage = {}
        # 반복하지 않고 마지막 프레임에 머무는 애니메이션
        self.hold = set()
        for name, fps in ANIMATION_FPS.items():
            path = folder if os.path.exists(f'{folder}/{name}.png') else base
            meta = metas[path]
            # 원본 해상도에 맞춰 줄인 그림이라 늘리지 않고 그린다.
            self.sprites[name] = Strip(f'{path}/{name}.png', meta['frame_w'], 1)
            if os.path.exists(f'{path}/{name}_glow.png'):
                self.glow[name] = Strip(f'{path}/{name}_glow.png', meta['frame_w'], 1)
            if os.path.exists(f'{path}/{name}_aura.png'):
                self.rage[name] = {layer: Strip(f'{path}/{name}_{layer}.png', meta['frame_w'], 1) for layer in ('aura', 'eyes')}
            self.center_y[name] = meta['center_y']
            self.fps[name] = meta['fps'].get(name, fps)
            if name in meta['hold']:
                self.hold.add(name)
        # 검귀는 스테이지 1에만 나오므로 스테이지 1 그림의 기운만 있다.
        self.auras = [Strip(f'{base}/charge_aura_{level}.png', metas[base]['frame_w'], 1) for level in range(AURA_LEVELS)]

    def draw(self, name, time, x, y, opacity=1, flip=False, duration=None, flip_v=False, body_h=config.PLAYER_H):
        """발이 (x, y)에 닿게 그린다. flip_v면 발이 위(y + body_h)에 닿게 거꾸로 그린다."""
        sprite = self.sprites[name]
        frame = self.frame(name, time, duration)
        draw_y = y + body_h - self.center_y[name] if flip_v else y + self.center_y[name]
        sprite.draw(frame, x, draw_y, opacity, flip, flip_v)

    def frame(self, name, time, duration):
        count = self.sprites[name].count
        if duration:
            return min(int(time / duration * count), count - 1)
        frame = int(time * self.fps[name])
        return min(frame, count - 1) if name in self.hold else frame % count

    def draw_aura(self, level, time, x, y, flip):
        """발이 (x, y)에 닿은 charge 뒤에 level단(0~3)의 푸른 기운을 그린다."""
        frame = self.frame('charge', time, None) * AURA_FLICKER + int(time * AURA_FPS) % AURA_FLICKER
        self.auras[level].draw(frame, x, y + self.center_y['charge'] + AURA_PAD / 2, flip=flip)

    def draw_rage(self, layer, name, time, x, y, opacity, flip, duration):
        """draw와 같은 자리에 심연 폭주의 테두리('aura')나 눈빛('eyes')을 그린다. 그림이 없는 동작이면 그리지 않는다."""
        if name in self.rage:
            self.rage[name][layer].draw(self.frame(name, time, duration), x, y + self.center_y[name], opacity, flip)

    def draw_glow(self, name, time, x, y, opacity, flip, duration):
        """draw와 같은 자리에 금빛 실루엣을 그린다. 실루엣이 없는 애니메이션이면 그리지 않는다."""
        if name in self.glow:
            self.glow[name].draw(self.frame(name, time, duration), x, y + self.center_y[name], opacity, flip)


class Run:
    ANIMATION = 'run'

    def __init__(self, player):
        self.player = player

    def enter(self):
        self.player.air_jumps = config.AIR_JUMPS

    def update(self, dt):
        player = self.player
        if player.try_flip():
            return
        if player.jump_buffer > 0:
            player.jump()
        elif player.try_attack():
            pass
        elif player.slide_buffer > 0 and player.s_held:
            player.change_state(player.slide_state)
        elif not player.on_ground:
            player.change_state(player.jump_state)


class Slide:
    ANIMATION = 'slide'

    def __init__(self, player):
        self.player = player
        self.timer = 0

    def enter(self):
        self.timer = 0
        self.player.slide_buffer = 0

    def update(self, dt):
        player = self.player
        self.timer += dt
        # 슬라이딩 중에 누른 공격이 끝난 뒤에 뒤늦게 나가지 않게 버린다.
        player.slash_buffer = 0
        player.dash_buffer = 0
        if player.try_flip():
            return
        if not player.on_ground:
            player.change_state(player.jump_state)
        elif not player.s_held or self.timer >= config.SLIDE_MAX_TIME:
            player.change_state(player.run_state)


class Jump:
    def __init__(self, player):
        self.player = player

    def enter(self):
        pass

    def update(self, dt):
        player = self.player
        if player.on_ground:
            player.change_state(player.run_state)
            # 착지 직전에 누른 입력이 같은 프레임에 이어지도록 Run에 바로 넘긴다.
            player.run_state.update(dt)
        elif player.try_flip():
            return
        elif player.jump_buffer > 0 and (player.coyote_timer > 0 or player.air_jumps > 0):
            if player.coyote_timer <= 0:
                player.air_jumps -= 1
            player.jump()
        elif player.slide_buffer > 0 and record.has_skill('dive'):
            player.change_state(player.dive_state)
        else:
            player.try_attack()


class Dive:
    ANIMATION = 'fall'

    def __init__(self, player):
        self.player = player

    def enter(self):
        self.player.slide_buffer = 0
        self.player.hang_timer = 0

    def update(self, dt):
        player = self.player
        player.vy = -config.DIVE_SPEED * player.gravity_dir
        if player.on_ground:
            player.land_dive()


class Fly:
    """중간 보스전의 비행. 움직임은 Player.fly가 맡고, 여기서는 점프와 슬라이딩을 받지 않게만 한다."""
    ANIMATION = 'dash'

    def __init__(self, player):
        self.player = player

    def enter(self):
        pass

    def update(self, dt):
        player = self.player
        if player.midboss:
            player.try_attack()
        else:
            player.change_state(player.jump_state)


class Slash:
    def __init__(self, player):
        self.player = player
        self.timer = 0
        self.prev_state = None
        self.ANIMATION = SLASH_COMBO[0]

    def enter(self):
        self.timer = 0

    def update(self, dt):
        player = self.player
        self.timer += dt
        # 왼손과 오른손 조작을 분리하므로 베는 중에도 점프와 슬라이딩은 그대로 받는다.
        self.prev_state.update(dt)
        if player.state is self and self.timer >= record.stat('attack_speed'):
            player.change_state(self.prev_state)


class Dash:
    ANIMATION = 'dash'

    def __init__(self, player):
        self.player = player
        self.timer = 0
        self.target = None
        self.start_x = 0
        self.start_y = 0

    def enter(self):
        self.timer = 0
        self.start_x = self.player.x
        self.start_y = self.player.y

    def update(self, dt):
        player = self.player
        self.timer += dt
        t = min(1, self.timer / config.DASH_TIME)
        # 대상이 움직여도 빗나가지 않도록 매 프레임 현재 위치로 보간한다.
        player.x = self.start_x + (self.target.dash_x() - self.start_x) * t
        player.y = self.start_y + (self.target.dash_y() - self.start_y) * t
        if t >= 1:
            player.finish_dash(self.target)


class Flurry:
    """천검난무. 그 자리에 떠서 주변을 연속으로 베고 그동안 무적이다."""
    ANIMATION = 'slash'

    def __init__(self, player):
        self.player = player
        self.timer = 0
        self.next_hit = 0
        self.effect = None

    def enter(self):
        player = self.player
        self.timer = config.FLURRY_TIME
        self.next_hit = 0
        player.flurry_cooldown = config.FLURRY_COOLDOWN
        player.vy = 0
        self.effect = Effect('dagger-flurry', 0, 0, player, config.FLURRY_FX_SPEED, flip=player.facing < 0, loop=True)
        game_world.add_object(self.effect, game_world.LAYER_EFFECT)

    def update(self, dt):
        player = self.player
        self.timer -= dt
        self.next_hit -= dt
        # 다음 프레임의 중력을 건너뛰어 그 높이에 머문다.
        player.hang_timer = dt
        if self.next_hit <= 0:
            self.next_hit = config.FLURRY_INTERVAL
            self.hit_around()
        if self.timer <= 0:
            game_world.remove_object(self.effect)
            player.change_state(player.run_state if player.on_ground else player.jump_state)

    def hit_around(self):
        player = self.player
        center_y = player.y + config.PLAYER_H / 2
        for monster in game_world.collision_pairs['player:monster'][1][:]:
            if math.hypot(monster.dash_x() - player.x, monster.dash_y() + config.PLAYER_H / 2 - center_y) <= config.FLURRY_RADIUS:
                monster.on_flurry_hit()


class Pierce:
    """관통 일섬. 화면 끝까지 곧게 돌진하며 경로의 적을 벤다."""
    ANIMATION = 'dash'

    def __init__(self, player):
        self.player = player
        self.timer = 0
        self.start_x = 0
        self.end_x = 0

    def enter(self):
        player = self.player
        self.timer = 0
        self.start_x = player.x
        if player.facing > 0:
            self.end_x = max(player.x, min(player.camera.base_x + config.SCREEN_W - config.PIERCE_END_MARGIN, player.forward_limit()))
        else:
            self.end_x = min(player.x, max(player.camera.base_x + config.PIERCE_END_MARGIN, player.forward_limit()))
        player.pierce_cooldown = config.PIERCE_COOLDOWN
        player.vy = 0
        player.hang_timer = 0

    def update(self, dt):
        player = self.player
        self.timer += dt
        t = min(1, self.timer / config.PIERCE_TIME)
        player.x = self.start_x + (self.end_x - self.start_x) * t
        for monster in game_world.collision_pairs['player:monster'][1][:]:
            if not monster.IS_BOSS and game_world.collide(player, monster):
                monster.kill(by_dash=True)
        if t >= 1:
            player.finish_pierce()


class Layer:
    """이펙트 사이에 끼워 넣는 그리기 호출."""

    def __init__(self, draw):
        self.draw = draw

    def update(self, dt):
        pass


class Flash:
    """화면 전체가 하얗게 번쩍였다가 사라진다."""

    def __init__(self, opacity, time):
        self.opacity = opacity
        self.time = time
        self.timer = time

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            game_world.remove_object(self)

    def draw(self, camera):
        draw_overlay('assets/ui/white.png', self.opacity * self.timer / self.time)


class Cut:
    """차원 절단. 힘을 모은 뒤 터뜨리고, 터진 뒤의 느린 시간은 Player.tick_cut_after가 맡는다."""

    def __init__(self, player):
        self.player = player
        self.timer = 0
        self.target = None
        self.layers = ()
        self.body = None
        self.dim_opacity = 0
        self.ANIMATION = 'charge'
        self.charge_time = load_fx_sheet(CHARGE_FX)[1]['meta']['pixelfx']['act']['hits'][0]['t']

    def enter(self):
        player = self.player
        self.timer = 0
        self.target = player.bullet_target
        self.ANIMATION = 'charge'
        player.bullet_target = None
        player.vy = 0
        player.hang_timer = 0
        self.dim_opacity = 0
        # 주변은 어두워지고, implosion의 어두운 구체가 플레이어를 가리지 않게 구체 위에 플레이어를 다시 그린다.
        dim = Layer(lambda camera: draw_overlay('assets/ui/black.png', self.dim_opacity))
        body = Layer(player.draw)
        self.layers = (dim, body)
        implosion_speed = config.IMPLOSION_POP_TIME / self.charge_time
        implosion = Effect(IMPLOSION_FX, 0, config.PLAYER_H / 2, player, implosion_speed, config.CUT_FX_SCALE)
        for layer in (dim, implosion, body, Effect(CHARGE_FX, 0, 0, player, scale=config.CUT_FX_SCALE)):
            game_world.add_object(layer, game_world.LAYER_EFFECT)

    def update(self, dt):
        if self.target is None:
            return
        self.timer += dt
        power = min(1, self.timer / self.charge_time)
        self.dim_opacity = config.CUT_DIM_OPACITY * power
        # 힘이 찰수록 땅이 크게 울린다.
        self.player.camera.shake(0.05, config.CUT_RUMBLE_AMP * power)
        if self.timer >= self.charge_time:
            for layer in self.layers:
                game_world.remove_object(layer)
            self.player.cut_target(self.target)
            # 터지는 빛과 집중선이 플레이어를 가리지 않게 그 위에 다시 그린다. 느린 시간이 끝나면 Player.tick_cut_after가 지운다.
            self.body = Layer(self.player.draw)
            game_world.add_object(self.body, game_world.LAYER_EFFECT)
            self.target = None
            self.ANIMATION = 'cut'
            self.player.animation_time = 0


class Sword:
    def __init__(self, player, spin, finisher, perfect_target, click_age):
        self.player = player
        self.spin = spin
        self.finisher = finisher
        # 베기를 누른 뒤 칼이 나오기까지 흐른 시간
        self.click_age = click_age
        # 게이지가 허용 범위에 있을 때 벤 몬스터. 이 칼로 처치하면 더 강한 타격 연출을 낸다.
        self.perfect_target = perfect_target
        self.timer = config.SWORD_TIME
        self.hit_boss = False

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            game_world.remove_object(self)

    def draw(self, camera):
        pass

    def get_bb(self):
        return self.player.slash_bb(self.spin)

    def handle_collision(self, group, other):
        pass


class Hit:
    ANIMATION = 'hit'

    def __init__(self, player):
        self.player = player
        self.timer = 0

    def enter(self):
        self.timer = 0

    def update(self, dt):
        player = self.player
        self.timer += dt
        # 맞은 순간 뒤로 밀렸다가 경직이 풀릴 때쯤 다시 달리는 속도를 되찾는다.
        player.x -= player.facing * config.KNOCKBACK_SPEED * max(0, 1 - self.timer / config.HIT_STUN_TIME) * dt
        if self.timer >= config.HIT_STUN_TIME:
            player.change_state(player.run_state if player.on_ground else player.jump_state)


class Guard:
    """막기. 'high'는 칼을 가로로 들어 머리 위를, 'mid'는 칼을 세로로 세워 몸 앞을 막는다."""

    def __init__(self, player):
        self.player = player
        self.timer = 0
        self.kind = 'high'
        # 검사 매복의 우클릭 막기는 위아래를 가리지 않고 막고, 막는 순간 검사의 공격에 맞춰 자세를 바꾼다.
        self.auto = False

    @property
    def ANIMATION(self):
        return f'guard_{self.kind}'

    def enter(self):
        self.timer = 0

    def update(self, dt):
        player = self.player
        self.timer += dt
        # 막는 중에도 베기를 누르면 막기를 끊고 곧바로 반격한다.
        if player.try_attack():
            return
        # 짧게 눌러도 GUARD_TIME 동안은 막고, 누르고 있으면 뗄 때까지 막는다.
        if self.timer < config.GUARD_TIME or (player.guard_click_held if self.auto else self.kind in player.held_guard):
            return
        if player.held_guard and not player.ambush:
            # 다른 쪽 막기 키를 아직 누르고 있으면 그 막기로 바꿔 든다.
            player.use_guard(next(iter(player.held_guard)))
        else:
            player.change_state(player.run_state if player.on_ground else player.jump_state)


class Gather:
    """검귀의 필살 참격을 맞받아치는 동안 그 자리에 떠서 힘을 모으고, 다 모으면 참격을 날린다(sword_lord.Clash)."""

    def __init__(self, player):
        self.player = player
        self.ANIMATION = 'charge'

    def enter(self):
        self.ANIMATION = 'charge'
        self.player.vy = 0
        self.player.hang_timer = 0

    def update(self, dt):
        pass


class Finish:
    """검사를 처치한 마무리 베기. 목을 치거나 허리를 베는 동작을 한 번 재생하고 베어 낸 자세에 머물다 돌아간다."""

    def __init__(self, player):
        self.player = player
        self.timer = 0
        self.ANIMATION = 'finish_neck'

    def enter(self):
        self.timer = 0

    def update(self, dt):
        player = self.player
        self.timer += dt
        if self.timer >= config.FINISH_TIME:
            player.change_state(player.run_state if player.on_ground else player.jump_state)


class WakeUp:
    """스테이지 1 시작 시 바닥에 누워 있다가 일어나는 연출."""
    ANIMATION = 'wakeup'

    def __init__(self, player):
        self.player = player
        self.timer = 0

    def enter(self):
        self.timer = 0

    def update(self, dt):
        self.timer += dt
        # 처음 잠시 누워 있는 동안에는 0번 프레임에 머물고, 그 뒤 일어나는 동작을 재생한다.
        self.player.animation_time = max(0, self.timer - config.WAKEUP_LIE_TIME)
        if self.timer >= config.WAKEUP_LIE_TIME + config.WAKEUP_RISE_TIME + config.WAKEUP_READY_TIME:
            self.player.change_state(self.player.run_state)


class Execute:
    """스테이지 1 보스 처형. Warden.execute와 boss.Ascension이 정한 동작을 재생하고, Ascension이 end_execution으로 끝낸다."""

    def __init__(self, player):
        self.player = player
        self.ANIMATION = 'charge'
        # 있으면 그 시간 동안 모든 프레임을 한 번 재생한다.
        self.duration = None
        self.body = None

    def enter(self):
        # 무릎 꿇은 보스와 겹쳐 서고, 목을 베는 순간 터지는 빛과 집중선에 가리지 않게 동작마다 맨 위에 다시 그린다.
        if self.body:
            game_world.remove_object(self.body)
        self.body = Layer(self.player.draw_shining)
        game_world.add_object(self.body, game_world.LAYER_EFFECT)

    def update(self, dt):
        pass


class Player:
    def __init__(self, camera, stage=0, intro=False):
        self.camera = camera
        self.x = config.PLAYER_SCREEN_X
        self.y = config.GROUND_TOP
        self.prev_y = self.y
        self.prev_top = self.y + config.PLAYER_H
        self.vy = 0
        # 1이면 아래로 떨어지는 보통 중력, -1이면 천장으로 붙는 반전 중력이다.
        self.gravity_dir = 1
        # 스테이지 2 중간 보스 전 중력 반전 구간이면 True다. SPACE가 일섬 대신 중력 반전이 된다.
        self.gravity_flip = False
        self.flip_trail = 0
        self.flip_buffer = 0
        # 1이면 오른쪽, -1이면 왼쪽을 본다. 달리기 구간에서는 늘 오른쪽이고 보스전에서는 가는 쪽, 멈추면 보스 쪽을 본다.
        self.facing = 1
        self.on_ground = True
        self.on_boss_head = False
        self.air_jumps = config.AIR_JUMPS
        self.coyote_timer = 0
        self.jump_buffer = 0
        self.slide_buffer = 0
        self.slash_buffer = 0
        self.dash_buffer = 0
        self.s_held = False
        self.sword = None
        self.dash_charges = self.max_dash_charges()
        self.dash_recharge = record.stat('dash_recharge')
        self.hang_timer = 0
        self.max_hp = int(record.stat('hp'))
        self.hp = self.max_hp
        self.invincible_timer = 0
        self.kills = 0
        self.run_time = 0
        self.run_gold = 0
        self.gold_fraction = 0
        self.combo = 0
        self.stage = stage
        record.data['best_stage'] = max(record.data['best_stage'], self.stage + 1)
        self.boss = None
        self.midboss = None
        # 마녀가 나타나 마법을 거는 동안과 검귀가 뛰어들어 분노하는 동안 True다. 제자리에 서서 입력을 받지 않는다.
        self.midboss_intro = False
        self.ambush = None
        # 매복 뒤 함께 달리며 싸우는 검귀(sword_lord.SwordLord)와, 그 필살 참격을 맞받아치는 동안의 sword_lord.Clash
        self.lord = None
        # 스테이지 3 중반에 쫓아오는 심연의 어둠(abyss.AbyssChase)과 후반 기믹 혈월 강림(abyss.BloodEclipse)
        self.abyss = None
        self.eclipse = None
        # 스테이지 3 달리기 구간의 심연 폭주(abyss.Rampage)
        self.rampage = Rampage(self)
        self.clash = None
        self.altar = None
        # 게임 시작 거처 구간(hideout.Hideout). 거처에서 스테이지 1로 넘어가기 전까지만 있다.
        self.hideout = None
        # 스테이지 1 보스 앞의 성문, 복도, 보스방 구간(castle_route.CastleRoute). 그 구간이 화면에 있을 때만 있다.
        self.route = None
        # 스테이지 2 중간 보스 뒤의 작은 발판 등반 구간(chunk_manager.RiftClimb). 등반하는 동안만 있다.
        self.climb = None
        self.window = None
        self.next_wall = None
        # 스테이지 1 보스를 처형한 뒤 몸에서 떠오른 빛(boss.Ascension). 획득할 때까지만 있고, 그동안은 A, D로 걷는다.
        self.relic = None
        # 빛을 흡수해 몸이 빛나는 세기(0~1). boss.Ascension이 정한다.
        self.glow = 0
        self.flurry_cooldown = 0
        self.pierce_cooldown = 0
        self.ultimate_cooldown = 0
        self.cast_timer = 0
        self.cleared = False
        self.upgraded = False
        self.just_upgraded = False
        self.dialogue_active = False
        # 화면 아래 대사 띠에 띄울 독백. HUD가 띄우고 비운다.
        self.line = None
        self.triple_count = 0
        self.triple_timer = 0
        self.slash_step = 0
        self.slash_combo_timer = 0
        self.held_move = set()
        # 누르고 있는 막기 키의 종류('high', 'mid')
        self.held_guard = set()
        self.guard_click_held = False
        # 마지막으로 본 마우스 커서의 화면 좌표. 아직 움직인 적이 없으면 None이다.
        self.mouse = None
        self.bullet_target = None
        self.bullet_timer = 0
        self.cut_after_timer = 0
        # 보스 처형에서 목을 벤 뒤의 슬로 모션이 남은 실제 시간
        self.slow_timer = 0
        self.press_times = {}
        self.animation_time = 0
        self.hit_stop = 0
        self.trail = []
        self.art = PlayerArt(stage)

        self.run_state = Run(self)
        self.slide_state = Slide(self)
        self.jump_state = Jump(self)
        self.slash_state = Slash(self)
        self.dash_state = Dash(self)
        self.dive_state = Dive(self)
        self.fly_state = Fly(self)
        self.flurry_state = Flurry(self)
        self.pierce_state = Pierce(self)
        self.cut_state = Cut(self)
        self.hit_state = Hit(self)
        self.guard_state = Guard(self)
        self.gather_state = Gather(self)
        self.finish_state = Finish(self)
        self.execute_state = Execute(self)
        self.wakeup_state = WakeUp(self)
        self.state = self.wakeup_state if intro else self.run_state

    def body_h(self):
        return config.SLIDE_H if self.state is self.slide_state else config.PLAYER_H

    def change_state(self, state):
        # 천장에 거꾸로 붙은 상태에서는 슬라이딩으로 키가 바뀔 때 발이 천장에 붙어 있게 y를 맞춘다.
        if self.gravity_dir < 0:
            if state is self.slide_state and self.state is not self.slide_state:
                self.y += config.PLAYER_H - config.SLIDE_H
            elif self.state is self.slide_state and state is not self.slide_state:
                self.y -= config.PLAYER_H - config.SLIDE_H
        self.state = state
        self.animation_time = 0
        state.enter()

    def jump(self):
        self.vy = config.JUMP_SPEED * self.gravity_dir
        self.jump_buffer = 0
        self.coyote_timer = 0
        self.hang_timer = 0
        self.change_state(self.jump_state)

    def try_flip(self):
        if self.gravity_flip and self.flip_buffer > 0:
            self.flip_gravity()
            return True
        return False

    def flip_gravity(self):
        if self.state is self.slide_state:
            self.change_state(self.run_state)
        self.gravity_dir *= -1
        self.vy = -self.gravity_dir * config.GRAVITY_FLIP_SPEED
        self.flip_trail = 0.3
        self.flip_buffer = 0
        self.coyote_timer = 0
        self.hang_timer = 0
        self.on_ground = False
        self.change_state(self.jump_state)
        self.camera.shake(0.08, 3)
        game_world.add_object(Effect('blink-out', self.x, self.y + config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)

    def end_gravity_flip(self):
        self.gravity_flip = False
        self.flip_buffer = 0
        self.flip_trail = 0
        if self.gravity_dir < 0:
            if self.state is self.slide_state:
                self.change_state(self.run_state)
            self.gravity_dir = 1
            self.vy = min(self.vy, 0)
            self.on_ground = False
            self.change_state(self.jump_state)

    def try_attack(self):
        # 운석을 시전하는 동안에는 공격할 수 없다.
        if self.cast_timer > 0:
            self.slash_buffer = 0
            self.dash_buffer = 0
            return False
        if not self.gravity_flip and self.dash_buffer > 0 and self.dash_charges > 0:
            target = self.find_dash_target()
            if target:
                self.start_dash(target)
                return True
            if record.has_skill('blink'):
                self.blink()
                return True
        if self.slash_buffer > 0 and self.state is not self.slash_state:
            self.start_slash()
            return True
        return False

    def start_slash(self):
        # 베는 중에 눌러 둔 베기는 앞 베기가 끝난 뒤에 나가므로, 누른 뒤 흐른 시간을 칼에 넘겨 누른 순간으로 판정하게 한다.
        click_age = config.INPUT_BUFFER - self.slash_buffer
        self.slash_buffer = 0
        spin = self.spin_ready()
        aim = self.gauge_target()
        perfect_target = aim[0] if aim and aim[1] <= aim[2] else None
        # 게이지로 노리던 몬스터가 사거리 밖이면 칼이 닿지 않으니 따로 알린다. 검사는 MISS를 띄운다.
        if aim and aim[1] > aim[2]:
            aim[0].on_slash_out_of_reach()
        self.slash_step = (self.slash_step + 1) % len(SLASH_COMBO) if self.slash_combo_timer > 0 else 0
        self.slash_combo_timer = config.SLASH_COMBO_WINDOW
        self.slash_state.ANIMATION = SLASH_COMBO[self.slash_step]
        self.slash_state.prev_state = self.state
        self.change_state(self.slash_state)
        finisher = self.count_triple()
        self.sword = Sword(self, spin, finisher, perfect_target, click_age)
        game_world.add_object(self.sword, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('sword:monster', self.sword, None)
        game_world.add_collision_pair('sword:bullet', self.sword, None)

    def spin_ready(self):
        """지금 베면 회전 베기가 나가는지."""
        return not self.on_ground and record.has_skill('spin')

    def slash_bb(self, spin):
        if spin:
            center_y = self.y + config.PLAYER_H / 2
            return (self.x - config.SPIN_REACH_X, center_y - config.SPIN_REACH_Y,
                    self.x + config.SPIN_REACH_X, center_y + config.SPIN_REACH_Y)
        bottom = self.y + (config.PLAYER_H - config.SWORD_H) / 2
        reach = config.THRUST_REACH if record.has_skill('thrust') else config.SWORD_REACH
        front = self.x + self.facing * config.PLAYER_W / 2
        left, right = (front, front + reach) if self.facing > 0 else (front - reach, front)
        return left, bottom, right, bottom + config.SWORD_H

    def gauge_target(self):
        """베기 게이지를 띄울 (몬스터, 몬스터까지 남은 거리, 베기 사거리)를 돌려준다.
        앞에 있고 베기 높이에 걸치는 몬스터 중 가장 가까운 것이다. 남은 거리가 사거리 이하면 지금 베어 맞힐 수 있다."""
        # 막는 중에도 클릭하면 막기를 끊고 바로 베므로 게이지를 보여 준다.
        if (self.bullet_target or self.in_ambush_cutscene() or self.midboss_intro
                or (self.boss and self.boss.holds_player())
                or not (self.can_use_skill_key() or self.state is self.guard_state)):
            return None
        sword_left, sword_bottom, sword_right, sword_top = self.slash_bb(self.spin_ready())
        front = self.x + self.facing * config.PLAYER_W / 2
        reach = sword_right - front if self.facing > 0 else front - sword_left
        aims = []
        for monster in skills.nearby_monsters(self):
            left, bottom, right, top = monster.get_bb()
            gap = left - front if self.facing > 0 else front - right
            # 이미 몸에 닿은 몬스터는 피해를 준 뒤라 노릴 대상이 아니다.
            # 부딪혀도 피해가 없는 몬스터는 겹친 채로도 뒤쪽 끝이 칼 앞에 남아 있는 동안 계속 노린다.
            far = right - front if self.facing > 0 else front - left
            close = gap >= 0 or not monster.CONTACT_DAMAGE and far > 0
            if close and gap <= reach + config.SLASH_GAUGE_LEAD and bottom <= sword_top and top >= sword_bottom:
                aims.append((max(gap, 0), monster))
        if not aims:
            return None
        gap, monster = min(aims, key=lambda aim: aim[0])
        return monster, gap, reach

    def count_triple(self):
        """이번 베기가 3연격의 마지막이면 True를 돌려준다."""
        if not record.has_skill('triple'):
            return False
        if self.triple_timer <= 0:
            self.triple_count = 0
            self.triple_timer = config.TRIPLE_WINDOW
        self.triple_count += 1
        if self.triple_count < 3:
            return False
        self.triple_timer = 0
        return True

    def find_dash_target(self):
        def dist2(monster):
            return (monster.x - self.x) ** 2 + (monster.dash_y() - self.y) ** 2

        monsters = game_world.collision_pairs['player:monster'][1]
        in_range = [m for m in monsters if (m.x - self.x) * self.facing > 0 and dist2(m) <= config.DASH_RANGE ** 2]
        return min(in_range, key=dist2, default=None)

    def start_dash(self, target):
        self.dash_buffer = 0
        self.dash_charges -= 1
        self.hang_timer = 0
        self.vy = 0
        # 돌진 중에 남은 베기 판정이 대상을 먼저 처치하면 돌진이 끝날 때 또 처치하게 된다.
        if self.sword:
            game_world.remove_object(self.sword)
        self.dash_state.target = target
        self.change_state(self.dash_state)

    def blink(self):
        self.dash_buffer = 0
        self.dash_charges -= 1
        game_world.add_object(Effect('blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        x = self.x + self.facing * config.BLINK_DISTANCE
        self.x = min(x, self.forward_limit()) if self.facing > 0 else max(x, self.forward_limit())
        if not self.on_ground:
            self.vy = 0
            self.hang_timer = config.DASH_HANG_TIME
        game_world.add_object(Effect('blink-in', self.x, self.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)

    def can_use_skill_key(self):
        return self.state in (self.run_state, self.jump_state, self.slash_state)

    def use_flurry(self):
        if record.has_skill('flurry') and self.flurry_cooldown <= 0 and self.can_use_skill_key():
            self.change_state(self.flurry_state)

    def use_pierce(self):
        if record.has_skill('pierce') and self.pierce_cooldown <= 0 and self.can_use_skill_key():
            if self.sword:
                game_world.remove_object(self.sword)
            self.change_state(self.pierce_state)

    def start_finish(self, kind):
        """검사를 처치한 마무리 베기를 한다. kind는 'neck'(목) 또는 'torso'(허리)다."""
        self.finish_state.ANIMATION = f'finish_{kind}'
        self.change_state(self.finish_state)

    def play_execution(self, animation, x, y, facing, duration=None):
        """보스 처형 중 (x, y)로 단숨에 옮겨 가 facing 쪽을 보고 animation을 재생한다."""
        if (x, y) != (self.x, self.y):
            self.streak_to(x, y)
        self.facing = facing
        self.vy = 0
        self.hang_timer = 0
        self.execute_state.ANIMATION = animation
        self.execute_state.duration = duration
        self.change_state(self.execute_state)

    def end_execution(self):
        game_world.remove_object(self.execute_state.body)
        self.execute_state.body = None
        # 보스전은 이미 끝났으므로 end_boss_fight처럼 다시 달려 갈 오른쪽을 본다.
        self.facing = 1
        self.change_state(self.run_state if self.on_ground else self.jump_state)

    def evolve(self, flash=True):
        """보스를 쓰러뜨리고 힘을 흡수해 다음 스테이지 모습으로 바뀐다. 스테이지 자체는 성문을 지날 때 바뀐다.
        flash면 바뀌는 순간 화면이 하얗게 번쩍인다."""
        self.art = PlayerArt(self.stage + 1)
        # 바뀐 모습이 빛기둥에 가리지 않게 빛기둥 위로 다시 올린다.
        game_world.remove_object(self.execute_state.body)
        game_world.add_object(self.execute_state.body, game_world.LAYER_EFFECT)
        if flash:
            game_world.add_object(Flash(config.ASCEND_FLASH_OPACITY, config.ASCEND_FLASH_TIME), game_world.LAYER_EFFECT)

    def draw_shining(self, camera):
        """처형 중 맨 위에 다시 그리는 몸. 빛나는 동안에는 몸 뒤에 금빛 테두리를 두르고 몸 위에도 금빛을 겹친다."""
        if self.glow <= 0:
            self.draw(camera)
            return
        name, time, duration = self.animation_name(), self.animation_time, self.execute_state.duration
        x, y, flip = self.x - camera.x, self.y - camera.y, self.facing < 0
        rim = config.ASCEND_GLOW_RIM
        for dx, dy in ((-rim, 0), (rim, 0), (0, -rim), (0, rim), (-rim, -rim), (rim, -rim), (-rim, rim), (rim, rim)):
            self.art.draw_glow(name, time, x + dx, y + dy, self.glow * config.ASCEND_GLOW_RIM_OPACITY, flip, duration)
        self.draw(camera)
        self.art.draw_glow(name, time, x, y, self.glow * config.ASCEND_GLOW_BODY_OPACITY, flip, duration)

    def in_execution(self):
        """스테이지 1 보스를 처형하고 빛을 획득해 바뀌는 연출 중인지. 장벽 앞에서 벌어지므로 그동안 장벽의 불릿 타임과 경고를 멈춘다."""
        return self.relic is not None or self.state is self.execute_state

    def use_guard(self, kind, auto=False):
        # 막는 중에 다시 누르면 다른 방향으로 바로 바꿔 들 수 있다.
        if self.can_use_skill_key() or self.state is self.guard_state:
            self.guard_state.kind = kind
            self.guard_state.auto = auto
            self.change_state(self.guard_state)

    def finish_pierce(self):
        game_world.add_object(Effect('crit-hit', self.x, self.y + config.PLAYER_H / 2, speed=DASH_KILL_FX_SPEED), game_world.LAYER_EFFECT)
        boss = self.boss
        # 등진 보스나 공중의 마녀처럼 높이가 다른 보스에게는 닿지 않는다.
        if boss and self.faces_boss() and self.y <= boss.y + boss.H and self.y + config.PLAYER_H >= boss.y:
            boss.on_pierce_hit()
        self.hang_timer = config.DASH_HANG_TIME
        self.change_state(self.jump_state)

    def forward_limit(self):
        """스킬로 앞으로 튀어 나갈 때 넘으면 안 되는 위치."""
        if self.boss:
            if self.faces_boss():
                return self.boss.dash_x()
            # 보스를 등지면 아레나 끝까지 갈 수 있다.
            half_w = config.PLAYER_W / 2
            if self.facing > 0:
                return self.boss.arena_right() - half_w - config.BOSS_CONTACT_GAP
            return self.camera.base_x + half_w
        if self.ambush:
            half_w = config.PLAYER_W / 2
            if self.facing > 0:
                return self.camera.base_x + config.SCREEN_W - half_w
            return self.camera.base_x + half_w
        if self.hideout and self.hideout.manual():
            return self.hideout.right_limit() if self.facing > 0 else self.hideout.left_limit()
        if self.facing < 0:
            return self.camera.base_x + config.PLAYER_W / 2
        if self.route and self.route.manual():
            return self.route.right_limit()
        if self.climb and self.climb.manual():
            return self.climb.right_limit()
        if self.altar:
            return self.altar.stop_x()
        if self.next_wall:
            return self.next_wall.x - config.PLAYER_W / 2 - config.BOSS_CONTACT_GAP
        return math.inf

    def faces_boss(self):
        return (self.boss.x - self.x) * self.facing > 0

    def finish_dash(self, target):
        target.on_dash_hit()
        if target.AIRBORNE:
            self.hang_timer = config.DASH_HANG_TIME
        self.change_state(self.jump_state)

    def land_dive(self):
        self.freeze(config.DIVE_HIT_STOP)
        self.camera.shake(config.DIVE_SHAKE_TIME, config.DIVE_SHAKE_AMP)
        game_world.add_object(Effect('heavy-landing', self.x, self.y), game_world.LAYER_EFFECT)
        left, right = self.x - config.DIVE_REACH, self.x + config.DIVE_REACH
        for monster in game_world.collision_pairs['player:monster'][1][:]:
            bb = monster.get_bb()
            # 지상 적만 맞는다. 공중의 사역마와 발판 위의 적은 충격파가 닿지 않는다.
            if not monster.AIRBORNE and bb[0] <= right and bb[2] >= left and abs(monster.y - self.y) < config.PLAYER_H:
                monster.on_dive_hit()
        self.change_state(self.run_state)

    def max_dash_charges(self):
        return config.DASH_MAX_CHARGES + 1 if record.has_skill('charge') else config.DASH_MAX_CHARGES

    def tick_dash_recharge(self, dt):
        if self.dash_charges == self.max_dash_charges():
            self.dash_recharge = record.stat('dash_recharge')
            return
        self.dash_recharge -= dt
        if self.dash_recharge <= 0:
            self.dash_charges += 1
            self.dash_recharge = record.stat('dash_recharge')

    def enter_boss_fight(self, boss):
        self.boss = boss

    def end_boss_fight(self):
        self.boss = None
        self.facing = 1

    def enter_midboss_intro(self):
        self.midboss_intro = True
        self.jump_buffer = 0
        self.slide_buffer = 0
        self.slash_buffer = 0
        self.dash_buffer = 0
        self.s_held = False
        if self.state in (self.slide_state, self.guard_state):
            self.change_state(self.run_state)

    def enter_midboss(self, midboss):
        self.end_gravity_flip()
        self.midboss_intro = False
        self.midboss = midboss
        self.vy = 0
        self.hang_timer = 0

    def end_midboss(self):
        self.midboss = None
        # 바닥 아래 트인 곳에서 끝나면 다시 깔리는 바닥 위로 올려 세운다. 그대로 두면 바닥 속에서 떨어져 죽는다.
        if self.y < config.GROUND_TOP:
            self.y = self.prev_y = config.GROUND_TOP
            self.vy = 0
        # 비행이 끝나면 떨어지는 동안 공중 점프를 쓸 수 있다.
        self.air_jumps = config.AIR_JUMPS

    def enter_ambush(self, ambush):
        self.ambush = ambush
        self.jump_buffer = 0
        self.slide_buffer = 0
        self.slash_buffer = 0
        self.dash_buffer = 0
        self.s_held = False
        if self.state in (self.slide_state, self.guard_state):
            self.change_state(self.run_state)

    def end_ambush(self):
        self.ambush = None
        self.facing = 1

    def start_gather(self, clash):
        self.clash = clash
        self.jump_buffer = 0
        self.slide_buffer = 0
        self.slash_buffer = 0
        self.dash_buffer = 0
        self.change_state(self.gather_state)

    def release_gather(self):
        self.gather_state.ANIMATION = 'cut'
        self.animation_time = 0

    def end_gather(self):
        if self.state is self.gather_state:
            self.change_state(self.run_state if self.on_ground else self.jump_state)

    def in_ambush_cutscene(self):
        return self.ambush is not None and self.ambush.state in ('approach', 'intro')

    def streak_to(self, x, y):
        """지나온 길에 잔상을 남기며 (x, y)로 단숨에 옮겨 간다."""
        for i in range(STREAK_TRAILS):
            t = i / STREAK_TRAILS
            self.trail.append((self.x + (x - self.x) * t, self.y + (y - self.y) * t, 0))
        self.x = x
        self.y = y

    def at_altar(self):
        return self.altar is not None and self.altar.is_stopped()

    def apply_stats(self):
        # 원석에서는 항상 HP가 가득 차 있으므로 늘어난 칸도 채운다.
        self.max_hp = int(record.stat('hp'))
        self.hp = self.max_hp

    def arrive_at_altar(self):
        self.hp = self.max_hp
        self.jump_buffer = 0
        self.slide_buffer = 0
        self.slash_buffer = 0
        self.dash_buffer = 0

    def enter_bullet_time(self, wall):
        self.bullet_target = wall
        self.bullet_timer = config.BULLET_TIME_MAX
        self.press_times.clear()
        self.jump_buffer = 0
        self.slide_buffer = 0
        self.slash_buffer = 0
        self.dash_buffer = 0
        # 슬라이딩에서는 절단으로 넘어갈 수 없으므로 달리기로 돌린다 (Q3).
        if self.state is self.slide_state:
            self.change_state(self.run_state)

    def end_bullet_time(self):
        self.bullet_target = None

    def tick_bullet_time(self, real_dt):
        self.bullet_timer -= real_dt
        if self.bullet_timer <= 0:
            target = self.bullet_target
            self.end_bullet_time()
            target.on_bullet_timeout()

    def is_simultaneous_click(self, button):
        if button not in OTHER_BUTTON:
            return False
        # 불릿 타임으로 느려져도 판정 시간은 변하지 않도록 실제 시간을 쓴다 (CT-1).
        now = get_time()
        other = OTHER_BUTTON[button]
        if other in self.press_times and now - self.press_times[other] <= config.SIMULTANEOUS_WINDOW:
            self.press_times.clear()
            return True
        self.press_times[button] = now
        return False

    def learned_ultimate(self):
        return next((skill for skill in ULTIMATES if record.has_skill(skill)), None)

    def use_ultimate(self):
        skill = self.learned_ultimate()
        # 궁극기는 보스에게만 쓰므로 달리기 구간과 마녀가 숨은 추억의 차원에서는 쿨타임을 쓰지 않는다.
        if skill and self.boss and not self.boss.hidden and self.ultimate_cooldown <= 0 and self.cast_timer <= 0:
            self.ultimate_cooldown = config.ULTIMATE_COOLDOWN
            skills.cast_ultimate(skill, self, self.boss)

    def cut_target(self, target):
        target.on_cut()
        self.cut_after_timer = config.CUT_AFTER_TIME
        self.camera.shake(config.CUT_SHAKE_TIME, config.CUT_SHAKE_AMP)
        self.freeze(config.CUT_HIT_STOP)
        center_x = self.camera.base_x + config.SCREEN_W / 2
        game_world.add_object(Effect(BURST_FX, *target.cut_center(), scale=config.CUT_FX_SCALE), game_world.LAYER_EFFECT)
        game_world.add_object(Effect('impact-frame', center_x, config.SCREEN_H / 2, speed=config.IMPACT_FRAME_SPEED, scale=config.IMPACT_FRAME_SCALE),
                              game_world.LAYER_EFFECT)

    def tick_cut_after(self, real_dt):
        """터진 뒤의 느린 시간을 실제 시간으로 재고, 이번 프레임의 시간 배율을 돌려준다."""
        self.cut_after_timer -= real_dt
        if self.cut_after_timer <= 0:
            game_world.remove_object(self.cut_state.body)
            self.change_state(self.run_state if self.on_ground else self.jump_state)
            return 1
        t = 1 - self.cut_after_timer / config.CUT_AFTER_TIME
        return config.CUT_AFTER_SCALE + (1 - config.CUT_AFTER_SCALE) * t * t

    def tick_slow_motion(self, real_dt):
        """슬로 모션을 실제 시간으로 재고, 이번 프레임의 시간 배율을 돌려준다. 처음이 가장 느리고 점점 제 속도로 돌아온다."""
        self.slow_timer = max(0, self.slow_timer - real_dt)
        t = 1 - self.slow_timer / config.BOSS_EXEC_SLOW_TIME
        return config.BOSS_EXEC_SLOW_SCALE + (1 - config.BOSS_EXEC_SLOW_SCALE) * t * t

    def handle_event(self, event):
        if event.type in (SDL_KEYDOWN, SDL_KEYUP) and event.key in MOVE_KEYS:
            # 보스전이 아닐 때 누른 키도 보스전에 들어가면 바로 움직이도록 항상 기록한다.
            if event.type == SDL_KEYDOWN:
                self.held_move.add(event.key)
            else:
                self.held_move.discard(event.key)
            return
        if event.type in (SDL_KEYDOWN, SDL_KEYUP) and event.key in GUARD_KEYS:
            # 원석이나 불릿 타임 중에 뗀 키도 눌린 채로 남지 않게 항상 기록한다.
            if event.type == SDL_KEYDOWN:
                self.held_guard.add(GUARD_KEYS[event.key])
            else:
                self.held_guard.discard(GUARD_KEYS[event.key])
        if event.type in (SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP) and event.button == SDL_BUTTON_RIGHT:
            self.guard_click_held = event.type == SDL_MOUSEBUTTONDOWN
        if event.type == SDL_MOUSEMOTION:
            # 비행이 시작되는 순간부터 커서를 따라가도록 항상 기록한다. 원석의 버튼도 이 이벤트를 쓰므로 아래로 그대로 넘긴다.
            self.mouse = mouse_pos(event)
        if self.at_altar():
            # 안전 구역에서는 원석 조작만 받는다.
            self.altar.handle_event(event)
            if event.type == SDL_KEYUP and event.key == SDLK_s:
                self.s_held = False
            return
        if (self.in_ambush_cutscene() or self.midboss_intro or self.state is self.wakeup_state
                or (self.boss and self.boss.holds_player())):
            if event.type == SDL_KEYUP and event.key == SDLK_s:
                self.s_held = False
            return
        if self.clash:
            # 맞받아치기 중에는 SPACE로 힘을 모으는 것만 받는다.
            if event.type == SDL_KEYDOWN and event.key == SDLK_SPACE:
                self.clash.press()
            elif event.type == SDL_KEYUP and event.key == SDLK_s:
                self.s_held = False
            return
        if self.bullet_target:
            # 불릿 타임 중 마우스는 동시 클릭 판정에만 쓰고 다른 입력은 받지 않는다 (CT-2, Q3).
            if event.type == SDL_MOUSEBUTTONDOWN:
                if self.is_simultaneous_click(event.button):
                    # 천검난무는 끝날 때 이펙트를 지우는데, 절단으로 넘어가면 끝나지 않으므로 여기서 지운다.
                    if self.state is self.flurry_state:
                        game_world.remove_object(self.flurry_state.effect)
                    self.change_state(self.cut_state)
            elif event.type == SDL_KEYUP and event.key == SDLK_s:
                self.s_held = False
            return
        if event.type == SDL_KEYDOWN and event.key == SDLK_f and self.relic and self.relic.in_reach():
            self.relic.collect()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_f and self.boss and self.boss.can_interact():
            self.boss.interact()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_f and self.hideout and self.hideout.can_interact():
            self.hideout.interact()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_f and self.route and self.route.can_interact():
            self.route.interact()
        elif event.type == SDL_KEYDOWN and event.key in GUARD_KEYS and not self.ambush:
            self.use_guard(GUARD_KEYS[event.key])
        elif event.type == SDL_KEYDOWN and event.key == SDLK_w:
            self.jump_buffer = config.INPUT_BUFFER
        elif event.type == SDL_KEYDOWN and event.key == SDLK_s:
            self.s_held = True
            self.slide_buffer = config.INPUT_BUFFER
        elif event.type == SDL_KEYUP and event.key == SDLK_s:
            self.s_held = False
        elif event.type == SDL_MOUSEBUTTONDOWN and self.ambush and event.button == SDL_BUTTON_RIGHT:
            self.use_guard(self.guard_state.kind, auto=True)
        elif event.type == SDL_MOUSEBUTTONDOWN:
            # 평소 좌클릭은 지연 없이 베기가 나가고, 우클릭까지 이어지면 궁극기가 함께 나간다.
            if event.button == SDL_BUTTON_LEFT:
                self.slash_buffer = config.INPUT_BUFFER
            if self.is_simultaneous_click(event.button):
                self.use_ultimate()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_SPACE:
            if self.gravity_flip:
                self.flip_buffer = config.INPUT_BUFFER
            else:
                self.dash_buffer = config.INPUT_BUFFER
        elif event.type == SDL_KEYDOWN and event.key == SDLK_q:
            self.use_flurry()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_e:
            self.use_pierce()

    def freeze(self, time):
        self.hit_stop = max(self.hit_stop, time)

    def update(self, dt):
        self.animation_time += dt
        self.trail = [(x, y, age + dt) for x, y, age in self.trail if age + dt < config.TRAIL_TIME]
        if self.state is self.dash_state or self.state is self.pierce_state or self.flip_trail > 0 or self.rampage.active():
            self.trail.append((self.x, self.y, 0))
        self.update_facing()
        if self.midboss and self.state in (self.run_state, self.jump_state, self.slide_state, self.dive_state, self.hit_state):
            self.change_state(self.fly_state)
        self.state.update(dt)
        self.coyote_timer = max(0, self.coyote_timer - dt)
        self.jump_buffer = max(0, self.jump_buffer - dt)
        self.flip_buffer = max(0, self.flip_buffer - dt)
        self.flip_trail = max(0, self.flip_trail - dt)
        self.slide_buffer = max(0, self.slide_buffer - dt)
        self.slash_buffer = max(0, self.slash_buffer - dt)
        self.dash_buffer = max(0, self.dash_buffer - dt)
        self.tick_dash_recharge(dt)
        self.triple_timer = max(0, self.triple_timer - dt)
        self.slash_combo_timer = max(0, self.slash_combo_timer - dt)
        self.flurry_cooldown = max(0, self.flurry_cooldown - dt)
        self.pierce_cooldown = max(0, self.pierce_cooldown - dt)
        self.ultimate_cooldown = max(0, self.ultimate_cooldown - dt)
        self.cast_timer = max(0, self.cast_timer - dt)
        self.invincible_timer = max(0, self.invincible_timer - dt)
        # 머리 위에 서 있으면 아래 stay_in_arena가 다시 True로 바꾼다.
        self.on_boss_head = False

        # 돌진 중에는 상태가 위치를 직접 정하고, 절단과 맞받아치기 중에는 그 자리에 떠서 힘을 모은다.
        if self.state in (self.dash_state, self.pierce_state, self.cut_state, self.gather_state):
            return

        self.x += self.speed() * dt
        self.prev_y = self.y
        self.prev_top = self.y + self.body_h()
        if self.midboss:
            self.fly(dt)
        elif self.hang_timer > 0:
            self.hang_timer -= dt
        else:
            # 등가속도 공식을 그대로 써서 프레임 수와 무관하게 점프 높이가 같게 한다.
            gravity = config.GRAVITY * config.STAGES[self.stage]['gravity']
            if self.vy * self.gravity_dir <= 0:
                gravity *= config.FALL_GRAVITY_RATIO
            accel = -gravity * self.gravity_dir
            self.y += self.vy * dt + accel * dt * dt / 2
            self.vy += accel * dt
            # 중력이 약한 스테이지에서는 2단 점프로 화면 위까지 올라갈 수 있어 천장에서 멈춘다. 위로 등반하거나 중력을 뒤집는 구간은 제외한다.
            ceiling = self.hideout.ceiling_limit() if self.hideout and self.hideout.is_inside() else config.SCREEN_H
            if not self.climb and not self.gravity_flip and self.y + config.PLAYER_H > ceiling:
                self.y = ceiling - config.PLAYER_H
                self.vy = min(self.vy, 0)
        if self.boss:
            self.stay_in_arena(dt)
        elif self.ambush:
            half_w = config.PLAYER_W / 2
            self.x = max(self.camera.base_x + half_w, min(self.x, self.camera.base_x + config.SCREEN_W - half_w))
        elif self.bullet_target:
            # 보스 뒤에서 쓰러뜨려 장벽 코앞에서 불릿 타임이 시작돼도 입력할 시간이 다 남도록 불릿 타임 동안에는 장벽에 닿지 않는다 (CT-6).
            self.x = min(self.x, self.bullet_target.x - config.PLAYER_W / 2 - config.BOSS_CONTACT_GAP)
        elif self.is_manual_move():
            # 카메라는 대개 뒤로 되감지 않으므로 화면 왼쪽 끝 밖으로는 나가지 못하게 막는다.
            # 성 안에서는 카메라가 뒤로도 따라오므로 이 끝은 복도 입구에서만 걸린다.
            left_limit = self.hideout.left_limit() if self.hideout and self.hideout.manual() else self.camera.base_x + config.PLAYER_W / 2
            if self.route and self.route.manual() and hasattr(self.route, 'left_limit'):
                left_limit = max(left_limit, self.route.left_limit())
            self.x = max(left_limit, self.x)
            # 거처와 성문, 보스방, 발판 등반에서는 카메라가 멈춰 있으므로 화면 오른쪽 끝 밖으로도 나가지 못한다.
            if self.hideout and self.hideout.manual():
                self.x = min(self.x, self.hideout.right_limit())
            if self.route and self.route.manual():
                self.x = min(self.x, self.route.right_limit())
            if self.relic and self.next_wall:
                # 빛을 획득하기 전에는 장벽을 지나가지 못한다.
                self.x = min(self.x, self.next_wall.x - config.PLAYER_W / 2 - config.BOSS_CONTACT_GAP)
            elif self.climb and self.climb.manual():
                self.x = min(self.x, self.climb.right_limit())
        # 다음 충돌 처리에서 지면에 닿으면 다시 True가 된다.
        self.on_ground = False

    def held_axis(self, keys):
        return sum(direction for key, direction in keys.items() if key in self.held_move)

    def fly(self, dt):
        """중력 없이 마우스 커서로 곧장 옮겨 화면 안을 떠다닌다. 지면 아래로는 내려가지 않아 떨어져 죽지 않는다."""
        # 카메라는 이번 프레임 끝에 달리는 속도만큼 흘러가므로 그 뒤의 화면을 기준으로 삼는다.
        left = self.camera.base_x + self.speed() * dt
        if self.mouse:
            # 몸 가운데가 커서에 오도록 옮긴다.
            self.fly_to(left + self.mouse[0], self.mouse[1] - config.PLAYER_H / 2, left)
        self.x, self.y = self.fly_clamp(self.x, self.y, left)
        self.vy = 0

    def fly_clamp(self, x, y, left):
        x = max(left + config.PLAYER_W / 2, min(x, left + config.FLY_MAX_SCREEN_X))
        y = max(config.MIDBOSS_FLOOR_Y, min(y, config.SCREEN_H - config.PLAYER_H))
        return x, y

    def fly_to(self, x, y, left):
        """(x, y)로 곧장 옮긴다. 가는 길에 장벽이나 탄이 있으면 그 자리에서 멈춰 맞으므로 순간이동으로 건너뛰지 못한다."""
        x, y = self.fly_clamp(x, y, left)
        if self.is_invincible():
            self.x, self.y = x, y
            return
        hazards = game_world.collision_pairs['player:strike'][1] + game_world.collision_pairs['player:bullet'][1]
        start_x, start_y = self.x, self.y
        # 판정 너비 간격으로 나눠 옮기면 장벽(판정과 같은 너비)이나 탄을 사이에 두고 건너뛰는 일이 없다.
        count = max(1, math.ceil(math.hypot(x - start_x, y - start_y) / config.FLY_HITBOX_W))
        for i in range(1, count + 1):
            self.x = start_x + (x - start_x) * i / count
            self.y = start_y + (y - start_y) * i / count
            if any(game_world.collide(self, hazard) for hazard in hazards):
                return

    def update_facing(self):
        """보스전이나 직접 이동 스테이지에서 보는 방향을 맞춘다. 돌진 중에는 처음 노린 쪽을 그대로 본다."""
        if self.state in (self.dash_state, self.pierce_state):
            return
        if self.boss:
            move = self.speed()
            if move == 0 and self.on_boss_head:
                # 머리 위에서 키를 떼면 보스 중심에서 먼 쪽으로 미끄러져 내려온다.
                move = self.x - self.boss.x
            if move:
                self.facing = 1 if move > 0 else -1
            elif self.x != self.boss.x:
                self.facing = 1 if self.boss.x > self.x else -1
        elif self.ambush:
            if self.ambush.state in ('approach', 'fight'):
                move = self.speed()
                if move:
                    self.facing = 1 if move > 0 else -1
        elif self.is_manual_move():
            if self.at_altar() or self.bullet_target:
                self.facing = 1
            else:
                move = self.speed()
                if move:
                    self.facing = 1 if move > 0 else -1

    def stay_in_arena(self, dt):
        """보스전에서 화면과 장벽 안에 머물고 보스 몸통을 뚫지 못한다. 보스 머리보다 높이 뛰면 위로 넘어갈 수 있다."""
        boss = self.boss
        half_w = config.PLAYER_W / 2
        gap = config.BOSS_CONTACT_GAP
        self.x = max(self.camera.base_x + half_w, min(self.x, boss.arena_right() - half_w - gap))
        # 순간이동 중인 마녀는 몸통이 없다.
        if boss.hidden:
            return
        left, bottom, right, top = boss.get_bb()
        reach = half_w + gap
        if self.x + reach <= left or self.x - reach >= right or self.y >= top + gap or self.y + config.PLAYER_H <= bottom - gap:
            return
        side = 1 if self.x > boss.x else -1
        if self.prev_y >= top + gap:
            # 머리 위에 내려앉으면 누르는 쪽으로 걸어가고, 누르지 않으면 가까운 쪽으로 미끄러져 내려온다.
            self.y = top + gap
            self.vy = 0
            self.on_boss_head = True
            if self.speed() == 0:
                self.x += side * config.BOSS_SLIDE_SPEED * dt
        elif self.prev_y + config.PLAYER_H <= bottom - gap and bottom - gap - config.PLAYER_H >= config.GROUND_TOP:
            # 공중의 마녀 아래에서 뛰어오르면 머리를 부딪힌다. 강림하는 마녀 밑은 자리가 없어 땅속으로 밀리므로 옆으로 밀어낸다.
            self.y = bottom - gap - config.PLAYER_H
            self.vy = min(self.vy, 0)
        else:
            self.x = right + reach if side > 0 else left - reach

    def animation_name(self):
        if self.state is self.jump_state:
            # 머리 위에서는 걷거나 미끄러져 내려오므로 늘 움직인다.
            if self.on_boss_head:
                return 'run'
            return 'rise' if self.vy * self.gravity_dir > 0 else 'fall'
        if self.state is self.run_state and self.speed() == 0:
            return 'idle'
        return self.state.ANIMATION

    def draw(self, camera):
        flip = self.facing < 0
        flip_v = self.gravity_dir < 0
        body_h = self.body_h()
        for x, y, age in self.trail:
            opacity = config.TRAIL_OPACITY * (1 - age / config.TRAIL_TIME)
            self.art.draw('dash', 0, x - camera.x, y - camera.y, opacity, flip, flip_v=flip_v, body_h=body_h)

        blink = self.invincible_timer > 0 and int(self.invincible_timer * config.BLINK_HZ) % 2 == 0
        opacity = config.BLINK_OPACITY if blink else 1
        # 베기는 공격 속도 강화로 짧아져도 휘두르는 끝 동작까지 보이게 상태 길이에 맞춰 재생한다.
        if self.state is self.slash_state:
            duration = record.stat('attack_speed')
        elif self.state is self.wakeup_state:
            duration = config.WAKEUP_RISE_TIME
        else:
            duration = self.execute_state.duration if self.state is self.execute_state else None
        if self.state is self.gather_state and self.gather_state.ANIMATION == 'charge':
            level = sum(self.clash.results)
            self.art.draw_aura(level, self.animation_time, self.x - camera.x, self.y - camera.y, flip)
        if self.rampage.active():
            draw_raging(self.art, self.animation_name(), self.animation_time, self.x - camera.x, self.y - camera.y, flip, duration,
                        opacity, self.rampage.time, self.rampage.rage())
            return
        self.art.draw(self.animation_name(), self.animation_time, self.x - camera.x, self.y - camera.y,
                      opacity, flip, duration, flip_v, body_h)

    def get_bb(self):
        if self.midboss:
            half_w = config.FLY_HITBOX_W / 2
            bottom = self.y + (config.PLAYER_H - config.FLY_HITBOX_H) / 2
            return self.x - half_w, bottom, self.x + half_w, bottom + config.FLY_HITBOX_H
        half_w = config.PLAYER_W / 2
        h = config.SLIDE_H if self.state is self.slide_state else config.PLAYER_H
        return self.x - half_w, self.y, self.x + half_w, self.y + h

    def is_invincible(self):
        # 불릿 타임에는 장벽 외의 피해를 받지 않는다. 장벽에 닿으면 불릿 타임을 먼저 끝낸다.
        return (self.invincible_timer > 0 or self.rampage.active() or self.bullet_target is not None or self.at_altar() or self.in_ambush_cutscene()
                or self.midboss_intro or (self.boss is not None and self.boss.holds_player())
                or (self.hideout is not None and self.hideout.is_inside())
                or self.state in (self.dash_state, self.pierce_state, self.flurry_state, self.cut_state, self.finish_state, self.execute_state, self.wakeup_state))

    def take_damage(self):
        if self.is_invincible():
            return
        self.hp -= 1
        self.invincible_timer = config.INVINCIBLE_TIME
        self.combo = 0
        self.freeze(config.HURT_HIT_STOP)
        self.camera.shake(config.HURT_SHAKE_TIME, config.HURT_SHAKE_AMP)
        # player:ground 그룹을 먼저 처리하므로 이번 프레임의 착지 여부가 이미 반영되어 있다.
        if self.on_ground:
            self.change_state(self.hit_state)

    def camera_locked(self):
        # 목을 베면 보스전은 끝나지만 처형과 빛 획득이 끝날 때까지 보스방에 멈춰 둔다.
        return self.boss is not None or self.ambush is not None or self.in_execution() or self.state is self.cut_state

    def camera_limit(self):
        return min(self.hideout.camera_limit() if self.hideout else math.inf,
                   self.route.camera_limit() if self.route else math.inf,
                   self.climb.camera_limit() if self.climb else math.inf)

    def camera_floor(self):
        if self.hideout:
            return self.hideout.camera_floor()
        if self.route:
            return self.route.camera_floor()
        if self.climb:
            return self.climb.camera_floor()
        return None

    def is_manual_move(self):
        return self.relic is not None or (config.STAGES[self.stage]['manual_move']
                or (self.hideout is not None and self.hideout.manual())
                or (self.route is not None and self.route.manual())
                or (self.climb is not None and self.climb.manual()))

    def run_speed(self):
        rampage = config.RAMPAGE_SPEED if self.rampage.active() else 1
        return config.SCROLL_SPEED * config.STAGES[self.stage]['speed'] * rampage

    def speed(self):
        # 절단과 맞받아치기, 마무리 베기, 처형, 기상 연출 중에는 제자리에 선다.
        if self.state in (self.cut_state, self.gather_state, self.finish_state, self.execute_state, self.wakeup_state):
            return 0
        if self.midboss_intro:
            return 0
        if self.hideout and self.hideout.holds_player():
            return 0
        if self.route and self.route.holds_player():
            return 0
        if self.ambush:
            if self.ambush.state == 'approach':
                return self.ambush.approach_speed()
            if self.ambush.state != 'fight' or self.state is self.hit_state or self.state is self.dive_state:
                return 0
            return self.held_axis(MOVE_KEYS) * config.BOSS_FIGHT_MOVE_SPEED
        if self.boss:
            # 마녀를 따라 차원으로 들어가거나 차원을 찢고 나오는 동안에는 제자리에 선다.
            if self.state is self.hit_state or self.state is self.dive_state or self.boss.holds_player():
                return 0
            return self.held_axis(MOVE_KEYS) * config.BOSS_FIGHT_MOVE_SPEED
        run_speed = self.run_speed()
        # 직접 걷는 곳에서는 허수아비 앞까지 걸어가야 하고, 멈춘 뒤 도전할 때까지는 서 있는다.
        if self.altar and (self.altar.is_stopped() or not self.is_manual_move()):
            return run_speed * self.altar.speed_ratio()
        if self.bullet_target:
            return run_speed
        if self.is_manual_move():
            if self.state is self.hit_state or self.state is self.dive_state:
                return 0
            if self.hideout and self.hideout.is_inside():
                walk_speed = config.HIDEOUT_WALK_SPEED
            elif self.route and hasattr(self.route, 'move_speed'):
                walk_speed = self.route.move_speed()
            else:
                walk_speed = run_speed
            return self.held_axis(MOVE_KEYS) * walk_speed
        return run_speed * (self.climb.speed_scale() if self.climb else 1)

    def play_hit_feedback(self, monster, by_dash, perfect=False):
        y = monster.dash_y() + config.PLAYER_H / 2
        flip = self.facing < 0
        if perfect:
            self.freeze(config.PERFECT_HIT_STOP)
            self.camera.shake(config.PERFECT_SHAKE_TIME, config.PERFECT_SHAKE_AMP)
            # 멈춤 동안에는 효과 레이어도 멈추므로 번쩍임이 멈춘 화면 위에 그대로 남았다가 사라진다.
            game_world.add_object(Flash(config.PERFECT_FLASH_OPACITY, config.PERFECT_FLASH_TIME), game_world.LAYER_EFFECT)
            effect = Effect('crit-hit', monster.dash_x(), y, speed=DASH_KILL_FX_SPEED, scale=config.PERFECT_FX_SCALE, flip=flip)
        elif by_dash:
            self.freeze(config.DASH_HIT_STOP)
            self.camera.shake(config.DASH_SHAKE_TIME, config.DASH_SHAKE_AMP)
            effect = Effect('crit-hit', monster.dash_x(), y, speed=DASH_KILL_FX_SPEED, flip=flip)
        else:
            hit = load_fx_sheet('sword-slash')[1]['meta']['pixelfx']['act']['hits'][0]
            self.freeze(hit['freeze'] * config.SLASH_HIT_STOP_RATIO)
            self.camera.shake(hit['shake'], hit['amp'] * config.SPRITE_SCALE)
            effect = Effect('hit-spark', monster.dash_x(), y, speed=KILL_FX_SPEED, scale=KILL_FX_SCALE, flip=flip)
        if monster.BLEEDS:
            # 불꽃 대신 피가 튄다. 시트의 기준점은 피가 떨어지는 바닥이라 발 높이에 놓는다.
            effect = Effect('blood-spray', monster.dash_x(), monster.y, flip=flip)
        game_world.add_object(effect, game_world.LAYER_EFFECT)

    def gain_gold(self, amount, x, y):
        # 배율로 생기는 소수점이 쌓이도록 따로 누적하고 정수 부분만 골드로 옮긴다.
        self.gold_fraction += amount * (1 + record.stat('gold_gain'))
        gained = int(self.gold_fraction)
        self.gold_fraction -= gained
        record.data['gold'] += gained
        self.run_gold += gained
        for _ in range(min(gained, config.COIN_MAX)):
            game_world.add_object(Coin(x, y, self), game_world.LAYER_EFFECT)

    def on_parry(self, x, y):
        self.gain_gold(config.PARRY_GOLD, x, y)

    def on_kill(self, monster, by_dash=False, bonus=0, perfect=False):
        self.gain_gold(monster.gold(by_dash, bonus), monster.dash_x(), monster.dash_y() + config.PLAYER_H / 2)
        self.play_hit_feedback(monster, by_dash, perfect)
        self.rampage.on_kill(by_dash or perfect)
        self.kills += 1
        self.combo += 1
        if self.combo % config.COMBO_HEAL == 0 and self.hp < self.max_hp:
            self.hp += 1

    def enter_stage(self, stage):
        self.stage = stage
        self.facing = 1
        self.art = PlayerArt(stage)
        record.data['best_stage'] = max(record.data['best_stage'], stage + 1)
        self.invincible_timer = max(self.invincible_timer, config.STAGE_INVINCIBLE_TIME)

    def handle_collision(self, group, other):
        if group == 'player:ground':
            if other.CEILING:
                if self.gravity_dir < 0 and self.vy >= 0 and self.prev_top <= other.bottom:
                    self.y = other.bottom - self.body_h()
                    self.vy = 0
                    self.on_ground = True
                    self.coyote_timer = config.COYOTE_TIME
                elif self.gravity_dir > 0 and self.vy > 0 and self.prev_top <= other.bottom:
                    self.y = other.bottom - self.body_h()
                    self.vy = 0
            else:
                if self.gravity_dir > 0 and self.vy <= 0 and self.prev_y >= other.top:
                    self.y = other.top
                    self.vy = 0
                    self.on_ground = True
                    self.coyote_timer = config.COYOTE_TIME
                elif self.gravity_dir < 0 and self.vy < 0 and self.prev_y >= other.top:
                    self.y = other.top
                    self.vy = 0
        elif group == 'player:gate':
            if other.stage > self.stage:
                self.enter_stage(other.stage)
        elif self.rampage.active() and group in SMASH_GROUPS:
            self.rampage.smash(group, other)
        elif group == 'player:bullet':
            # 피해를 주면 곧바로 무적이 되므로 탄 쪽에서 무적을 확인하면 맞은 탄이 사라지지 않는다.
            if not self.is_invincible():
                self.take_damage()
                game_world.remove_object(other)
        elif group == 'player:wall':
            # 입력하지 못한 채 닿으면 절단 기회는 끝난다. 무적이면 HP는 그대로이고 장벽만 부서진다 (Q4).
            if self.bullet_target:
                self.end_bullet_time()
            self.take_damage()
        elif group == 'player:monster' and not other.CONTACT_DAMAGE:
            return
        else:
            self.take_damage()
