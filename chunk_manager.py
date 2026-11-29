import math
import random
from collections import namedtuple

import config
import game_world
from abyss import AbyssChase, BloodEclipse
from abyss_route import AbyssRoute
from boss import Executor, Warden, Witch
from castle_route import CastleRoute
from midboss import BroomFlee, BroomWitch, PRESS_LINE_GAP, PRESS_LINE_OPACITY, SHOCK_IMAGE, draw_bolt
from monster import Familiar, Goblin, Grunt, Mage, Swordsman, SwordsmanAmbush
from sword_lord import SwordLord
from obstacle import (Boulder, Ceiling, CeilingPlatform, EvolutionAltar, Ground, Pendulum, PlasmaShot, Platform, Portcullis, Rubble,
                      StageGate, Wall, make_barricade, make_beam, make_ceiling_high_obstacle, make_ceiling_low_obstacle,
                      make_high_obstacle, make_low_obstacle, make_spikes)
from sprite import Effect, get_image
from ui import draw_text

Chunk = namedtuple('Chunk', 'length obstacles pits monsters platforms', defaults=((), (), (), ()))


# 조각의 종류별 (몬스터, 지면 위 높이).
PATTERN_MONSTERS = {
    'grunt': (Grunt, 0),
    'goblin': (Goblin, 0),
    'swordsman': (Swordsman, 0),
    'mage': (Mage, 0),
    'mage_high': (Mage, config.MAGE_PLATFORM_H),
    'bat': (Familiar, config.BAT_H),
    'bat_high': (Familiar, config.BAT_HIGH_H),
}
# 조각의 종류별 (장애물을 만드는 함수, 폭). 돌과 상자의 폭은 스테이지마다 달라 STAGES의 low_size에서 읽는다.
PATTERN_OBSTACLES = {
    'rock': (make_low_obstacle, None),
    'pillar': (make_high_obstacle, config.HIGH_OBSTACLE_W),
    'spikes': (make_spikes, config.SPIKES_W),
    'barricade': (make_barricade, config.BARRICADE_W),
    'beam': (make_beam, config.BEAM_W),
    'boulder': (Boulder, config.BOULDER_SIZE),
    'rubble': (Rubble, config.RUBBLE_W),
    'portcullis': (Portcullis, config.PORTCULLIS_W),
    'axe': (Pendulum, config.PENDULUM_W),
}
PATTERN_PITS = {'pit': config.PIT_W_SHORT, 'pit_long': config.PIT_W_LONG}


def build_pattern(pattern, stage):
    speed = config.STAGES[stage]['speed']
    start = random.randint(*config.STAGES[stage]['pattern_gap']) * speed
    obstacles, pits, monsters, platforms = [], [], [], []
    end = start
    for kind, x in pattern:
        offset = int(start + x * speed)
        width = 0
        if kind in PATTERN_OBSTACLES:
            make, width = PATTERN_OBSTACLES[kind]
            width = width or config.STAGES[stage]['low_size'][0]
            obstacles.append((make, offset))
        elif kind in PATTERN_PITS:
            width = int(PATTERN_PITS[kind] * speed)
            pits.append((offset, width))
        else:
            make, height = PATTERN_MONSTERS[kind]
            width = config.MAGE_PLATFORM_HALF_W if kind == 'mage_high' else 40
            monsters.append((make, offset, config.GROUND_TOP + height))
            if kind == 'mage_high':
                platforms.append((offset - config.MAGE_PLATFORM_HALF_W, offset + config.MAGE_PLATFORM_HALF_W, config.MAGE_PLATFORM_H))
        end = max(end, offset + width)
    return Chunk(int(end), obstacles, pits, monsters, platforms)


def build_cliff(stage):
    start = int(config.SCROLL_SPEED * config.STAGES[stage]['speed'] * config.CLIFF_RUN_UP_TIME)
    pits = [(start, config.CLIFF_W)]
    monsters = [(Familiar, start + x, config.GROUND_TOP + y) for x, y in config.CLIFF_FAMILIARS]
    tier = config.STAGES[stage]['cliff_run_up']
    obstacles = build_pattern(random.choice(config.PATTERNS[tier]), stage).obstacles if tier else ()
    return Chunk(start + config.CLIFF_W + config.CHUNK_MARGIN, obstacles, pits, monsters)


def build_island(name):
    layout = config.ISLAND_CHUNKS[name]
    monsters = [(Familiar, x, config.GROUND_TOP + y) for x, y in layout['familiars']]
    return Chunk(layout['length'], pits=layout['pits'], monsters=monsters, platforms=layout['platforms'])


# 스테이지 순서다.
BOSSES = (Warden, Witch, Executor)
# 개발자 테스트에서 스테이지 2 보스가 등장하자마자 도망쳐 들어가는 추억의 차원(봄, 여름, 가을, 겨울 순)
DIMENSION_GOALS = ('dim_spring', 'dim_summer', 'dim_autumn', 'dim_winter')
CLIMB_HINT_SIZE = 28
CLIMB_HINT_COLOR = (255, 214, 90)


class RiftClimb:
    """스테이지 2 중간 보스 뒤의 수직 등반 구간. 마녀가 바닥에 전기 마법을 걸고 위로 달아나면,
    A, D와 W로 작은 발판을 밟아 올라가 전기를 피하고 정상에서 좌표를 바닥 높이로 맞춰 원석과 보스로 잇는다."""

    def __init__(self, chunks, shaft_x, player):
        self.chunks = chunks
        self.player = player
        self.shaft_x = shaft_x
        self.state = 'approach'
        self.time = 0
        self.cast_timer = config.CLIMB_CAST_TIME
        self.electric_y = 0
        self.target_y = 0
        self.witch = None
        self.start_ground = chunks.add_ground(shaft_x, shaft_x + config.SCREEN_W)
        self.platforms = []
        x, y = shaft_x + config.PLAYER_SCREEN_X, config.GROUND_TOP
        for dx, dy, width in config.CLIMB_STEPS:
            x += dx
            y += dy
            self.platforms.append(chunks.add_platform(x - width / 2, x + width / 2, y - config.GROUND_TOP))
        self.summit_x = x + config.CLIMB_SUMMIT_DX
        self.summit_y = y + config.CLIMB_SUMMIT_DY
        self.shift = self.summit_y - config.GROUND_TOP
        self.summit_ground = chunks.add_ground(self.summit_x, self.summit_x + config.CLIMB_SUMMIT_LENGTH, self.summit_y)
        chunks.end_x = self.summit_x + config.CLIMB_SUMMIT_LENGTH
        player.climb = self

    def witch_pos(self):
        return self.shaft_x + config.CLIMB_WITCH_POS[0], config.CLIMB_WITCH_POS[1]

    def manual(self):
        return self.state in ('cast', 'climb')

    def camera_limit(self):
        return self.shaft_x if self.state in ('approach', 'cast') else math.inf

    def camera_floor(self):
        return self.shaft_x if self.state == 'climb' else None

    def right_limit(self):
        return self.shaft_x + config.SCREEN_W - config.PLAYER_W / 2 if self.state == 'cast' else math.inf

    def progress(self):
        ratio = max(0, min(1, (self.player.y - config.GROUND_TOP) / self.shift))
        return config.MIDBOSS_PROGRESS + (1 - config.MIDBOSS_PROGRESS) * ratio

    def update(self, dt):
        self.time += dt
        player = self.player
        camera = player.camera
        if self.state == 'approach':
            if camera.base_x >= self.shaft_x:
                self.state = 'cast'
                self.cast_timer = config.CLIMB_CAST_TIME
                if self.witch is None:
                    self.witch = BroomFlee(player, *self.witch_pos(), state='cast')
                    game_world.add_object(self.witch, game_world.LAYER_WARNING)
        elif self.state == 'cast':
            # 도망치던 마녀가 아직 날아오는 중이면 자리에 닿아 시전을 시작할 때까지 기다린다.
            if self.witch.state == 'cast':
                self.cast_timer -= dt
            if self.cast_timer <= 0:
                self.state = 'climb'
                camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        elif self.state == 'climb':
            self.electric_y += config.CLIMB_ELECTRIC_SPEED * dt
            if player.y < self.electric_y and player.hp > 0:
                player.hp = 0
                camera.shake(config.HURT_SHAKE_TIME, config.HURT_SHAKE_AMP)
                game_world.add_object(Effect('zap-hit', player.x, player.y + config.PLAYER_H / 2), game_world.LAYER_EFFECT)
        elif self.state == 'summit':
            self.electric_y -= config.CLIMB_ELECTRIC_RETREAT * dt

    def update_target(self):
        """카메라가 상승하는 전기 높이를 기준으로 따라 올라가도록 목표 높이를 맞춘다."""
        player = self.player
        if player.on_ground and self.state != 'summit' and player.y >= self.summit_y - 1 and player.x >= self.summit_x - config.PLAYER_W / 2:
            self.state = 'summit'
            player.facing = 1
        if self.state == 'summit':
            self.target_y = self.shift
            return
        self.target_y = max(0, min(self.shift, self.electric_y - config.CLIMB_ELECTRIC_SCREEN_H))

    def ready_to_finish(self):
        camera = self.player.camera
        return self.state == 'summit' and self.electric_y <= camera.base_y and abs(camera.base_y - self.shift) <= 1

    def finish(self):
        player = self.player
        shift = self.shift
        # 정상 아래 화면 밖에 남은 등반 발판과 시작 바닥을 치운 뒤 좌표를 GROUND_TOP으로 내린다.
        for obj in [self.start_ground, *self.platforms]:
            if obj in self.chunks.objects:
                self.chunks.objects.remove(obj)
            game_world.remove_object(obj)
        player.camera.base_y = shift
        player.camera.rebase_y(shift)
        player.y -= shift
        player.prev_y -= shift
        player.trail = [(x, y - shift, age) for x, y, age in player.trail]
        self.summit_ground.top = config.GROUND_TOP
        for obj in game_world.layers[game_world.LAYER_EFFECT]:
            if isinstance(obj, Effect) and obj.anchor is None:
                obj.y -= shift
        player.climb = None
        self.chunks.finish_climb()
        game_world.remove_object(self)

    def draw_electric(self, camera, height, opacity):
        image = get_image(SHOCK_IMAGE)
        image.opacify(opacity)
        image.draw_to_origin(0, 0, config.SCREEN_W, height)
        image.opacify(1)

    def draw(self, camera):
        if self.state == 'cast':
            blink = 0.35 + 0.45 * (0.5 + 0.5 * math.sin(self.time * config.PRESS_WARNING_BLINK))
            self.draw_electric(camera, config.GROUND_TOP + 24, blink)
            draw_bolt(camera, camera.x, config.GROUND_TOP + 24, camera.x + config.SCREEN_W, config.GROUND_TOP + 24, self.time)
            draw_text(CLIMB_HINT_SIZE, config.SCREEN_W / 2, config.SCREEN_H * 0.78,
                      '전기가 올라온다! A D 이동 · W 점프로 위로 올라가라', CLIMB_HINT_COLOR, align=0.5)
            return
        if self.state not in ('climb', 'summit'):
            return
        top = self.electric_y - camera.y
        if top > 0:
            self.draw_electric(camera, top, 1)
            for i in range(int(top // PRESS_LINE_GAP) + 1):
                y = self.electric_y - i * PRESS_LINE_GAP
                draw_bolt(camera, camera.x, y, camera.x + config.SCREEN_W, y, self.time + i, 1 if i == 0 else PRESS_LINE_OPACITY)


class ChunkManager:
    def __init__(self, player, dev_goal=None):
        """dev_goal이 None이 아니면 개발자 테스트다. 원석에서 시작해 강화를 고르고, 원석 다음에 나올 것을 고른다.
        'run'이면 달리기 구간의 처음, 'ambush'면 스테이지 1 검사 매복, 'lord'면 매복 뒤의 검귀, 'after_ambush'면 검귀까지 끝낸 번개 구간,
        'midboss'면 중간 보스, 'midboss_end'면 버틸 시간이 거의 끝난 중간 보스, 'climb'이면 중간 보스 뒤의 발판 등반,
        'rampage'면 폭주 게이지가 한 칸 남은 스테이지 3 달리기, 'abyss'면 스테이지 3 심연의 눈 추격전, 'boss'면 보스 아레나, DIMENSION_GOALS면 등장하자마자 그 추억의 차원으로 도망치는 스테이지 2 보스의 아레나, 'boss_end'면 원석과 성문, 복도 없이 보스방 입구에서 HP가 거의 없는 스테이지 1 보스를 만나고, 'gate'면 스테이지 1 매복을 끝낸 빗속의 성문(그 뒤 복도와 보스방에 보스가 나온다)이다."""
        self.player = player
        self.dev_goal = dev_goal
        self.objects = []
        # 마녀전 동안 걷어 둔 바닥. 걷지 않았으면 None이다.
        self.hidden_floor = None
        self.last_chunk = None
        self.stage = player.stage
        self.run_time = 0
        self.last_camera_x = 0
        self.altar_placed = False
        # 중간 매복과 중간 보스가 아직 안 나왔으면 'ahead', 평지를 잇는 중이면 'active', 지나갔으면 'done'이다.
        self.ambush = 'ahead'
        # 진행 중인 매복(monster.SwordsmanAmbush). 매복이 끝나면 검귀가 나온다.
        self.ambush_event = None
        # 매복 뒤의 검귀. 매복과 같이 'ahead', 'active', 'done'이다.
        self.lord = 'ahead'
        # 스테이지 3 심연의 눈 추격전과 혈월 강림. 매복과 같이 'ahead', 'active', 'done'이다.
        self.abyss = 'ahead'
        self.eclipse = 'ahead'
        self.midboss = 'ahead'
        self.climb = None
        self.climb_done = False
        # 스테이지 2 중간 보스 전 중력 반전 구간. 마지막으로 깐 면('bottom' 또는 'top'), 천장 높이, 구간 시작·끝 x를 기억한다.
        self.flip_side = 'bottom'
        self.flip_top_y = config.CEILING_BOTTOM
        self.flip_start_x = None
        self.flip_end_x = None
        self.last_flip_kind = None
        self.last_flip_tier = None
        self.plasma_timer = config.PLASMA_FIRST_DELAY
        self.patterns_until_cliff = random.randint(config.CLIFF_EVERY_MIN, config.CLIFF_EVERY_MAX)
        self.end_x = 0
        if dev_goal is None:
            # 시작 지점에서 반응할 시간을 주도록 첫 화면은 평지로 둔다.
            self.add_ground(0, config.SCREEN_W)
            self.end_x = config.SCREEN_W
            return
        if dev_goal == 'boss_end':
            self.run_time = config.STAGE_RUN_TIME
            self.spawn_arena()
            self.player.route.skip_to_hall()
            return
        self.spawn_altar()
        if dev_goal in ('boss', 'gate') or dev_goal in DIMENSION_GOALS:
            self.run_time = config.STAGE_RUN_TIME
            if dev_goal == 'gate':
                self.ambush = 'done'
            if dev_goal in ('boss', 'boss_rage', 'abyss_gate', 'abyss_trial'):
                self.abyss = 'done'
                self.eclipse = 'done'
        else:
            # 스테이지 끝의 원석은 따로 나와야 한다.
            self.altar_placed = False
            if dev_goal == 'ambush':
                self.run_time = config.STAGE_RUN_TIME * config.AMBUSH_PROGRESS
            elif dev_goal in ('lord', 'after_ambush'):
                self.run_time = config.STAGE_RUN_TIME * config.AMBUSH_PROGRESS
                self.ambush = 'done'
                if dev_goal == 'after_ambush':
                    self.lord = 'done'
            elif dev_goal in ('midboss', 'midboss_end'):
                self.run_time = config.STAGE_RUN_TIME * config.MIDBOSS_PROGRESS
            elif dev_goal == 'abyss':
                self.run_time = config.STAGE_RUN_TIME * config.ABYSS_PROGRESS
            elif dev_goal == 'eclipse':
                self.run_time = config.STAGE_RUN_TIME * config.ECLIPSE_PROGRESS
                self.abyss = 'done'
            elif dev_goal == 'rampage':
                self.player.rampage.gauge = config.RAMPAGE_GOAL - 1
            elif dev_goal == 'climb':
                self.run_time = config.STAGE_RUN_TIME * config.MIDBOSS_PROGRESS
                self.midboss = 'done'

    def add_ground(self, left, right, top=config.GROUND_TOP):
        ground = Ground(left, right, self.stage, top)
        self.objects.append(ground)
        if self.hidden_floor is None:
            self.show_ground(ground)
        else:
            self.hidden_floor.append(ground)
        return ground

    def show_ground(self, ground):
        game_world.add_object(ground, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, ground)

    def update_floor(self):
        """마녀와 날며 싸우는 동안은 바닥을 걷어 아래가 트인 균열로 보이게 하고, 싸움이 끝나 내려앉을 때 다시 깐다."""
        if self.player.midboss and self.hidden_floor is None:
            self.hidden_floor = [obj for obj in self.objects if type(obj) is Ground]
            for ground in self.hidden_floor:
                game_world.remove_object(ground)
        elif not self.player.midboss and self.hidden_floor is not None:
            for ground in self.hidden_floor:
                # 걷어 둔 동안 화면 뒤로 지나가 치워진 바닥은 다시 깔지 않는다.
                if ground in self.objects:
                    self.show_ground(ground)
            self.hidden_floor = None

    def add_ceiling(self, left, right, bottom=config.CEILING_BOTTOM):
        ceiling = Ceiling(left, right, self.stage) if bottom >= config.CEILING_BOTTOM else CeilingPlatform(left, right, bottom, self.stage)
        self.objects.append(ceiling)
        game_world.add_object(ceiling, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, ceiling)
        return ceiling

    def add_surface(self, side, left, right, top_y=config.CEILING_BOTTOM):
        return self.add_ground(left, right) if side == 'bottom' else self.add_ceiling(left, right, top_y)

    def add_platform(self, left, right, height):
        platform = Platform(left, right, config.GROUND_TOP + height, self.stage)
        self.objects.append(platform)
        game_world.add_object(platform, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, platform)
        return platform

    def add_gate(self, stage):
        gate = StageGate(self.end_x, stage)
        self.objects.append(gate)
        game_world.add_object(gate, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:gate', None, gate)

    def add_obstacle(self, obstacle):
        self.objects.append(obstacle)
        game_world.add_object(obstacle, game_world.LAYER_MAP)
        # 진자 도끼는 기울어진 사슬까지 스스로 판정하므로 사각형 충돌 그룹에 넣지 않는다.
        if not isinstance(obstacle, Pendulum):
            game_world.add_collision_pair('player:obstacle', None, obstacle)

    def add_monster(self, monster):
        self.objects.append(monster)
        game_world.add_object(monster, game_world.LAYER_MONSTER)
        game_world.add_collision_pair('player:monster', None, monster)
        game_world.add_collision_pair('sword:monster', None, monster)
        game_world.add_collision_pair('shard:monster', None, monster)

    def add_wall(self, x):
        wall = Wall(x, self.player)
        self.objects.append(wall)
        game_world.add_object(wall, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:wall', None, wall)
        return wall

    def add_altar(self, x):
        altar = EvolutionAltar(x, self.player)
        self.objects.append(altar)
        game_world.add_object(altar, game_world.LAYER_MAP)
        return altar

    def spawn_altar(self):
        self.add_ground(self.end_x, self.end_x + config.ALTAR_CHUNK_LENGTH)
        self.add_altar(self.end_x + config.ALTAR_OFFSET)
        self.end_x += config.ALTAR_CHUNK_LENGTH
        self.altar_placed = True

    def spawn_castle_route(self):
        route = CastleRoute(self.end_x + config.CASTLE_GATE_RUN_UP, self.player)
        # 빗속 성문 위로 그리는 어두운 화면 전환이 이펙트까지 덮도록 경고 층에 둔다.
        game_world.add_object(route, game_world.LAYER_WARNING)
        # 보스방에서 카메라가 멈췄을 때 장벽이 화면 안 CASTLE_HALL_WALL_X에 오도록 아레나 시작을 맞춘다.
        arena_x = route.hall_x + config.CASTLE_HALL_WALL_X - config.ARENA_WALL_OFFSET
        self.add_ground(self.end_x, arena_x)
        # 진화의 허수아비는 성 밖이 아니라 복도 안, 보스방이 화면에 들어오기 전에 둔다.
        route.altar = self.add_altar(route.hall_x - config.CASTLE_ALTAR_GAP)
        self.end_x = arena_x
        return route

    def spawn_abyss_route(self):
        gate_x = self.end_x + config.ABYSS_GATE_RUN_UP
        self.add_ground(self.end_x, gate_x)

        def make_boss(boss_x):
            boss = Executor(boss_x, config.GROUND_TOP, self.player, None)
            if self.dev_goal == 'boss_rage':
                boss.hp = boss.MAX_HP * (config.EXEC_RAGE_HP_RATIO + 0.03)
            self.add_monster(boss)
            return boss

        route = AbyssRoute(gate_x, self.player, make_boss)
        game_world.add_object(route, game_world.LAYER_WARNING)
        self.end_x = route.boss_end + config.SCREEN_W
        self.last_chunk = None
        self.altar_placed = False
        if self.dev_goal == 'abyss_trial':
            route.skip_to_trial()
        elif self.dev_goal in ('boss', 'boss_rage'):
            route.skip_to_boss()
        return route

    def spawn_sanctuary_route(self):
        """스테이지 2 달리기 끝의 신사 입구, 회랑, 균열의 방, 무너진 회랑. 차원 절단으로 부수는 장벽 없이 균열의 방에서 마녀와 싸운다."""
        gate_x = self.end_x + config.SANCTUARY_RUN_UP
        self.add_ground(self.end_x, gate_x)
        route = SanctuaryRoute(gate_x, self.player)
        # 입구 문 위로 그리는 어두운 화면 전환이 이펙트까지 덮도록 경고 층에 둔다.
        game_world.add_object(route, game_world.LAYER_WARNING)
        route.altar = self.add_altar(route.altar_x)
        for left, right, height in config.SANCTUARY_PLATFORMS:
            self.add_platform(route.hall_x + left, route.hall_x + right, height, rock=True)
        boss = Witch(route.hall_x + config.SANCTUARY_WITCH_X, config.GROUND_TOP, self.player, None)
        if self.dev_goal in DIMENSION_GOALS:
            boss.flee_count = DIMENSION_GOALS.index(self.dev_goal)
            boss.hp = boss.MAX_HP * config.WITCH_FLEE_HP[boss.flee_count]
        elif self.dev_goal == 'witch_end':
            boss.flee_count = len(config.WITCH_FLEE_HP)
            boss.hp = config.BOSS_DEV_END_HP
        self.add_monster(boss)
        route.boss = boss
        if self.dev_goal in DIMENSION_GOALS or self.dev_goal == 'witch_end':
            boss.skip_intro = True
            route.skip_to_hall()
        self.end_x = route.next_x
        self.last_chunk = None
        self.altar_placed = False
        self.stage += 1
        self.run_time = 0
        # 돌문에서 나와 반응할 시간을 주도록 첫 화면은 평지로 둔다.
        self.add_ground(self.end_x, self.end_x + config.SCREEN_W)
        self.end_x += config.SCREEN_W

    def spawn_arena(self):
        if config.STAGES[self.stage].get('abyss_route'):
            self.spawn_abyss_route()
            return
        if config.STAGES[self.stage].get('sanctuary_route'):
            self.spawn_sanctuary_route()
            return
        route = self.spawn_castle_route() if config.STAGES[self.stage]['castle_route'] else None
        self.add_ground(self.end_x, self.end_x + config.ARENA_LENGTH)
        for left, right, height in config.STAGES[self.stage]['arena_platforms']:
            self.add_platform(self.end_x + left, self.end_x + right, height)
        wall_x = self.end_x + config.ARENA_WALL_OFFSET
        has_next = self.stage + 1 < len(config.STAGES)
        spawn_boss = config.STAGES[self.stage]['spawn_boss'] or self.dev_goal in ('boss', 'boss_end', 'gate') or self.dev_goal in DIMENSION_GOALS
        # 마지막 보스를 쓰러뜨리면 바로 클리어이므로 뒤를 막는 장벽이 없다. 보스가 없으면 장벽 없이 그대로 달려 지나간다.
        wall = self.add_wall(wall_x) if has_next and spawn_boss else None
        if spawn_boss:
            boss = BOSSES[self.stage](wall_x - config.BOSS_WALL_GAP, config.GROUND_TOP, self.player, wall)
            if self.dev_goal == 'boss_end':
                boss.hp = config.BOSS_DEV_END_HP
            elif self.dev_goal in DIMENSION_GOALS:
                boss.flee_count = DIMENSION_GOALS.index(self.dev_goal)
                boss.hp = boss.MAX_HP * config.WITCH_FLEE_HP[boss.flee_count]
            self.add_monster(boss)
        self.end_x += config.ARENA_LENGTH
        if route:
            # 보스방 뒤편 끝까지 바닥을 잇는다. 다음 스테이지는 뒤편 포털로 건너가는 화면 밖 지점에서 시작하므로 관문이 없다.
            self.add_ground(self.end_x, route.back_end)
            self.end_x = route.exit_x
        self.last_chunk = None
        self.altar_placed = False
        if has_next:
            self.stage += 1
            self.run_time = 0
            if route:
                # 포털에서 나와 반응할 시간을 주도록 첫 화면은 평지로 둔다.
                self.add_ground(self.end_x, self.end_x + config.SCREEN_W)
                self.end_x += config.SCREEN_W
            else:
                self.add_gate(self.stage)

    def spawn_chunk(self, built, name):
        ground_left = self.end_x
        for offset, width in built.pits:
            self.add_ground(ground_left, self.end_x + offset)
            ground_left = self.end_x + offset + width
        self.add_ground(ground_left, self.end_x + built.length)
        for left, right, height in built.platforms:
            self.add_platform(self.end_x + left, self.end_x + right, height)
        for make, offset in built.obstacles:
            self.add_obstacle(make(self.end_x + offset, self.stage, self.player))
        if config.STAGES[self.stage]['spawn_monsters']:
            for make, offset, y in built.monsters:
                self.add_monster(make(self.end_x + offset, y, self.player))
        self.end_x += built.length
        self.last_chunk = name

    def progress(self):
        if self.climb:
            return self.climb.progress()
        return min(1, self.run_time / config.STAGE_RUN_TIME)

    def spawn_climb(self):
        self.climb = RiftClimb(self, self.end_x, self.player)
        game_world.add_object(self.climb, game_world.LAYER_WARNING)

    def finish_climb(self):
        self.climb = None
        self.climb_done = True
        self.run_time = config.STAGE_RUN_TIME

    def pick_pattern(self):
        tiers = next(tiers for start, tiers in reversed(config.STAGES[self.stage]['pattern_tiers']) if self.progress() >= start)
        patterns = [pattern for tier in tiers for pattern in config.PATTERNS[tier]]
        choices = [pattern for pattern in patterns if pattern != self.last_chunk]
        return random.choice(choices or patterns)

    def spawn_flat(self, length):
        self.add_ground(self.end_x, self.end_x + length)
        self.end_x += length

    def flip_dx(self, top_y):
        """바닥(GROUND_TOP)과 높이 top_y의 천장 사이를 중력 반전으로 건너는 동안 앞으로 가는 가로 거리(px)."""
        dist = max(40, top_y - config.GROUND_TOP - config.PLAYER_H)
        g = config.GRAVITY * config.STAGES[self.stage]['gravity'] * config.FALL_GRAVITY_RATIO
        v0 = config.GRAVITY_FLIP_SPEED
        t = (-v0 + math.sqrt(v0 * v0 + 2 * g * dist)) / g
        return config.SCROLL_SPEED * config.STAGES[self.stage]['speed'] * t

    def pick_top_y(self):
        """위쪽 바닥의 높이를 고른다. 공중 중간에 뜬 작은 조각이거나 화면 맨 위 천장이다."""
        if random.random() < config.GRAVITY_FLIP_FLOAT_CHANCE:
            return random.randint(*config.GRAVITY_FLIP_FLOAT_Y)
        return config.CEILING_BOTTOM

    def pick_flip_length(self):
        """직전과 다른 길이 등급(짧음·보통·약간 긺)을 골라 길이를 돌려준다."""
        tiers = [i for i in range(len(config.GRAVITY_FLIP_TIERS)) if i != self.last_flip_tier]
        tier = random.choice(tiers)
        self.last_flip_tier = tier
        return random.randint(*config.GRAVITY_FLIP_TIERS[tier])

    def flip_start_offset(self, top_y, length):
        """끝보다 조금 일찍(약 100px 전)이나 끝 직후에 반전해도 다음 발판에 안정적으로 착지하는 시작 오프셋."""
        dx = self.flip_dx(top_y)
        low = min(length - 70, 100)
        high = min(length - 40, 150)
        return int(dx) - random.randint(min(low, high), max(low, high))

    def add_gravity_obstacle(self, side, x, top_y, obstacle_kind):
        """중력 반전 구간의 바닥 또는 천장에 점프(jump)나 슬라이딩(slide) 장애물을 놓는다."""
        if side == 'bottom':
            if obstacle_kind == 'jump':
                make = random.choice((make_low_obstacle, make_spikes))
                self.add_obstacle(make(x, self.stage, self.player))
            else:
                self.add_obstacle(make_high_obstacle(x, self.stage, self.player))
        else:
            if obstacle_kind == 'jump':
                self.add_obstacle(make_ceiling_low_obstacle(x, top_y, self.stage))
            else:
                self.add_obstacle(make_ceiling_high_obstacle(x, top_y, self.stage))

    def spawn_plasma_shot(self):
        player = self.player
        offset = random.choice((34, 78))
        if player.gravity_dir > 0:
            y = player.y + offset
        else:
            y = player.y + player.body_h() - offset
        shot = PlasmaShot(player, y)
        game_world.add_object(shot, game_world.LAYER_EFFECT)
        game_world.add_collision_pair('player:bullet', None, shot)
        game_world.add_collision_pair('sword:bullet', None, shot)

    def add_gravity_crow(self, side, x, top_y):
        """중력 반전 구간의 바닥 또는 천장 높이에 베어 처치할 까마귀(사역마)를 놓는다."""
        y = config.GROUND_TOP + config.GRAVITY_FLIP_CROW_Y if side == 'bottom' else top_y - config.GRAVITY_FLIP_CROW_Y
        self.add_monster(Familiar(x, y, self.player))

    def spawn_gravity_chunk(self):
        """스테이지 2 중간 보스 전 중력 반전 구간.
        바닥과 천장(공중 조각·최상단)을 불규칙하게 교차시키되, 점프(W)·슬라이딩(S) 장애물과 까마귀 처치 구간을 고루 섞는다."""
        if self.flip_start_x is None:
            # 진입 직후 바로 떨어지지 않도록 짧은 바닥을 깔고 중력 반전 모드를 켠다.
            self.flip_start_x = max(0, self.end_x - 600)
            self.spawn_flat(random.randint(240, 400))
            self.flip_side = 'bottom'
            return
        pool = ('crow_run', 'crow_run', 'action_jump', 'action_slide', 'rapid', 'switch')
        choices = [k for k in pool if k != self.last_flip_kind]
        kind = random.choice(choices)
        self.last_flip_kind = kind
        if kind == 'crow_run':
            other = 'top' if self.flip_side == 'bottom' else 'bottom'
            top_y = self.pick_top_y() if other == 'top' else self.flip_top_y
            length = random.randint(*config.GRAVITY_FLIP_CROW_LEN)
            start = self.end_x + self.flip_start_offset(top_y, length)
            self.add_surface(other, start, start + length, top_y)
            count = 3 if length >= 760 else 2
            for i in range(count):
                self.add_gravity_crow(other, start + config.GRAVITY_FLIP_OBSTACLE_OFFSET + i * config.GRAVITY_FLIP_CROW_GAP, top_y)
            self.end_x = start + length
            self.flip_side = other
            if other == 'top':
                self.flip_top_y = top_y
        elif kind in ('action_jump', 'action_slide'):
            other = 'top' if self.flip_side == 'bottom' else 'bottom'
            top_y = self.pick_top_y() if other == 'top' else self.flip_top_y
            length_range = config.GRAVITY_FLIP_JUMP_LEN if kind == 'action_jump' else config.GRAVITY_FLIP_SLIDE_LEN
            length = random.randint(*length_range)
            start = self.end_x + self.flip_start_offset(top_y, length)
            self.add_surface(other, start, start + length, top_y)
            obs_kind = 'jump' if kind == 'action_jump' else 'slide'
            self.add_gravity_obstacle(other, start + config.GRAVITY_FLIP_OBSTACLE_OFFSET, top_y, obs_kind)
            self.end_x = start + length
            self.flip_side = other
            if other == 'top':
                self.flip_top_y = top_y
        elif kind == 'switch':
            other = 'top' if self.flip_side == 'bottom' else 'bottom'
            top_y = self.pick_top_y() if other == 'top' else self.flip_top_y
            length = self.pick_flip_length()
            start = self.end_x + self.flip_start_offset(top_y, length)
            self.add_surface(other, start, start + length, top_y)
            if length >= 330 and random.random() < 0.7:
                self.add_gravity_crow(other, start + int(length * 0.62), top_y)
            self.end_x = start + length
            self.flip_side = other
            if other == 'top':
                self.flip_top_y = top_y
        else:
            self.last_flip_tier = 0
            for _ in range(random.choice((2, 3, 4))):
                other = 'top' if self.flip_side == 'bottom' else 'bottom'
                top_y = self.pick_top_y() if other == 'top' else self.flip_top_y
                length = random.randint(*config.GRAVITY_FLIP_RAPID_LEN)
                start = self.end_x + self.flip_start_offset(top_y, length)
                self.add_surface(other, start, start + length, top_y)
                self.end_x = start + length
                self.flip_side = other
                if other == 'top':
                    self.flip_top_y = top_y

    def spawn_run_chunk(self):
        if self.ambush == 'active':
            self.spawn_flat(config.SCREEN_W)
            return
        if self.lord == 'active':
            # 검귀와 싸우는 동안은 평지만 잇는다.
            if self.player.lord:
                self.spawn_flat(config.SCREEN_W)
                return
            self.lord = 'done'
        if self.abyss == 'active':
            # 심연의 어둠에 쫓기는 동안은 평지만 잇는다.
            if self.player.abyss:
                self.spawn_flat(config.SCREEN_W)
                return
            self.abyss = 'done'
        elif self.abyss == 'ahead' and self.stage == config.ABYSS_STAGE and self.progress() >= config.ABYSS_PROGRESS:
            self.abyss = 'active'
            game_world.add_object(AbyssChase(self.end_x, self.player), game_world.LAYER_WARNING)
            # 어둠은 카메라가 이 평지의 시작에 닿으면 깨어난다. 그때까지 다음 청크가 붙지 않도록 화면 두 개 길이로 깐다.
            self.spawn_flat(2 * config.SCREEN_W)
            return
        if self.eclipse == 'active':
            # 혈월 강림 중에는 평지만 잇는다.
            if self.player.eclipse:
                self.spawn_flat(config.SCREEN_W)
                return
            self.eclipse = 'done'
        elif self.eclipse == 'ahead' and self.abyss == 'done' and self.stage == config.ECLIPSE_STAGE and self.progress() >= config.ECLIPSE_PROGRESS:
            self.eclipse = 'active'
            game_world.add_object(BloodEclipse(self.end_x, self.player), game_world.LAYER_WARNING)
            self.spawn_flat(2 * config.SCREEN_W)
            return
        if self.midboss == 'active':
            # 날아다니는 동안에는 평지만 잇고, 비행이 끝나면 바로 발판 등반 구간을 붙인다.
            if not self.player.midboss:
                self.midboss = 'done'
                self.spawn_climb()
                return
            self.spawn_flat(config.SCREEN_W)
        elif self.midboss == 'done' and self.stage == config.MIDBOSS_STAGE and not self.climb_done:
            self.spawn_climb()
        elif self.lord == 'ahead' and self.ambush == 'done' and self.stage == config.AMBUSH_STAGE:
            # 개발자 테스트에서 매복 없이 검귀부터 시작할 때다. 카메라가 이 평지의 시작에 닿으면 나타난다.
            self.start_lord(self.end_x)
            self.spawn_flat(2 * config.SCREEN_W)
        elif self.ambush == 'ahead' and self.stage == config.AMBUSH_STAGE and self.progress() >= config.AMBUSH_PROGRESS:
            self.ambush = 'active'
            # 번개 섬광이 검사와 이펙트까지 덮도록 경고 층에 둔다.
            self.ambush_event = SwordsmanAmbush(self.end_x, self.player)
            game_world.add_object(self.ambush_event, game_world.LAYER_WARNING)
            # 매복은 카메라가 이 평지의 시작에 닿으면 시작한다. 전투 뒤 다시 달릴 평지까지 화면 두 개 길이로 깐다.
            self.spawn_flat(2 * config.SCREEN_W)
        elif self.midboss == 'ahead' and self.stage == config.MIDBOSS_STAGE and self.progress() >= config.MIDBOSS_PROGRESS:
            self.midboss = 'active'
            if self.flip_start_x is not None:
                # 천장에서 달리고 있었으면 마지막 천장 끝을 지난 직후 자동으로 원래 중력으로 돌아와 중간 보스 평지에 내려앉는다.
                self.flip_end_x = self.end_x + (120 if self.flip_side == 'top' else 0)
            witch = BroomWitch(self.end_x, self.player)
            if self.dev_goal == 'midboss_end':
                witch.remain = config.MIDBOSS_DEV_END_TIME
            game_world.add_object(witch, game_world.LAYER_MONSTER)
            # 마녀는 카메라가 이 평지의 시작에 닿으면 나타난다. 그때까지 다음 청크가 붙지 않도록 화면 두 개 길이로 깐다.
            self.spawn_flat(2 * config.SCREEN_W)
        elif self.stage == config.MIDBOSS_STAGE and self.midboss == 'ahead':
            self.spawn_gravity_chunk()
        elif not config.STAGES[self.stage]['pattern_tiers']:
            name = random.choice([island for island in config.ISLAND_CHUNKS if island != self.last_chunk])
            self.spawn_chunk(build_island(name), name)
        elif self.stage != 0 and self.patterns_until_cliff == 0:
            self.patterns_until_cliff = random.randint(config.CLIFF_EVERY_MIN, config.CLIFF_EVERY_MAX)
            self.spawn_chunk(build_cliff(self.stage), 'cliff')
        else:
            if self.stage != 0:
                self.patterns_until_cliff -= 1
            pattern = self.pick_pattern()
            self.spawn_chunk(build_pattern(pattern, self.stage), pattern)

    def start_lord(self, start_x):
        self.lord = 'active'
        game_world.add_object(SwordLord(start_x, self.player), game_world.LAYER_MONSTER)

    def update(self, camera, dt):
        if self.player.hideout and self.player.hideout.is_inside():
            return
        if self.ambush == 'active' and self.ambush_event.state == 'clear' and not self.player.ambush:
            # 매복의 검사를 모두 처치하면 조금 더 달린 뒤 우두머리 검귀가 나타난다.
            self.ambush = 'done'
            self.start_lord(camera.base_x + config.LORD_RUN_IN)
        self.update_floor()
        # 아레나를 붙인 뒤 다음 스테이지의 관문을 지나기 전까지는 달린 시간을 세지 않는다.
        # 개발자 테스트에서 시작 원석에 멈춰 있는 동안과 중간 보스전, 발판 등반 동안도 세지 않는다.
        if (not self.player.boss and not self.player.midboss and not self.player.midboss_intro and not self.player.ambush and not self.player.lord and not self.player.abyss
                and not self.player.altar and not self.climb and self.player.stage == self.stage
                and self.player.state is not self.player.wakeup_state):
            if config.STAGES[self.stage]['manual_move']:
                self.run_time += max(0, camera.base_x - self.last_camera_x) / self.player.run_speed()
            else:
                self.run_time += dt
        self.last_camera_x = camera.base_x
        if self.flip_start_x is not None and self.player.x >= self.flip_start_x:
            if self.flip_end_x is None or self.player.x < self.flip_end_x:
                self.player.gravity_flip = True
                if not self.player.at_altar():
                    self.plasma_timer -= dt
                    if self.plasma_timer <= 0 and self.player.on_ground:
                        self.spawn_plasma_shot()
                        self.plasma_timer = random.uniform(*config.PLASMA_INTERVAL)
            elif self.player.gravity_flip:
                self.player.end_gravity_flip()
                for obj in game_world.layers[game_world.LAYER_EFFECT][:]:
                    if isinstance(obj, PlasmaShot):
                        game_world.remove_object(obj)
        if self.climb and self.climb.ready_to_finish():
            self.climb.finish()
        if not self.climb and self.end_x <= camera.x + config.SCREEN_W:
            if self.run_time < config.STAGE_RUN_TIME:
                self.spawn_run_chunk()
            elif not self.altar_placed and not config.STAGES[self.stage]['castle_route']:
                self.spawn_altar()
            else:
                self.spawn_arena()

        for obj in self.objects[:]:
            if obj.get_bb()[2] < camera.x:
                self.objects.remove(obj)
                game_world.remove_object(obj)
