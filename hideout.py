import math

import config
import game_world
import sound
from obstacle import ALTAR_FPS, ALTAR_FRAME_W, SPIRIT_COUNT, SPIRIT_ORBIT, SPIRIT_ORBIT_TIME, SPIRIT_ORBIT_Y
from sprite import Effect, Strip, get_image
from ui import draw_overlay, draw_text
from upgrade_window import UpgradeWindow

CAVE_IMAGE = 'assets/bg/hideout_cave.png'
SWORDS_IMAGE = 'assets/bg/hideout_cave_swords.png'
FRONT_IMAGE = 'assets/bg/hideout_front.png'
SCARECROW_IMAGE = 'assets/map/scarecrow.png'

HINT_SIZE = 24
SUB_HINT_SIZE = 20
PROMPT_Y_GAP = 24
PROMPT_COLOR = (255, 214, 90)
HINT_COLOR = (210, 205, 225)
GATE_PROMPT_X = 1135
GATE_PROMPT_Y = 385
CAVE_RETURN_X = 175
CAVE_RETURN_Y = 365


class HideoutFloor:
    """거처 구간의 보이지 않는 바닥 판정. 바닥 그림은 거처 배경 이미지에 이미 그려져 있다."""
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


class HideoutAltar:
    """거처 앞마당 중앙의 진화의 허수아비. 플레이어를 강제로 멈추지 않고 가까이서 F로 강화 창을 연다."""

    def __init__(self, x, hideout):
        self.x = x
        self.hideout = hideout
        self.player = hideout.player
        self.time = 0
        self.strip = Strip(SCARECROW_IMAGE, ALTAR_FRAME_W)
        self.spirits = [Effect('spirit-flame', x, config.GROUND_TOP, loop=True) for _ in range(SPIRIT_COUNT)]
        for i, spirit in enumerate(self.spirits):
            spirit.index = i * len(spirit.frames) // SPIRIT_COUNT

    def in_reach(self):
        return self.hideout.state == 'front' and abs(self.player.x - self.x) <= config.HIDEOUT_ALTAR_REACH

    def open_upgrade(self):
        self.player.window = UpgradeWindow(self.player, self)

    def start_challenge(self):
        # 강화 창의 '도전' 버튼을 누르면 바로 스테이지 1로 출발한다.
        self.hideout.start_stage1()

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
        behind = [spirit for spirit in self.spirits if spirit.y > config.GROUND_TOP + SPIRIT_ORBIT_Y]
        for spirit in behind:
            spirit.draw(camera)
        self.strip.draw(frame, self.x - camera.x, center_y - camera.y)
        for spirit in self.spirits:
            if spirit not in behind:
                spirit.draw(camera)

    def draw_prompt(self, camera):
        if self.in_reach() and not self.player.window:
            top = config.GROUND_TOP + self.strip.image.h * config.SPRITE_SCALE
            draw_text(HINT_SIZE, self.x - camera.x, top + PROMPT_Y_GAP - camera.y, 'F 강화', PROMPT_COLOR, align=0.5)


class Hideout:
    """게임 시작 공간. 동굴 거처(생활·수련 공간 -> 검 장식 공간)에서 깨어나 거처 앞마당으로 나와
    진화의 허수아비에서 강화한 뒤, 오른쪽 석문을 지나 스테이지 1로 진입한다."""

    def __init__(self, player, chunks):
        scale = config.SPRITE_SCALE
        self.player = player
        self.chunks = chunks
        self.cave_img = get_image(CAVE_IMAGE)
        self.swords_img = get_image(SWORDS_IMAGE)
        self.front_img = get_image(FRONT_IMAGE)

        self.cave_x = config.HIDEOUT_CAVE_X
        self.swords_x = self.cave_x + self.cave_img.w * scale
        self.cave_end = self.swords_x + self.swords_img.w * scale

        self.front_x = config.HIDEOUT_FRONT_X
        self.front_end = self.front_x + self.front_img.w * scale

        self.floor = HideoutFloor(self.cave_x - 200, self.front_end + 200)
        game_world.add_object(self.floor, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, self.floor)

        self.altar = HideoutAltar(self.front_x + config.HIDEOUT_ALTAR_X, self)

        # 'cave' 동굴 내부, 'to_front' 앞마당으로 암전, 'front' 거처 앞마당,
        # 'to_cave' 동굴로 암전, 'to_stage1' 스테이지 1로 암전, 'arrive' 스테이지 1 밝아지는 중
        self.state = 'cave'
        self.fade = 0
        self.moved = False

        # 동굴 왼쪽 잠자리 위에서 깨어난다.
        player.hideout = self
        player.x = self.cave_x + config.HIDEOUT_SPAWN_X
        player.y = config.GROUND_TOP
        player.prev_y = player.y
        player.camera.base_x = self.cave_x
        player.camera.x = self.cave_x

    def is_inside(self):
        return self.state != 'arrive'

    def manual(self):
        return self.is_inside()

    def holds_player(self):
        return self.state in ('to_front', 'to_cave', 'to_stage1')

    def location_name(self):
        if self.state in ('cave', 'to_front', 'to_cave'):
            return '거처 · 동굴'
        return '거처 · 앞마당'

    def camera_floor(self):
        if self.state in ('cave', 'to_front', 'to_cave'):
            return self.cave_x
        if self.state in ('front', 'to_stage1'):
            return self.front_x
        return None

    def camera_limit(self):
        if self.state in ('cave', 'to_front', 'to_cave'):
            return max(self.cave_x, self.cave_end - config.SCREEN_W)
        if self.state in ('front', 'to_stage1'):
            return self.front_x
        return math.inf

    def left_limit(self):
        if self.state in ('cave', 'to_front', 'to_cave'):
            return self.cave_x + config.HIDEOUT_CAVE_LEFT_MARGIN
        if self.state in ('front', 'to_stage1'):
            return self.front_x + config.HIDEOUT_FRONT_LEFT_MARGIN
        return -math.inf

    def right_limit(self):
        if self.state in ('cave', 'to_front', 'to_cave'):
            return self.cave_end - config.PLAYER_W / 2
        if self.state in ('front', 'to_stage1'):
            return self.front_end - config.PLAYER_W / 2
        return math.inf

    def ceiling_limit(self):
        if self.state in ('cave', 'to_front', 'to_cave'):
            return config.HIDEOUT_CAVE_CEILING_Y
        return config.SCREEN_H

    def cave_return_in_reach(self):
        return (self.state == 'front' and not self.altar.in_reach()
                and self.player.x <= self.front_x + config.HIDEOUT_FRONT_REENTER_X)

    def can_interact(self):
        return self.altar.in_reach() or self.cave_return_in_reach()

    def interact(self):
        if self.altar.in_reach():
            self.altar.open_upgrade()
        elif self.cave_return_in_reach():
            self.state = 'to_cave'

    def start_stage1(self):
        if self.state in ('cave', 'front'):
            self.state = 'to_stage1'
            sound.play('gate_open')

    def enter_front(self):
        player, camera = self.player, self.player.camera
        camera.base_x = self.front_x
        camera.x = self.front_x + camera.offset_x
        player.x = self.front_x + config.HIDEOUT_FRONT_SPAWN_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.facing = 1
        self.state = 'front'

    def enter_cave_from_front(self):
        player, camera = self.player, self.player.camera
        camera.base_x = max(self.cave_x, self.cave_end - config.SCREEN_W)
        camera.x = camera.base_x + camera.offset_x
        player.x = self.cave_end - config.HIDEOUT_CAVE_EXIT_MARGIN - 60
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.facing = -1
        self.state = 'cave'

    def enter_stage1(self):
        player, camera = self.player, self.player.camera
        game_world.remove_object(self.floor)
        camera.base_x = 0
        camera.x = camera.offset_x
        player.x = config.PLAYER_SCREEN_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.facing = 1
        player.run_time = 0
        self.chunks.last_camera_x = 0
        self.chunks.run_time = 0
        self.state = 'arrive'

    def update(self, dt):
        if self.state in ('front', 'to_cave', 'to_stage1'):
            self.altar.update(dt)
        if self.state == 'cave':
            self.fade = max(0, self.fade - dt / config.HIDEOUT_FADE_TIME)
            if self.player.speed() != 0:
                self.moved = True
            if self.player.state is not self.player.wakeup_state and self.player.x >= self.cave_end - config.HIDEOUT_CAVE_EXIT_MARGIN:
                self.state = 'to_front'
        elif self.state == 'to_front':
            self.fade = min(1, self.fade + dt / config.HIDEOUT_FADE_TIME)
            if self.fade >= 1:
                self.enter_front()
        elif self.state == 'front':
            self.fade = max(0, self.fade - dt / config.HIDEOUT_FADE_TIME)
            if self.player.x >= self.front_end - config.HIDEOUT_STAGE_EXIT_MARGIN:
                self.start_stage1()
        elif self.state == 'to_cave':
            self.fade = min(1, self.fade + dt / config.HIDEOUT_FADE_TIME)
            if self.fade >= 1:
                self.enter_cave_from_front()
        elif self.state == 'to_stage1':
            self.fade = min(1, self.fade + dt / config.HIDEOUT_FADE_TIME)
            if self.fade >= 1:
                self.enter_stage1()
        elif self.state == 'arrive':
            self.fade = max(0, self.fade - dt / config.HIDEOUT_FADE_TIME)
            if self.fade <= 0:
                self.player.hideout = None
                game_world.remove_object(self)

    def draw_image(self, image, left, camera):
        scale = config.SPRITE_SCALE
        w = image.w * scale
        if left < camera.x + config.SCREEN_W and left + w > camera.x:
            image.draw_to_origin(left - camera.x, -camera.y, w, image.h * scale)

    def draw_scenery(self, camera):
        if self.state in ('cave', 'to_front', 'to_cave'):
            self.draw_image(self.cave_img, self.cave_x, camera)
            self.draw_image(self.swords_img, self.swords_x, camera)
        elif self.state in ('front', 'to_stage1'):
            self.draw_image(self.front_img, self.front_x, camera)
            self.altar.draw(camera)

    def draw(self, camera):
        if self.state == 'cave' and self.player.state is not self.player.wakeup_state and not self.moved and not self.player.dialogue_active:
            draw_text(HINT_SIZE, config.SCREEN_W / 2, config.GROUND_TOP / 2, 'A D 이동   →   동굴 밖으로', HINT_COLOR, align=0.5)
        elif self.state == 'front' and not self.player.window:
            self.altar.draw_prompt(camera)
            if self.cave_return_in_reach():
                draw_text(SUB_HINT_SIZE, self.front_x + CAVE_RETURN_X - camera.x, CAVE_RETURN_Y - camera.y, 'F 동굴로', HINT_COLOR, align=0.5)
            draw_text(SUB_HINT_SIZE, self.front_x + GATE_PROMPT_X - camera.x, GATE_PROMPT_Y - camera.y, 'STAGE 1 →', PROMPT_COLOR, align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)

