"""스테이지 3 보스 루트(3개 맵)와 보스전 전초 리듬·전투 시련 이벤트.

맵 1 — 심연의 성채 입구(abyss_gate.png): 스테이지 3 달리기 끝에 도달하는 성채 대문. 붉은 포털이 열리면 입장한다.
맵 2 — 심연의 회랑(abyss_corridor.png): 왼쪽 홀에 진화의 허수아비(자유 강화)가 있고, 오른쪽 시련의 회랑에 들어서면
       마지막 스테이지에 걸맞은 3악장 이벤트 「심연의 시련 · 붉은 진혼곡」(전투 + 리듬 회피 + 공명 파쇄 + 수호자 결전)이 펼쳐진다.
       시련을 클리어하면 치유의 성화와 보스방 포털이 열린다.
맵 3 — 심연의 옥좌(abyss_boss.png): 보스 '심연의 집행자'와 결투를 벌이는 왕좌 결투장. 집행자를 쓰러뜨리면 옥좌에 최종 보스가 나타나고,
       칼을 내리꽂는 순간 배경이 최후의 결전장(abyss_boss_domain.png)으로 바뀐다.
"""
import math
import random

from pico2d import draw_rectangle

import config
import game_world
import sound
from castle_route import GrowingPortal
from memories import draw_sheet
from monster import FAMILIAR_FPS, FAMILIAR_FRAME_W, GRUNT_FRAME_W, Monster, Swordsman, SwordsmanPack, monster_strip
from obstacle import ALTAR_FPS, ALTAR_FRAME_W, SPIRIT_COUNT, SPIRIT_ORBIT, SPIRIT_ORBIT_TIME, SPIRIT_ORBIT_Y
from sprite import Effect, OneShot, Strip, get_image
from ui import draw_overlay, draw_text
from upgrade_window import UpgradeWindow

GATE_IMAGE = 'assets/bg/abyss_gate.png'
CORRIDOR_IMAGE = 'assets/bg/abyss_corridor.png'
BOSS_IMAGE = 'assets/bg/abyss_boss.png'
DOMAIN_IMAGE = 'assets/bg/abyss_boss_domain.png'
BOSS_FLAME_SCALE = 1.35
SCARECROW_IMAGE = 'assets/map/scarecrow.png'

HINT_SIZE = 24
SUB_SIZE = 20
BANNER_SIZE = 44
TITLE_COLOR = (255, 224, 214)
GOLD_COLOR = (255, 212, 96)
CRIMSON_COLOR = (242, 64, 72)
WARN_ORANGE = (255, 142, 64)
BAR_BG = (34, 14, 18)
BAR_BORDER = (220, 180, 175)
WAVE_FRAME_W = 160
WAVE_FPS = 14
WAVE_SCALE = 1.45
SIGIL_CENTER = 52
TORCH_PHASE_STEP = 19

# 리듬 트랙 HUD 위치 (화면 하단 검은 띠 위쪽 중앙)
RHYTHM_Y = 58
RHYTHM_W = 520
RHYTHM_H = 26
RHYTHM_LOOKAHEAD = 3.0


class AbyssFloor:
    """스테이지 3 보스 루트(성채 입구, 회랑, 옥좌)의 보이지 않는 바닥 충돌 상자.
    바닥 그림은 각 640x360 배경 이미지에 직접 그려져 있다."""
    CEILING = False

    def __init__(self, left, right):
        self.left = left
        self.right = right
        self.top = config.GROUND_TOP
        self.bottom = 0

    def update(self, dt):
        pass

    def draw(self, camera):
        pass

    def get_bb(self):
        return self.left, self.bottom, self.right, self.top

    def handle_collision(self, group, other):
        pass


class CorridorAltar:
    """맵 2(심연의 회랑) 왼쪽 홀에 놓인 진화의 허수아비. 멈추지 않고 가까이서 F로 최종 강화를 마친다."""

    def __init__(self, x, route):
        self.x = x
        self.route = route
        self.player = route.player
        self.time = 0
        self.strip = Strip(SCARECROW_IMAGE, ALTAR_FRAME_W)
        self.spirits = [Effect('spirit-flame', x, config.GROUND_TOP, loop=True) for _ in range(SPIRIT_COUNT)]
        for i, spirit in enumerate(self.spirits):
            spirit.index = i * len(spirit.frames) // SPIRIT_COUNT

    def in_reach(self):
        return self.route.state == 'corridor' and abs(self.player.x - self.x) <= config.ABYSS_CORRIDOR_ALTAR_REACH

    def open_upgrade(self):
        self.player.hp = self.player.max_hp
        self.player.window = UpgradeWindow(self.player, self)

    def start_challenge(self):
        # 강화 창에서 도전을 누르면 창을 닫고 바로 오른쪽 시련의 회랑으로 걸어갈 수 있다.
        self.player.window = None

    def update(self, dt):
        self.time += dt
        for i, spirit in enumerate(self.spirits):
            spirit.update(dt)
            angle = 2 * math.pi * (self.time / SPIRIT_ORBIT_TIME + i / SPIRIT_COUNT)
            spirit.x = self.x + SPIRIT_ORBIT[0] * math.cos(angle)
            spirit.y = config.GROUND_TOP + SPIRIT_ORBIT_Y + SPIRIT_ORBIT[1] * math.sin(angle)

    def draw(self, camera):
        frame = int(self.time * ALTAR_FPS) % self.strip.count
        center_y = config.GROUND_TOP + self.strip.image.h * config.SPRITE_SCALE / 2
        behind = [s for s in self.spirits if s.y > config.GROUND_TOP + SPIRIT_ORBIT_Y]
        for s in behind:
            s.draw(camera)
        self.strip.draw(frame, self.x - camera.x, center_y - camera.y)
        for s in self.spirits:
            if s not in behind:
                s.draw(camera)

    def draw_prompt(self, camera):
        if self.in_reach() and not self.player.window:
            top = config.GROUND_TOP + self.strip.image.h * config.SPRITE_SCALE
            draw_text(HINT_SIZE, self.x - camera.x, top + 24 - camera.y, 'F 최종 강화 · 회복', GOLD_COLOR, align=0.5)


# ---------------------------------------------------------------- 전초 리듬 시련용 적과 패턴


class TrialVanguard(Monster):
    """시련 1악장의 심연 근위병. 양쪽 어디서 나타나도 플레이어를 향해 달려와 공격한다."""
    GOLD = 8
    DASH_BONUS = 4
    AIRBORNE = False

    def __init__(self, x, player, left_bound, right_bound):
        super().__init__(x, config.GROUND_TOP, player)
        self.left_bound = left_bound
        self.right_bound = right_bound
        self.facing = -1 if x > player.x else 1
        self.time = 0
        self.state = 'chase'
        self.timer = 0
        self.sprites = {name: monster_strip(f'grunt_{name}', GRUNT_FRAME_W) for name in ('run', 'windup', 'attack', 'recover')}

    def update(self, dt):
        self.time += dt
        dx = self.player.x - self.x
        if self.state == 'chase':
            self.facing = 1 if dx >= 0 else -1
            if abs(dx) <= 130:
                self.state = 'windup'
                self.timer = 0.42
            else:
                self.x = max(self.left_bound, min(self.right_bound, self.x + self.facing * 235 * dt))
        elif self.state == 'windup':
            self.timer -= dt
            if self.timer <= 0:
                self.state = 'attack'
                self.timer = 0.16
                sound.play_at('enemy_swing', self.x, self.player.camera)
                self.x = max(self.left_bound, min(self.right_bound, self.x + self.facing * 45))
        elif self.state == 'attack':
            self.timer -= dt
            if self.timer <= 0:
                self.state = 'recover'
                self.timer = 0.48
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.state = 'chase'

    def draw(self, camera):
        name = 'run' if self.state == 'chase' else self.state
        sprite = self.sprites[name]
        frame = int(self.time * (6 if name == 'run' else 1)) % sprite.count
        # grunt 원본은 왼쪽을 보므로 오른쪽을 볼 때 좌우 반전한다.
        sprite.draw(frame, self.x - camera.x, self.y + sprite.image.h / 2 - camera.y, flip=self.facing > 0)

    def get_bb(self):
        hw = config.GRUNT_W / 2
        extra = 38 if self.state == 'attack' else 0
        left = self.x - hw - (extra if self.facing < 0 else 0)
        right = self.x + hw + (extra if self.facing > 0 else 0)
        return left, self.y, right, self.y + config.GRUNT_H

    def dash_y(self):
        return self.y

    def make_death(self):
        return Effect('abyss-blink-out', self.x, self.y, speed=config.BLINK_FX_SPEED)


class TrialPhantom(Monster):
    """시련 1악장의 공중 심연 사역마. 점프나 일섬으로 쳐내며 싸운다."""
    KILL_SOUND = 'kill_spirit'
    GOLD = 8
    DASH_BONUS = 4
    AIRBORNE = True

    def __init__(self, x, y, player, left_bound, right_bound):
        super().__init__(x, y, player)
        self.base_y = y
        self.left_bound = left_bound
        self.right_bound = right_bound
        self.facing = -1 if x > player.x else 1
        self.time = random.uniform(0, 4)
        self.strip = monster_strip('familiar_float', FAMILIAR_FRAME_W)

    def update(self, dt):
        self.time += dt
        dx = self.player.x - self.x
        self.facing = 1 if dx >= 0 else -1
        if abs(dx) > 45:
            self.x = max(self.left_bound, min(self.right_bound, self.x + self.facing * 155 * dt))
        target_y = config.GROUND_TOP + 150 + 55 * math.sin(self.time * 2.2)
        self.y += (target_y - self.y) * min(1, 2.5 * dt)

    def draw(self, camera):
        frame = int(self.time * FAMILIAR_FPS) % self.strip.count
        self.strip.draw(frame, self.x - camera.x, self.y - camera.y, flip=self.facing > 0)

    def get_bb(self):
        half = config.FAMILIAR_SIZE / 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def dash_y(self):
        return self.y - config.PLAYER_H / 2

    def make_death(self):
        return Effect('abyss-blink-out', self.x, self.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED)


class TrialWave:
    """리듬 박자에 맞춰 회랑을 가로지르는 붉은 검기 파동.
    'low'는 점프(W), 'high'는 슬라이딩(S)으로 피한다."""

    def __init__(self, x, direction, kind, left_bound, right_bound):
        self.x = x
        self.direction = direction
        self.kind = kind
        self.left_bound = left_bound
        self.right_bound = right_bound
        self.time = 0
        self.w, self.bottom, self.top = config.LORD_WAVE_LOW if kind == 'low' else config.LORD_WAVE_HIGH
        self.strip = Strip('assets/monster/abyss_wave.png', WAVE_FRAME_W, WAVE_SCALE)
        self.dead = False

    def update(self, dt):
        self.time += dt
        self.x += self.direction * config.TRIAL_WAVE_SPEED * dt
        if self.x < self.left_bound - self.w or self.x > self.right_bound + self.w:
            self.dead = True
            game_world.remove_object(self)

    def draw(self, camera):
        y = config.GROUND_TOP + (self.bottom + self.top) / 2
        # abyss_wave는 오른쪽으로 향하므로 왼쪽으로 날아갈 때 뒤집는다.
        self.strip.draw(int(self.time * WAVE_FPS) % self.strip.count, self.x - camera.x, y - camera.y, flip=self.direction < 0)

    def get_bb(self):
        return self.x - self.w / 2, config.GROUND_TOP + self.bottom, self.x + self.w / 2, config.GROUND_TOP + self.top

    def handle_collision(self, group, other):
        pass


class TrialWaveTelegraph:
    """파동이 발사되기 1박자 전에 회랑 높이에 붉은 예고선을 깔아 점프/슬라이딩을 명확히 알린다."""

    def __init__(self, trial, side, kind, lead_time):
        self.trial = trial
        self.side = side
        self.kind = kind
        self.lead_time = lead_time
        self.time = 0
        self.dead = False

    def update(self, dt):
        self.time += dt
        if self.time >= self.lead_time:
            self.dead = True
            game_world.remove_object(self)
            start_x = self.trial.left + 20 if self.side < 0 else self.trial.right - 20
            wave = TrialWave(start_x, -self.side, self.kind, self.trial.left, self.trial.right)
            sound.play_at('shockwave', start_x, self.trial.player.camera, 0.7)
            self.trial.spawn_hazard(wave, game_world.LAYER_EFFECT, ('player:strike',))

    def draw(self, camera):
        _, bottom, top = config.LORD_WAVE_LOW if self.kind == 'low' else config.LORD_WAVE_HIGH
        blink = 0.25 + 0.35 * (0.5 + 0.5 * math.sin(self.time * 24))
        warn = get_image('assets/ui/warning.png')
        warn.opacify(blink)
        warn.draw_to_origin(self.trial.left - camera.x, config.GROUND_TOP + bottom - camera.y, config.SCREEN_W, top - bottom)
        warn.opacify(1)
        label = '▲ 점프 (W)' if self.kind == 'low' else '▼ 슬라이딩 (S)'
        sx = (self.trial.left + 120 if self.side < 0 else self.trial.right - 120) - camera.x
        draw_text(SUB_SIZE, sx, config.GROUND_TOP + (bottom + top) / 2 - camera.y, label, GOLD_COLOR, align=0.5)


class TrialPillar:
    """리듬 박자에 맞춰 바닥에서 솟는 붉은 불기둥."""

    def __init__(self, x, warning_time, player):
        self.x = x
        self.warning_time = warning_time
        self.player = player
        self.time = 0
        self.state = 'warn'
        self.fx_spawned = False
        self.dead = False

    def update(self, dt):
        self.time += dt
        if self.state == 'warn':
            if not self.fx_spawned and self.time >= max(0, self.warning_time - 0.52):
                self.fx_spawned = True
                game_world.add_object(Effect('abyss-flame-pillar', self.x, config.GROUND_TOP, speed=1.35), game_world.LAYER_EFFECT)
            if self.time >= self.warning_time:
                self.state = 'hit'
                self.time = 0
                self.player.camera.shake(0.14, 5)
                sound.play_at('fire_burst', self.x, self.player.camera, 0.7)
                game_world.add_collision_pair('player:strike', None, self)
        else:
            if self.time >= config.TRIAL_PILLAR_HIT_TIME:
                self.dead = True
                game_world.remove_object(self)

    def draw(self, camera):
        if self.state != 'warn':
            return
        hw = config.TRIAL_PILLAR_W / 2
        sx = self.x - camera.x
        bottom = config.GROUND_TOP - 8 - camera.y
        ratio = min(1, self.time / max(0.01, self.warning_time))
        warn = get_image('assets/ui/warning.png')
        warn.opacify(0.18 + 0.25 * ratio)
        warn.draw_to_origin(sx - hw, config.GROUND_TOP - camera.y, config.TRIAL_PILLAR_W, config.TRIAL_PILLAR_H * 0.5)
        warn.opacify(1)
        draw_rectangle(sx - hw, bottom, sx + hw, bottom + 10, 255, 84, 62, 255, True)

    def get_bb(self):
        if self.state != 'hit':
            return -1e9, -1e9, -1e9, -1e9
        hw = config.TRIAL_PILLAR_W / 2
        return self.x - hw, config.GROUND_TOP, self.x + hw, config.GROUND_TOP + config.TRIAL_PILLAR_H

    def handle_collision(self, group, other):
        pass


class ResonanceCore(Monster):
    """리듬 2악장의 심연 공명핵. 줄어드는 황금-붉은 리듬 링이 핵에 닿기 전에 베거나 일섬으로 파괴한다!
    파괴하면 일섬이 충전되고 화려한 패링 폭발이 터지며, 놓치면 피할 수 있는 바닥 파동이 퍼진다."""
    KILL_SOUND = 'kill_spirit'
    GOLD = 0
    DASH_BONUS = 0
    AIRBORNE = True
    CONTACT_DAMAGE = False

    def __init__(self, trial, x, height):
        super().__init__(x, config.GROUND_TOP + height, trial.player)
        self.trial = trial
        self.time = 0
        self.life = config.TRIAL_CORE_LIFE

    def update(self, dt):
        self.time += dt
        if self.time >= self.life:
            self.dead = True
            game_world.remove_object(self)
            # 놓치면 즉사가 아니라 피할 수 있는 하단 파동으로 퍼진다.
            sound.play_at('magic_burst', self.x, self.player.camera)
            for d in (-1, 1):
                wave = TrialWave(self.x, d, 'low', self.trial.left, self.trial.right)
                self.trial.spawn_hazard(wave, game_world.LAYER_EFFECT, ('player:strike',))
            game_world.add_object(Effect('abyss-blink-out', self.x, self.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED),
                                  game_world.LAYER_EFFECT)

    def kill(self, by_dash=False, bonus=0, perfect=False):
        if self.dead:
            return
        self.dead = True
        game_world.remove_object(self)
        player = self.player
        player.play_hit_feedback(self, by_dash, True)
        player.dash_charges = min(player.max_dash_charges(), player.dash_charges + 1)
        game_world.add_object(Effect('parry', self.x, self.y, scale=2.2), game_world.LAYER_EFFECT)
        self.trial.cores_broken += 1

    def draw(self, camera):
        sx, sy = self.x - camera.x, self.y - camera.y
        draw_sheet('blood-sigil', self.time, sx, sy - SIGIL_CENTER * 1.5, 1.5)
        # 줄어드는 리듬 타이밍 사각 링
        remain = max(0, 1 - self.time / self.life)
        r = config.TRIAL_CORE_R * (1.0 + 1.4 * remain)
        color = GOLD_COLOR if remain < 0.45 else CRIMSON_COLOR
        draw_rectangle(sx - r, sy - r, sx + r, sy + r, *color, 255, False)
        draw_text(18, sx, sy + r + 14, '★ 베기/일섬!', color, align=0.5)

    def get_bb(self):
        r = config.TRIAL_CORE_R
        return self.x - r, self.y - r, self.x + r, self.y + r

    def dash_y(self):
        return self.y - config.PLAYER_H / 2


# 2악장 24박자 리듬 시퀀스: (박자 인덱스, 종류, 데이터)
# 종류: 'low' (점프 파동), 'high' (슬라이딩 파동), 'pillars' (좌표 비율 목록), 'core' (x비율, 높이), 'safe' (안전구역 중심 x비율)
ACT2_CHART = (
    (1, 'low', 1),
    (3, 'high', -1),
    (5, 'pillars', (0.18, 0.50, 0.82)),
    (7, 'low', 1),
    (9, 'pillars', (0.15,)),
    (10, 'pillars', (0.33,)),
    (11, 'pillars', (0.51,)),
    (12, 'pillars', (0.69,)),
    (13, 'high', 1),
    (15, 'core', (0.32, 130)),
    (17, 'core', (0.68, 210)),
    (19, 'core', (0.50, 140)),
    (21, 'safe', 0.50),
    (23, 'low', -1),
)
CHART_LABEL = {
    'low': ('▲', CRIMSON_COLOR),
    'high': ('▼', WARN_ORANGE),
    'pillars': ('◆', CRIMSON_COLOR),
    'core': ('★', GOLD_COLOR),
    'safe': ('◎', GOLD_COLOR),
}


class AbyssTrial(SwordsmanPack):
    """맵 2(심연의 회랑)에서 보스방 진입 전 펼쳐지는 스테이지 3 전용 3악장 이벤트.
    1악장: 심연 근위병·사역마 처치 + 리듬 파동/불기둥 회피
    2악장: 붉은 진혼곡 — 24박자 리듬 회피 & 공명핵 파쇄 & 안전 구역 피날레
    3악장: 옥좌의 수호자 — 심연 근위 검사 2인 결전 + 리듬 불기둥 합주
    """

    def __init__(self, route, left):
        self.route = route
        self.player = route.player
        self.left = left
        self.right = left + config.SCREEN_W
        # SwordsmanPack 호환: state == 'fight'일 때 근위 검사가 움직인다.
        self.state = 'fight'
        self.act = 0
        self.act_time = 0
        self.clock = 0
        self.beat_index = -1
        self.wave_idx = 0
        self.enemies = []
        self.hazards = []
        self.cores_broken = 0
        self.banner = ('', '', 0)
        self.safe_zone = None  # (center_x, timer)
        self.done = False
        self.start_act(1)

    def bpm(self):
        return config.TRIAL_BPM_ACT2 if self.act == 2 else config.TRIAL_BPM_ACT1

    def beat_len(self):
        return 60.0 / self.bpm()

    def set_banner(self, title, sub, duration=2.4):
        self.banner = (title, sub, duration)

    def spawn_enemy(self, enemy):
        self.enemies.append(enemy)
        game_world.add_object(enemy, game_world.LAYER_MONSTER)
        for group in ('player:monster', 'sword:monster', 'shard:monster'):
            game_world.add_collision_pair(group, None, enemy)
        game_world.add_object(Effect('abyss-blink-in', enemy.x, enemy.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        return enemy

    def spawn_hazard(self, obj, layer, groups=()):
        self.hazards.append(obj)
        game_world.add_object(obj, layer)
        for group in groups:
            game_world.add_collision_pair(group, None, obj)
        return obj

    def clear_hazards(self):
        for h in self.hazards:
            h.dead = True
            game_world.remove_object(h)
        self.hazards.clear()

    def start_act(self, act):
        self.act = act
        self.act_time = 0
        self.beat_index = -1
        self.safe_zone = None
        if act == 1:
            self.wave_idx = 0
            self.set_banner('제1악장 · 심연의 전초전', '리듬 파동을 피하며 심연의 근위병을 모두 처치하라!')
            self.spawn_act1_wave()
        elif act == 2:
            self.clear_hazards()
            self.cores_broken = 0
            self.player.camera.shake(0.35, 8)
            sound.play('rage')
            self.set_banner('제2악장 · 붉은 진혼곡', '박자에 맞춰 점프(W) · 슬라이딩(S) · 이동(A D) · 공명핵 베기!', 3.0)
        elif act == 3:
            self.clear_hazards()
            self.player.camera.shake(0.35, 8)
            sound.play('rage')
            self.set_banner('제3악장 · 옥좌의 수호자', '양옆의 심연 근위 검사를 처치해 옥좌의 봉인을 풀어라!', 2.8)
            self.spawn_act3_guards()

    def spawn_act1_wave(self):
        spec = config.TRIAL_ACT1_WAVES[self.wave_idx]
        spots = (0.18, 0.82, 0.50) if self.wave_idx == 0 else (0.20, 0.50, 0.80)
        for kind, ratio in zip(spec, spots):
            x = self.left + config.SCREEN_W * ratio
            # 플레이어와 너무 겹치면 반대쪽으로 옮긴다.
            if abs(x - self.player.x) < 160:
                x = self.left + config.SCREEN_W * (1 - ratio)
            if kind == 'grunt':
                self.spawn_enemy(TrialVanguard(x, self.player, self.left + 40, self.right - 40))
            else:
                self.spawn_enemy(TrialPhantom(x, config.GROUND_TOP + 185, self.player, self.left + 50, self.right - 50))
        self.wave_idx += 1

    def spawn_act3_guards(self):
        self.enemies = []
        for side, ratio in ((1, 0.14), (-1, 0.86)):
            x = self.left + config.SCREEN_W * ratio
            guard = Swordsman(x, config.GROUND_TOP, self.player, side, self)
            self.spawn_enemy(guard)

    def update(self, dt):
        if self.done:
            return
        self.clock += dt
        self.act_time += dt
        if self.banner[2] > 0:
            self.banner = (self.banner[0], self.banner[1], max(0, self.banner[2] - dt))
        if self.safe_zone is not None:
            cx, remain = self.safe_zone
            self.safe_zone = (cx, remain - dt) if remain - dt > 0 else None
        self.enemies = [e for e in self.enemies if not e.dead]
        self.hazards = [h for h in self.hazards if not h.dead]

        beat = int(self.act_time / self.beat_len())
        if beat > self.beat_index:
            self.beat_index = beat
            self.on_beat(beat)

        if self.act == 1:
            if not self.enemies:
                if self.wave_idx < len(config.TRIAL_ACT1_WAVES):
                    self.spawn_act1_wave()
                else:
                    self.start_act(2)
        elif self.act == 2:
            if self.act_time >= (config.TRIAL_ACT2_BEATS + 2.5) * self.beat_len():
                self.start_act(3)
        elif self.act == 3:
            if not self.enemies:
                self.finish()

    def on_beat(self, beat):
        # 배경음 대신 북이 박자를 친다. 마디 첫 박은 세게, 둘째 박은 약하게, 나머지는 북테를 친다.
        if beat % 4 == 0:
            sound.play('beat_don')
        elif beat % 2 == 0:
            sound.play('beat_don', volume=0.55)
        else:
            sound.play('beat_ka', volume=0.6)
        lead = self.beat_len() * 1.4
        if self.act == 1:
            if beat >= 4 and beat % 5 == 0:
                kind = 'low' if (beat // 5) % 2 == 1 else 'high'
                side = 1 if (beat // 5) % 2 == 1 else -1
                self.spawn_hazard(TrialWaveTelegraph(self, side, kind, lead), game_world.LAYER_WARNING)
            elif beat >= 7 and beat % 7 == 0:
                # 플레이어 위치 양옆으로 불기둥 2개
                px = self.player.x
                for ox in (-170, 170):
                    x = max(self.left + 80, min(self.right - 80, px + ox))
                    self.spawn_hazard(TrialPillar(x, config.TRIAL_PILLAR_WARNING, self.player), game_world.LAYER_WARNING)
        elif self.act == 2:
            for c_beat, kind, data in ACT2_CHART:
                if c_beat == beat:
                    self.trigger_chart_note(kind, data, lead)
        elif self.act == 3:
            if beat >= 5 and beat % 6 == 0:
                # 수호자 결전 중 리듬을 유지하는 바닥 불기둥 2개 (플레이어 위치를 기준으로 양옆에 솟아 자리싸움을 유도)
                base = max(self.left + 200, min(self.right - 200, self.player.x))
                for ox in (-260, 260):
                    x = max(self.left + 80, min(self.right - 80, base + ox))
                    self.spawn_hazard(TrialPillar(x, config.TRIAL_PILLAR_WARNING + 0.12, self.player), game_world.LAYER_WARNING)

    def trigger_chart_note(self, kind, data, lead):
        if kind in ('low', 'high'):
            self.spawn_hazard(TrialWaveTelegraph(self, data, kind, lead), game_world.LAYER_WARNING)
        elif kind == 'pillars':
            for ratio in data:
                x = self.left + config.SCREEN_W * ratio
                self.spawn_hazard(TrialPillar(x, config.TRIAL_PILLAR_WARNING, self.player), game_world.LAYER_WARNING)
        elif kind == 'core':
            ratio, h = data
            core = ResonanceCore(self, self.left + config.SCREEN_W * ratio, h)
            self.spawn_enemy(core)
        elif kind == 'safe':
            cx = self.left + config.SCREEN_W * data
            self.safe_zone = (cx, 1.55)
            # 안전 구역 바깥 양쪽으로 붉은 불기둥 장막이 솟는다!
            for ratio in (0.09, 0.21, 0.33, 0.67, 0.79, 0.91):
                x = self.left + config.SCREEN_W * ratio
                self.spawn_hazard(TrialPillar(x, 0.95, self.player), game_world.LAYER_WARNING)

    def finish(self):
        self.done = True
        self.clear_hazards()
        for e in self.enemies[:]:
            e.dead = True
            game_world.remove_object(e)
        self.enemies.clear()
        self.player.camera.shake(0.55, 12)
        sound.play('explosion')
        game_world.add_object(Effect('abyss-explosion', self.left + config.SCREEN_W / 2, config.GROUND_TOP + 180, scale=3.0),
                              game_world.LAYER_EFFECT)
        self.player.gain_gold(config.TRIAL_CLEAR_GOLD, self.player.x, self.player.y + 120)
        self.route.on_trial_cleared()

    def draw_world(self, camera):
        # 양쪽 봉인 결계 (시련 진행 중에는 빠져나갈 수 없음을 시각적으로 표시)
        pulse = 0.55 + 0.35 * math.sin(self.clock * 7)
        warn = get_image('assets/ui/warning.png')
        warn.opacify(0.38 * pulse)
        warn.draw_to_origin(self.left - camera.x, config.GROUND_TOP - camera.y, 18, config.SCREEN_H - config.GROUND_TOP)
        warn.draw_to_origin(self.right - 18 - camera.x, config.GROUND_TOP - camera.y, 18, config.SCREEN_H - config.GROUND_TOP)
        warn.opacify(1)
        if self.safe_zone is not None:
            cx, _ = self.safe_zone
            hw = config.TRIAL_SAFE_W / 2
            sx = cx - camera.x
            bottom = config.GROUND_TOP - camera.y
            draw_rectangle(sx - hw, bottom, sx + hw, bottom + 14, *GOLD_COLOR, 255, True)
            draw_rectangle(sx - hw, bottom, sx + hw, bottom + 220, *GOLD_COLOR, 255, False)
            draw_text(HINT_SIZE, sx, bottom + 236, '◎ 안전 구역!', GOLD_COLOR, align=0.5)

    def draw_ui(self):
        center = config.SCREEN_W / 2
        bar_w = 420
        bar_y = config.SCREEN_H - 108
        act_names = {1: '제1악장 · 심연의 전초전', 2: '제2악장 · 붉은 진혼곡', 3: '제3악장 · 옥좌의 수호자'}
        if self.act == 1:
            total = sum(len(w) for w in config.TRIAL_ACT1_WAVES)
            rem = len(self.enemies) + sum(len(w) for w in config.TRIAL_ACT1_WAVES[self.wave_idx:])
            ratio = (total - rem) / total
            label = f'심연의 시련  {act_names[1]}  ({total - rem}/{total})'
        elif self.act == 2:
            ratio = min(1, self.act_time / (config.TRIAL_ACT2_BEATS * self.beat_len()))
            label = f'심연의 시련  {act_names[2]}  (공명핵 {self.cores_broken})'
        else:
            done = config.TRIAL_ACT3_GUARDS - len(self.enemies)
            ratio = done / config.TRIAL_ACT3_GUARDS
            label = f'심연의 시련  {act_names[3]}  ({done}/{config.TRIAL_ACT3_GUARDS})'

        draw_text(22, center, bar_y + 24, label, TITLE_COLOR, align=0.5)
        left = center - bar_w / 2
        draw_rectangle(left, bar_y, left + bar_w, bar_y + 10, *BAR_BG, 255, True)
        draw_rectangle(left, bar_y, left + bar_w * ratio, bar_y + 10, *CRIMSON_COLOR, 255, True)
        draw_rectangle(left, bar_y, left + bar_w, bar_y + 10, *BAR_BORDER, 255, False)

        # 리듬 비트 바 (하단 중앙): 박자마다 중앙 마커가 심장처럼 맥동하고, 2악장에서는 다가오는 노트를 보여 준다!
        self.draw_rhythm_bar()

        if self.banner[2] > 0:
            draw_text(BANNER_SIZE, center, 485, self.banner[0], GOLD_COLOR, align=0.5)
            draw_text(SUB_SIZE, center, 442, self.banner[1], TITLE_COLOR, align=0.5)

    def draw_rhythm_bar(self):
        cx = config.SCREEN_W / 2
        half = RHYTHM_W / 2
        top = RHYTHM_Y + RHYTHM_H / 2
        bot = RHYTHM_Y - RHYTHM_H / 2
        draw_rectangle(cx - half, bot, cx + half, top, *BAR_BG, 255, True)
        draw_rectangle(cx - half, bot, cx + half, top, *BAR_BORDER, 255, False)
        # 박자 맥동 (0에 가까울수록 정박)
        bl = self.beat_len()
        phase = (self.act_time % bl) / bl
        pulse = max(0, 1 - phase * 4.5)
        r = 10 + 7 * pulse
        draw_rectangle(cx - r, RHYTHM_Y - r, cx + r, RHYTHM_Y + r, *(GOLD_COLOR if pulse > 0.35 else CRIMSON_COLOR), 255, True)
        draw_rectangle(cx - r, RHYTHM_Y - r, cx + r, RHYTHM_Y + r, 255, 240, 235, 255, False)
        # 양옆에서 중앙으로 수렴하는 박자 틱
        for step in (1, 2):
            off = ((step - phase) / 2.2) * (half - 16)
            for side in (-1, 1):
                tx = cx + side * off
                draw_rectangle(tx - 2, bot + 4, tx + 2, top - 4, 180, 90, 95, 255, True)
        # 2악장에서는 다가오는 리듬 패턴 노트를 오른쪽에서 중앙으로 흘려보낸다.
        if self.act == 2:
            cur_beat = self.act_time / bl
            for c_beat, kind, _ in ACT2_CHART:
                dt_beats = c_beat - cur_beat
                if -0.2 <= dt_beats <= RHYTHM_LOOKAHEAD:
                    nx = cx + (dt_beats / RHYTHM_LOOKAHEAD) * (half - 24)
                    glyph, col = CHART_LABEL[kind]
                    draw_rectangle(nx - 11, bot + 2, nx + 11, top - 2, *col, 255, True)
                    draw_text(18, nx, RHYTHM_Y, glyph, (18, 8, 10), align=0.5)


# ---------------------------------------------------------------- 스테이지 3 보스 루트 (3개 맵)


class AbyssRoute:
    """스테이지 3 보스 루트.
    1) 맵 1 (성채 입구, abyss_gate.png): 달리기 끝에 도달. A/D로 이동해 붉은 포털로 성채에 입장한다.
    2) 맵 2 (심연의 회랑, abyss_corridor.png): 왼쪽 홀 허수아비에서 최종 강화 후 오른쪽 시련의 회랑으로 들어서면
       「심연의 시련 · 붉은 진혼곡」이 시작된다. 클리어하면 치유의 성화와 옥좌 포털이 열린다.
    3) 맵 3 (심연의 옥좌, abyss_boss.png): 최종 보스 '심연의 집행자'와 결투하는 왕좌 결투장.
    """

    def __init__(self, gate_x, player, boss_factory, final_factory):
        scale = config.SPRITE_SCALE
        self.player = player
        self.boss_factory = boss_factory
        self.final_factory = final_factory
        self.gate_img = get_image(GATE_IMAGE)
        self.corridor_img = get_image(CORRIDOR_IMAGE)
        self.boss_img = get_image(BOSS_IMAGE)
        self.domain_img = get_image(DOMAIN_IMAGE)

        self.gate_x = gate_x
        self.corridor_x = gate_x + config.SCREEN_W * 2
        self.trial_x = self.corridor_x + config.SCREEN_W
        self.corridor_end = self.trial_x + config.SCREEN_W
        self.boss_x = self.corridor_end + config.SCREEN_W
        self.boss_end = self.boss_x + config.SCREEN_W

        # 맵 1~3 전체를 잇는 보이지 않는 충돌 바닥 (그림은 각 640x360 배경에 포함됨)
        self.floor = AbyssFloor(self.gate_x - 40, self.boss_end + 200)
        game_world.add_object(self.floor, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, self.floor)

        # 맵 1 성채 입구 화로 & 포털
        self.gate_portal_x = self.gate_x + config.ABYSS_GATE_PORTAL_X * scale
        self.gate_portal = GrowingPortal('castle-portal', 'portal-burst', self.gate_portal_x,
                                         config.GROUND_TOP + config.ABYSS_GATE_PORTAL_Y * scale, player.camera, flip=True)
        self.gate_braziers = [Effect('brazier-crimson', self.gate_x + x * scale, config.GROUND_TOP + y * scale, loop=True)
                              for x, y in config.ABYSS_GATE_BRAZIERS]

        # 맵 2 회랑 횃불 & 왼쪽 홀 허수아비
        self.corridor_torches = [
            Effect('torch', self.corridor_x + i * config.SCREEN_W + x * scale, config.GROUND_TOP + y * scale, loop=True)
            for i in range(config.ABYSS_CORRIDOR_TILES)
            for x, y in config.ABYSS_CORRIDOR_TORCHES
        ]
        self.altar = CorridorAltar(self.corridor_x + config.ABYSS_CORRIDOR_ALTAR_X, self)

        # 맵 2 시련 클리어 후 열리는 치유의 성화 & 보스방 포털
        self.heal_x = self.trial_x + config.TRIAL_HEAL_X
        self.heal_fx = Effect('sunburst', self.heal_x, config.GROUND_TOP + 54, scale=1.5, loop=True)
        self.healed = False
        self.boss_portal_x = self.trial_x + config.TRIAL_PORTAL_X
        self.boss_portal = GrowingPortal('castle-portal', 'portal-burst', self.boss_portal_x,
                                         config.GROUND_TOP + 8, player.camera, flip=True)

        # 맵 3 심연의 옥좌 좌우 화로 불꽃
        self.boss_flames = [Effect('exec-rage-flames', self.boss_x + x * scale, config.GROUND_TOP + y * scale, scale=BOSS_FLAME_SCALE, loop=True)
                            for x, y in config.ABYSS_BOSS_BRAZIERS]
        # 최종 보스가 정한다: 옥좌 화로 불의 밝기와 크기 배율, 결전장 배경이 겹쳐 보이는 정도, 결전이 시작됐는지
        self.flame_opacity = 1
        self.flame_scale = 1
        self.domain = 0
        self.final = False

        for i, fx in enumerate(self.gate_braziers + self.corridor_torches + self.boss_flames):
            fx.index = i * TORCH_PHASE_STEP % len(fx.frames)

        # 'approach' -> 'gate' -> 'enter_corridor' -> 'corridor' -> 'trial' -> 'trial_clear' -> 'enter_boss' -> 'boss'
        self.state = 'approach'
        self.time = 0
        self.fade = 0
        self.trial = None
        self.boss_spawned = False
        player.route = self

    def location_name(self):
        names = {
            'approach': 'STAGE 3 · 폭주하는 심연',
            'gate': 'STAGE 3 · 심연의 성채 입구',
            'enter_corridor': 'STAGE 3 · 심연의 성채 입구',
            'corridor': 'STAGE 3 · 심연의 회랑',
            'trial': 'STAGE 3 · 시련의 회랑',
            'trial_clear': 'STAGE 3 · 시련의 회랑',
            'enter_boss': 'STAGE 3 · 심연의 옥좌',
            'boss': 'STAGE 3 · 심연의 옥좌',
        }
        if self.final:
            return 'STAGE 3 · 최후의 결전'
        return names.get(self.state, 'STAGE 3 · 폭주하는 심연')

    def manual(self):
        return self.state in ('gate', 'corridor', 'trial', 'trial_clear', 'boss')

    def move_speed(self):
        return config.BOSS_FIGHT_MOVE_SPEED

    def holds_player(self):
        return self.state in ('enter_corridor', 'enter_boss')

    def indoors(self):
        return self.state in ('corridor', 'trial', 'trial_clear', 'enter_boss', 'boss')

    def camera_limit(self):
        if self.state in ('approach', 'gate', 'enter_corridor'):
            return self.gate_x
        if self.state in ('corridor', 'trial', 'trial_clear', 'enter_boss'):
            return self.trial_x
        return self.boss_x

    def camera_floor(self):
        if self.state == 'corridor':
            return self.corridor_x
        if self.state in ('trial', 'trial_clear', 'enter_boss'):
            return self.trial_x
        if self.state == 'boss':
            return self.boss_x
        return None

    def right_limit(self):
        return self.camera_limit() + config.SCREEN_W - config.PLAYER_W / 2

    def gate_portal_in_reach(self):
        return (self.state == 'gate' and self.gate_portal.ready()
                and abs(self.player.x - self.gate_portal_x) <= config.ABYSS_GATE_PORTAL_ENTER_W + 24)

    def heal_in_reach(self):
        return (self.state == 'trial_clear' and not self.healed and self.player.hp < self.player.max_hp
                and abs(self.player.x - self.heal_x) <= 85)

    def boss_portal_in_reach(self):
        return (self.state == 'trial_clear' and self.boss_portal.ready()
                and abs(self.player.x - self.boss_portal_x) <= config.TRIAL_PORTAL_REACH)

    def can_interact(self):
        return (self.altar.in_reach() or self.gate_portal_in_reach()
                or self.heal_in_reach() or self.boss_portal_in_reach())

    def interact(self):
        if self.altar.in_reach():
            self.altar.open_upgrade()
        elif self.gate_portal_in_reach():
            self.state = 'enter_corridor'
            sound.play('portal_enter')
        elif self.heal_in_reach():
            self.healed = True
            self.player.hp = self.player.max_hp
            sound.play('heal')
            game_world.add_object(Effect('holy-pillar', self.player.x, self.player.y, speed=1.4), game_world.LAYER_EFFECT)
        elif self.boss_portal_in_reach():
            self.state = 'enter_boss'
            sound.play('portal_enter')

    def music(self):
        if self.state == 'approach':
            return 'run3'
        if self.state in ('gate', 'enter_corridor', 'corridor', 'trial_clear'):
            return 'abyss_route'
        # 시련에서는 박자 북이 배경음을 대신하고, 옥좌에서는 보스가 나타날 때까지 조용하다.
        return None

    def enter_corridor(self):
        player, camera = self.player, self.player.camera
        if player.rampage.active():
            player.rampage.end()
        camera.base_x = self.corridor_x
        camera.x = camera.base_x + camera.offset_x
        player.x = self.corridor_x + 170
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.facing = 1
        self.state = 'corridor'

    def start_trial(self):
        camera = self.player.camera
        camera.base_x = self.trial_x
        camera.x = camera.base_x + camera.offset_x
        self.state = 'trial'
        self.trial = AbyssTrial(self, self.trial_x)

    def on_trial_cleared(self):
        self.state = 'trial_clear'
        self.time = 0
        self.boss_portal.advance(0)

    def enter_boss_room(self):
        player, camera = self.player, self.player.camera
        camera.base_x = self.boss_x
        camera.x = camera.base_x + camera.offset_x
        player.x = self.boss_x + config.ABYSS_BOSS_PLAYER_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.facing = 1
        self.state = 'boss'
        if not self.boss_spawned:
            self.boss_spawned = True
            self.boss_factory(self.boss_x + config.ABYSS_BOSS_SPAWN_X)

    def start_final(self, remains):
        """집행자를 쓰러뜨리면 옥좌에 최종 보스를 부른다. remains는 화면이 어두워질 때 치울 집행자의 잘린 몸이다."""
        self.final_factory(remains)

    # 개발자 테스트용 빠른 이동 메서드들
    def skip_to_gate(self):
        player, camera = self.player, self.player.camera
        camera.base_x = self.gate_x
        camera.x = self.gate_x
        player.x = self.gate_x + 220
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        self.state = 'gate'
        self.time = 0

    def skip_to_trial(self):
        self.enter_corridor()
        self.player.x = self.trial_x + 260
        self.start_trial()

    def skip_to_boss(self):
        self.enter_boss_room()

    def skip_to_final(self):
        """집행자 없이 보스방에 들어선다. 최종 보스는 개발자 테스트가 따로 부른다."""
        self.boss_spawned = True
        self.enter_boss_room()

    def update(self, dt):
        for fx in self.gate_braziers + self.corridor_torches + self.boss_flames:
            fx.update(dt)
        if self.state in ('corridor', 'trial', 'trial_clear'):
            self.altar.update(dt)
        if self.state == 'trial_clear':
            self.heal_fx.update(dt)

        camera = self.player.camera
        if self.state == 'approach':
            if camera.base_x >= self.gate_x:
                self.state = 'gate'
                self.time = 0
                sound.play('gate_open')
        elif self.state == 'gate':
            self.time += dt
            self.gate_portal.advance(self.time)
            if self.gate_portal.ready() and abs(self.player.x - self.gate_portal_x) <= config.ABYSS_GATE_PORTAL_ENTER_W:
                self.state = 'enter_corridor'
                sound.play('portal_enter')
        elif self.state == 'enter_corridor':
            self.time += dt
            self.gate_portal.advance(self.time)
            self.fade = min(1, self.fade + dt / config.ABYSS_FADE_TIME)
            if self.fade >= 1:
                self.enter_corridor()
        elif self.state == 'corridor':
            self.fade = max(0, self.fade - dt / config.ABYSS_FADE_TIME)
            # 시련의 회랑 안쪽으로 들어서면 봉인이 닫히며 3악장 시련이 시작된다.
            if self.player.x >= self.trial_x + 170:
                self.start_trial()
        elif self.state == 'trial':
            self.fade = max(0, self.fade - dt / config.ABYSS_FADE_TIME)
            if self.trial:
                self.trial.update(dt)
        elif self.state == 'trial_clear':
            self.time += dt
            self.boss_portal.advance(self.time)
            if self.boss_portal.ready() and abs(self.player.x - self.boss_portal_x) <= config.ABYSS_GATE_PORTAL_ENTER_W:
                self.state = 'enter_boss'
                sound.play('portal_enter')
        elif self.state == 'enter_boss':
            self.time += dt
            self.boss_portal.advance(self.time)
            self.fade = min(1, self.fade + dt / config.ABYSS_FADE_TIME)
            if self.fade >= 1:
                self.enter_boss_room()
        elif self.state == 'boss':
            self.fade = max(0, self.fade - dt / config.ABYSS_FADE_TIME)

    def draw_full_room(self, image, left, camera):
        w = image.w * config.SPRITE_SCALE
        h = image.h * config.SPRITE_SCALE
        if left < camera.x + config.SCREEN_W and left + w > camera.x:
            image.draw_to_origin(left - camera.x, -camera.y, w, h)

    def draw_scenery(self, camera):
        if self.state in ('approach', 'gate', 'enter_corridor'):
            self.draw_full_room(self.gate_img, self.gate_x, camera)
            for b in self.gate_braziers:
                b.draw(camera)
            self.gate_portal.draw(camera)
        elif self.state in ('corridor', 'trial', 'trial_clear', 'enter_boss'):
            for i in range(config.ABYSS_CORRIDOR_TILES):
                self.draw_full_room(self.corridor_img, self.corridor_x + i * config.SCREEN_W, camera)
            for t in self.corridor_torches:
                t.draw(camera)
            self.altar.draw(camera)
            if self.state == 'trial_clear':
                if not self.healed:
                    self.heal_fx.draw(camera)
                self.boss_portal.draw(camera)
            elif self.state == 'enter_boss':
                self.boss_portal.draw(camera)
        elif self.state == 'boss':
            self.draw_full_room(self.boss_img, self.boss_x, camera)
            if self.domain > 0:
                self.domain_img.opacify(self.domain)
                self.draw_full_room(self.domain_img, self.boss_x, camera)
                self.domain_img.opacify(1)
            for f in self.boss_flames:
                f.opacity = self.flame_opacity
                f.scale = BOSS_FLAME_SCALE * self.flame_scale
                f.draw(camera)

    def draw(self, camera):
        if self.state == 'gate':
            if not self.gate_portal.ready():
                draw_text(HINT_SIZE, config.SCREEN_W / 2, config.GROUND_TOP / 2, '심연의 성채 대문이 열리고 있다... (A D 이동)', TITLE_COLOR, align=0.5)
            else:
                draw_text(HINT_SIZE, self.gate_portal_x - camera.x, config.GROUND_TOP + 268 - camera.y, '성채로 입장 (포털 진입 / F)', GOLD_COLOR, align=0.5)
        elif self.state == 'corridor' and not self.player.window:
            self.altar.draw_prompt(camera)
            draw_text(SUB_SIZE, self.corridor_x + 1110 - camera.x, config.GROUND_TOP + 260 - camera.y, '시련의 회랑 →', CRIMSON_COLOR, align=0.5)
        elif self.state == 'trial' and self.trial:
            self.trial.draw_world(camera)
            self.trial.draw_ui()
        elif self.state == 'trial_clear':
            if self.time < 2.6:
                draw_text(BANNER_SIZE, config.SCREEN_W / 2, 490, '시련 돌파! 옥좌의 문이 열렸다', GOLD_COLOR, align=0.5)
            if self.heal_in_reach():
                draw_text(HINT_SIZE, self.heal_x - camera.x, config.GROUND_TOP + 135 - camera.y, 'F HP 완전 회복', GOLD_COLOR, align=0.5)
            if self.boss_portal.ready():
                draw_text(HINT_SIZE, self.boss_portal_x - camera.x, config.GROUND_TOP + 225 - camera.y, 'F 심연의 옥좌로 입장', GOLD_COLOR, align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)
