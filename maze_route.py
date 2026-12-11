"""스테이지 2 결계 미궁. 산정에서 결계 아래로 떨어진 검사가 신사 회랑에서 깨어나 균열의 방으로 가는 길을 찾는다.

구역(config.MAZE_AREAS)은 화면 한 칸씩 이어 붙인 그림(tools/make_maze_map_art.py)이고, 문과 계단(config.MAZE_LINKS)으로 오간다.
신사 회랑의 첫 번째 문(창고)과 두 계단(지하 묘실, 해골 납골당), 깊은 회랑의 내려가는 계단(지하 묘실)은 막다른 방이다.
창고에는 보물상자(pickups/chest-open)가 있고, 지하 묘실과 해골 납골당에서는 바닥에서 해골(monster.Skeleton)이 솟는다.
봉인의 방으로 가는 깊은 회랑에서도 해골이 솟아 길을 막는다. 해골이 다 쓰러질 때까지 그 구역의 문과 계단은 봉인된다.
신사 회랑을 조금 걸으면 길 안내 정령(critters/wisp)이 나타나, 플레이어가 다가올 때마다 맞는 문으로 날아가 봉인의 방 제단까지 이끈다.
정령이 제단 위에서 소멸하면 그 자리에 청록 포털이 작게 나타나 커지고, 그 포털로 균열의 방에 간다(sanctuary_route.SanctuaryRoute).
"""
import config
import dialogues
import game_world
import sound
from dimension import RiftPortal
from monster import Skeleton
from sprite import Effect, get_image
from ui import draw_overlay, draw_text

PROMPT_SIZE = 22
PROMPT_COLOR = (236, 214, 255)
# 밝은 종이문 위에서도 읽히도록 글자 아래에 어두운 그림자를 깐다.
PROMPT_SHADOW = (13, 10, 18)
HINT_SIZE = 22
HINT_COLOR = (210, 205, 225)
PASSAGE_LABELS = {'down': 'F 내려가기', 'up': 'F 올라가기'}
SEALED_LABEL = '해골을 모두 쓰러뜨려야 열린다'
SEALED_COLOR = (255, 150, 140)
CHEST_APPEAR_FX_SPEED = 1.5


def draw_prompt(x, y, text, color=PROMPT_COLOR):
    draw_text(PROMPT_SIZE, x + 2, y - 2, text, PROMPT_SHADOW, align=0.5)
    draw_text(PROMPT_SIZE, x, y, text, color, align=0.5)


class Area:
    """화면 한 칸(640x360 그림을 2배)씩 이어 붙인 구역. 그림 이름 끝이 '~'면 좌우로 뒤집어 그린다."""

    def __init__(self, name, title, left, tiles):
        self.name = name
        self.title = title
        self.left = left
        self.tiles = [(get_image(f'assets/bg/{tile.rstrip("~")}.png'), tile.endswith('~')) for tile in tiles]
        self.right = left + len(tiles) * config.SCREEN_W

    def contains(self, x):
        return self.left <= x < self.right

    def draw(self, camera):
        w, h = config.SCREEN_W, config.SCREEN_H
        for i, (image, flip) in enumerate(self.tiles):
            left = self.left + i * w
            if left >= camera.x + w or left + w <= camera.x:
                continue
            if flip:
                image.composite_draw(0, 'h', left + w / 2 - camera.x, h / 2 - camera.y, w, h)
            else:
                image.draw_to_origin(left - camera.x, -camera.y, w, h)


class Passage:
    """구역 사이를 잇는 문이나 계단의 한쪽 끝. other가 반대쪽 끝이다. deeper면 미궁 안쪽으로 들어가는 쪽이다."""

    def __init__(self, area, x, kind, deeper):
        self.area = area
        self.x = x
        self.kind = kind
        self.other = None
        self.label = PASSAGE_LABELS.get(kind, 'F 들어가기' if deeper else 'F 나가기')


class Chest:
    """막다른 방의 보물상자. F로 열면 뚜껑이 튀어 열리며 골드가 쏟아지고, 다 모이면 사라진다."""

    def __init__(self, area, x, player):
        self.area = area
        self.x = x
        self.player = player
        self.effect = Effect('maze-chest', x, config.GROUND_TOP, scale=config.MAZE_FX_SCALE)
        self.length = sum(frame['duration'] for frame in self.effect.frames) / 1000
        self.state = 'closed'
        self.time = 0

    def in_reach(self):
        return self.state == 'closed' and abs(self.player.x - self.x) <= config.MAZE_CHEST_REACH

    def open(self):
        self.state = 'open'
        sound.play_at('chest_open', self.x, self.player.camera)

    def update(self, dt):
        if self.state != 'open':
            return
        before, self.time = self.time, self.time + dt
        self.effect.update(dt)
        if before < config.MAZE_CHEST_COIN_AT <= self.time:
            gold = config.MAZE_CHEST_GOLD * config.STAGES[self.player.stage]['gold_rate']
            self.player.gain_gold(gold, self.x, config.GROUND_TOP + config.PLAYER_H / 2)
        if self.time >= self.length:
            self.state = 'gone'

    def draw(self, camera):
        if self.state != 'gone':
            self.effect.draw(camera)


class SkeletonRoom:
    """들어와 trigger_x를 지나면 바닥에서 해골이 차례로 솟는 구역. 해골이 다 쓰러질 때까지 구역의 문과 계단이 봉인되고,
    chest_x가 있으면 다 쓰러뜨린 자리에 보물상자가 나타난다. x는 구역 왼쪽 끝에서 잰다."""

    def __init__(self, maze, area, trigger_x, skeletons, chest_x):
        self.maze = maze
        self.area = area
        self.trigger_x = area.left + trigger_x
        # 아직 솟지 않은 해골의 (x, 솟는 시각). 트리거를 지난 뒤 흐른 시간(rise_time)으로 센다.
        self.waiting = [(area.left + x, at) for x, at in skeletons]
        self.skeletons = []
        self.chest_x = None if chest_x is None else area.left + chest_x
        self.rise_time = None

    def sealed(self):
        return self.rise_time is not None and (self.waiting or any(not skeleton.dead for skeleton in self.skeletons))

    def update(self, dt):
        player = self.maze.player
        if self.rise_time is None:
            if self.area.contains(player.x) and player.x >= self.trigger_x:
                self.rise_time = 0
                # 봉인의 방으로 가는 길목을 막는 해골은 막다른 방과 다른 독백을 띄운다.
                player.line = dialogues.MAZE_AMBUSH_LINE if self.area.name == 'passage' else dialogues.MAZE_SKELETON_LINE
            return
        self.rise_time += dt
        for x, at in [entry for entry in self.waiting if entry[1] <= self.rise_time]:
            self.waiting.remove((x, at))
            skeleton = Skeleton(x, config.GROUND_TOP, player, (self.area.left, self.area.right))
            self.skeletons.append(skeleton)
            sound.play_at('skeleton_rise', x, player.camera)
            game_world.add_object(skeleton, game_world.LAYER_MONSTER)
        if self.chest_x is not None and not self.sealed():
            self.maze.chests.append(Chest(self.area, self.chest_x, player))
            game_world.add_object(Effect('blink-in', self.chest_x, config.GROUND_TOP, speed=CHEST_APPEAR_FX_SPEED), game_world.LAYER_EFFECT)
            sound.play_at('blink', self.chest_x, player.camera)
            # 상자는 한 번만 나타난다.
            self.chest_x = None


class GuideSpirit:
    """길 안내 정령. 'hidden' -> 'appear'(나타남) -> 'wait'(플레이어를 기다림) -> 'move'(다음 자리로 날아감)
    -> 'enter'(문으로 사라짐, 문 건너편에 다시 나타남) ... -> 'final'(제단 위에서 기다림) -> 'gone'(소멸) 순서다."""

    def __init__(self, maze):
        self.maze = maze
        self.state = 'hidden'
        self.area = None
        self.x = 0
        self.alpha = 0
        self.stop = 0
        self.effect = Effect('maze-wisp', 0, config.GROUND_TOP, scale=config.MAZE_FX_SCALE, loop=True)

    def appear(self, area, x):
        self.area = area
        self.x = x
        self.alpha = 0
        self.state = 'appear'
        sound.play_at('spirit_chime', x, self.maze.player.camera)

    def target_x(self):
        name, x = config.SPIRIT_ROUTE[self.stop]
        return self.maze.areas[name].left + x

    def player_near(self, distance):
        player = self.maze.player
        return self.area.contains(player.x) and abs(player.x - self.x) <= distance

    def update(self, dt):
        if self.state in ('hidden', 'gone'):
            return
        self.effect.update(dt)
        if self.state == 'appear':
            self.alpha = min(1, self.alpha + dt / config.SPIRIT_FADE_TIME)
            if self.alpha >= 1:
                self.state = 'wait'
        elif self.state == 'wait':
            if self.player_near(config.SPIRIT_LEAD_DIST):
                self.state = 'move'
        elif self.state == 'move':
            gap = self.target_x() - self.x
            step = config.SPIRIT_SPEED * dt
            self.effect.flip = gap < 0
            if abs(gap) > step:
                self.x += step if gap > 0 else -step
            elif self.stop == len(config.SPIRIT_ROUTE) - 1:
                self.x = self.target_x()
                self.state = 'final'
            else:
                self.x = self.target_x()
                self.state = 'enter'
        elif self.state == 'enter':
            self.alpha = max(0, self.alpha - dt / config.SPIRIT_FADE_TIME)
            if self.alpha <= 0:
                other = self.maze.passage_at(self.area, self.x).other
                self.stop += 1
                ahead = 1 if self.target_x() > other.x else -1
                self.appear(other.area, other.x + ahead * config.SPIRIT_DOOR_AHEAD)
        elif self.state == 'final':
            if self.player_near(config.SPIRIT_VANISH_DIST):
                self.state = 'gone'
                y = config.GROUND_TOP + config.SPIRIT_BODY_Y * config.MAZE_FX_SCALE
                game_world.add_object(Effect('rift-portal-burst-guide', self.x, y, scale=config.SPIRIT_VANISH_SCALE), game_world.LAYER_EFFECT)
                self.maze.open_portal(self.x)

    def draw(self, camera):
        if self.state in ('hidden', 'gone'):
            return
        self.effect.x = self.x
        self.effect.image.opacify(self.alpha)
        self.effect.draw(camera)
        self.effect.image.opacify(1)


class Maze:
    """결계 미궁의 구역, 문과 계단, 막다른 방, 길 안내 정령과 포털. left부터 구역을 MAZE_AREA_GAP씩 띄워 늘어놓는다.
    state는 'explore'(걷는 중), 'out'(문을 지나며 어두워짐), 'in'(건너편에서 밝아짐)이다."""

    def __init__(self, left, player):
        self.player = player
        self.areas = {}
        x = left
        for name, title, tiles in config.MAZE_AREAS:
            area = Area(name, title, x, tiles)
            self.areas[name] = area
            x = area.right + config.MAZE_AREA_GAP
        self.right = x - config.MAZE_AREA_GAP
        self.passages = []
        for name_a, x_a, kind_a, name_b, x_b, kind_b in config.MAZE_LINKS:
            a, b = self.areas[name_a], self.areas[name_b]
            near = Passage(a, a.left + x_a, kind_a, True)
            far = Passage(b, b.left + x_b, kind_b, False)
            near.other, far.other = far, near
            self.passages += [near, far]
        self.chests = [Chest(self.areas[name], self.areas[name].left + x, player) for name, x in config.MAZE_CHESTS]
        self.rooms = [SkeletonRoom(self, self.areas[name], trigger_x, skeletons, chest_x)
                      for name, trigger_x, skeletons, chest_x in config.MAZE_SKELETON_ROOMS]
        self.spirit = GuideSpirit(self)
        self.portal = None
        self.area = self.areas['upper']
        self.state = 'explore'
        self.fade = 0
        self.going = None
        # 아직 문이나 계단을 한 번도 지나지 않았으면 조작 안내를 띄운다.
        self.used_passage = False

    def wake_x(self):
        return self.areas['upper'].left + config.MAZE_WAKE_X

    def sanctum(self):
        return self.areas['sanctum']

    def passage_at(self, area, x):
        return min((p for p in self.passages if p.area is area), key=lambda p: abs(p.x - x))

    def passage_in_reach(self):
        if self.state != 'explore':
            return None
        player = self.player
        for passage in self.passages:
            if passage.area is self.area and abs(player.x - passage.x) <= config.MAZE_DOOR_REACH:
                return passage
        return None

    def sealed(self):
        """지금 구역에서 솟은 해골이 남아 문과 계단이 봉인되었는지."""
        return any(room.area is self.area and room.sealed() for room in self.rooms)

    def chest_in_reach(self):
        for chest in self.chests:
            if chest.area is self.area and chest.in_reach():
                return chest
        return None

    def portal_in_reach(self):
        return (self.state == 'explore' and self.portal is not None and self.portal.ready()
                and abs(self.player.x - self.portal.x) <= config.RIFT_PORTAL_REACH)

    def holds_player(self):
        return self.state != 'explore'

    def camera_limit(self):
        return self.area.right - config.SCREEN_W

    def can_interact(self):
        passage = self.passage_in_reach() is not None and not self.sealed()
        return self.state == 'explore' and (passage or self.chest_in_reach() is not None)

    def interact(self):
        chest = self.chest_in_reach()
        if chest:
            chest.open()
            return
        self.going = self.passage_in_reach()
        self.used_passage = True
        self.state = 'out'

    def open_portal(self, x):
        self.portal = RiftPortal(x, self.player.camera, 'guide', config.GROUND_TOP + config.MAZE_PORTAL_Y, config.GROWING_PORTAL_TIME)

    def place_player(self, area, x):
        """플레이어를 area의 x에 세우고 카메라를 그 구역 안에 맞춘다. 구역 안쪽을 바라본다."""
        player, camera = self.player, self.player.camera
        self.area = area
        player.x = x
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.facing = 1 if x < (area.left + area.right) / 2 else -1
        camera.base_x = max(area.left, min(x - config.SCREEN_W / 2, area.right - config.SCREEN_W))
        camera.x = camera.base_x + camera.offset_x

    def update(self, dt):
        player = self.player
        if self.state == 'out':
            self.fade = min(1, self.fade + dt / config.MAZE_FADE_TIME)
            if self.fade >= 1:
                other = self.going.other
                self.place_player(other.area, other.x)
                self.state = 'in'
        elif self.state == 'in':
            self.fade = max(0, self.fade - dt / config.MAZE_FADE_TIME)
            if self.fade <= 0:
                self.state = 'explore'
        upper = self.areas['upper']
        if self.spirit.state == 'hidden' and upper.contains(player.x) and player.x >= upper.left + config.SPIRIT_TRIGGER_X:
            self.spirit.appear(upper, upper.left + config.SPIRIT_APPEAR_X)
            player.line = dialogues.MAZE_SPIRIT_LINE
        self.spirit.update(dt)
        for room in self.rooms:
            room.update(dt)
        for chest in self.chests:
            chest.update(dt)
        if self.portal:
            self.portal.update(dt)

    def draw_scenery(self, camera):
        self.area.draw(camera)
        for chest in self.chests:
            if chest.area is self.area:
                chest.draw(camera)
        if self.portal and self.sanctum() is self.area:
            self.portal.draw(camera)
        if self.spirit.area is self.area:
            self.spirit.draw(camera)

    def draw(self, camera):
        prompt_y = config.GROUND_TOP + config.SANCTUARY_PROMPT_Y - camera.y
        passage = self.passage_in_reach()
        chest = self.chest_in_reach()
        if passage and not self.player.window:
            if self.sealed():
                draw_prompt(passage.x - camera.x, prompt_y, SEALED_LABEL, SEALED_COLOR)
            else:
                draw_prompt(passage.x - camera.x, prompt_y, passage.label)
        elif chest and not self.player.window:
            draw_prompt(chest.x - camera.x, prompt_y, 'F 열기')
        elif self.portal_in_reach():
            draw_prompt(self.portal.x - camera.x, prompt_y, 'F 입장')
        if not self.used_passage and self.state == 'explore' and self.player.state is not self.player.wakeup_state:
            draw_text(HINT_SIZE, config.SCREEN_W / 2, config.GROUND_TOP / 2, 'A D 이동   F 문 · 계단', HINT_COLOR, align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)
