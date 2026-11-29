"""스테이지 2 보스 앞뒤 구간. 사용자가 준 그림 네 장(tools/map_src/stage2/sanctuary)을 640x360으로 줄여 2배로 그린다.

맵 1 — 신사 입구(witch_sanctuary_approach.png): 달리기 끝에 닿는 무너진 신사 문. 보랏빛 불꽃이 일렁이는 문에서 F로 들어간다.
맵 2 — 신사 회랑(witch_sanctuary_corridor.png): 두 칸 이어지는 회랑. 진화의 허수아비를 지나 걸어 들어간다.
맵 3 — 균열의 방(witch_sanctuary_boss.png): 둥근 달문 앞에서 균열의 마녀와 결투한다. 카메라가 멈춘다.
맵 4 — 무너진 회랑(witch_sanctuary_exit.png): 마녀를 쓰러뜨리고 빛을 얻은 뒤 오른쪽으로 걸어가, 무너진 벽 옆 돌문에서 F로 스테이지 3에 간다.
바닥 그림은 배경에 그려져 있어 보이지 않는 바닥 판정을 깐다. 모든 그림의 바닥선(위에서 300줄)이 GROUND_TOP과 맞는다.
"""
import math

import config
import game_world
from dimension import DimensionFloor
from sprite import Effect, get_image
from ui import draw_overlay, draw_text

APPROACH_IMAGE = 'assets/bg/witch_sanctuary_approach.png'
CORRIDOR_IMAGE = 'assets/bg/witch_sanctuary_corridor.png'
HALL_IMAGE = 'assets/bg/witch_sanctuary_boss.png'
EXIT_IMAGE = 'assets/bg/witch_sanctuary_exit.png'
HINT_SIZE = 24
PROMPT_COLOR = (236, 214, 255)
# 신사 입구 그림의 왼쪽 끝을 이 폭(px)에 걸쳐 투명하게 그려, 달려오는 길의 배경에서 스며들 듯 나타나게 한다.
EDGE_FADE_W = 240
EDGE_FADE_STEPS = 12


class SanctuaryRoute:
    """스테이지 2 보스 루트. 상태는 'approach'(입구로 달려옴) -> 'gate'(입구 앞, A D로 걷고 F로 입장) -> 'enter'(어두워짐)
    -> 'corridor'(회랑, 허수아비를 지나 걷는다) -> 'hall'(균열의 방, 카메라가 멈추고 보스전) -> 'aftermath'(마녀를 쓰러뜨리고 빛과 스킬 창을 기다림)
    -> 'exit'(무너진 회랑으로 걸어감) -> 'leave'(돌문으로 들어가며 어두워짐) -> 'arrive'(스테이지 3에서 다시 밝아짐) 순서다."""

    def __init__(self, gate_x, player):
        w = config.SCREEN_W
        self.player = player
        self.gate_x = gate_x
        self.corridor_x = gate_x + w
        self.hall_x = self.corridor_x + w * config.SANCTUARY_CORRIDOR_TILES
        self.exit_x = self.hall_x + w
        self.exit_end = self.exit_x + w
        # 스테이지 3이 시작되는 곳. 구간을 깐 ChunkManager가 여기서부터 스테이지 3을 잇는다.
        self.next_x = self.exit_end + config.SANCTUARY_EXIT_GAP
        self.gate_door_x = gate_x + config.SANCTUARY_GATE_DOOR_X
        self.exit_door_x = self.exit_x + config.SANCTUARY_EXIT_DOOR_X
        self.altar_x = self.hall_x - config.SANCTUARY_ALTAR_GAP
        self.floor = DimensionFloor(gate_x, self.exit_end)
        game_world.add_object(self.floor, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, self.floor)
        scale = config.SPRITE_SCALE
        # 균열의 방 화로 위 여우불을 그림 위에서 일렁이게 한다.
        self.flames = [Effect('foxfire', self.hall_x + x * scale, config.GROUND_TOP + y * scale, scale=1.5, loop=True)
                       for x, y in config.SANCTUARY_HALL_FLAMES]
        for i, flame in enumerate(self.flames):
            flame.index = i * 23 % len(flame.frames)
        self.images = [(get_image(APPROACH_IMAGE), gate_x)]
        self.images += [(get_image(CORRIDOR_IMAGE), self.corridor_x + i * w) for i in range(config.SANCTUARY_CORRIDOR_TILES)]
        self.images += [(get_image(HALL_IMAGE), self.hall_x), (get_image(EXIT_IMAGE), self.exit_x)]
        # 보스전 동안 둘러싼 균열의 마녀. 구간을 깐 ChunkManager가 넣는다.
        self.boss = None
        # 회랑의 진화의 허수아비. 구간을 깐 ChunkManager가 넣는다.
        self.altar = None
        self.state = 'approach'
        self.time = 0
        self.fade = 0
        player.route = self

    def location_name(self):
        if self.state in ('approach', 'gate', 'enter'):
            return 'STAGE 2 · 균열의 신사 입구'
        if self.state == 'corridor':
            return 'STAGE 2 · 신사 회랑'
        if self.state in ('hall', 'aftermath'):
            return 'STAGE 2 · 균열의 방'
        return 'STAGE 2 · 무너진 회랑'

    def move_speed(self):
        return config.BOSS_FIGHT_MOVE_SPEED

    def manual(self):
        return self.state in ('gate', 'corridor', 'aftermath', 'exit')

    def holds_player(self):
        return self.state in ('enter', 'leave')

    def indoors(self):
        return self.corridor_x <= self.player.x < self.exit_end

    def camera_limit(self):
        if self.state in ('approach', 'gate', 'enter'):
            return self.gate_x
        if self.state in ('corridor', 'hall', 'aftermath'):
            return self.hall_x
        return self.exit_x

    def camera_floor(self):
        """뒤로 걸으면 카메라도 되돌아갈 수 있는 왼쪽 끝. 입구 밖에서는 None이다."""
        if self.state == 'corridor':
            return self.corridor_x
        if self.state in ('hall', 'aftermath', 'exit', 'leave'):
            return self.hall_x
        return None

    def right_limit(self):
        return self.camera_limit() + config.SCREEN_W - config.PLAYER_W / 2

    def gate_in_reach(self):
        return self.state == 'gate' and abs(self.player.x - self.gate_door_x) <= config.SANCTUARY_DOOR_REACH

    def exit_in_reach(self):
        return self.state == 'exit' and abs(self.player.x - self.exit_door_x) <= config.SANCTUARY_DOOR_REACH

    def can_interact(self):
        return self.gate_in_reach() or self.exit_in_reach()

    def interact(self):
        self.state = 'enter' if self.gate_in_reach() else 'leave'

    def open_exit(self):
        """마녀를 쓰러뜨리고 얻은 스킬 창을 닫으면 무너진 회랑으로 걸어갈 수 있다."""
        self.state = 'exit'

    def update(self, dt):
        self.time += dt
        for flame in self.flames:
            flame.update(dt)
        player = self.player
        camera = player.camera
        if self.state == 'approach':
            if camera.base_x >= self.gate_x:
                self.state = 'gate'
        elif self.state == 'enter':
            self.fade = min(1, self.fade + dt / config.CASTLE_FADE_TIME)
            if self.fade >= 1:
                self.enter_corridor(self.corridor_x)
        elif self.state == 'corridor':
            self.fade = max(0, self.fade - dt / config.CASTLE_FADE_TIME)
            if player.boss:
                # 일섬으로 카메라를 앞질러 보스전이 시작돼도 카메라는 균열의 방에 맞춘다.
                camera.base_x = self.hall_x
                camera.x = camera.base_x + camera.offset_x
                self.state = 'hall'
        elif self.state == 'hall':
            if self.boss.dead:
                self.state = 'aftermath'
        elif self.state == 'leave':
            self.fade = min(1, self.fade + dt / config.CASTLE_FADE_TIME)
            if self.fade >= 1:
                self.leave()
        elif self.state == 'arrive':
            self.fade = max(0, self.fade - dt / config.CASTLE_FADE_TIME)
            if self.fade <= 0:
                player.route = None
                game_world.remove_object(self.floor)
                game_world.remove_object(self)

    def enter_corridor(self, left):
        player, camera = self.player, self.player.camera
        camera.base_x = left
        camera.x = camera.base_x + camera.offset_x
        player.x = left + config.PLAYER_SCREEN_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        self.state = 'corridor'

    def skip_to_hall(self):
        """개발자 테스트에서 입구와 회랑을 건너뛰고 균열의 방 입구에서 시작한다. 회랑의 허수아비는 지난 것으로 친다."""
        self.altar.state = 'done'
        self.enter_corridor(self.hall_x)

    def leave(self):
        """스테이지 3이 시작되는 곳에 서서 다음 스테이지로 들어간다. 화면이 다시 밝아지는 동안 달리기 시작한다."""
        player, camera = self.player, self.player.camera
        camera.base_x = self.next_x
        camera.x = camera.base_x + camera.offset_x
        player.x = self.next_x + config.PLAYER_SCREEN_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.enter_stage(player.stage + 1)
        self.state = 'arrive'

    def draw_scenery(self, camera):
        w, h = config.SCREEN_W, config.SCREEN_H
        for image, left in self.images:
            if left >= camera.x + w or left + w <= camera.x:
                continue
            if left == self.gate_x:
                self.draw_faded_edge(image, left, camera)
            else:
                image.draw_to_origin(left - camera.x, -camera.y, w, h)
        for flame in self.flames:
            if -200 < flame.x - camera.x < w + 200:
                flame.draw(camera)

    def draw_faded_edge(self, image, left, camera):
        """왼쪽 끝 EDGE_FADE_W는 띠마다 불투명도를 올려 그리고 나머지는 그대로 그린다."""
        scale = config.SPRITE_SCALE
        step = EDGE_FADE_W // EDGE_FADE_STEPS
        for i in range(EDGE_FADE_STEPS):
            image.opacify((i + 1) / (EDGE_FADE_STEPS + 1))
            image.clip_draw_to_origin(i * step // scale, 0, step // scale, image.h, left + i * step - camera.x, -camera.y, step, config.SCREEN_H)
        image.opacify(1)
        rest = EDGE_FADE_W // scale
        image.clip_draw_to_origin(rest, 0, image.w - rest, image.h, left + EDGE_FADE_W - camera.x, -camera.y,
                                  config.SCREEN_W - EDGE_FADE_W, config.SCREEN_H)

    def draw(self, camera):
        bob = 4 * math.sin(self.time * 4)
        if self.state == 'gate':
            draw_text(HINT_SIZE, config.SCREEN_W / 2, config.GROUND_TOP / 2, 'A D 이동', align=0.5)
        if self.gate_in_reach():
            draw_text(HINT_SIZE, self.gate_door_x - camera.x, config.GROUND_TOP + config.SANCTUARY_PROMPT_Y + bob - camera.y,
                      'F 입장', PROMPT_COLOR, align=0.5)
        elif self.exit_in_reach():
            draw_text(HINT_SIZE, self.exit_door_x - camera.x, config.GROUND_TOP + config.SANCTUARY_PROMPT_Y + bob - camera.y,
                      'F 입장', PROMPT_COLOR, align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)
