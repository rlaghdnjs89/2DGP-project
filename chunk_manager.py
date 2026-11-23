import random
from collections import namedtuple

import config
import game_world
from boss import Executor, Warden, Witch
from castle_route import CastleRoute
from midboss import BroomWitch
from monster import Familiar, Goblin, Grunt, Mage, Swordsman, SwordsmanAmbush
from obstacle import (Boulder, EvolutionAltar, Ground, Pendulum, Platform, Portcullis, Rubble, StageGate, Wall, make_barricade,
                      make_beam, make_high_obstacle, make_low_obstacle, make_spikes)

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


class ChunkManager:
    def __init__(self, player, dev_goal=None):
        """dev_goal이 None이 아니면 개발자 테스트다. 원석에서 시작해 강화를 고르고, 원석 다음에 나올 것을 고른다.
        'run'이면 달리기 구간의 처음, 'ambush'면 스테이지 1 검사 매복, 'after_ambush'면 매복 뒤 번개 구간,
        'midboss'면 중간 보스, 'midboss_end'면 버틸 시간이 거의 끝난 중간 보스, 'boss'면 보스 아레나, 'boss_end'면 원석과 성문, 복도 없이 보스방 입구에서 HP가 거의 없는 스테이지 1 보스를 만나고,
        'gate'면 스테이지 1 매복을 끝낸 빗속의 성문(그 뒤 복도와 보스방에 보스가 나온다)이다."""
        self.player = player
        self.dev_goal = dev_goal
        self.objects = []
        self.last_chunk = None
        self.stage = player.stage
        self.run_time = 0
        self.last_camera_x = 0
        self.altar_placed = False
        # 중간 매복과 중간 보스가 아직 안 나왔으면 'ahead', 평지를 잇는 중이면 'active', 지나갔으면 'done'이다.
        self.ambush = 'ahead'
        self.midboss = 'ahead'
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
        if dev_goal in ('boss', 'gate'):
            self.run_time = config.STAGE_RUN_TIME
            if dev_goal == 'gate':
                self.ambush = 'done'
        else:
            # 스테이지 끝의 원석은 따로 나와야 한다.
            self.altar_placed = False
            if dev_goal == 'ambush':
                self.run_time = config.STAGE_RUN_TIME * config.AMBUSH_PROGRESS
            elif dev_goal == 'after_ambush':
                self.run_time = config.STAGE_RUN_TIME * config.AMBUSH_PROGRESS
                self.ambush = 'done'
            elif dev_goal in ('midboss', 'midboss_end'):
                self.run_time = config.STAGE_RUN_TIME * config.MIDBOSS_PROGRESS

    def add_ground(self, left, right):
        ground = Ground(left, right, self.stage)
        self.objects.append(ground)
        game_world.add_object(ground, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, ground)

    def add_platform(self, left, right, height):
        platform = Platform(left, right, config.GROUND_TOP + height, self.stage)
        self.objects.append(platform)
        game_world.add_object(platform, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, platform)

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

    def spawn_arena(self):
        route = self.spawn_castle_route() if config.STAGES[self.stage]['castle_route'] else None
        self.add_ground(self.end_x, self.end_x + config.ARENA_LENGTH)
        for left, right, height in config.STAGES[self.stage]['arena_platforms']:
            self.add_platform(self.end_x + left, self.end_x + right, height)
        wall_x = self.end_x + config.ARENA_WALL_OFFSET
        has_next = self.stage + 1 < len(config.STAGES)
        spawn_boss = config.STAGES[self.stage]['spawn_boss'] or self.dev_goal in ('boss', 'boss_end', 'gate')
        # 마지막 보스를 쓰러뜨리면 바로 클리어이므로 뒤를 막는 장벽이 없다. 보스가 없으면 장벽 없이 그대로 달려 지나간다.
        wall = self.add_wall(wall_x) if has_next and spawn_boss else None
        if spawn_boss:
            boss = BOSSES[self.stage](wall_x - config.BOSS_WALL_GAP, config.GROUND_TOP, self.player, wall)
            if self.dev_goal == 'boss_end':
                boss.hp = config.BOSS_DEV_END_HP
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
        return min(1, self.run_time / config.STAGE_RUN_TIME)

    def pick_pattern(self):
        tiers = next(tiers for start, tiers in reversed(config.STAGES[self.stage]['pattern_tiers']) if self.progress() >= start)
        patterns = [pattern for tier in tiers for pattern in config.PATTERNS[tier]]
        choices = [pattern for pattern in patterns if pattern != self.last_chunk]
        return random.choice(choices or patterns)

    def spawn_flat(self, length):
        self.add_ground(self.end_x, self.end_x + length)
        self.end_x += length

    def spawn_run_chunk(self):
        if self.ambush == 'active':
            if not self.player.ambush:
                self.ambush = 'done'
            else:
                self.spawn_flat(config.SCREEN_W)
                return
        if self.midboss == 'active':
            # 날아다니는 동안에는 평지만 잇고, 비행이 끝난 뒤에도 내려앉을 평지를 한 번 더 깐다.
            if not self.player.midboss:
                self.midboss = 'done'
            self.spawn_flat(config.SCREEN_W)
        elif self.ambush == 'ahead' and self.stage == config.AMBUSH_STAGE and self.progress() >= config.AMBUSH_PROGRESS:
            self.ambush = 'active'
            # 번개 섬광이 검사와 이펙트까지 덮도록 경고 층에 둔다.
            game_world.add_object(SwordsmanAmbush(self.end_x, self.player), game_world.LAYER_WARNING)
            # 매복은 카메라가 이 평지의 시작에 닿으면 시작한다. 전투 뒤 다시 달릴 평지까지 화면 두 개 길이로 깐다.
            self.spawn_flat(2 * config.SCREEN_W)
        elif self.midboss == 'ahead' and self.stage == config.MIDBOSS_STAGE and self.progress() >= config.MIDBOSS_PROGRESS:
            self.midboss = 'active'
            witch = BroomWitch(self.end_x, self.player)
            if self.dev_goal == 'midboss_end':
                witch.remain = config.MIDBOSS_DEV_END_TIME
            game_world.add_object(witch, game_world.LAYER_MONSTER)
            # 마녀는 카메라가 이 평지의 시작에 닿으면 나타난다. 그때까지 다음 청크가 붙지 않도록 화면 두 개 길이로 깐다.
            self.spawn_flat(2 * config.SCREEN_W)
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

    def update(self, camera, dt):
        # 아레나를 붙인 뒤 다음 스테이지의 관문을 지나기 전까지는 달린 시간을 세지 않는다.
        # 개발자 테스트에서 시작 원석에 멈춰 있는 동안과 중간 보스전 동안도 세지 않는다.
        if not self.player.boss and not self.player.midboss and not self.player.ambush and not self.player.altar and self.player.stage == self.stage:
            if config.STAGES[self.stage]['manual_move']:
                self.run_time += max(0, camera.base_x - self.last_camera_x) / self.player.run_speed()
            else:
                self.run_time += dt
        self.last_camera_x = camera.base_x
        if self.end_x <= camera.x + config.SCREEN_W:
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
