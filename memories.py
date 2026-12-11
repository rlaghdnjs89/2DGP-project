"""추억의 차원 기믹. 균열의 마녀가 숨어든 차원마다 플레이어의 추억이 악몽이 되어 나타나고, 기믹을 풀어야 차원을 찢을 균열이 열린다.

봄: 사형제의 환영 검사와 대련한다(막기와 타이밍 베기).
여름: 그림자 손이 솟는 연못에서 반딧불을 잡는다(일섬으로 잡으면 일섬이 돌아와 공중에서 이어 간다).
가을: 기억 등불이 빛난 순서를 기억해 그대로 벤다(틀리면 낙엽 귀신이 깨어난다).
겨울: 칼이 닿지 않는 눈보라 정령에게 눈덩이를 쳐내 되돌린다(돌풍이 플레이어를 민다).
"""
import math
import random

from pico2d import draw_rectangle

import config
import game_world
import sound
from bullet import Bullet
from monster import Monster, Swordsman, SwordsmanPack, gauge_zone, random_zone
from sprite import Effect, Strip, load_fx_sheet
from ui import draw_overlay, draw_text, get_font, text_width

VILLAIN_GROUPS = ('player:monster', 'sword:monster', 'shard:monster')
FIREFLY_FRAME_W = 24
FIREFLY_FPS = 10
ORB_FX = ('memory-orb-red', 'memory-orb-gold', 'memory-orb-blue')
# 기억 등불 시트의 기준점은 바닥 빛줄이다. 구슬 가운데가 기준점보다 이만큼(그림 px) 위에 있고, 아래 빛줄은 잘라 낸다.
ORB_CENTER = 52
ORB_CUT = 14
LEAF_GHOST_FX = 'memory-leaf-ghost'
# 낙엽 귀신 시트에서 몸 가운데가 기준점보다 이만큼(그림 px) 위에 있다.
LEAF_GHOST_CENTER = 38
SHADOW_HANDS_FX = 'memory-shadow-hands'
SPIRIT_FX = 'memory-blizzard-spirit'
SPIRIT_SCALE = 1.6
OBJECTIVE_SIZE = 22
# 보스 HP 막대(화면 위쪽) 바로 아래에 띄운다.
OBJECTIVE_Y = 596
ALERT_GAP = 30
TITLE_SIZE = 40
TITLE_Y = 500
HINT_SIZE = 20
HINT_Y = 460
TEXT_COLOR = (255, 238, 200)
HINT_COLOR = (230, 222, 240)
ALERT_COLOR = (255, 150, 120)
# 봄처럼 밝은 계절 그림 위에서도 글자가 읽히게 아래에 깔 그림자
TEXT_SHADOW = (24, 14, 24)


def draw_sheet(name, time, x, y, scale=config.SPRITE_SCALE, opacity=1, cut_bottom=0, loop=True):
    """pixelfx 시트에서 time초의 프레임을 기준점이 화면의 (x, y)에 오게 그린다. cut_bottom은 아래에서 잘라 낼 그림 줄 수다."""
    image, data = load_fx_sheet(name)
    frames = data['frames']
    index = int(time * 1000 / frames[0]['duration'])
    index = index % len(frames) if loop else min(index, len(frames) - 1)
    r = frames[index]['frame']
    px, py = data['meta']['pixelfx']['pivot']
    h = r['h'] - cut_bottom
    top = y + py * scale
    image.opacify(opacity)
    image.clip_draw_to_origin(r['x'], image.h - r['y'] - r['h'] + cut_bottom, r['w'], h,
                              x - px * scale, top - h * scale, r['w'] * scale, h * scale)
    image.opacify(1)


def sheet_time(name):
    _, data = load_fx_sheet(name)
    return len(data['frames']) * data['frames'][0]['duration'] / 1000


def draw_shadowed(size, x, y, text, color):
    draw_text(size, x + 2, y - 2, text, TEXT_SHADOW, align=0.5)
    draw_text(size, x, y, text, color, align=0.5)


class Memory:
    """차원 하나의 기믹. 들어온 뒤 제목을 읽을 동안 기다렸다가 시작하고, 풀면 남은 악당을 걷고 done이 된다."""
    TITLE = ''
    HINT = ''
    # 차원에 들어온 플레이어가 서는 곳(차원 왼쪽 끝에서 잰 x). 악당과 장치가 없는 자리다.
    SPAWN_X = config.SCREEN_W / 2

    def __init__(self, nightmare):
        self.player = nightmare.player
        self.left = nightmare.x
        self.right = nightmare.x + config.SCREEN_W
        self.time = 0
        self.done = False
        # 차원을 나가거나 기믹을 풀 때 지울 물체
        self.objects = []

    def spawn(self, obj, layer, groups=()):
        self.objects.append(obj)
        game_world.add_object(obj, layer)
        for group in groups:
            game_world.add_collision_pair(group, None, obj)
        return obj

    def clear(self):
        for obj in self.objects:
            game_world.remove_object(obj)
        self.objects = []

    def finish(self):
        self.done = True
        self.clear()
        sound.play('spirit_chime')

    def started(self):
        return self.time >= config.MEMORY_START_DELAY

    def update(self, dt):
        self.time += dt
        if self.started() and not self.done:
            self.play(dt)

    def play(self, dt):
        pass

    def nearest_x(self, things):
        alive = [thing for thing in things if not thing.dead]
        if not alive:
            return self.left + config.SCREEN_W / 2
        return min(alive, key=lambda thing: abs(thing.x - self.player.x)).x

    def focus_x(self):
        """플레이어가 멈추면 바라볼 곳."""
        return self.left + config.SCREEN_W / 2

    def objective(self):
        return ''

    def alert(self):
        """목표 아래에 잠깐 띄우는 경고. 없으면 빈 문자열이다."""
        return ''

    def draw(self, camera):
        pass

    def draw_ui(self):
        center = config.SCREEN_W / 2
        if self.time < config.MEMORY_TITLE_TIME:
            draw_shadowed(TITLE_SIZE, center, TITLE_Y, self.TITLE, TEXT_COLOR)
            draw_shadowed(HINT_SIZE, center, HINT_Y, self.HINT, HINT_COLOR)
        if not self.done:
            draw_shadowed(OBJECTIVE_SIZE, center, OBJECTIVE_Y, self.objective(), TEXT_COLOR)
            alert = self.alert()
            if alert:
                draw_shadowed(OBJECTIVE_SIZE, center, OBJECTIVE_Y - ALERT_GAP, alert, ALERT_COLOR)


# ---------------------------------------------------------------- 봄


# 봄 차원의 꿈속 동료들. 전설의 검사가 힘을 빼앗기기 전에 동고동락했던 이들이다.
# 그림 이름마다 (나타날 때 하는 말, 베여 쓰러질 때 하는 말). 맏형 무진(eldest), 막내 한결(youngest), 여검객 서린(woman)이다.
# 말에는 이름을 붙이지 않는다. 그림은 tools/make_comrade_art.py가 만든다.
COMRADES = {
    'eldest': ('여기 남아라. 이 봄은 끝나지 않는다.', '...그래, 그래야지. 깨어나라.'),
    'youngest': ('형님, 또 우리를 두고 가시게요?', '역시... 형님은 못 이기겠네요.'),
    'woman': ('깨어나면 다시는 우리를 못 봐.', '...잊지 마. 우리의 봄을.'),
}
# 물결마다 나오는 동료. 맏형 무진과 먼저 겨루고, 한결과 서린이 양옆에서 함께 나온다.
COMRADE_WAVES = (('eldest',), ('youngest', 'woman'))
LINE_SIZE = 20
LINE_Y = config.SWORDSMAN_H + 96
# 작별의 말은 다음 동료가 같은 자리에서 하는 말과 겹치지 않게 한 줄 위에 띄운다.
FAREWELL_Y = LINE_Y + 32
LINE_MARGIN = 16
LINE_COLOR = (255, 246, 236)
LINE_SHADOW = (40, 16, 30)
PETALS_FX = 'memory-comrade-petals'


def draw_line(x, y, line):
    """머리 위에 말을 띄운다. 밝은 벚꽃 배경에서도 읽히게 어두운 그림자를 깐다."""
    text = f'"{line}"'
    # 화면 끝에서 나타난 동료의 말도 잘리지 않게 화면 안으로 민다.
    half = text_width(get_font(LINE_SIZE), text) / 2
    x = max(LINE_MARGIN + half, min(x, config.SCREEN_W - LINE_MARGIN - half))
    draw_text(LINE_SIZE, x + 2, y - 2, text, LINE_SHADOW, align=0.5)
    draw_text(LINE_SIZE, x, y, text, LINE_COLOR, align=0.5)


class FarewellLine:
    """쓰러진 동료가 남긴 말. 쓰러진 자리 위에 잠깐 떠 있다."""

    def __init__(self, x, y, line):
        self.x = x
        self.y = y
        self.line = line
        self.time = 0

    def update(self, dt):
        self.time += dt
        if self.time >= config.SPRING_LINE_TIME:
            game_world.remove_object(self)

    def draw(self, camera):
        draw_line(self.x - camera.x, self.y - camera.y, self.line)


class Comrade(Swordsman):
    """봄 차원의 꿈속 동료. 매복 검사처럼 막고 타이밍에 맞춰 베어야 하고, 꿈이라 조금 비친다.
    베여 쓰러지면 벚꽃잎으로 흩어지며 작별의 말을 남긴다. 골드는 주지 않는다."""
    OPACITY = config.SPRING_COMRADE_OPACITY
    # 꿈속 동료라 목이나 허리를 베는 마무리 없이 무릎 꿇고 쓰러진다.
    FINISHES = ()

    def __init__(self, who, x, y, player, facing, pack):
        self.ART = f'comrade_{who}'
        super().__init__(x, y, player, facing, pack)
        self.greeting, self.farewell = COMRADES[who]
        self.hp = config.SPRING_COMRADE_HP
        self.zone = random_zone(self.zone_width())
        self.age = 0

    def zone_width(self):
        # 마지막 한 번을 빼고는 게이지 절반 폭의 넓은 칸에서 베어도 맞고, 마지막은 매복 검사처럼 좁은 칸에서 베야 쓰러진다.
        return gauge_zone(config.SWORDSMAN_GAUGE_ZONE if self.hp <= 1 else config.SPRING_COMRADE_WIDE_ZONE)

    def update(self, dt):
        self.age += dt
        super().update(dt)

    def draw(self, camera):
        super().draw(camera)
        if self.age < config.SPRING_LINE_TIME:
            draw_line(self.x - camera.x, self.y + LINE_Y - camera.y, self.greeting)

    def gold(self, by_dash, bonus):
        return 0

    def die(self):
        super().die()
        y = self.y + config.SWORDSMAN_H * 0.6
        game_world.add_object(Effect(PETALS_FX, self.x, y), game_world.LAYER_EFFECT)
        game_world.add_object(FarewellLine(self.x, self.y + FAREWELL_Y, self.farewell), game_world.LAYER_EFFECT)


class SpringDuel(Memory, SwordsmanPack):
    TITLE = '봄 · 벚꽃 아래의 동료들'
    HINT = '꿈에서 깨어나려면 함께했던 동료들을 베어야 한다   U 상단 막기 · I 중단 막기 · 게이지 초록 칸에서 J로 베기'

    def __init__(self, nightmare):
        super().__init__(nightmare)
        # 검사(Swordsman)는 함께 싸우는 무리의 state가 'fight'일 때 움직인다.
        self.state = 'fight'
        self.enemies = []
        self.wave = 0
        self.wave_timer = 0

    def play(self, dt):
        if any(not enemy.dead for enemy in self.enemies):
            return
        if self.wave == len(COMRADE_WAVES):
            self.finish()
            return
        self.wave_timer -= dt
        if self.wave_timer <= 0:
            self.spawn_wave()

    def spawn_wave(self):
        # 양옆에서 번갈아 나타나 플레이어를 사이에 둔다.
        for i, who in enumerate(COMRADE_WAVES[self.wave]):
            side = -1 if (self.wave + i) % 2 == 0 else 1
            x = self.left + config.SPRING_SPAWN_MARGIN if side < 0 else self.right - config.SPRING_SPAWN_MARGIN
            comrade = Comrade(who, x, config.GROUND_TOP, self.player, -side, self)
            self.enemies.append(self.spawn(comrade, game_world.LAYER_MONSTER, VILLAIN_GROUPS))
            game_world.add_object(Effect('blink-in', x, config.GROUND_TOP, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
            sound.play_at('blink', x, self.player.camera)
        self.wave += 1
        self.wave_timer = config.SPRING_WAVE_DELAY

    def objective(self):
        defeated = sum(enemy.dead for enemy in self.enemies)
        return f'꿈속의 동료  {defeated} / {sum(len(wave) for wave in COMRADE_WAVES)}'

    def focus_x(self):
        return self.nearest_x(self.enemies)


# ---------------------------------------------------------------- 여름


class Firefly(Monster):
    """여름 차원의 반딧불. 풀숲에서 떠올라 연못 위를 떠돈다. 일섬으로 잡으면 일섬 충전이 하나 돌아온다."""
    KILL_SOUND = 'kill_spirit'
    GOLD = 0
    DASH_BONUS = 0
    AIRBORNE = True
    CONTACT_DAMAGE = False

    def __init__(self, x, y, memory):
        super().__init__(x, y, memory.player)
        self.memory = memory
        self.time = random.uniform(0, 10)
        self.strip = Strip('assets/monster/firefly.png', FIREFLY_FRAME_W)
        self.target = (x, y)
        self.pick_target()

    def pick_target(self):
        margin = config.SUMMER_FIREFLY_MARGIN
        self.target = (random.uniform(self.memory.left + margin, self.memory.right - margin),
                       config.GROUND_TOP + random.uniform(*config.SUMMER_FIREFLY_HEIGHT))

    def update(self, dt):
        self.time += dt
        dx, dy = self.target[0] - self.x, self.target[1] - self.y
        distance = math.hypot(dx, dy)
        step = config.SUMMER_FIREFLY_SPEED * dt
        if distance <= step:
            self.pick_target()
        else:
            self.x += dx / distance * step
            self.y += dy / distance * step

    def draw(self, camera):
        self.strip.draw(int(self.time * FIREFLY_FPS) % self.strip.count, self.x - camera.x, self.y - camera.y)

    def get_bb(self):
        half = config.SUMMER_FIREFLY_SIZE / 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def dash_y(self):
        return self.y - config.PLAYER_H / 2

    def on_dash_hit(self):
        player = self.player
        player.dash_charges = min(player.max_dash_charges(), player.dash_charges + 1)
        super().on_dash_hit()

    def die(self):
        super().die()
        self.memory.catch()

    def make_death(self):
        return Effect('blink-out', self.x, self.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED)


class ShadowHands:
    """여름 차원 연못의 그림자. 바닥에 경고가 뜨고, 웅덩이가 열린 뒤 그림자 손이 솟아 그 위를 움켜쥔다.
    경고 시간(WARNING), 효과 시트(FX)에서 움켜쥐는 구간(HIT), 판정 크기(W, H)를 바꿔 다른 바닥 공격에도 쓴다."""
    FX = SHADOW_HANDS_FX
    WARNING = config.SUMMER_HAND_WARNING
    HIT = config.SUMMER_HAND_HIT
    W = config.SUMMER_HAND_W
    H = config.SUMMER_HAND_H

    def __init__(self, x):
        self.x = x
        self.time = 0
        self.grabbing = False
        self.dead = False

    def update(self, dt):
        self.time += dt
        rise = self.time - self.WARNING
        start, end = self.HIT
        grabbing = start <= rise < end
        if grabbing != self.grabbing:
            self.grabbing = grabbing
            if grabbing:
                game_world.add_collision_pair('player:strike', None, self)
                sound.play('seal_strike', volume=0.6)
            else:
                game_world.remove_collision('player:strike', self)
        if rise >= sheet_time(self.FX):
            game_world.remove_object(self)

    def draw(self, camera):
        rise = self.time - self.WARNING
        if rise < 0:
            half = self.W / 2
            bottom = config.GROUND_TOP - 8 - camera.y
            # 보스의 바닥 경고와 같은 띠로 자리를 먼저 알린다.
            draw_rectangle(self.x - half - camera.x, bottom, self.x + half - camera.x, bottom + 8, *config.BOSS_STRIKE_WARNING_COLOR, 255, True)
            return
        draw_sheet(self.FX, rise, self.x - camera.x, config.GROUND_TOP - camera.y, loop=False)

    def get_bb(self):
        half = self.W / 2
        return self.x - half, config.GROUND_TOP, self.x + half, config.GROUND_TOP + self.H

    def handle_collision(self, group, other):
        pass


class SummerFireflies(Memory):
    TITLE = '여름 · 반딧불 연못'
    HINT = f'반딧불 {config.SUMMER_GOAL}마리를 잡아라   일섬(Space)으로 잡으면 일섬이 돌아온다 · 바닥에서 솟는 그림자 손을 피하라'
    SPAWN_X = 200

    def __init__(self, nightmare):
        super().__init__(nightmare)
        self.caught = 0
        self.fireflies = []
        self.spawn_timer = 0
        self.hand_timer = config.SUMMER_HAND_INTERVAL

    def play(self, dt):
        self.fireflies = [firefly for firefly in self.fireflies if not firefly.dead]
        self.spawn_timer -= dt
        if self.spawn_timer <= 0 and len(self.fireflies) < config.SUMMER_FIREFLY_MAX:
            x = random.uniform(self.left + config.SUMMER_FIREFLY_MARGIN, self.right - config.SUMMER_FIREFLY_MARGIN)
            # 풀숲에서 떠오른다.
            firefly = Firefly(x, config.GROUND_TOP + config.SUMMER_FIREFLY_RISE_Y, self)
            self.fireflies.append(self.spawn(firefly, game_world.LAYER_MONSTER, VILLAIN_GROUPS))
            self.spawn_timer = config.SUMMER_FIREFLY_SPAWN_TIME
        self.hand_timer -= dt
        if self.hand_timer <= 0:
            half = config.SUMMER_HAND_W / 2
            x = max(self.left + half, min(self.player.x, self.right - half))
            self.spawn(ShadowHands(x), game_world.LAYER_EFFECT)
            self.hand_timer = config.SUMMER_HAND_INTERVAL

    def catch(self):
        self.caught += 1
        if self.caught >= config.SUMMER_GOAL:
            self.finish()

    def objective(self):
        return f'반딧불  {self.caught} / {config.SUMMER_GOAL}'

    def focus_x(self):
        return self.nearest_x(self.fireflies)

    def draw(self, camera):
        # 반딧불을 잡을수록 연못의 어둠이 걷힌다.
        draw_overlay('assets/ui/black.png', config.SUMMER_DARKNESS * (1 - self.caught / config.SUMMER_GOAL))


# ---------------------------------------------------------------- 가을


class MemoryOrb:
    """가을 차원의 기억 등불. 순서를 보여 주거나 맞게 베면 밝게 빛나고, 그 밖에는 희미하다."""

    def __init__(self, memory, index, x, y):
        self.memory = memory
        self.index = index
        self.x = x
        self.y = y
        self.time = random.uniform(0, 3)
        self.glow = 0
        self.dead = False
        self.last_sword = None

    def update(self, dt):
        self.time += dt
        self.glow = max(0, self.glow - dt)

    def light(self, time):
        self.glow = time

    def draw(self, camera):
        lit = self.glow > 0
        scale = config.SPRITE_SCALE * (config.AUTUMN_ORB_LIT_SCALE if lit else 1)
        opacity = 1 if lit else config.AUTUMN_ORB_DIM
        draw_sheet(ORB_FX[self.index], self.time, self.x - camera.x, self.y - ORB_CENTER * scale - camera.y,
                   scale, opacity, ORB_CUT)

    def get_bb(self):
        r = config.AUTUMN_ORB_R
        return self.x - r, self.y - r, self.x + r, self.y + r

    def handle_collision(self, group, other):
        # 칼 판정은 여러 프레임 살아 있으므로 한 번 휘두른 칼은 한 번만 울린다.
        if group == 'sword:monster' and other is not self.last_sword:
            self.last_sword = other
            self.memory.strike(self)


class LeafGhost(Monster):
    """가을 차원의 낙엽 귀신. 떠다니며 플레이어에게 다가오고 몸에 닿으면 다친다. 한 번 베면 흩어진다."""
    KILL_SOUND = 'kill_spirit'
    GOLD = 0
    DASH_BONUS = 0
    AIRBORNE = True

    def __init__(self, x, y, player):
        super().__init__(x, y, player)
        self.time = random.uniform(0, 3)
        self.base_y = y

    def update(self, dt):
        self.time += dt
        target_x = self.player.x
        target_y = self.player.y + config.PLAYER_H / 2
        dx, dy = target_x - self.x, target_y - self.base_y
        distance = math.hypot(dx, dy)
        if distance > 1:
            step = config.AUTUMN_GHOST_SPEED * dt
            self.x += dx / distance * step
            self.base_y += dy / distance * step
        self.y = self.base_y + config.AUTUMN_GHOST_SWAY * math.sin(self.time * config.AUTUMN_GHOST_SWAY_SPEED)

    def draw(self, camera):
        draw_sheet(LEAF_GHOST_FX, self.time, self.x - camera.x, self.y - LEAF_GHOST_CENTER * config.SPRITE_SCALE - camera.y)

    def get_bb(self):
        half = config.AUTUMN_GHOST_SIZE / 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def dash_y(self):
        return self.y - config.PLAYER_H / 2

    def make_death(self):
        return Effect('blink-out', self.x, self.y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED)


class AutumnLanterns(Memory):
    TITLE = '가을 · 산사의 기억 등불'
    HINT = '등불이 빛난 순서를 기억해 그대로 베어라   틀리면 낙엽 귀신이 깨어난다'
    SPAWN_X = 450

    def __init__(self, nightmare):
        super().__init__(nightmare)
        self.orbs = [self.spawn(MemoryOrb(self, i, self.left + x, config.GROUND_TOP + y), game_world.LAYER_BACKGROUND, ('sword:monster',))
                     for i, (x, y) in enumerate(config.AUTUMN_ORB_SPOTS)]
        self.ghosts = []
        self.ghost_timer = config.AUTUMN_GHOST_INTERVAL
        self.round = 0
        self.sequence = []
        self.step = 0
        # 'show' 순서를 보여 줌, 'input' 플레이어가 벰, 'pause' 다음 순서나 다시 보여 주기 전에 쉼
        self.phase = 'show'
        self.timer = 0
        self.after_pause = 'next'
        self.new_round()

    def new_round(self):
        self.sequence = []
        for _ in range(config.AUTUMN_ROUNDS[self.round]):
            # 같은 등불이 연달아 빛나면 한 번인지 두 번인지 헷갈린다.
            choices = [i for i in range(len(self.orbs)) if not self.sequence or i != self.sequence[-1]]
            self.sequence.append(random.choice(choices))
        self.show()

    def show(self):
        self.phase = 'show'
        self.step = 0
        self.timer = config.AUTUMN_SHOW_GAP

    def play(self, dt):
        self.timer -= dt
        if self.phase == 'show' and self.timer <= 0:
            if self.step < len(self.sequence):
                self.orbs[self.sequence[self.step]].light(config.AUTUMN_SHOW_TIME)
                sound.play('spirit_chime')
                self.step += 1
                self.timer = config.AUTUMN_SHOW_TIME + config.AUTUMN_SHOW_GAP
            else:
                self.phase = 'input'
                self.step = 0
        elif self.phase == 'pause' and self.timer <= 0:
            if self.after_pause == 'replay':
                self.show()
            elif self.round + 1 == len(config.AUTUMN_ROUNDS):
                self.finish()
                return
            else:
                self.round += 1
                self.new_round()
        self.ghosts = [ghost for ghost in self.ghosts if not ghost.dead]
        self.ghost_timer -= dt
        if self.ghost_timer <= 0:
            self.ghost_timer = config.AUTUMN_GHOST_INTERVAL
            if len(self.ghosts) < config.AUTUMN_GHOST_IDLE_MAX:
                self.add_ghost()

    def add_ghost(self):
        # 플레이어에게서 먼 쪽 끝에서 나타난다.
        side = 1 if self.player.x < self.left + config.SCREEN_W / 2 else -1
        x = self.left + config.SCREEN_W / 2 + side * (config.SCREEN_W / 2 - config.AUTUMN_GHOST_MARGIN)
        y = config.GROUND_TOP + random.uniform(*config.AUTUMN_GHOST_HEIGHT)
        self.ghosts.append(self.spawn(LeafGhost(x, y, self.player), game_world.LAYER_MONSTER, VILLAIN_GROUPS))
        game_world.add_object(Effect('blink-in', x, y - config.PLAYER_H / 2, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        sound.play_at('blink', x, self.player.camera, 0.6)

    def strike(self, orb):
        if self.phase != 'input':
            return
        if orb.index == self.sequence[self.step]:
            orb.light(config.AUTUMN_HIT_GLOW)
            sound.play('spirit_chime')
            game_world.add_object(Effect('hit-spark', orb.x, orb.y - config.PLAYER_H / 2), game_world.LAYER_EFFECT)
            self.step += 1
            if self.step == len(self.sequence):
                for each in self.orbs:
                    each.light(config.AUTUMN_PAUSE_TIME)
                self.pause('next')
            return
        # 틀리면 등불이 튕겨 내고 낙엽 귀신이 깨어난 뒤 같은 순서를 다시 보여 준다.
        game_world.add_object(Effect('shield-block', orb.x, orb.y - config.PLAYER_H / 2), game_world.LAYER_EFFECT)
        sound.play_at('shield_block', orb.x, self.player.camera)
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        for _ in range(config.AUTUMN_MISTAKE_GHOSTS):
            if len(self.ghosts) < config.AUTUMN_GHOST_MAX:
                self.add_ghost()
        self.pause('replay')

    def pause(self, after):
        self.phase = 'pause'
        self.after_pause = after
        self.timer = config.AUTUMN_PAUSE_TIME

    def objective(self):
        if self.phase == 'input':
            return f'기억 {self.round + 1} / {len(config.AUTUMN_ROUNDS)}   벤 등불  {self.step} / {len(self.sequence)}'
        return f'기억 {self.round + 1} / {len(config.AUTUMN_ROUNDS)}   등불을 지켜보라'

    def alert(self):
        if self.phase == 'pause' and self.after_pause == 'replay':
            return '순서가 틀렸다! 다시 보여 준다'
        return ''

    def focus_x(self):
        return self.nearest_x(self.ghosts)


# ---------------------------------------------------------------- 겨울


class BlizzardSpirit:
    """겨울 차원의 눈보라 정령. 바닥을 떠돌며 눈덩이를 던진다. 몸은 바람이라 칼이 튕기고, 쳐낸 눈덩이에만 다친다. 몸에 닿으면 다친다."""

    def __init__(self, memory, x, phase):
        self.memory = memory
        self.player = memory.player
        self.base_x = x
        self.x = x
        self.y = config.GROUND_TOP
        self.phase = phase
        self.time = random.uniform(0, 2)
        self.hp = config.WINTER_SPIRIT_HP
        self.dead = False
        self.flash = 0
        self.throw_timer = config.WINTER_FIRST_THROW + phase * config.WINTER_THROW_STAGGER
        self.last_sword = None

    def muzzle_y(self):
        return self.y + config.WINTER_SPIRIT_MUZZLE_Y

    def update(self, dt):
        self.time += dt
        self.flash = max(0, self.flash - dt)
        self.x = self.base_x + config.WINTER_SPIRIT_DRIFT * math.sin(self.time * config.WINTER_SPIRIT_DRIFT_SPEED + self.phase)
        self.throw_timer -= dt
        if self.throw_timer <= 0:
            self.throw()
            self.throw_timer = config.WINTER_THROW_INTERVAL

    def throw(self):
        player = self.player
        snowball = Bullet(self.x, self.muzzle_y(), player.x, player.y + config.PLAYER_H / 2, self,
                          'assets/monster/bullet_snow.png', config.WINTER_SNOWBALL_SPEED)
        self.memory.spawn(snowball, game_world.LAYER_EFFECT, ('player:bullet', 'sword:bullet'))
        sound.play_at('swing', self.x, player.camera, 0.5)

    def draw(self, camera):
        x, y = self.x - camera.x, self.y - camera.y
        # 바람결이 성겨 한 번만 그리면 눈보라 배경에 묻히므로 겹쳐 그려 짙게 한다.
        draw_sheet(SPIRIT_FX, self.time, x, y, SPIRIT_SCALE)
        draw_sheet(SPIRIT_FX, self.time + config.WINTER_SPIRIT_LAYER_OFFSET, x, y, SPIRIT_SCALE)
        if self.flash > 0:
            # 되돌아온 눈덩이에 맞으면 한 번 더 겹쳐 그려 하얗게 번쩍인다.
            draw_sheet(SPIRIT_FX, self.time, x, y, SPIRIT_SCALE, self.flash / config.WINTER_SPIRIT_FLASH)

    def get_bb(self):
        half = config.WINTER_SPIRIT_W / 2
        return self.x - half, self.y, self.x + half, self.y + config.WINTER_SPIRIT_H

    def handle_collision(self, group, other):
        if group == 'reflected:mage':
            self.hit()
        elif group == 'sword:monster' and other is not self.last_sword:
            # 칼은 바람에 튕긴다.
            self.last_sword = other
            game_world.add_object(Effect('shield-block', self.x, self.y + config.PLAYER_H / 2, scale=config.BOSS_BLOCK_FX_SCALE,
                                         flip=self.player.x < self.x), game_world.LAYER_EFFECT)
            self.player.freeze(config.BOSS_BLOCK_HIT_STOP)
            sound.play_at('shield_block', self.x, self.player.camera)

    def hit(self):
        self.hp -= 1
        sound.play_at('hit', self.x, self.player.camera)
        self.flash = config.WINTER_SPIRIT_FLASH
        self.player.camera.shake(config.BOSS_BLOCK_SHAKE_TIME, config.BOSS_BLOCK_SHAKE_AMP)
        if self.hp > 0:
            return
        self.dead = True
        game_world.remove_object(self)
        game_world.add_object(Effect('ice-shatter', self.x, self.y, speed=config.SHATTER_FX_SPEED, scale=config.SHATTER_FX_SCALE),
                              game_world.LAYER_EFFECT)
        sound.play_at('seal_break', self.x, self.player.camera, 0.7)
        self.memory.spirit_down()


class WinterSpirits(Memory):
    TITLE = '겨울 · 눈보라 속의 정령'
    HINT = '정령은 칼이 닿지 않는다   날아오는 눈덩이를 베어 되돌려라 · 돌풍에 밀리지 마라'
    SPAWN_X = 480

    def __init__(self, nightmare):
        super().__init__(nightmare)
        self.spirits = []
        # 'calm' 잠잠함, 'warn' 곧 돌풍, 'gust' 돌풍이 플레이어를 민다
        self.wind = 'calm'
        self.wind_timer = config.WINTER_GUST_INTERVAL
        self.wind_dir = 1

    def play(self, dt):
        if not self.spirits:
            for i, x in enumerate(config.WINTER_SPIRIT_X):
                spirit = BlizzardSpirit(self, self.left + x, i)
                self.spirits.append(self.spawn(spirit, game_world.LAYER_MONSTER, ('sword:monster', 'reflected:mage', 'player:strike')))
                game_world.add_object(Effect('blink-in', spirit.x, spirit.y, speed=config.BLINK_FX_SPEED), game_world.LAYER_EFFECT)
        self.wind_timer -= dt
        if self.wind_timer <= 0:
            if self.wind == 'calm':
                self.wind = 'warn'
                self.wind_timer = config.WINTER_GUST_WARNING
            elif self.wind == 'warn':
                self.wind = 'gust'
                self.wind_timer = config.WINTER_GUST_TIME
            else:
                self.wind = 'calm'
                self.wind_timer = config.WINTER_GUST_INTERVAL
                # 돌풍은 번갈아 반대쪽으로 분다.
                self.wind_dir = -self.wind_dir
        if self.wind == 'gust':
            self.player.x += self.wind_dir * config.WINTER_GUST_PUSH * dt

    def spirit_down(self):
        if all(spirit.dead for spirit in self.spirits):
            self.finish()

    def objective(self):
        return f'눈보라 정령  {sum(spirit.dead for spirit in self.spirits)} / {len(config.WINTER_SPIRIT_X)}'

    def alert(self):
        arrow = '→' if self.wind_dir > 0 else '←'
        if self.wind == 'warn':
            return f'곧 돌풍 {arrow}'
        if self.wind == 'gust':
            return f'돌풍 {arrow} {arrow} {arrow}'
        return ''

    def focus_x(self):
        return self.nearest_x(self.spirits)
