"""스테이지 2 보스 앞뒤 구간.

산정 — 자동 질주 등반의 정상. A, D로 걷다가 위화감에 멈춰 둘러보면 발밑에 결계가 그려지고, 결계가 열려 아래로 떨어진다.
결계 미궁(maze_route.Maze) — 신사 회랑에서 깨어나 갈림길을 헤매다 길 안내 정령을 따라 봉인의 방에 가고, 정령이 소멸한 자리의 포털로 들어간다.
균열의 방(witch_sanctuary_boss.png) — 둥근 달문 앞에서 균열의 마녀와 결투한다. 카메라가 멈춘다.
무너진 회랑(witch_sanctuary_exit.png) — 마녀를 쓰러뜨리고 빛을 얻은 뒤 오른쪽으로 걸어가면 돌문에 붉은 포털이 작게 나타나 커지고, F로 들어가 스테이지 3에 간다.
미궁과 균열의 방, 무너진 회랑은 바닥이 배경 그림에 그려져 있어 보이지 않는 바닥 판정을 깐다. 모든 그림의 바닥선(위에서 300줄)이 GROUND_TOP과 맞는다.
"""
import math

import config
import dialogues
import game_world
import sound
from dimension import DimensionFloor, RiftPortal
from maze_route import Maze
from sprite import Effect, get_image
from ui import draw_overlay, draw_text

HALL_IMAGE = 'assets/bg/witch_sanctuary_boss.png'
EXIT_IMAGE = 'assets/bg/witch_sanctuary_exit.png'
HINT_SIZE = 24
PROMPT_COLOR = (236, 214, 255)
MARK_SIZE = 34
MARK_COLOR = (255, 214, 90)
# 발밑에 그려지는 결계(arcane/rune-circle)와 결계가 열리는 균열(spawn/spawn-portal)의 크기
CIRCLE_SCALE = 2
RIFT_SCALE = 2.5


class SanctuaryRoute:
    """스테이지 2 보스 루트. 상태는 'summit'(산정을 걷는다) -> 'unease'(위화감에 멈춰 둘러보고 발밑에 결계가 열린다)
    -> 'drop'(결계 아래로 떨어지며 어두워짐) -> 'maze'(결계 미궁) -> 'to_hall'(포털로 들어가며 어두워짐)
    -> 'hall_walk'(균열의 방에서 마녀가 나타날 때까지 걷는다) -> 'hall'(보스전) -> 'aftermath'(빛과 스킬 창을 기다림)
    -> 'exit'(무너진 회랑으로 걸어가면 돌문에 붉은 포털이 열린다) -> 'leave'(포털로 들어가며 어두워짐) -> 'arrive'(스테이지 3에서 다시 밝아짐) 순서다.
    summit_left는 산정 바닥의 왼쪽 끝, grounds는 결계가 열릴 때 발밑에서 걷어 낼 산정 바닥이다."""

    def __init__(self, summit_left, grounds, player):
        w = config.SCREEN_W
        self.player = player
        self.summit_left = summit_left
        self.summit_right = summit_left + config.SANCTUARY_SUMMIT_LENGTH
        self.grounds = grounds
        self.maze = Maze(self.summit_right + config.MAZE_AREA_GAP, player)
        self.hall_x = self.maze.right + config.MAZE_AREA_GAP
        self.exit_x = self.hall_x + w
        self.exit_end = self.exit_x + w
        # 스테이지 3이 시작되는 곳. 구간을 깐 ChunkManager가 여기서부터 스테이지 3을 잇는다.
        self.next_x = self.exit_end + config.SANCTUARY_EXIT_GAP
        self.exit_door_x = self.exit_x + config.SANCTUARY_EXIT_DOOR_X
        self.altar_x = self.maze.sanctum().left + config.MAZE_ALTAR_X
        self.floor = DimensionFloor(self.maze.areas['upper'].left, self.exit_end)
        game_world.add_object(self.floor, game_world.LAYER_MAP)
        game_world.add_collision_pair('player:ground', None, self.floor)
        scale = config.SPRITE_SCALE
        # 균열의 방 화로 위 여우불을 그림 위에서 일렁이게 한다.
        self.flames = [Effect('foxfire', self.hall_x + x * scale, config.GROUND_TOP + y * scale, scale=1.5, loop=True)
                       for x, y in config.SANCTUARY_HALL_FLAMES]
        for i, flame in enumerate(self.flames):
            flame.index = i * 23 % len(flame.frames)
        self.images = [(get_image(HALL_IMAGE), self.hall_x), (get_image(EXIT_IMAGE), self.exit_x)]
        # 보스전 동안 둘러싼 균열의 마녀. 구간을 깐 ChunkManager가 넣는다.
        self.boss = None
        # 봉인의 방의 진화의 허수아비. 구간을 깐 ChunkManager가 넣는다.
        self.altar = None
        # 위화감 연출 중 발밑에 그려지는 결계와, 무너진 회랑 돌문에 열리는 붉은 포털
        self.circle = None
        self.exit_portal = None
        self.state = 'summit'
        self.time = 0
        self.fade = 0
        # 미궁 회랑에서 깨어나는 독백을 띄웠는지
        self.woke = False
        player.route = self

    def location_name(self):
        if self.state in ('summit', 'unease', 'drop'):
            return 'STAGE 2 · 균열의 산정'
        if self.state in ('maze', 'to_hall'):
            return f'STAGE 2 · {self.maze.area.title}'
        if self.state in ('hall_walk', 'hall', 'aftermath'):
            return 'STAGE 2 · 균열의 방'
        return 'STAGE 2 · 무너진 회랑'

    def move_speed(self):
        return config.BOSS_FIGHT_MOVE_SPEED

    def manual(self):
        return self.state in ('summit', 'maze', 'hall_walk', 'aftermath', 'exit')

    def holds_player(self):
        return self.state in ('unease', 'drop', 'to_hall', 'leave') or (self.state == 'maze' and self.maze.holds_player())

    def indoors(self):
        return self.state not in ('summit', 'unease', 'drop', 'arrive')

    def camera_limit(self):
        if self.state in ('summit', 'unease', 'drop'):
            return self.summit_right - config.SCREEN_W
        if self.state in ('maze', 'to_hall'):
            return self.maze.camera_limit()
        if self.state in ('hall_walk', 'hall', 'aftermath'):
            return self.hall_x
        return self.exit_x

    def camera_floor(self):
        """뒤로 걸으면 카메라도 되돌아갈 수 있는 왼쪽 끝. 산정에서는 None이라 카메라가 되감기지 않는다."""
        if self.state in ('maze', 'to_hall'):
            return self.maze.area.left
        if self.state in ('hall_walk', 'hall', 'aftermath', 'exit', 'leave'):
            return self.hall_x
        return None

    def right_limit(self):
        return self.camera_limit() + config.SCREEN_W - config.PLAYER_W / 2

    def left_limit(self):
        """산정 바닥 왼쪽의 빈 하늘로 걸어 나가지 못하게 한다."""
        if self.state == 'summit':
            return self.summit_left + config.PLAYER_W / 2
        return -math.inf

    def exit_in_reach(self):
        return (self.state == 'exit' and self.exit_portal is not None and self.exit_portal.ready()
                and abs(self.player.x - self.exit_portal.x) <= config.RIFT_PORTAL_REACH)

    def can_interact(self):
        if self.state == 'maze':
            return self.maze.can_interact() or self.maze.portal_in_reach()
        return self.exit_in_reach()

    def interact(self):
        if self.state != 'maze':
            self.state = 'leave'
            sound.play('portal_enter')
        elif self.maze.portal_in_reach():
            self.state = 'to_hall'
            sound.play('portal_enter')
        else:
            self.maze.interact()

    def open_exit(self):
        """마녀를 쓰러뜨리고 얻은 스킬 창을 닫으면 무너진 회랑으로 걸어갈 수 있다."""
        self.state = 'exit'

    def music(self):
        if self.state == 'summit':
            return 'run2'
        if self.state in ('maze', 'to_hall'):
            return 'maze'
        if self.state in ('aftermath', 'exit', 'leave'):
            return 'calm'
        # 위화감에 멈춰 떨어지는 동안, 마녀가 나타나기를 기다리며 걷는 동안, 다음 스테이지로 넘어가는 동안
        return None

    def update(self, dt):
        self.time += dt
        for flame in self.flames:
            flame.update(dt)
        player = self.player
        camera = player.camera
        if self.state == 'summit':
            if player.x >= self.summit_left + config.SANCTUARY_UNEASE_X:
                self.state = 'unease'
                self.time = 0
                player.line = dialogues.MAZE_UNEASE_LINE
        elif self.state == 'unease':
            self.update_unease(dt)
        elif self.state == 'drop':
            if self.time >= config.SANCTUARY_DROP_FADE_DELAY:
                self.fade = min(1, self.fade + dt / config.SANCTUARY_DROP_FADE_TIME)
                if self.fade >= 1:
                    self.enter_maze()
        elif self.state == 'maze':
            self.maze.update(dt)
            if player.state is player.wakeup_state and not self.woke and player.wakeup_state.timer >= config.WAKEUP_FADE_TIME:
                self.woke = True
                player.line = dialogues.MAZE_WAKE_LINE
        elif self.state == 'to_hall':
            self.maze.update(dt)
            self.fade = min(1, self.fade + dt / config.CASTLE_FADE_TIME)
            if self.fade >= 1:
                self.enter_hall()
        elif self.state == 'hall_walk':
            self.fade = max(0, self.fade - dt / config.CASTLE_FADE_TIME)
            if player.boss:
                # 일섬으로 카메라를 앞질러 보스전이 시작돼도 카메라는 균열의 방에 맞춘다.
                camera.base_x = self.hall_x
                camera.x = camera.base_x + camera.offset_x
                self.state = 'hall'
        elif self.state == 'hall':
            if self.boss.dead:
                self.state = 'aftermath'
        elif self.state == 'exit':
            if self.exit_portal is None and camera.base_x >= self.exit_x - 1:
                self.exit_portal = RiftPortal(self.exit_door_x, camera, 'blood', config.GROUND_TOP + config.SANCTUARY_EXIT_PORTAL_Y,
                                              config.GROWING_PORTAL_TIME, config.SANCTUARY_EXIT_PORTAL_SCALE)
            if self.exit_portal:
                self.exit_portal.update(dt)
        elif self.state == 'leave':
            self.exit_portal.update(dt)
            self.fade = min(1, self.fade + dt / config.CASTLE_FADE_TIME)
            if self.fade >= 1:
                self.leave()
        elif self.state == 'arrive':
            self.fade = max(0, self.fade - dt / config.CASTLE_FADE_TIME)
            if self.fade <= 0:
                player.route = None
                game_world.remove_object(self.floor)
                game_world.remove_object(self)

    def update_unease(self, dt):
        """제자리에 서서 뒤를 돌아보고 다시 앞을 본 뒤, 발밑에 결계가 그려지고 열려 아래로 떨어진다."""
        player = self.player
        t = self.time
        if t >= config.SANCTUARY_LOOK_FRONT:
            player.facing = 1
        elif t >= config.SANCTUARY_LOOK_BACK:
            player.facing = -1
        if t >= config.SANCTUARY_CIRCLE_AT and self.circle is None:
            self.circle = Effect('maze-barrier-circle', player.x, config.GROUND_TOP, scale=CIRCLE_SCALE, loop=True)
            sound.play('summon')
        if self.circle:
            self.circle.update(dt)
        if t >= config.SANCTUARY_RIFT_AT:
            game_world.add_object(Effect('maze-barrier-rift', player.x, config.GROUND_TOP, scale=RIFT_SCALE), game_world.LAYER_EFFECT)
            player.camera.shake(*config.RIFT_PORTAL_BURST_SHAKE)
            sound.play('barrier_drop')
            # 발밑 바닥 판정을 걷어 결계 속으로 떨어지게 한다. 바닥 그림은 남아 떨어지는 몸을 가린다.
            for ground in self.grounds:
                game_world.remove_collision('player:ground', ground)
            self.state = 'drop'
            self.time = 0

    def enter_maze(self):
        """결계 아래 신사 회랑에 누운 채로 떨어져 있다가 깨어난다. 깨어나는 동작이 화면을 밝힌다."""
        player = self.player
        self.circle = None
        self.fade = 0
        self.maze.place_player(self.maze.areas['upper'], self.maze.wake_x())
        player.facing = 1
        player.change_state(player.wakeup_state)
        self.woke = False
        self.state = 'maze'

    def enter_hall(self):
        player, camera = self.player, self.player.camera
        camera.base_x = self.hall_x
        camera.x = camera.base_x + camera.offset_x
        player.x = self.hall_x + config.PLAYER_SCREEN_X
        player.y = player.prev_y = config.GROUND_TOP
        player.vy = 0
        player.facing = 1
        self.state = 'hall_walk'

    def skip_to_maze(self):
        """개발자 테스트에서 산정을 건너뛰고 결계 미궁의 회랑에서 깨어난다."""
        self.enter_maze()

    def skip_to_hall(self):
        """개발자 테스트에서 산정과 미궁을 건너뛰고 균열의 방 입구에서 시작한다. 봉인의 방의 허수아비는 지난 것으로 친다."""
        self.altar.state = 'done'
        self.enter_hall()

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
        if self.state in ('maze', 'to_hall'):
            self.maze.draw_scenery(camera)
            return
        w, h = config.SCREEN_W, config.SCREEN_H
        for image, left in self.images:
            if left < camera.x + w and left + w > camera.x:
                image.draw_to_origin(left - camera.x, -camera.y, w, h)
        for flame in self.flames:
            if -200 < flame.x - camera.x < w + 200:
                flame.draw(camera)
        if self.exit_portal and self.state in ('exit', 'leave'):
            self.exit_portal.draw(camera)

    def draw(self, camera):
        player = self.player
        if self.state == 'summit':
            draw_text(HINT_SIZE, config.SCREEN_W / 2, config.GROUND_TOP / 2, 'A D 이동', align=0.5)
        elif self.state == 'unease':
            start, end = config.SANCTUARY_UNEASE_MARK_TIME
            if start <= self.time <= end:
                bob = 4 * math.sin(self.time * 6)
                draw_text(MARK_SIZE, player.x - camera.x, player.y + config.SANCTUARY_UNEASE_MARK_Y + bob - camera.y, '!?', MARK_COLOR, align=0.5)
            if self.circle:
                self.circle.image.opacify(min(1, (self.time - config.SANCTUARY_CIRCLE_AT) / config.SANCTUARY_CIRCLE_FADE))
                self.circle.draw(camera)
                self.circle.image.opacify(1)
        elif self.state in ('maze', 'to_hall'):
            self.maze.draw(camera)
        elif self.exit_in_reach():
            draw_text(HINT_SIZE, self.exit_portal.x - camera.x, config.GROUND_TOP + config.SANCTUARY_PROMPT_Y - camera.y,
                      'F 입장', PROMPT_COLOR, align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)
