"""스킬트리 스킬이 남기는 것: 참격의 불길(SwordWave)과 잔영 발도의 잔상(IaiEcho)."""
import config
import game_world
import record
import sound
from sprite import Effect
from ui import draw_text

BULLET_CLEAR_FX_SCALE = 2
# 잔영이 벤 자리 앞뒤로 가로지르는 거리(px)
ECHO_SWEEP = 300


def nearby_monsters(player):
    return [monster for monster in game_world.collision_pairs['player:monster'][1] if not monster.IS_BOSS]


class SwordWave:
    """참격의 불길. 발밑에서 보는 쪽으로 땅을 기어가며 처음 닿은 적 하나만 쓰러뜨리고(보스는 피해), 그 뒤에 닿는 일반 적은 기절시킨다.
    한 적에는 한 번만 닿는다. 지나간 자리에는 불길이 남아 사그라든다. 3단은 닿은 탄을 지우고, 참격 극의를 배웠으면 장애물까지 부순다.
    숨은 마녀에게는 닿지 않는다. 불길 그림은 스테이지(플레이어 모습)와 단마다 다르다."""

    def __init__(self, player, level):
        ratio, distance, hit_w, hit_h, stun_time = config.WAVE_LEVELS[level - 1]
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
        self.stun_time = stun_time
        self.dir = player.facing
        # 불길의 맨 앞 x와 불길이 기어가는 높이(시전한 발 높이). 불길 꼬리가 내리벤 자세를 덮지 않게 몸 앞에서 조금 떨어져 일어난다.
        self.x = player.x + self.dir * (config.PLAYER_W / 2 + config.WAVE_START_GAP)
        self.y = player.y
        self.distance = distance
        self.hit_w = hit_w
        self.hit_h = hit_h
        self.trail_time = config.WAVE_TRAIL_TIMES[level - 1]
        self.trail_left = config.WAVE_TRAIL_START
        # 쓰러뜨릴 적을 이미 만났는지. 그 뒤로 닿는 적은 기절한다.
        self.spent = False
        self.hit = []
        self.fx_name = f'wave-fire-s{player.art.stage + 1}-l{level}'
        self.effect = Effect(self.fx_name, self.x, self.y, scale=config.WAVE_FIRE_SCALE, flip=self.dir < 0, loop=True)
        game_world.add_object(self, game_world.LAYER_EFFECT)

    def update(self, dt):
        step = config.WAVE_SPEED * dt
        self.x += self.dir * step
        self.distance -= step
        self.effect.x = self.x
        self.effect.update(dt)
        self.trail_left -= step
        if self.trail_left <= 0:
            self.trail_left = config.WAVE_TRAIL_GAP
            game_world.add_object(WaveTrail(self.fx_name, self.x, self.y, self.dir, self.trail_time), game_world.LAYER_EFFECT)
        if self.level == len(config.WAVE_LEVELS):
            self.player.camera.shake(*config.WAVE_FINAL_RUMBLE)
        for monster in game_world.collision_pairs['player:monster'][1][:]:
            if monster in self.hit or (monster.IS_BOSS and monster.hidden) or not game_world.collide(self, monster):
                continue
            self.hit.append(monster)
            if not self.spent:
                self.spent = True
                monster.on_wave_hit(self)
            elif not monster.IS_BOSS:
                monster.on_wave_stun(self.stun_time)
        if self.clears_bullets:
            for bullet in game_world.collision_pairs['player:bullet'][1][:]:
                if game_world.collide(self, bullet):
                    left, bottom, right, top = bullet.get_bb()
                    game_world.remove_object(bullet)
                    game_world.add_object(Effect('hit-spark', (left + right) / 2, (bottom + top) / 2, scale=BULLET_CLEAR_FX_SCALE),
                                          game_world.LAYER_EFFECT)
                    sound.play_at('hit', (left + right) / 2, self.player.camera, 0.6)
        if self.breaks_obstacles:
            for obstacle in game_world.collision_pairs['player:obstacle'][1][:]:
                if game_world.collide(self, obstacle):
                    left, bottom, right, top = obstacle.get_bb()
                    game_world.remove_object(obstacle)
                    game_world.add_object(Effect('dirt-explosion', (left + right) / 2, bottom), game_world.LAYER_EFFECT)
                    self.player.camera.shake(*config.RAMPAGE_SMASH_SHAKE)
                    sound.play_at('rock_fall', (left + right) / 2, self.player.camera)
        if self.distance <= 0:
            game_world.remove_object(self)

    def draw(self, camera):
        self.effect.draw(camera)

    def get_bb(self):
        back = self.x - self.dir * self.hit_w
        return min(back, self.x), self.y, max(back, self.x), self.y + self.hit_h


class WaveTrail:
    """참격의 불길이 지나간 자리에 남아 작아지며 사그라드는 불길."""

    def __init__(self, fx_name, x, y, direction, life):
        self.effect = Effect(fx_name, x, y, scale=config.WAVE_TRAIL_SCALE, flip=direction < 0, loop=True)
        self.life = life
        self.time = 0

    def update(self, dt):
        self.time += dt
        self.effect.update(dt)
        k = 1 - self.time / self.life
        if k <= 0:
            game_world.remove_object(self)
            return
        self.effect.opacity = k
        self.effect.scale = config.WAVE_TRAIL_SCALE * (0.5 + 0.5 * k)

    def draw(self, camera):
        self.effect.draw(camera)


class WaveLevelText:
    """참격의 단이 오를 때 머리 위에 떠올랐다 사라지는 'n단' 글자."""

    def __init__(self, player, level):
        self.player = player
        self.text = f'{level}단'
        self.color = config.WAVE_LEVEL_COLORS[player.art.stage]
        self.time = 0

    def update(self, dt):
        self.time += dt
        if self.time >= config.WAVE_LEVEL_TEXT_TIME:
            game_world.remove_object(self)

    def draw(self, camera):
        rise = config.WAVE_LEVEL_TEXT_RISE * min(1, self.time / config.WAVE_LEVEL_TEXT_TIME * 2)
        player = self.player
        draw_text(config.WAVE_LEVEL_TEXT_SIZE, player.x - camera.x, player.y + config.PLAYER_H + 24 + rise - camera.y, self.text,
                  self.color, align=0.5)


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
            sound.play('iai_echo')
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
