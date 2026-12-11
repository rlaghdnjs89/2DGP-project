import math

import config
import game_world
import sound
from sprite import Effect, Strip, get_image
from ui import draw_overlay, draw_text

GATE_IMAGE = 'assets/map/castle_gate.png'
DOOR_IMAGE = 'assets/map/castle_gate_door.png'
DOOR_FRAME_W = 192
CORRIDOR_IMAGE = 'assets/bg/castle_corridor.png'
HALL_IMAGE = 'assets/bg/castle_hall.png'
BACK_IMAGE = 'assets/bg/castle_hall_back.png'
# tools/make_castle_route_art.py가 만드는 포털 크기(%). 버티는 동안은 45%를 넘지 않고, 터지면 115%에서 100%로 가라앉는다.
STRUGGLE_SIZES = (10, 15, 20, 25, 30, 35, 40, 45)
BURST_SIZES = (100, 105, 110, 115)
HINT_SIZE = 24
TORCH_PHASE_STEP = 23
# 분수와 뒤편 포털의 바닥에서 F 안내 글자까지의 높이(px). 물줄기와 포털 위에 뜬다.
PROMPT_Y = 210


def portal_size(age):
    """문이 열린 뒤 age초가 지났을 때 포털의 크기(%). 작게 나타나 커지려다 도로 줄어들기를 되풀이하다가 터지며 커진다."""
    if age < config.CASTLE_PORTAL_APPEAR:
        scale = 0.1 + 0.1 * age / config.CASTLE_PORTAL_APPEAR
    elif age < config.CASTLE_PORTAL_BURST_AT:
        k = (age - config.CASTLE_PORTAL_APPEAR) / config.CASTLE_PORTAL_STRUGGLE
        # 부풀었다 돌아오는 시도가 갈수록 잦고 세진다.
        phase = 2 * math.pi * (1.2 * k + 1.8 * k * k) * 1.6
        scale = 0.2 + 0.2 * k * k + (0.03 + 0.09 * k) * max(0, math.sin(phase)) ** 2
        return min(STRUGGLE_SIZES[-1], max(STRUGGLE_SIZES[0], round(scale * 20) * 5))
    else:
        k = min(1, (age - config.CASTLE_PORTAL_BURST_AT) / config.CASTLE_PORTAL_SETTLE)
        scale = 1.15 - 0.15 * k
    return round(scale * 20) * 5


class GrowingPortal:
    """문이 열린 뒤 작게 나타나 커지려다 도로 줄어들기를 되풀이하다가 터지며 커지는 포털. 성문과 보스방 뒤편 돌문에 쓴다.
    tools/make_castle_route_art.py가 만든 '{name}-{크기}' 시트와 터질 때 쓰는 '{burst}' 시트를 쓴다."""

    def __init__(self, name, burst, x, y, camera, flip=False):
        self.x = x
        self.y = y
        self.burst = burst
        self.camera = camera
        self.sizes = {size: Effect(f'{name}-{size}', x, y, flip=flip) for size in STRUGGLE_SIZES + BURST_SIZES}
        # 열린 뒤 지난 시간(초). 음수면 아직 열리지 않았다.
        self.age = -math.inf
        self.burst_started = False

    def advance(self, age):
        before, self.age = self.age, age
        # 폭발 이펙트는 에너지가 한 점으로 빨려 든 뒤 터지므로, 하얗게 터지는 순간이 포털이 커지는 순간과 맞게 먼저 시작한다.
        if not self.burst_started and age >= config.CASTLE_PORTAL_BURST_AT - config.CASTLE_BURST_FLASH:
            self.burst_started = True
            burst = Effect(self.burst, self.x, self.y + config.CASTLE_BURST_Y * config.SPRITE_SCALE)
            game_world.add_object(burst, game_world.LAYER_EFFECT)
        if before < config.CASTLE_PORTAL_BURST_AT - config.PORTAL_OPEN_SOUND_LEAD <= age:
            sound.play('portal_open')
        if before < config.CASTLE_PORTAL_BURST_AT <= age:
            self.camera.shake(*config.CASTLE_BURST_SHAKE)

    def ready(self):
        return self.age >= config.CASTLE_PORTAL_BURST_AT + config.CASTLE_PORTAL_SETTLE

    def draw(self, camera):
        if self.age < 0:
            return
        portal = self.sizes[portal_size(self.age)]
        # 크기가 바뀌어도 소용돌이가 끊기지 않게 모든 크기를 같은 시각의 프레임으로 맞춘다.
        portal.index = int(self.age * 1000 / portal.frames[0]['duration']) % len(portal.frames)
        portal.draw(camera)


class CastleRoute:
    """스테이지 1 보스 앞 구간. 성문에 닿으면 카메라가 멈추고 A, D로 걷는다.
    문이 열리고 그 안의 포털이 버티다 터지면 들어가 복도를 지나고, 카메라가 멈추는 보스방에서 보스와 싸운다.
    보스전이 끝나면 보스방 뒤편으로 걸어 들어가 분수에서 HP를 채우고, 돌문의 포털로 스테이지 2가 시작되는 곳에 간다."""

    def __init__(self, gate_x, player):
        scale = config.SPRITE_SCALE
        self.player = player
        self.gate = get_image(GATE_IMAGE)
        self.doors = Strip(DOOR_IMAGE, DOOR_FRAME_W)
        self.corridor = get_image(CORRIDOR_IMAGE)
        self.hall = get_image(HALL_IMAGE)
        self.gate_x = gate_x
        self.corridor_x = gate_x + config.SCREEN_W
        self.hall_x = self.corridor_x + self.corridor.w * scale * config.CASTLE_CORRIDOR_TILES
        self.back = get_image(BACK_IMAGE)
        self.back_x = self.hall_x + self.hall.w * scale
        self.back_end = self.back_x + self.back.w * scale
        # 스테이지 2가 시작되는 곳. 구간을 깐 ChunkManager가 여기서부터 스테이지 2를 잇는다.
        self.exit_x = self.back_end + config.CASTLE_EXIT_GAP
        self.portal_x = gate_x + config.CASTLE_PORTAL_X * scale
        self.torches = [Effect('torch', gate_x + x * scale, config.GROUND_TOP + y * scale, loop=True) for x, y in config.CASTLE_TORCHES]
        tile_w = self.corridor.w * scale
        self.torches += [Effect('torch', self.corridor_x + i * tile_w + x * scale, config.GROUND_TOP + y * scale, loop=True)
                         for i in range(config.CASTLE_CORRIDOR_TILES) for x, y in config.CASTLE_CORRIDOR_TORCHES]
        self.braziers = [Effect('brazier-shadow', self.hall_x + x * scale, config.GROUND_TOP + y * scale, loop=True)
                         for x, y in config.CASTLE_HALL_BRAZIERS]
        self.back_torches = [Effect('torch', self.back_x + x * scale, config.GROUND_TOP + y * scale, loop=True)
                             for x, y in config.CASTLE_BACK_TORCHES]
        x, y = config.CASTLE_BACK_FOUNTAIN
        self.fountain = Effect('fountain', self.back_x + x * scale, config.GROUND_TOP + y * scale, loop=True)
        self.fountain_used = False
        x, y = config.CASTLE_BACK_PORTAL
        self.back_portal = GrowingPortal('back-portal', 'back-portal-burst', self.back_x + x * scale, config.GROUND_TOP + y * scale,
                                         player.camera)
        self.back_props = self.back_torches + [self.fountain]
        # 불들이 똑같이 흔들리지 않게 시작 프레임을 어긋나게 둔다.
        for i, fire in enumerate(self.torches + self.braziers + self.back_torches):
            fire.index = i * TORCH_PHASE_STEP % len(fire.frames)
        # 붙여 받은 pixelfx 예시의 flip: true 대로 소용돌이 방향을 뒤집는다.
        self.gate_portal = GrowingPortal('castle-portal', 'portal-burst', self.portal_x, config.GROUND_TOP, player.camera, flip=True)
        # 'approach' 성문으로 달려오는 중, 'gate' 성문 앞, 'enter' 포털로 들어가며 화면이 어두워지는 중,
        # 'corridor' 복도와 그 끝의 보스방(앞뒤로 걸을 수 있고 카메라는 보스방에서 멈춤), 'done' 보스전이 시작됐거나 보스 없이 보스방으로 달려가는 중,
        # 'back' 보스전이 끝나 보스방과 뒤편을 걷는 중(카메라는 뒤편에서 멈춤), 'exit' 뒤편 포털로 들어가며 화면이 어두워지는 중,
        # 'arrive' 스테이지 2가 시작되는 곳에서 화면이 다시 밝아지는 중
        self.state = 'approach'
        # 성문 앞에 도착한 뒤 지난 시간
        self.time = 0
        self.fade = 0
        # 복도의 진화의 허수아비. 구간을 깐 ChunkManager가 넣는다. 허수아비에서 도전한 뒤에는 보스방으로 자동으로 달려간다.
        self.altar = None
        player.route = self

    def portal_age(self):
        return self.time - self.doors.count / config.CASTLE_DOOR_FPS

    def manual(self):
        return self.state in ('gate', 'back') or (self.state == 'corridor' and self.altar.state != 'done')

    def holds_player(self):
        return self.state in ('enter', 'exit')

    def indoors(self):
        return self.corridor_x <= self.player.x < self.back_end

    def camera_limit(self):
        if self.state in ('approach', 'gate', 'enter'):
            return self.gate_x
        if self.state == 'corridor':
            return self.hall_x
        if self.state in ('back', 'exit'):
            return self.back_end - config.SCREEN_W
        return math.inf

    def camera_floor(self):
        """카메라가 되돌아갈 수 있는 왼쪽 끝. 성 안에서만 뒤로 돌아갈 수 있고 그 밖에서는 None이다."""
        if self.state == 'corridor':
            return self.corridor_x
        if self.state in ('back', 'exit'):
            return self.hall_x
        return None

    def fountain_in_reach(self):
        player = self.player
        return (self.state == 'back' and not self.fountain_used and player.hp < player.max_hp
                and abs(player.x - self.fountain.x) <= config.CASTLE_FOUNTAIN_REACH)

    def portal_in_reach(self):
        return (self.state == 'back' and self.back_portal.ready()
                and abs(self.player.x - self.back_portal.x) <= config.CASTLE_BACK_PORTAL_REACH)

    def can_interact(self):
        return self.fountain_in_reach() or self.portal_in_reach()

    def interact(self):
        """F로 분수를 마셔 HP를 채우거나 뒤편 포털로 들어간다."""
        if self.fountain_in_reach():
            self.fountain_used = True
            self.player.hp = min(self.player.max_hp, self.player.hp + config.CASTLE_FOUNTAIN_HEAL)
            sound.play('fountain')
        else:
            self.state = 'exit'
            sound.play('portal_enter')

    def right_limit(self):
        return self.camera_limit() + config.SCREEN_W - config.PLAYER_W / 2

    def update(self, dt):
        for fire in self.torches + self.braziers + self.back_props:
            fire.update(dt)
        camera = self.player.camera
        if self.state == 'approach':
            if camera.base_x >= self.gate_x:
                self.state = 'gate'
                sound.play('gate_open')
        elif self.state == 'gate':
            self.time += dt
            self.gate_portal.advance(self.portal_age())
            if self.gate_portal.ready() and abs(self.player.x - self.portal_x) <= config.CASTLE_PORTAL_ENTER_W:
                self.state = 'enter'
                sound.play('portal_enter')
        elif self.state == 'enter':
            self.time += dt
            self.gate_portal.advance(self.portal_age())
            self.fade = min(1, self.fade + dt / config.CASTLE_FADE_TIME)
            if self.fade >= 1:
                self.enter_corridor(self.corridor_x)
        elif self.state == 'corridor':
            self.fade = max(0, self.fade - dt / config.CASTLE_FADE_TIME)
            if self.player.boss or self.player.bullet_target:
                # 일섬이나 순간이동으로 카메라를 앞질러 보스전이나 발도술이 시작돼도 카메라는 보스방에 맞춘다.
                camera.base_x = self.hall_x
                camera.x = camera.base_x + camera.offset_x
                self.state = 'done'
            elif not self.player.next_wall and self.altar.state == 'done':
                # 보스와 장벽이 없으면 보스방까지 그대로 달려간다.
                self.state = 'done'
        elif self.state == 'done':
            # 보스를 처형한 뒤 빛을 획득해 장벽이 무너지고 연출이 끝나면 걸을 수 있다.
            if not self.player.next_wall and not self.player.camera_locked() and camera.base_x >= self.hall_x:
                self.state = 'back'
        elif self.state == 'back':
            portal = self.back_portal
            if portal.age >= 0:
                portal.advance(portal.age + dt)
            elif camera.base_x >= self.camera_limit():
                # 카메라가 뒤편에 멈춰 돌문이 다 보이면 포털이 열리기 시작한다.
                portal.advance(0)
        elif self.state == 'exit':
            self.back_portal.advance(self.back_portal.age + dt)
            self.fade = min(1, self.fade + dt / config.CASTLE_FADE_TIME)
            if self.fade >= 1:
                self.leave()
        elif self.state == 'arrive':
            self.fade = max(0, self.fade - dt / config.CASTLE_FADE_TIME)
            if self.fade <= 0:
                self.player.route = None
                game_world.remove_object(self)

    def music(self):
        if self.state == 'approach':
            return 'run1'
        if self.state in ('gate', 'enter', 'corridor'):
            return 'castle'
        if self.state in ('back', 'exit'):
            return 'calm'
        # 보스를 쓰러뜨린 뒤 빛을 얻는 동안과 다음 스테이지로 넘어가는 동안
        return None

    def enter_corridor(self, left):
        """화면 왼쪽 끝이 left인 곳으로 들어간다. 포털로 들어가면 복도 입구다."""
        player, camera = self.player, self.player.camera
        camera.base_x = left
        camera.x = camera.base_x + camera.offset_x
        player.x = left + config.PLAYER_SCREEN_X
        player.y = config.GROUND_TOP
        player.vy = 0
        self.state = 'corridor'

    def leave(self):
        """스테이지 2가 시작되는 곳에 서서 다음 스테이지로 들어간다. 화면이 다시 밝아지는 동안 달리기 시작한다."""
        player, camera = self.player, self.player.camera
        camera.base_x = self.exit_x
        camera.x = camera.base_x + camera.offset_x
        player.x = self.exit_x + config.PLAYER_SCREEN_X
        player.y = config.GROUND_TOP
        player.vy = 0
        player.enter_stage(player.stage + 1)
        self.state = 'arrive'

    def skip_to_hall(self):
        """개발자 테스트에서 성문과 복도를 건너뛰고 보스방 입구에서 시작한다. 복도의 허수아비는 지난 것으로 친다."""
        self.altar.state = 'done'
        self.enter_corridor(self.hall_x)

    def draw_scenery(self, camera):
        scale = config.SPRITE_SCALE
        if self.state in ('approach', 'gate', 'enter'):
            self.draw_gate(camera)
        tile_w = self.corridor.w * scale
        for i in range(config.CASTLE_CORRIDOR_TILES):
            self.draw_room(self.corridor, self.corridor_x + i * tile_w, camera)
        for torch in self.torches[len(config.CASTLE_TORCHES):]:
            torch.draw(camera)
        self.draw_room(self.hall, self.hall_x, camera)
        if self.hall_x < camera.x + config.SCREEN_W:
            for brazier in self.braziers:
                brazier.draw(camera)
        self.draw_room(self.back, self.back_x, camera)
        if self.back_x < camera.x + config.SCREEN_W:
            for prop in self.back_props:
                prop.draw(camera)
            self.back_portal.draw(camera)

    def draw_room(self, image, left, camera):
        scale = config.SPRITE_SCALE
        if left < camera.x + config.SCREEN_W and left + image.w * scale > camera.x:
            image.draw_to_origin(left - camera.x, config.GROUND_TOP - camera.y, image.w * scale, image.h * scale)

    def draw_gate(self, camera):
        scale = config.SPRITE_SCALE
        self.draw_room(self.gate, self.gate_x, camera)
        frame = min(self.doors.count - 1, int(self.time * config.CASTLE_DOOR_FPS))
        door_x, door_y = config.CASTLE_DOOR_CENTER
        self.doors.draw(frame, self.gate_x + door_x * scale - camera.x, config.GROUND_TOP + door_y * scale - camera.y)
        for torch in self.torches[:len(config.CASTLE_TORCHES)]:
            torch.draw(camera)
        self.gate_portal.draw(camera)

    def draw(self, camera):
        if self.state == 'gate' and not self.gate_portal.ready():
            draw_text(HINT_SIZE, config.SCREEN_W / 2, config.GROUND_TOP / 2, 'A D 이동', align=0.5)
        if self.fountain_in_reach():
            draw_text(HINT_SIZE, self.fountain.x - camera.x, self.fountain.y + PROMPT_Y - camera.y, 'F 회복', align=0.5)
        elif self.portal_in_reach():
            draw_text(HINT_SIZE, self.back_portal.x - camera.x, self.back_portal.y + PROMPT_Y - camera.y, 'F 입장', align=0.5)
        if self.fade > 0:
            draw_overlay('assets/ui/black.png', self.fade)
