import config
import game_world
import sound
from memories import AutumnLanterns, SpringDuel, SummerFireflies, WinterSpirits, draw_sheet
from sprite import Effect, get_image, load_fx_sheet
from ui import draw_overlay, draw_text

# tools/make_season_fx_art.py가 만든 계절 색 포털(rift-portal-{계절}-{크기%}) 중 커지는 동안 쓰는 크기와 터진 뒤 가라앉는 크기.
# 결계 미궁의 청록 포털(guide)과 스테이지 3 입구의 붉은 포털(blood)은 tools/make_maze_fx_art.py가 같은 크기로 만든다.
GROW_SIZES = (10, 15, 20, 25, 30, 35, 40, 45)
BURST_SIZES = (115, 110, 105, 100)
# 100% 포털 소용돌이의 가운데가 바닥에서 떠 있는 높이(px). 마녀가 이곳으로 날아 들어간다.
PORTAL_CENTER_Y = 96
# 계절 이름(포털과 균열, 차원 절단의 색), 계절 배경 그림, 그 위에 겹치는 날씨 효과(tools/render_dimension_fx.mjs), 그 차원의 기믹(memories.py).
# 마녀가 도망칠 때마다 이 순서로 나온다. 봄은 벚꽃 분홍, 여름은 반딧불 연두, 가을은 단풍 주황, 겨울은 얼음 파랑이다.
SEASONS = (('spring', 'assets/bg/bg_spring_blossom.png', 'dimension-spring', SpringDuel),
           ('summer', 'assets/bg/bg_summer_firefly.png', 'dimension-summer', SummerFireflies),
           ('autumn', 'assets/bg/bg_autumn_leaves.png', 'dimension-autumn', AutumnLanterns),
           ('winter', 'assets/bg/bg_winter_snow.png', 'dimension-winter', WinterSpirits))
# 계절 그림의 걷는 자리가 지면 높이보다 낮게 그려진 그림은 이만큼 올려 그린다. 봄은 꽃잎 융단과 풀이 만나는 줄에 발이 닿게 한다.
BACKGROUND_RAISE = {'assets/bg/bg_spring_blossom.png': 18}
# 계절마다 색이 다른 차원 절단 전환과 균열(tools/make_season_fx_art.py). 뒤에 계절 이름이 붙는다.
TEAR_FX = 'dimension-tear-'
SEAM_FX = 'dimension-seam-'
PROMPT_SIZE = 26
PROMPT_Y = 596
PORTAL_PROMPT_SIZE = 24
# 포털 바닥에서 F 안내 글자까지의 높이(px). 소용돌이 위에 뜬다.
PORTAL_PROMPT_Y = 230
PROMPT_COLOR = (255, 225, 140)


class RiftPortal:
    """마녀가 도망칠 때 바닥에 여는 포털. 작게 나타나 grow_time 동안 커지다가 터지며 열린다. 들어갈 차원의 계절 색이다.
    결계 미궁의 길 안내 포털과 스테이지 3 입구의 붉은 포털도 이것을 더 천천히 키워 쓴다. y는 포털이 선 바닥 높이다."""

    def __init__(self, x, camera, season, y=config.GROUND_TOP, grow_time=config.RIFT_PORTAL_GROW_TIME, scale=config.SPRITE_SCALE):
        self.x = x
        self.y = y
        self.camera = camera
        self.season = season
        self.grow_time = grow_time
        self.scale = scale
        self.sizes = {size: Effect(f'rift-portal-{season}-{size}', x, self.y, scale=scale) for size in GROW_SIZES + BURST_SIZES}
        self.age = 0

    def update(self, dt):
        before, self.age = self.age, self.age + dt
        # 마녀가 도망칠 때 여는 포털은 이 소리보다 빨리 터지므로 boss.py가 다른 소리를 낸다.
        if before < self.grow_time - config.PORTAL_OPEN_SOUND_LEAD <= self.age:
            sound.play_at('portal_open', self.x, self.camera)
        if before < self.grow_time <= self.age:
            game_world.add_object(Effect(f'rift-portal-burst-{self.season}', self.x, self.y, scale=self.scale), game_world.LAYER_EFFECT)
            self.camera.shake(*config.RIFT_PORTAL_BURST_SHAKE)

    def size(self):
        if self.age < self.grow_time:
            return GROW_SIZES[int(self.age / self.grow_time * len(GROW_SIZES))]
        k = min(1, (self.age - self.grow_time) / config.RIFT_PORTAL_SETTLE_TIME)
        return BURST_SIZES[min(len(BURST_SIZES) - 1, int(k * len(BURST_SIZES)))]

    def ready(self):
        return self.age >= self.grow_time + config.RIFT_PORTAL_SETTLE_TIME

    def center_y(self):
        return self.y + PORTAL_CENTER_Y

    def in_reach(self, player):
        # 포털 위 떠다니는 돌에 서 있어도 발이 소용돌이 꼭대기보다 낮으면 들어갈 수 있다.
        return abs(player.x - self.x) <= config.RIFT_PORTAL_REACH and player.y < self.y + 2 * PORTAL_CENTER_Y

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
    """차원 공간 한 화면을 덮는 계절 배경과 그 위에 겹치는 날씨 효과. 날씨 효과의 바닥(쌓인 꽃잎, 풀, 낙엽, 눈)이 지면 높이에 오도록 올려 그린다."""

    def __init__(self, background, weather):
        self.background = background
        self.weather = weather
        self.time = 0

    def update(self, dt):
        self.time += dt

    def draw(self, camera):
        background = get_image(self.background)
        background.draw_to_origin(0, 0, config.SCREEN_W, config.SCREEN_H)
        raise_y = BACKGROUND_RAISE.get(self.background, 0)
        if raise_y:
            # 올려 그리면 드러나는 맨 아래 띠는 먼저 그린 같은 그림의 흙이 채운다.
            background.draw_to_origin(0, raise_y, config.SCREEN_W, config.SCREEN_H)
        image, data = load_fx_sheet(self.weather)
        frames = data['frames']
        r = frames[int(self.time * data['meta']['pixelfx']['fps']) % len(frames)]['frame']
        bottom = image.h - r['y'] - r['h']
        shift = config.DIMENSION_FLOOR_SHIFT
        image.clip_draw_to_origin(r['x'], bottom, r['w'], r['h'], 0, shift, config.SCREEN_W, config.SCREEN_H)


class Seam:
    """차원의 기믹을 풀면 가운데에 열리는 균열. 베면 차원이 찢어진다."""

    def __init__(self, nightmare, x):
        self.nightmare = nightmare
        self.x = x
        self.y = config.GROUND_TOP + config.DIMENSION_SEAM_Y
        self.time = 0

    def update(self, dt):
        self.time += dt

    def draw(self, camera):
        draw_sheet(SEAM_FX + self.nightmare.season[0], self.time, self.x - camera.x, self.y - camera.y)

    def get_bb(self):
        half = config.DIMENSION_SEAM_W / 2
        return self.x - half, self.y, self.x + half, self.y + config.DIMENSION_SEAM_H

    def handle_collision(self, group, other):
        if group == 'sword:monster' and self.nightmare.state == 'inside':
            player = self.nightmare.player
            player.freeze(config.PERFECT_HIT_STOP)
            game_world.add_object(Effect('crit-hit', self.x, self.y + config.DIMENSION_SEAM_H / 2 - config.PLAYER_H / 2,
                                         flip=player.facing < 0), game_world.LAYER_EFFECT)
            self.nightmare.tear()


class Nightmare:
    """마녀가 포털로 도망친 뒤의 흐름. 플레이어가 포털 앞에서 F를 누르면 화면이 어두워지며 추억의 차원으로 옮겨 가고,
    그 차원의 기믹을 풀어 열린 균열을 베면 차원이 찢어져 아레나의 포털 자리로 돌아오고 마녀가 다시 나타난다."""

    def __init__(self, witch, portal_x, season):
        self.witch = witch
        self.player = witch.player
        self.portal = RiftPortal(portal_x, self.player.camera, season[0])
        game_world.add_object(self.portal, game_world.LAYER_BACKGROUND)
        self.season = season
        self.x = config.DIMENSION_X
        self.scenery = None
        self.floor = None
        self.memory = None
        self.seam = None
        self.seam_timer = config.DIMENSION_SEAM_DELAY
        self.arena_camera_x = None
        # 'open' 포털이 열리고 마녀가 들어가는 중, 'wait' 플레이어를 기다림, 'enter' 화면이 어두워짐, 'inside' 차원 안, 'tear' 차원을 찢는 중
        self.state = 'open'
        self.fade = 0
        self.tear_time = 0
        self.returned = False

    def update(self, dt):
        if self.state == 'open' and self.witch.hidden:
            self.state = 'wait'
        elif self.state == 'enter':
            self.fade = min(1, self.fade + dt / config.DIMENSION_FADE_TIME)
            if self.fade >= 1:
                self.go_inside()
        elif self.state == 'inside':
            self.fade = max(0, self.fade - dt / config.DIMENSION_FADE_TIME)
            # 숨은 마녀의 자리를 가장 가까운 악당에 맞춰, 플레이어가 멈추면 그쪽을 보고 베게 한다.
            self.witch.x = self.memory.focus_x()
            if self.memory.done and self.seam is None:
                self.seam_timer -= dt
                if self.seam_timer <= 0:
                    self.open_seam()
        elif self.state == 'tear':
            self.update_tear(dt)

    def go_inside(self):
        player = self.player
        camera = player.camera
        self.arena_camera_x = camera.base_x
        _, background, weather, memory = self.season
        self.scenery = DimensionScenery(background, weather)
        game_world.add_object(self.scenery, game_world.LAYER_BACKGROUND)
        # 여름 연못의 어둠처럼 배경 위, 플레이어 아래에 그리는 것이 있어 배경 다음에 넣는다.
        self.memory = memory(self)
        game_world.add_object(self.memory, game_world.LAYER_BACKGROUND)
        self.floor = DimensionFloor(self.x, self.x + config.SCREEN_W)
        game_world.add_object(self.floor, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, self.floor)
        camera.base_x = self.x
        camera.x = self.x + camera.offset_x
        player.x = self.x + self.memory.SPAWN_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        self.state = 'inside'

    def open_seam(self):
        x = self.x + config.SCREEN_W / 2
        self.seam = Seam(self, x)
        game_world.add_object(self.seam, game_world.LAYER_BACKGROUND)
        game_world.add_collision_pair('sword:monster', None, self.seam)
        game_world.add_object(Effect('back-portal-burst', x, self.seam.y), game_world.LAYER_EFFECT)
        self.player.camera.shake(*config.RIFT_PORTAL_BURST_SHAKE)
        sound.play_at('tear', x, self.player.camera)

    def can_enter(self):
        return self.state == 'wait' and self.portal.in_reach(self.player)

    def enter(self):
        self.state = 'enter'
        sound.play('portal_enter')

    def inside(self):
        return self.state == 'inside' or (self.state == 'tear' and not self.returned)

    def arena_right(self):
        return self.x + config.SCREEN_W

    def tear(self):
        self.state = 'tear'
        sound.play('cut_boom')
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
        _, data = load_fx_sheet(TEAR_FX + self.season[0])
        if frame >= len(data['frames']):
            self.witch.end_nightmare()
            game_world.remove_object(self)

    def tear_frame(self):
        _, data = load_fx_sheet(TEAR_FX + self.season[0])
        return int(self.tear_time * data['meta']['pixelfx']['fps'])

    def go_back(self):
        self.returned = True
        player = self.player
        camera = player.camera
        self.memory.clear()
        for obj in (self.scenery, self.memory, self.seam, self.floor, self.portal):
            game_world.remove_object(obj)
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
            image, data = load_fx_sheet(TEAR_FX + self.season[0])
            frames = data['frames']
            r = frames[min(self.tear_frame(), len(frames) - 1)]['frame']
            image.clip_draw_to_origin(r['x'], image.h - r['y'] - r['h'], r['w'], r['h'], 0, 0, config.SCREEN_W, config.SCREEN_H)
            return
        if self.state == 'inside':
            self.memory.draw_ui()
            if self.seam:
                draw_text(PROMPT_SIZE, config.SCREEN_W / 2, PROMPT_Y, '균열을 베어 차원을 찢어라', PROMPT_COLOR, align=0.5)
        elif self.state == 'wait':
            portal = self.portal
            if self.can_enter():
                draw_text(PORTAL_PROMPT_SIZE, portal.x - camera.x, portal.y + PORTAL_PROMPT_Y - camera.y, 'F 입장', PROMPT_COLOR, align=0.5)
            else:
                draw_text(PORTAL_PROMPT_SIZE, config.SCREEN_W / 2, PROMPT_Y, '포털 앞에서 F를 눌러 마녀를 쫓아라', PROMPT_COLOR, align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)

    def handle_collision(self, group, other):
        pass
