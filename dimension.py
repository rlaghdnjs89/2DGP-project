from pico2d import draw_rectangle

import config
import game_world
from sprite import Effect, load_fx_sheet
from ui import draw_overlay, draw_text

# tools/make_castle_route_art.py가 만든 보라색 포털(back-portal-{크기%}) 중 커지는 동안 쓰는 크기와 터진 뒤 가라앉는 크기.
GROW_SIZES = (10, 15, 20, 25, 30, 35, 40, 45)
BURST_SIZES = (115, 110, 105, 100)
# 100% 포털 소용돌이의 가운데가 바닥에서 떠 있는 높이(px). 마녀가 이곳으로 날아 들어간다.
PORTAL_CENTER_Y = 96
# tools/render_dimension_fx.mjs가 만든 계절 배경. 마녀가 도망칠 때마다 이 순서로 나온다.
SEASONS = ('dimension-spring', 'dimension-summer', 'dimension-autumn', 'dimension-winter')
# 배경 그림 아래 지면 밑을 채우는 색. 각 배경의 맨 아래 줄 색이다. 그 줄을 늘려 그리면 꽃잎과 낙엽이 세로 줄무늬로 늘어난다.
FLOOR_COLORS = {'dimension-spring': (38, 24, 44), 'dimension-summer': (20, 27, 30),
                'dimension-autumn': (34, 24, 37), 'dimension-winter': (100, 119, 156)}
TEAR_FX = 'dimension-tear'
PROMPT_SIZE = 26
PROMPT_COLOR = (255, 225, 140)


class RiftPortal:
    """마녀가 도망칠 때 바닥에 여는 포털. 작게 나타나 커지다가 터지며 열린다."""

    def __init__(self, x, camera):
        self.x = x
        self.y = config.GROUND_TOP
        self.camera = camera
        self.sizes = {size: Effect(f'back-portal-{size}', x, self.y) for size in GROW_SIZES + BURST_SIZES}
        self.age = 0

    def update(self, dt):
        before, self.age = self.age, self.age + dt
        if before < config.RIFT_PORTAL_GROW_TIME <= self.age:
            game_world.add_object(Effect('back-portal-burst', self.x, self.y), game_world.LAYER_EFFECT)
            self.camera.shake(*config.RIFT_PORTAL_BURST_SHAKE)

    def size(self):
        if self.age < config.RIFT_PORTAL_GROW_TIME:
            return GROW_SIZES[int(self.age / config.RIFT_PORTAL_GROW_TIME * len(GROW_SIZES))]
        k = min(1, (self.age - config.RIFT_PORTAL_GROW_TIME) / config.RIFT_PORTAL_SETTLE_TIME)
        return BURST_SIZES[min(len(BURST_SIZES) - 1, int(k * len(BURST_SIZES)))]

    def ready(self):
        return self.age >= config.RIFT_PORTAL_GROW_TIME + config.RIFT_PORTAL_SETTLE_TIME

    def center_y(self):
        return self.y + PORTAL_CENTER_Y

    def touches(self, player):
        return abs(player.x - self.x) <= config.RIFT_PORTAL_ENTER_W and player.y <= self.y + PORTAL_CENTER_Y

    def draw(self, camera):
        portal = self.sizes[self.size()]
        # 크기가 바뀌어도 소용돌이가 끊기지 않게 모든 크기를 같은 시각의 프레임으로 맞춘다.
        portal.index = int(self.age * 1000 / portal.frames[0]['duration']) % len(portal.frames)
        portal.draw(camera)


class DimensionFloor:
    """차원 공간의 보이지 않는 바닥 판정. 바닥 그림은 계절 배경에 그려져 있다."""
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


class DimensionScenery:
    """차원 공간 한 화면을 덮는 계절 배경. 배경 그림의 바닥이 지면 높이에 오도록 올려 그리고, 그 아래는 바닥 색으로 채운다."""

    def __init__(self, season):
        self.season = season
        self.time = 0

    def update(self, dt):
        self.time += dt

    def draw(self, camera):
        image, data = load_fx_sheet(self.season)
        frames = data['frames']
        r = frames[int(self.time * data['meta']['pixelfx']['fps']) % len(frames)]['frame']
        bottom = image.h - r['y'] - r['h']
        shift = config.DIMENSION_FLOOR_SHIFT
        image.clip_draw_to_origin(r['x'], bottom, r['w'], r['h'], 0, shift, config.SCREEN_W, config.SCREEN_H)
        draw_rectangle(0, 0, config.SCREEN_W, shift, *FLOOR_COLORS[self.season], 255, True)


class Nightmare:
    """마녀가 포털로 도망친 뒤의 흐름. 플레이어가 포털에 닿으면 화면이 어두워지며 추억의 차원으로 옮겨 가고,
    차원을 찢으면 아레나의 포털 자리로 돌아오고 마녀가 다시 나타난다."""

    def __init__(self, witch, portal_x, season):
        self.witch = witch
        self.player = witch.player
        self.portal = RiftPortal(portal_x, self.player.camera)
        game_world.add_object(self.portal, game_world.LAYER_BACKGROUND)
        self.season = season
        self.x = config.DIMENSION_X
        self.scenery = None
        self.floor = None
        self.arena_camera_x = None
        # 'open' 포털이 열리고 마녀가 들어가는 중, 'wait' 플레이어를 기다림, 'enter' 화면이 어두워짐, 'inside' 차원 안, 'tear' 차원을 찢는 중
        self.state = 'open'
        self.fade = 0
        self.tear_time = 0
        self.returned = False

    def update(self, dt):
        if self.state == 'open' and self.witch.hidden:
            self.state = 'wait'
        elif self.state == 'wait' and self.portal.touches(self.player):
            self.state = 'enter'
        elif self.state == 'enter':
            self.fade = min(1, self.fade + dt / config.DIMENSION_FADE_TIME)
            if self.fade >= 1:
                self.go_inside()
        elif self.state == 'inside':
            self.fade = max(0, self.fade - dt / config.DIMENSION_FADE_TIME)
        elif self.state == 'tear':
            self.update_tear(dt)

    def go_inside(self):
        player = self.player
        camera = player.camera
        self.arena_camera_x = camera.base_x
        self.scenery = DimensionScenery(self.season)
        game_world.add_object(self.scenery, game_world.LAYER_BACKGROUND)
        self.floor = DimensionFloor(self.x, self.x + config.SCREEN_W)
        game_world.add_object(self.floor, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, self.floor)
        camera.base_x = self.x
        camera.x = self.x + camera.offset_x
        player.x = self.x + config.DIMENSION_SPAWN_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        # 마녀는 차원 안에 숨어 있다. 플레이어가 마녀 쪽을 보고 칼을 휘두르는 기준이 차원 안에 오게 한다.
        self.witch.x = self.x + config.SCREEN_W / 2
        self.state = 'inside'

    def inside(self):
        return self.state == 'inside' or (self.state == 'tear' and not self.returned)

    def arena_right(self):
        return self.x + config.SCREEN_W

    def can_tear(self):
        return self.state == 'inside' and self.fade == 0

    def tear(self):
        self.state = 'tear'
        self.tear_time = 0

    def update_tear(self, dt):
        before = self.tear_frame()
        self.tear_time += dt
        frame = self.tear_frame()
        if before < config.DIMENSION_TEAR_SPLIT_FRAME <= frame:
            self.player.camera.shake(*config.DIMENSION_TEAR_SHAKE)
        # 첫 칼날이 화면을 다 덮은 뒤에 아레나로 옮겨, 두 번째 칼날이 덮개를 가르면 아레나가 드러나게 한다.
        if not self.returned and frame >= config.DIMENSION_TEAR_SWAP_FRAME:
            self.go_back()
        _, data = load_fx_sheet(TEAR_FX)
        if frame >= len(data['frames']):
            self.witch.end_nightmare()
            game_world.remove_object(self)

    def tear_frame(self):
        _, data = load_fx_sheet(TEAR_FX)
        return int(self.tear_time * data['meta']['pixelfx']['fps'])

    def go_back(self):
        self.returned = True
        player = self.player
        camera = player.camera
        game_world.remove_object(self.scenery)
        game_world.remove_object(self.floor)
        game_world.remove_object(self.portal)
        camera.base_x = self.arena_camera_x
        camera.x = camera.base_x + camera.offset_x
        player.x = self.portal.x
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        self.witch.reappear()

    def holds_player(self):
        return self.state in ('enter', 'tear')

    def draw(self, camera):
        if self.state == 'tear':
            image, data = load_fx_sheet(TEAR_FX)
            frames = data['frames']
            r = frames[min(self.tear_frame(), len(frames) - 1)]['frame']
            image.clip_draw_to_origin(r['x'], image.h - r['y'] - r['h'], r['w'], r['h'], 0, 0, config.SCREEN_W, config.SCREEN_H)
            return
        if self.can_tear():
            # 추억의 악당을 처치하는 기믹이 정해지기 전까지는 F로 바로 차원을 찢는다.
            draw_text(PROMPT_SIZE, config.SCREEN_W / 2, config.GROUND_TOP / 2, 'F 차원 찢기', PROMPT_COLOR, align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)

    def handle_collision(self, group, other):
        pass
