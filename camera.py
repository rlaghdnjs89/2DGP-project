import random

import config
import settings


class Camera:
    def __init__(self):
        self.base_x = 0
        self.base_y = 0
        self.bg_y = 0
        self.x = 0
        self.y = 0
        self.shake_time = 0
        self.shake_total = 1
        self.shake_amp = 0
        self.offset_x = 0
        self.offset_y = 0

    def follow(self, target, dt):
        if target.camera_locked():
            return
        # 평소에는 플레이어와 같은 속도로 움직여 간격이 없고, 일섬으로 벌어진 간격만 서서히 줄인다.
        step = target.speed() * dt
        # 중간 보스전에서는 플레이어가 화면 안을 날아다니므로 따라가지 않고 달리는 속도로만 흐른다.
        gap = 0 if target.midboss else target.x - config.PLAYER_SCREEN_X - (self.base_x + step)
        move = step + gap * min(1, config.CAMERA_CATCH_UP * dt)
        floor = target.camera_floor()
        if floor is None:
            # 보스전 뒤에 플레이어가 기준 위치보다 뒤에 있어도 되감지 않고 따라올 때까지 기다린다.
            move = max(0, move)
        # 성문과 보스방 앞에서는 그림에 맞춰 멈추고, 성 안에서 뒤로 걸으면 복도 입구까지 되돌아간다.
        self.base_x = min(self.base_x + move, target.camera_limit())
        if floor is not None:
            self.base_x = max(self.base_x, floor)
        self.x = self.base_x + self.offset_x
        climb = target.climb
        if climb:
            climb.update_target()
            self.base_y += (climb.target_y - self.base_y) * min(1, config.CLIMB_CAMERA_CATCH_UP * dt)
            if target.gravity_dir > 0:
                top_floor = min(climb.shift, target.y - (config.SCREEN_H - config.PLAYER_H - config.CLIMB_TOP_MARGIN))
                self.base_y = max(self.base_y, top_floor)
            if climb.state == 'summit' and abs(climb.shift - self.base_y) < 1:
                self.base_y = climb.shift
        self.y = self.base_y + self.offset_y

    def rebase_y(self, shift):
        """정상 바닥에 오른 뒤 월드 높이를 GROUND_TOP으로 내린다. 배경 세로 위치는 이어지게 남긴다."""
        self.base_y -= shift
        self.y = self.base_y + self.offset_y
        self.bg_y += shift

    def update_shake(self, dt):
        self.shake_time = max(0, self.shake_time - dt)
        # 흔들림이 줄어들며 끝나야 다음 장면으로 자연스럽게 돌아온다.
        amp = self.shake_amp * self.shake_time / self.shake_total
        self.offset_x = random.uniform(-amp, amp)
        self.offset_y = random.uniform(-amp, amp)
        self.x = self.base_x + self.offset_x
        self.y = self.base_y + self.offset_y

    def shake(self, time, amp):
        if not settings.data['screen_shake']:
            return
        # 약한 흔들림이 진행 중인 큰 흔들림을 덮어쓰지 않게 한다.
        if amp * time < self.shake_amp * self.shake_time:
            return
        self.shake_time = time
        self.shake_total = time
        self.shake_amp = amp
