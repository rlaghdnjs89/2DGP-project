from pico2d import SDL_KEYDOWN, SDL_KEYUP, SDLK_ESCAPE, SDLK_q

import config
import dialogues
import game_framework
import game_world
import record
import result_mode
import sound
import title_mode
from background import Background, Rain
from camera import Camera
from chunk_manager import ChunkManager
from hideout import Hideout
from player import Player
from ui import HUD, draw_overlay, draw_text

PAUSE_OPACITY = 0.6
PAUSE_TITLE_SIZE = 60
PAUSE_MENU_SIZE = 24
# 스테이지별 달리기 구간의 배경음
RUN_MUSIC = ('run1', 'run2', 'run3')

player = None
camera = None
chunks = None
game_over_timer = None
paused = False
# 개발자 테스트로 시작할 (스테이지 번호, 원석 다음에 나올 것: 'run', 'ambush', 'lord', 'after_ambush', 'midboss', 'midboss_end', 'climb', 'run_climb', 'summit', 'maze', 'rampage', 'abyss', 'boss', 'dim_spring', 'dim_summer', 'dim_autumn', 'dim_winter', 'boss_end', 'gate', 'training'). 보통 시작이면 None이고, 결과 화면에서 재도전해도 그대로 쓴다.
dev_start = None
from_prologue = False
last_run = None
death_streak = 0
last_wakeup_line = ''


def init():
    global player, camera, chunks, game_over_timer, paused, from_prologue, last_wakeup_line
    paused = False
    game_world.clear()
    camera = Camera()
    stage, dev_goal = dev_start or (0, None)
    player = Player(camera, stage, intro=stage == 0 and dev_goal is None)
    chunks = ChunkManager(player, dev_goal)
    game_over_timer = None
    rain = Rain(player, chunks)
    game_world.add_object(Background(player, rain), game_world.LAYER_BACKGROUND)
    game_world.add_object(player, game_world.LAYER_PLAYER)
    # 근경 빗줄기는 캐릭터 앞에 내린다.
    game_world.add_object(rain, game_world.LAYER_EFFECT)
    game_world.add_collision_pair('player:ground', player, None)
    game_world.add_collision_pair('player:gate', player, None)
    # 같은 프레임에 닿으면 베기가 이기도록 피격 그룹보다 먼저 처리한다.
    game_world.add_collision_pair('sword:monster', None, None)
    game_world.add_collision_pair('sword:bullet', None, None)
    game_world.add_collision_pair('player:obstacle', player, None)
    game_world.add_collision_pair('player:monster', player, None)
    game_world.add_collision_pair('player:bullet', player, None)
    game_world.add_collision_pair('player:strike', player, None)
    game_world.add_collision_pair('player:wall', player, None)
    game_world.add_collision_pair('reflected:mage', None, None)
    game_world.add_collision_pair('reflected:shot', None, None)
    game_world.add_collision_pair('reflected:witch', None, None)
    game_world.add_collision_pair('shard:monster', None, None)
    wakeup_line = None
    if stage == 0 and dev_goal is None:
        game_world.add_object(Hideout(player, chunks), game_world.LAYER_WARNING)
        wakeup_line = dialogues.pick_wakeup_line(last_run, from_prologue, record.data['best_clear_time'] is not None, last_wakeup_line)
        last_wakeup_line = wakeup_line
        from_prologue = False
    game_world.add_object(HUD(player, chunks, wakeup_line), game_world.LAYER_UI)
    # 스테이지 3 폭주 게이지와 폭주 중 화면 가장자리 빛
    game_world.add_object(player.rampage, game_world.LAYER_UI)


def handle_event(event):
    global paused
    if player.window:
        player.window.handle_event(event)
        # 창을 연 동안 뗀 키가 눌린 채로 남지 않게 한다.
        if event.type == SDL_KEYUP:
            player.handle_event(event)
    elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE and game_over_timer is None:
        paused = not paused
        sound.set_paused(paused)
        sound.play('ui_select' if paused else 'ui_back')
    elif paused:
        if event.type == SDL_KEYDOWN and event.key == SDLK_q:
            record.save()
            game_framework.change_mode(title_mode)
            sound.play('ui_back')
        # 멈춘 동안 S를 떼어도 슬라이딩 입력이 눌린 채로 남지 않게 한다.
        elif event.type == SDL_KEYUP:
            player.handle_event(event)
    elif game_over_timer is None:
        player.handle_event(event)


def choose_music():
    """지금 장면에 맞는 배경음 이름. None이면 음악을 끄고 연출의 효과음만 들린다. 보스와 길목은 스스로 정한다."""
    if game_over_timer is not None or player.midboss_intro:
        return None
    if player.boss:
        return player.boss.music()
    if player.midboss:
        return 'midboss'
    if player.ambush:
        # 매복한 검사들과 마주 서는 동안은 빗소리와 천둥만 들린다.
        return 'lord' if player.ambush.state == 'fight' else None
    if player.lord:
        return 'lord'
    if player.abyss or player.eclipse:
        return 'abyss'
    if player.route:
        return player.route.music()
    if player.hideout and player.hideout.is_inside():
        return 'hideout'
    return RUN_MUSIC[player.stage]


def update(dt):
    global game_over_timer, last_run, death_streak
    if paused:
        return
    sound.play_music(choose_music())
    if player.window:
        game_world.update_layer(game_world.LAYER_EFFECT, dt)
        return
    if player.state is not player.wakeup_state and not (player.hideout and player.hideout.is_inside()):
        player.run_time += dt
    camera.update_shake(dt)
    # 멈춤 동안 로직만 쉬고 입력은 handle_event로 계속 받아 버퍼에 남는다.
    if player.hit_stop > 0:
        player.hit_stop -= dt
        return
    if game_over_timer is not None:
        game_over_timer -= dt
        if game_over_timer <= 0:
            result_mode.set_result(player)
            game_framework.change_mode(result_mode)
            return
        dt *= config.GAME_OVER_TIME_SCALE
    elif player.bullet_target:
        player.tick_bullet_time(dt)
        dt *= config.BULLET_TIME_SCALE
    elif player.clash:
        dt *= player.clash.tick(dt)
    elif player.cut_after_timer > 0:
        dt *= player.tick_cut_after(dt)
    elif player.slow_timer > 0:
        dt *= player.tick_slow_motion(dt)

    game_world.update(dt)
    game_world.handle_collisions()
    camera.follow(player, dt)
    chunks.update(camera, dt)
    if game_over_timer is None:
        top_limit = (max(camera.base_y, player.climb.target_y) if player.climb else camera.base_y) + config.SCREEN_H
        fell = player.get_bb()[3] < camera.base_y or (player.gravity_flip and player.get_bb()[1] > top_limit)
        # 스테이지 2 산정에서 결계 아래로 떨어지는 연출은 낙사가 아니다.
        fell = fell and not (player.route and player.route.holds_player())
        if not player.cleared and fell and player.god_mode:
            player.rescue_from_fall(top_limit)
            return
        dead = player.hp <= 0 and not player.god_mode
        if not player.cleared and (dead or fell) and player.try_revive(fell):
            return
        if player.cleared or dead or fell:
            game_over_timer = config.CLEAR_TIME if player.cleared else config.GAME_OVER_TIME
            sound.play('victory' if player.cleared else 'game_over')
            if dev_start is None:
                death_streak = 0 if player.cleared else death_streak + 1
                last_run = {
                    'cleared': player.cleared,
                    'stage': player.stage,
                    'boss': player.boss is not None,
                    'midboss': player.midboss is not None,
                    'fell': fell,
                    'upgraded': player.upgraded,
                    'run_time': player.run_time,
                    'death_streak': death_streak,
                }
        elif player.hp == 1:
            # 마지막 한 칸이 남으면 심장이 뛴다. 박동 간격은 sound.VOLUMES의 최소 간격이다.
            sound.play('heartbeat')


def draw():
    game_world.render(camera)
    if player.state is player.wakeup_state and player.wakeup_state.timer < config.WAKEUP_FADE_TIME:
        draw_overlay('assets/ui/black.png', 1 - player.wakeup_state.timer / config.WAKEUP_FADE_TIME)
    if paused:
        draw_overlay('assets/ui/black.png', PAUSE_OPACITY)
        x = config.SCREEN_W / 2
        draw_text(PAUSE_TITLE_SIZE, x, config.SCREEN_H * 0.6, '일시 정지', align=0.5)
        draw_text(PAUSE_MENU_SIZE, x, config.SCREEN_H * 0.45, 'ESC 계속     F11 전체화면     Q 타이틀', align=0.5)
