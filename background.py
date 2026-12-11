import random

import config
import sound
from sprite import Strip, get_image, load_fx_sheet

# 스테이지 2 중간 보스전과 수직 등반 구간 원경 효과(tools/render_midboss_fx.mjs).
MIDBOSS_SKY_FX = 'starry-sky'
CLIMB_CLOUDS_FX = 'climb-clouds'
CLIMB_FOG_FX = 'climb-fog'


def move_toward(value, target, step):
    if value < target:
        return min(target, value + step)
    return max(target, value - step)


def draw_layer(path, parallax, camera, opacity=1, scroll_y=False):
    image = get_image(path)
    # 이미지 두 장을 이어 그려 화면을 항상 덮는다. 정수로 맞춰 이음매에 틈이 생기지 않게 한다.
    x = -(int(camera.x * parallax) % image.w)
    y = -int((camera.base_y + camera.bg_y) * parallax) if scroll_y else 0
    if y + image.h <= 0:
        return
    image.opacify(opacity)
    image.draw_to_origin(x, y)
    image.draw_to_origin(x + image.w, y)
    image.opacify(1)


def draw_background(stage, camera, rain=0, after_far=None):
    for i, (path, parallax) in enumerate(config.STAGES[stage]['background']):
        draw_layer(path, parallax, camera, scroll_y=stage == config.MIDBOSS_STAGE and i == 1)
        if rain > 0 and stage == config.AMBUSH_STAGE:
            draw_layer(config.RAIN_BACKGROUND[i], parallax, camera, rain)
        if i == 0 and after_far:
            after_far(camera)


class Lightning:
    """스테이지 1 매복을 클리어한 뒤 그 스테이지가 끝날 때까지 빗속 하늘에 이따금 치는 번개."""

    def __init__(self, player, chunks):
        self.player = player
        self.chunks = chunks
        # 다음 번개까지 남은 시간. 번개가 칠 때가 아니면 None이다.
        self.wait = None
        # 마지막 번개가 친 뒤 지난 시간. 번쩍임이 다 사라졌으면 None이다.
        self.time = None
        self.image = None
        self.flip = ''
        # 원경과 같은 비율로 흐르도록 원경 좌표로 기억한다.
        self.far_x = 0

    def update(self, dt):
        if self.time is not None:
            before = self.time
            self.time += dt
            # 창이 열려 카메라가 멈춘 동안에는 흔들림이 쌓이지 않게 한다.
            if before < config.LIGHTNING_THUNDER_DELAY <= self.time and not self.player.window:
                self.player.camera.shake(*config.LIGHTNING_THUNDER_SHAKE)
                sound.play('thunder')
            if self.time >= self.end_time():
                self.time = None
        route = self.player.route
        if self.chunks.ambush != 'done' or self.player.stage != config.AMBUSH_STAGE or (route and route.indoors()):
            self.wait = None
            return
        if self.wait is None:
            self.wait = config.LIGHTNING_FIRST_DELAY
        self.wait -= dt
        if self.wait <= 0:
            self.strike()
            self.wait = random.uniform(*config.LIGHTNING_INTERVAL)

    def strike(self):
        self.time = 0
        self.image = get_image(random.choice(config.LIGHTNING_BOLTS))
        self.flip = random.choice(('', 'h'))
        self.far_x = random.uniform(*config.LIGHTNING_X) + self.player.camera.x * self.parallax()

    def parallax(self):
        return config.STAGES[config.AMBUSH_STAGE]['background'][0][1]

    def end_time(self):
        return config.LIGHTNING_FLASH[-1][0] + max(config.LIGHTNING_BOLT_FADE, config.LIGHTNING_GLOW_FADE)

    def brightness(self, fade):
        if self.time is None:
            return 0
        for end, value in config.LIGHTNING_FLASH:
            if self.time < end:
                return value
        last_end, last_value = config.LIGHTNING_FLASH[-1]
        return max(0, last_value * (1 - (self.time - last_end) / fade))

    def draw_bolt(self, camera):
        opacity = self.brightness(config.LIGHTNING_BOLT_FADE)
        if opacity <= 0:
            return
        image = self.image
        w, h = image.w * config.SPRITE_SCALE, image.h * config.SPRITE_SCALE
        x = self.far_x - camera.x * self.parallax()
        image.opacify(opacity)
        # 줄기 위쪽이 화면 위 끝에 닿게 그린다.
        image.composite_draw(0, self.flip, x, config.SCREEN_H - h / 2, w, h)
        image.opacify(1)

    def draw_glow(self):
        opacity = self.brightness(config.LIGHTNING_GLOW_FADE) * config.LIGHTNING_GLOW_OPACITY
        if opacity <= 0:
            return
        image = get_image(config.LIGHTNING_GLOW)
        image.opacify(opacity)
        image.draw_to_origin(0, 0, config.SCREEN_W, config.SCREEN_H)
        image.opacify(1)


class RainLayer:
    def __init__(self, spec):
        path, count, self.speed_range, self.opacity, self.parallax = spec
        self.image = get_image(path)
        # 화면 좌표의 [x, y, 낙하 속도]. 처음에는 화면 전체에 흩어 둔다.
        self.drops = [[random.uniform(0, config.SCREEN_W), random.uniform(0, config.SCREEN_H), random.uniform(*self.speed_range)]
                      for _ in range(count)]

    def update(self, dt, camera_dx, floor=0, on_land=None):
        for drop in self.drops:
            drop[0] = (drop[0] + config.RAIN_WIND * drop[2] * dt - camera_dx * self.parallax) % config.SCREEN_W
            drop[1] -= drop[2] * dt
            if drop[1] < floor:
                if on_land:
                    on_land(drop[0])
                drop[0] = random.uniform(0, config.SCREEN_W)
                drop[1] += config.SCREEN_H - floor
                drop[2] = random.uniform(*self.speed_range)

    def draw(self, amount, camera):
        image = self.image
        w, h = image.w * config.SPRITE_SCALE, image.h * config.SPRITE_SCALE
        image.opacify(self.opacity)
        # 비가 그치거나 시작할 때는 빗줄기 수로 세기를 조절한다.
        for x, y, _ in self.drops[:int(len(self.drops) * amount)]:
            image.draw(x - camera.offset_x, y - camera.y, w, h)
        image.opacify(1)


class Rain:
    """스테이지 1 매복이 다가오면 내리기 시작해 그 스테이지가 끝날 때까지 이어지는 비."""

    def __init__(self, player, chunks):
        self.player = player
        self.chunks = chunks
        # 0이면 맑고 1이면 비가 가장 세다. 배경도 이 비율만큼 흐린 그림으로 바뀐다.
        # 매복을 이미 끝낸 상태로 시작하는 테스트에서는 처음부터 비가 쏟아지게 둔다.
        self.amount = 1 if chunks.ambush == 'done' and player.stage == config.AMBUSH_STAGE else 0
        self.last_camera_x = player.camera.base_x
        self.far = RainLayer(config.RAIN_FAR)
        self.near = RainLayer(config.RAIN_NEAR)
        self.splash = Strip('assets/bg/rain_splash.png', 8)
        # 땅에 떨어져 튀는 물방울의 [월드 x, 지난 시간].
        self.splashes = []
        self.lightning = Lightning(player, chunks)

    def update(self, dt):
        self.lightning.update(dt)
        raining = self.chunks.ambush != 'ahead' and self.player.stage == config.AMBUSH_STAGE
        step = dt / config.RAIN_FADE_TIME
        self.amount = min(1, self.amount + step) if raining else max(0, self.amount - step)
        # 지붕 아래에서는 빗소리가 먹먹하게 줄어든다.
        sound.set_rain(self.amount * (config.RAIN_INDOOR_VOLUME if self.indoors() else 1))
        camera = self.player.camera
        camera_dx = camera.base_x - self.last_camera_x
        self.last_camera_x = camera.base_x
        self.far.update(dt, camera_dx)
        self.near.update(dt, camera_dx, config.GROUND_TOP, self.add_splash)
        for splash in self.splashes:
            splash[1] += dt
        self.splashes = [splash for splash in self.splashes if splash[1] * config.RAIN_SPLASH_FPS < self.splash.count]

    def add_splash(self, screen_x):
        if random.random() < self.amount:
            self.splashes.append([screen_x + self.player.camera.base_x, 0])

    def indoors(self):
        # 성 안은 지붕 아래라 빗줄기를 그리지 않는다. 바깥 날씨는 그대로라 밖으로 나오면 곧바로 빗속이다.
        route = self.player.route
        return route is not None and route.indoors()

    def draw_far(self, camera):
        if self.amount > 0 and not self.indoors():
            self.far.draw(self.amount, camera)

    def draw(self, camera):
        if self.amount <= 0 or self.indoors():
            return
        self.near.draw(self.amount, camera)
        bottom = config.GROUND_TOP + self.splash.image.h * config.SPRITE_SCALE / 2
        for x, time in self.splashes:
            self.splash.draw(int(time * config.RAIN_SPLASH_FPS), x - camera.x, bottom - camera.y, self.near.opacity)


class Background:
    def __init__(self, player, rain):
        self.player = player
        self.rain = rain
        # 스테이지 2 중간 보스전의 밤하늘이 덮은 정도. 마녀의 마법으로 한순간에 바뀌고, 싸움이 끝나면 서서히 걷힌다.
        self.sky = 0
        # 마녀가 위로 도망치고 발판을 등반할 때 깔리는 달·구름 밤하늘과 정상 부근의 안개 농도.
        self.clouds = 0
        self.fog = 0
        self.climb_ratio = 0
        self.sky_time = 0

    def update(self, dt):
        self.sky_time += dt
        if self.player.midboss:
            self.sky = 1
        else:
            self.sky = max(0, self.sky - dt / config.MIDBOSS_SKY_FADE)
        if self.player.stage != config.MIDBOSS_STAGE:
            self.clouds = 0
            self.fog = 0
            self.climb_ratio = 0
            return
        climb = self.player.climb
        if self.rain.chunks.climb_done:
            clouds_target = 1
            fog_target = 1
        elif climb and climb.state in ('climb', 'summit'):
            if climb.state == 'summit':
                ratio = 1
            else:
                height = max(self.player.camera.base_y, self.player.y - config.GROUND_TOP)
                ratio = max(0, min(1, height / climb.shift))
            self.climb_ratio = max(self.climb_ratio, ratio)
            clouds_target = min(1, 0.25 + 0.75 * self.climb_ratio / config.CLIMB_CLOUDS_END)
            fog_span = config.CLIMB_FOG_END - config.CLIMB_FOG_START
            fog_target = max(0, min(1, (self.climb_ratio - config.CLIMB_FOG_START) / fog_span))
        else:
            clouds_target = 0
            fog_target = 0
        step = dt / config.CLIMB_BG_FADE
        self.clouds = move_toward(self.clouds, clouds_target, step)
        self.fog = move_toward(self.fog, fog_target, step)

    def draw_fx_bg(self, fx_name, opacity):
        image, data = load_fx_sheet(fx_name)
        frames = data['frames']
        r = frames[int(self.sky_time * data['meta']['pixelfx']['fps']) % len(frames)]['frame']
        image.opacify(opacity)
        image.clip_draw_to_origin(r['x'], image.h - r['y'] - r['h'], r['w'], r['h'], 0, 0, config.SCREEN_W, config.SCREEN_H)
        image.opacify(1)

    def draw_after_far(self, camera):
        # 번개 줄기는 원경 하늘 앞, 근경 나무와 폐허 뒤에 친다.
        self.rain.lightning.draw_bolt(camera)
        # 밤하늘은 원경만 덮는다. 근경 바위는 그 앞에서 계속 흘러가 앞으로 날아가는 것이 보인다.
        if self.sky > 0:
            self.draw_fx_bg(MIDBOSS_SKY_FX, self.sky)

    def draw(self, camera):
        if self.player.hideout and self.player.hideout.is_inside():
            self.player.hideout.draw_scenery(camera)
            return
        # 등반으로 달·구름 밤하늘이 완전히 덮으면 떠 있는 신사·근경 바위 없이 밤하늘만 그린다.
        if self.clouds < 1:
            draw_background(self.player.stage, camera, self.rain.amount, self.draw_after_far)
        if self.clouds > 0:
            self.draw_fx_bg(CLIMB_CLOUDS_FX, self.clouds)
        if self.fog > 0:
            self.draw_fx_bg(CLIMB_FOG_FX, self.fog)
        self.rain.lightning.draw_glow()
        self.rain.draw_far(camera)
        if self.player.route:
            self.player.route.draw_scenery(camera)
