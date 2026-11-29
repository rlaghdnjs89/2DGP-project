"""스킬트리 스킬이 남기는 것: 참격의 검기(SwordWave)와 잔영 발도의 잔상(IaiEcho)."""
import config
import game_world
import record
from sprite import Effect

BULLET_CLEAR_FX_SCALE = 2
# 잔영이 벤 자리 앞뒤로 가로지르는 거리(px)
ECHO_SWEEP = 300


def nearby_monsters(player):
    return [monster for monster in game_world.collision_pairs['player:monster'][1] if not monster.IS_BOSS]


class SwordWave:
    """참격의 검기. 보는 쪽으로 곧게 날아가며 닿은 적을 벤다. 1단은 처음 닿은 적에서 사라지고, 2단부터는 꿰뚫는다.
    3단은 닿은 탄을 지우고, 참격 극의를 배웠으면 장애물까지 부순다. 숨은 마녀에게는 닿지 않는다."""

    def __init__(self, player, level):
        scale, ratio, distance = config.WAVE_LEVELS[level - 1]
        final = level == len(config.WAVE_LEVELS)
        if final and record.has_skill('wave3'):
            ratio = config.WAVE_FINAL_DAMAGE
        if record.has_skill('wave2'):
            ratio *= config.WAVE_MASTERY_DAMAGE
        self.player = player
        self.level = level
        self.boss_damage = record.stat('attack') * ratio
        self.clears_bullets = final
        self.breaks_obstacles = final and record.has_skill('wave3')
        self.dir = player.facing
        self.x = player.x + self.dir * config.PLAYER_W / 2
        self.y = player.y + config.PLAYER_H * 0.55
        self.distance = distance
        self.half_w = config.WAVE_HIT_W * scale / 2
        self.half_h = config.WAVE_HIT_H * scale / 2
        # 한 적은 한 번만 벤다.
        self.hit = []
        self.effect = Effect('skill-wave', self.x, self.y, scale=scale, flip=self.dir < 0, loop=True)
        game_world.add_object(self, game_world.LAYER_EFFECT)

    def update(self, dt):
        step = config.WAVE_SPEED * dt
        self.x += self.dir * step
        self.distance -= step
        self.effect.x = self.x
        self.effect.update(dt)
        for monster in game_world.collision_pairs['player:monster'][1][:]:
            if monster in self.hit or (monster.IS_BOSS and monster.hidden) or not game_world.collide(self, monster):
                continue
            self.hit.append(monster)
            monster.on_wave_hit(self)
            if self.level == 1:
                game_world.remove_object(self)
                return
        if self.clears_bullets:
            for bullet in game_world.collision_pairs['player:bullet'][1][:]:
                if game_world.collide(self, bullet):
                    left, bottom, right, top = bullet.get_bb()
                    game_world.remove_object(bullet)
                    game_world.add_object(Effect('hit-spark', (left + right) / 2, (bottom + top) / 2, scale=BULLET_CLEAR_FX_SCALE),
                                          game_world.LAYER_EFFECT)
        if self.breaks_obstacles:
            for obstacle in game_world.collision_pairs['player:obstacle'][1][:]:
                if game_world.collide(self, obstacle):
                    left, bottom, right, top = obstacle.get_bb()
                    game_world.remove_object(obstacle)
                    game_world.add_object(Effect('dirt-explosion', (left + right) / 2, bottom), game_world.LAYER_EFFECT)
                    self.player.camera.shake(*config.RAMPAGE_SMASH_SHAKE)
        if self.distance <= 0:
            game_world.remove_object(self)

    def draw(self, camera):
        self.effect.draw(camera)

    def get_bb(self):
        return self.x - self.half_w, self.y - self.half_h, self.x + self.half_w, self.y + self.half_h

    def handle_collision(self, group, other):
        pass


class IaiEcho:
    """잔영 발도. 칼을 넣은 뒤 파고들던 모습의 잔상이 벤 자리를 다시 가로지르고, IAI_ECHO_DELAY에 한 번 더 벤다.
    남은 적을 쓰러뜨리고 보스에게 공격력의 IAI_ECHO_DAMAGE배 피해를 더 준다."""

    def __init__(self, player, targets, target):
        self.player = player
        self.targets = targets
        left, bottom, right, top = target.get_bb()
        self.x = (left + right) / 2
        self.y = target.dash_y()
        self.cut_y = (bottom + top) / 2
        self.facing = player.facing
        self.time = 0
        self.cut = False

    def update(self, dt):
        self.time += dt
        if not self.cut and self.time >= config.IAI_ECHO_DELAY:
            self.cut = True
            game_world.add_object(Effect('skill-iai-cut', self.x, self.cut_y, scale=config.IAI_CUT_SCALE, flip=self.facing < 0),
                                  game_world.LAYER_EFFECT)
            self.player.camera.shake(config.DASH_SHAKE_TIME, config.DASH_SHAKE_AMP)
            for target in self.targets:
                self.player.iai_hit(target, config.IAI_ECHO_DAMAGE)
        if self.time >= config.IAI_ECHO_DELAY + config.IAI_ECHO_TIME:
            game_world.remove_object(self)

    def draw(self, camera):
        # 베기 직전 ECHO_TIME 동안 반투명한 잔상이 벤 자리를 뒤에서 앞으로 가로지른다.
        k = (self.time - (config.IAI_ECHO_DELAY - config.IAI_ECHO_TIME)) / config.IAI_ECHO_TIME
        if not 0 <= k <= 1:
            return
        x = self.x + self.facing * ECHO_SWEEP * (k - 0.5)
        self.player.art.draw('dash', 0, x - camera.x, self.y - camera.y, config.IAI_ECHO_OPACITY, self.facing < 0)
