import random

import config
from sprite import Strip, get_image


def draw_layer(path, parallax, camera, opacity=1):
    image = get_image(path)
    # 이미지 두 장을 이어 그려 화면을 항상 덮는다. 정수로 맞춰 이음매에 틈이 생기지 않게 한다.
    x = -(int(camera.x * parallax) % image.w)
    image.opacify(opacity)
    image.draw_to_origin(x, 0)
    image.draw_to_origin(x + image.w, 0)
    image.opacify(1)


def draw_background(stage, camera, rain=0):
    for i, (path, parallax) in enumerate(config.STAGES[stage]['background']):
        draw_layer(path, parallax, camera)
        if rain > 0 and stage == config.AMBUSH_STAGE:
            draw_layer(config.RAIN_BACKGROUND[i], parallax, camera, rain)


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
        self.amount = 0
        self.last_camera_x = player.camera.base_x
        self.far = RainLayer(config.RAIN_FAR)
        self.near = RainLayer(config.RAIN_NEAR)
        self.splash = Strip('assets/bg/rain_splash.png', 8)
        # 땅에 떨어져 튀는 물방울의 [월드 x, 지난 시간].
        self.splashes = []

    def update(self, dt):
        raining = self.chunks.ambush != 'ahead' and self.player.stage == config.AMBUSH_STAGE
        step = dt / config.RAIN_FADE_TIME
        self.amount = min(1, self.amount + step) if raining else max(0, self.amount - step)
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

    def draw_far(self, camera):
        if self.amount > 0:
            self.far.draw(self.amount, camera)

    def draw(self, camera):
        if self.amount <= 0:
            return
        self.near.draw(self.amount, camera)
        bottom = config.GROUND_TOP + self.splash.image.h * config.SPRITE_SCALE / 2
        for x, time in self.splashes:
            self.splash.draw(int(time * config.RAIN_SPLASH_FPS), x - camera.x, bottom - camera.y, self.near.opacity)


class Background:
    def __init__(self, player, rain):
        self.player = player
        self.rain = rain

    def update(self, dt):
        pass

    def draw(self, camera):
        draw_background(self.player.stage, camera, self.rain.amount)
        self.rain.draw_far(camera)
