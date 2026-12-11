SCREEN_W = 1280
SCREEN_H = 720
MAX_DT = 0.05
# pico2d 볼륨은 0~128이다.
SPRITE_SCALE = 2

SCROLL_SPEED = 400
GROUND_TOP = 120
CEILING_BOTTOM = SCREEN_H - GROUND_TOP

PLAYER_W = 60
PLAYER_H = 100
# 일섬 뒤에도 돌아오는 화면 왼쪽 1/4 위치 (DS-6)
PLAYER_SCREEN_X = SCREEN_W / 4
CAMERA_CATCH_UP = 6

JUMP_HEIGHT = 150
TIME_TO_APEX = 0.35
GRAVITY = 2 * JUMP_HEIGHT / TIME_TO_APEX ** 2
JUMP_SPEED = 2 * JUMP_HEIGHT / TIME_TO_APEX
FALL_GRAVITY_RATIO = 1.5
AIR_JUMPS = 1
INPUT_BUFFER = 0.12
# 발판 끝을 지나친 직후에도 땅 점프로 인정하는 유예 시간
COYOTE_TIME = 0.08
# 이보다 빠르게 떨어지다 땅에 닿아야 착지 소리를 낸다. 땅 위를 달리는 동안에도 매 프레임 착지 판정이 난다.
LAND_SOUND_SPEED = 300
# R(상단 막기)이나 F(중단 막기)를 짧게 눌러도 막는 최소 시간. 누르고 있으면 뗄 때까지 막는다.
GUARD_TIME = 0.3
# 검사를 처치한 마무리 베기(목 베기, 허리 베기)를 하는 시간. 그동안은 무적이다.
FINISH_TIME = 0.6
# 스테이지 1 시작 시 바닥에 누워 있다가 일어나는 연출 시간(누워 있는 시간, 일어나는 시간, 일어선 뒤 머무는 시간, 화면 페이드인)
WAKEUP_LIE_TIME = 0.45
WAKEUP_RISE_TIME = 0.9
WAKEUP_READY_TIME = 0.25
WAKEUP_FADE_TIME = 0.5

# 게임 시작 거처(동굴 내부 -> 검 장식 공간 -> 거처 앞마당 -> 스테이지 1 진입). 스테이지 1(x >= 0)과 겹치지 않게 음수 좌표에 둔다.
HIDEOUT_CAVE_X = -10000
HIDEOUT_FRONT_X = -5000
HIDEOUT_SPAWN_X = 175
HIDEOUT_WALK_SPEED = 300
HIDEOUT_CAVE_CEILING_Y = 445
HIDEOUT_CAVE_LEFT_MARGIN = 110
HIDEOUT_CAVE_EXIT_MARGIN = 110
HIDEOUT_FRONT_LEFT_MARGIN = 140
HIDEOUT_FRONT_SPAWN_X = 210
HIDEOUT_FRONT_REENTER_X = 250
HIDEOUT_ALTAR_X = 640
HIDEOUT_ALTAR_REACH = 120
HIDEOUT_STAGE_EXIT_MARGIN = 110
HIDEOUT_FADE_TIME = 0.3

SLIDE_MAX_TIME = 1.0
SLIDE_H = PLAYER_H * 0.5

STAGES = (
    # pattern_tiers는 달린 비율이 앞 값을 넘으면 그 등급에서 조각을 고른다. 없으면 직접 설계한 군도를 쓴다.
    # pattern_gap은 조각과 조각 사이의 빈 거리(px, 최소와 최대)다. 줄이면 쉴 틈이 줄어든다.
    # cliff_run_up은 낭떠러지 앞 평지에 까는 조각의 등급이다. None이면 평지를 비워 둔다.
    # manual_move가 True이면 자동 달리기 대신 A, D로 직접 좌우 이동한다.
    # spawn_monsters, spawn_boss가 False이면 해당 스테이지에서 일반 몬스터나 보스를 소환하지 않는다.
    # castle_route가 True이면 원석 뒤에 성문, 복도, 보스방이 차례로 나온다(castle_route.py).
    # sanctuary_route가 True이면 달리기 끝에 신사 입구, 회랑, 균열의 방, 무너진 회랑이 차례로 나온다(sanctuary_route.py).
    {'name': '무너지는 고성', 'gravity': 1.0, 'speed': 1.25, 'gold_rate': 1, 'manual_move': False,
     'spawn_monsters': True, 'spawn_boss': False, 'castle_route': True,
     # 매복(AMBUSH_PROGRESS 0.5) 뒤에는 중반 조각에 후반 조각을 섞어 올리다가 0.75부터 후반 조각만 쓴다.
     'pattern_tiers': ((0, ('easy',)), (0.1, ('easy', 'castle')), (0.3, ('castle',)), (0.5, ('castle', 'castle_rush')), (0.75, ('castle_rush',))),
     'pattern_gap': (260, 340), 'cliff_run_up': None,
     'low': ('assets/map/low_crate_big.png', 'assets/map/low_rock_big.png'), 'low_size': (84, 76), 'high': 'assets/map/high_pillar_phase1.png',
     'gate': 'assets/map/gate.png',
     'background': (('assets/bg/phase1_far.png', 0.1), ('assets/bg/phase1_near.png', 0.35)),
     'ground': 'assets/map/ground_phase1.png',
     'platform': 'assets/map/platform_phase1.png', 'platform_cap': 'assets/map/platform_cap_phase1.png', 'arena_platforms': ()},
    {'name': '무중력 균열', 'gravity': 0.6, 'speed': 1.25, 'gold_rate': 1.5, 'manual_move': False,
     'spawn_monsters': True, 'spawn_boss': True, 'castle_route': False, 'sanctuary_route': True,
     'pattern_tiers': (), 'pattern_gap': (420, 600), 'cliff_run_up': None,
     'low': ('assets/map/low_crate.png', 'assets/map/low_rock.png'), 'low_size': (60, 60), 'high': 'assets/map/high_pillar.png',
     'gate': 'assets/map/gate.png',
     'background': (('assets/bg/phase2_far.png', 0.1), ('assets/bg/phase2_near.png', 0.35)),
     'ground': 'assets/map/ground_phase2.png',
     'platform': 'assets/map/platform_phase2.png', 'platform_cap': 'assets/map/platform_cap_phase2.png',
     # 보스방 발판은 SANCTUARY_PLATFORMS에 둔다.
     'arena_platforms': ()},
    {'name': '폭주하는 심연', 'gravity': 1.0, 'speed': 1.75, 'gold_rate': 2, 'manual_move': False,
     'spawn_monsters': True, 'spawn_boss': True, 'castle_route': False, 'abyss_route': True,
     'pattern_tiers': ((0, ('normal',)), (0.3, ('normal', 'hard')), (0.65, ('hard',))),
     'pattern_gap': (420, 600), 'cliff_run_up': None,
     'low': ('assets/map/low_crate_phase3.png', 'assets/map/low_rock_phase3.png'), 'low_size': (60, 60), 'high': 'assets/map/high_pillar_phase3.png',
     'gate': 'assets/map/gate_phase3.png',
     'background': (('assets/bg/phase3_far.png', 0.1), ('assets/bg/phase3_near.png', 0.35)),
     'ground': 'assets/map/ground_phase3.png',
     'platform': 'assets/map/platform_phase3.png', 'platform_cap': 'assets/map/platform_cap_phase3.png', 'arena_platforms': ()},
)
STAGE_INVINCIBLE_TIME = 1.0
# 달린 시간으로 잰다. 보스전 시간은 세지 않는다.
STAGE_RUN_TIME = 90
GATE_W = 40

BULLET_TIME_SCALE = 0.2
BULLET_TIME_MAX = 3.0
SIMULTANEOUS_WINDOW = 0.15
# 힘을 모으는 시간은 charge-up 이펙트가 터지는 시점(meta.pixelfx.act.hits[0].t)을 쓴다.
CUT_FX_SCALE = 3
CUT_RUMBLE_AMP = 5
CUT_DIM_OPACITY = 0.7
# implosion 시트에서 빛이 터지는 시점(초). 힘을 다 모으는 순간에 맞춰 재생 속도를 정한다.
IMPLOSION_POP_TIME = 1.0
# 터진 뒤 이 시간 동안 0.15배속에서 원래 속도로 서서히 돌아온다.
CUT_AFTER_TIME = 0.9
CUT_AFTER_SCALE = 0.15
CUT_SHAKE_TIME = 0.8
CUT_SHAKE_AMP = 20
# impact-frame 시트 한 칸(320×180)을 화면보다 크게 그려 크게 흔들려도 가장자리가 드러나지 않게 한다.
IMPACT_FRAME_SCALE = 5
# 흑백 번쩍임이 터지는 장면을 오래 가리지 않게 느려진 시간을 감안해 빨리 재생한다.
IMPACT_FRAME_SPEED = 8

WALL_W = 120
WALL_WARNING_TIME = 1.5
# 불릿 타임 3초 동안 스크롤 속도 × 0.6초만큼 전진하므로 그보다 멀리서 시작해야 입력할 시간이 다 보장된다 (CT-6).
WALL_ENTRY_TIME = 0.7
ARENA_LENGTH = 2000
ARENA_WALL_OFFSET = 1300

ALTAR_CHUNK_LENGTH = 2200
# 원석이 화면에 들어올 때(플레이어 앞 960px) 앞 청크의 적이 모두 뒤에 있도록 청크 안쪽 깊이 둔다.
ALTAR_OFFSET = 1300
ALTAR_STOP_GAP = 130
ALTAR_SLOW_DISTANCE = 830
ALTAR_MIN_SPEED_RATIO = 0.15
ALTAR_COUNTDOWN = 3

# 내려찍기를 피하지 않고 베기와 일섬만 쓰면 HP 3칸으로는 이길 수 없는 값이다.
BOSS_HP = 600
# 스테이지 순서다. 처음 쓰러뜨릴 때와 다시 쓰러뜨릴 때의 골드.
BOSS_FIRST_GOLD = (200, 400, 800)
BOSS_REPEAT_GOLD = (100, 200, 400)
# 일섬 피해는 베기의 3배다.
DASH_DAMAGE_RATIO = 3
BOSS_W = 110
BOSS_H = 210
# 일섬 사거리(400)보다 멀리서 보스전을 시작해 카메라가 멈추기 전에는 일섬이 닿지 않게 한다.
BOSS_ENGAGE_GAP = 450
# 보스에 붙어 쓰러뜨려도 장벽까지 장벽이 있는 스테이지 1, 2의 스크롤 속도 × 0.6초(300px) 이상 남아 불릿 타임이 다 보장된다 (CT-6).
BOSS_WALL_GAP = 305
BOSS_INTRO_TIME = 1.2
BOSS_WALK_SPEED = 130
BOSS_ATTACK_RANGE = 230
BOSS_RECOVER_TIME = 1.2
# 공격 준비 동작 동안 흰 몸을 겹쳐 그려 빛나게 한다.
BOSS_GLOW_OPACITY = 0.5
BOSS_GLOW_SPEED = 18
# 첫 파동을 1단 점프로 넘으면 착지할 무렵 둘째 파동이 와 공중 점프를 써야 한다.
BOSS_WAVE_WINDUP = 0.6
BOSS_WAVE_INTERVAL = 0.55
BOSS_WAVE_RECOVER = 0.8
BOSS_WAVE_SPEED = 520
BOSS_WAVE_W = 50
BOSS_WAVE_H = 70
BOSS_WAVE_FX_SPEED = 1.5
BOSS_RAGE_HP_RATIO = 0.5
BOSS_RAGE_SPEED = 1.3
# 분노 중 돌진. 방패를 내밀고 준비한 뒤 보는 쪽 아레나 끝까지 달리고, 앞을 막은 플레이어에 부딪히면 멈춘다.
# 판정은 몸통과 같아 2단 점프로 머리 위를 넘어야 피한다. 속도에는 분노 배율(1.3)이 곱해진다.
BOSS_CHARGE_WINDUP = 0.8
BOSS_CHARGE_SPEED = 800
BOSS_CHARGE_RECOVER = 1.0
# 몸통 판정(BOSS_W)보다 앞으로 나온 방패 앞면까지의 거리. 달리는 그림에서는 100, 숙이며 멈추는 그림에서는 130까지 나온다.
# 돌진 판정은 달리는 그림에, 멈추는 자리는 멈춘 그림의 방패가 플레이어나 화면 끝을 덮지 않게 맞춘다.
BOSS_CHARGE_FRONT = 100
BOSS_CHARGE_STOP_FRONT = 130
# 달리는 동안 발뒤꿈치에서 dirt-explosion을 이 간격으로 작게 터뜨리고 화면을 흔든다. 박차고 나가는 자리에서는 크게 터뜨린다.
BOSS_CHARGE_DUST_INTERVAL = 0.14
BOSS_CHARGE_DUST_SCALE = 1
BOSS_CHARGE_DUST_SPEED = 1.5
BOSS_CHARGE_BURST_SCALE = 2
BOSS_CHARGE_SHAKE_AMP = 5
BOSS_CHARGE_STOP_SHAKE_AMP = 12
# 방패로 땅을 찍어 플레이어가 선 자리와 양옆(SPREAD)에서 바위를 솟게 한다. 시간은 pixelfx moves/earth-stomp의 act를 옮겨 왔다.
# 준비(windup) 0.5초 뒤 0.06초에 방패가 땅에 닿고, earth-stomp에서는 0.49초에 바위가 솟는다.
# 피할 시간을 늘려 방패가 땅에 닿은 뒤 WARNING초에 솟게 한다. 바닥 경고는 그동안 계속 보이고, 바닥은 솟기 0.34초 전부터 빛나며 갈라진다.
BOSS_QUAKE_WINDUP = 0.5
BOSS_QUAKE_STOMP = 0.06
BOSS_QUAKE_RAM = 0.49
BOSS_QUAKE_WARNING = 0.6
BOSS_QUAKE_RECOVER = 1.2
BOSS_QUAKE_SHAKE_TIME = 0.2
BOSS_QUAKE_SHAKE_AMP = 6
# 바위 사이(SPREAD - W = 140)에 서거나, 바위 높이(120)보다 높은 1단 점프(150)로 넘어 피한다.
BOSS_QUAKE_SPREAD = 230
BOSS_QUAKE_W = 90
BOSS_QUAKE_H = 120
# 분노 중 내려찍기는 망치가 떨어진 자리(몸 앞 106)에서 pixelfx nature/thorns 가시가 앞으로 차례로 솟는다.
# 가시마다 (원점에서 앞으로의 거리, 폭, 높이, 다 솟는 시간)이고 길이는 시트 픽셀이다. thorns 소스의 값을 옮겨 왔다
# (i번째 가시: 10 + 16i, 6 + 1.8i, 12 + 7.2i, 0.12 + 0.075i초에 솟기 시작해 0.11초 만에 다 솟음).
# 범위를 줄이려고 thorns의 span 옵션으로 가시 간격을 104에서 80으로 좁히고, 마지막 가시는 last 옵션으로 0.75배로 줄여 렌더링했다.
# 3배로 그리면 몸 앞 136~376에 높이 36~122로 솟고 마지막 가시는 108이다.
BOSS_THORN_SCALE = 3
BOSS_THORN_ORIGIN = 106
BOSS_THORNS = ((10, 6, 12, 0.23), (26, 7.8, 19.2, 0.305), (42, 9.6, 26.4, 0.38),
               (58, 11.4, 33.6, 0.455), (74, 13.2, 40.8, 0.53), (90, 11.25, 36, 0.605))
# HP가 다 닳으면 처형 연출로 쓰러진다. 보스가 무릎을 꿇는 동안(groggy 4프레임) 플레이어가 방패 앞에 나타나 칼을 들고,
# 다 꿇는 순간 내려쳐(cut 2번 프레임) 방패를 반으로 가른다. 방패가 떨어지고(break 8프레임) 고개를 숙이면 보스를 꿰뚫고 뒤로 지나가며 목을 벤다.
BOSS_EXEC_KNEEL_TIME = 0.5
BOSS_EXEC_SWING_TIME = 0.125
BOSS_EXEC_BREAK_TIME = 1.1
# 목을 벨 때는 방패 앞에서 보스 뒤(몸 뒤 LAND_X)로 곧장 지나간다. 목 없는 몸은 앞으로 엎어지므로 플레이어와 겹치지 않는다.
BOSS_EXEC_LAND_X = 170
# 목을 벤 뒤 SLOW_TIME초(실제 시간) 동안 시간이 SLOW_SCALE배에서 점점 제 속도로 돌아온다. 그동안 게임 시간은 약 0.6초 흘러
# 머리가 가장 높이 날아오르고 피가 다 솟을 때까지(사망 그림 6번째 프레임)를 느리게 보인다.
BOSS_EXEC_SLOW_TIME = 1.4
BOSS_EXEC_SLOW_SCALE = 0.15
# 처형 뒤 빛 획득 연출(boss.Ascension). 몸이 바닥에 닿으면(목을 벤 뒤 게임 시간 LIGHT_TIME, 사망 그림 13번째 프레임)
# 엎어진 몸통(몸 앞 BODY_X)에서 pixelfx holy/sunburst가 떠올라 계속 빛나고, FREE_TIME부터 플레이어가 A, D로 걸을 수 있다.
# 빛에서 REACH 안에서 F를 누르면 획득해, 빛이 ABSORB_TIME 동안 LIGHT_SCALE배에서 ABSORB_SCALE배로 작아지며 점점 빨라져 플레이어 가슴으로 빨려 들어간다.
# 다 들어가면 플레이어 자리에 holy/holy-pillar가 열리고, 빛줄기가 내리꽂히는 순간(그 뒤 PILLAR_HIT, 소스의 HIT)
# 스테이지 2 모습으로 바뀌며 장벽이 무너진다. 빛기둥이 걷히면(그 뒤 END_TIME, 소스의 LIFT) 다시 달린다.
ASCEND_BODY_X = 40
ASCEND_LIGHT_TIME = 1.1
ASCEND_LIGHT_Y = 40
ASCEND_LIGHT_SCALE = 2
ASCEND_FREE_TIME = 1.2
ASCEND_REACH = 70
ASCEND_PROMPT_SIZE = 24
ASCEND_PROMPT_Y = 110
ASCEND_ABSORB_TIME = 0.5
ASCEND_ABSORB_SCALE = 0.3
ASCEND_PILLAR_HIT = 0.66
ASCEND_END_TIME = 2.75
ASCEND_FLASH_OPACITY = 0.6
ASCEND_FLASH_TIME = 0.4
# 빛을 흡수하면 몸이 금빛으로 빛난다. 빛이 다가오는 동안 GLOW_START까지, 다 흡수한 뒤 빛줄기가 내리꽂힐 때까지 1까지 밝아지고,
# 모습이 바뀐 뒤 GLOW_FADE초 동안 사그라든다. 세기는 GLOW_PULSE만큼 맥동한다.
# 몸 뒤 여덟 방향 GLOW_RIM px에 금빛 실루엣을 깔아 테두리를 두르고, 몸 위에는 옅게 겹쳐 몸의 형태가 보이게 한다(tools/make_player_glow.py).
ASCEND_GLOW_START = 0.5
ASCEND_GLOW_FADE = 0.8
ASCEND_GLOW_PULSE = 0.3
ASCEND_GLOW_PULSE_SPEED = 14
ASCEND_GLOW_RIM = 2
ASCEND_GLOW_RIM_OPACITY = 1
ASCEND_GLOW_BODY_OPACITY = 0.3
# 거리는 보스 중심에서 플레이어 쪽으로 잰다. 방패 가운데는 몸 앞 40이다.
# 플레이어가 설 자리(앞 CUT_X, 뒤 LAND_X)가 화면이나 장벽 밖으로 나가지 않게 보스를 아레나 끝에서 MARGIN만큼 떨어뜨린다.
BOSS_EXEC_MARGIN = 200
BOSS_EXEC_CUT_X = 115
BOSS_EXEC_SHIELD_X = 40
BOSS_EXEC_BREAK_HIT_STOP = 0.15
BOSS_EXEC_BREAK_SHAKE_AMP = 10
BOSS_EXEC_FX_SPEED = 1.5
BOSS_EXEC_FX_SCALE = 2
# 개발자 테스트의 '수문장 처형'은 HP가 이만큼 남은 보스로 시작해 한 번 베면 쓰러진다.
BOSS_DEV_END_HP = 1
BOSS_GUARD_TIME = 2
BOSS_GROGGY_TIME = 1
BOSS_GROGGY_DAMAGE_RATE = 1.5
# 빈틈(내려찍기 뒤, 그로기) 밖에서는 갑옷이 피해를 줄인다. 초당 4번 베기만 반복하면 강화 없이도 10초 안에 끝나기 때문이다.
BOSS_ARMOR_DAMAGE_RATE = 0.4
BOSS_BLOCK_FX_SCALE = 3
BOSS_BLOCK_HIT_STOP = 0.06
BOSS_BLOCK_SHAKE_TIME = 0.12
BOSS_BLOCK_SHAKE_AMP = 4
# 내려찍기 판정. 높이는 1단 점프(150)로 넘을 수 있고, 뒤로 물러나 피할 수도 있다.
BOSS_STRIKE_TIME = 0.12
BOSS_STRIKE_REACH = 340
BOSS_STRIKE_H = 110
BOSS_STRIKE_WARNING_COLOR = (255, 70, 70)
BOSS_FX_SCALE = 4
# hammer-smash의 망치는 기준점 앞 21칸(4배로 84)에 떨어지고, 수문장 그림의 망치는 몸 앞 106에 떨어진다.
BOSS_SMASH_FX_X = 22
# hammer-smash의 멈춤 수치는 그대로 쓰면 내려찍을 때마다 흐름이 끊겨 줄여 쓴다.
BOSS_HIT_STOP_RATIO = 0.5
BOSS_FLASH_TIME = 0.08
BOSS_DEATH_FX_SCALE = 3
BOSS_DEATH_HIT_STOP = 0.2
BOSS_DEATH_SHAKE_TIME = 0.5
BOSS_DEATH_SHAKE_AMP = 14
BOSS_FIGHT_MOVE_SPEED = 360
# 충돌 판정이 경계를 포함하므로 맞닿지 않게 띄운다.
BOSS_CONTACT_GAP = 2
# 보스 몸통은 뚫지 못하고, 2단 점프로 머리보다 높이 뛰면 넘어갈 수 있다. 머리 위에 떨어지면 A, D를 누르지 않는 동안 가까운 쪽으로 미끄러져 내려온다.
BOSS_SLIDE_SPEED = 400

EXEC_HP = 1650
EXEC_W = 100
EXEC_H = 190
EXEC_WALK_SPEED = 320
EXEC_ATTACK_RANGE = 270
EXEC_RECOVER_TIME = 0.95
EXEC_GROGGY_TIME = 2.2
EXEC_GROGGY_DAMAGE_RATE = 1.5
# 빈틈(공격 뒤 recover, 그로기) 밖에서는 갑옷이 피해를 줄인다.
EXEC_ARMOR_DAMAGE_RATE = 0.40
# 대검 삼연격(하단 쓸기 -> 상단 베기 -> 대검 내려찍기). 점프(W)와 슬라이딩(S)으로 차례로 피한다.
EXEC_STRIKE_WINDUP = 0.56
EXEC_HIGH_WINDUP = 0.54
EXEC_CLEAVE_WINDUP = 0.62
EXEC_SWING_TIME = 0.14
EXEC_STRIKE_REACH = 290
EXEC_CLEAVE_REACH = 300
EXEC_LOW_H = 84
# 슬라이딩 높이(50)보다 위라 슬라이딩으로 지나갈 수 있다.
EXEC_HIGH_BOTTOM = 62
EXEC_HIGH_TOP = 260
EXEC_CLEAVE_H = 150
EXEC_STRIKE_FX_SCALE = 3.5
EXEC_STRIKE_FX_SPEED = 2.0
# 대검 내려찍기 + 불기둥 생성. 칼을 바닥에 박으며 가까운 충격파를 내고, 바깥으로 불기둥 3개가 차례로 솟는다.
EXEC_PILLAR_WINDUP = 0.60
EXEC_PILLAR_SLAM_TIME = 0.18
EXEC_PILLAR_AFTER = 0.92
EXEC_PILLAR_SLAM_REACH = 215
EXEC_PILLAR_SLAM_H = 125
EXEC_PILLAR_WARNING = 0.74
EXEC_PILLAR_HIT_TIME = 0.40
EXEC_PILLAR_SPREAD = 250
EXEC_PILLAR_COUNT = 3
EXEC_PILLAR_W = 96
EXEC_PILLAR_H = 380
# 대검 검기 파동(원거리 견제: 낮음/높음 2연발)
EXEC_WAVE_WINDUP = 0.56
EXEC_WAVE_GAP = 0.68
EXEC_WAVE_RECOVER = 0.80
EXEC_WAVE_SPEED = 490
# 대검 돌진 베기
EXEC_LUNGE_WINDUP = 0.72
EXEC_LUNGE_TIME = 0.34
EXEC_LUNGE_DIST = 380
EXEC_LUNGE_RECOVER = 0.95
EXEC_LUNGE_BOX_W = 135
EXEC_LUNGE_BOX_H = 105
# 폭주 전환(HP 50%): 대검이 산산조각 나고 맨주먹 격투 페이즈로 돌입한다.
EXEC_RAGE_HP_RATIO = 0.50
EXEC_SHATTER_BUILD_TIME = 0.75
EXEC_SHATTER_ROAR_TIME = 1.10
EXEC_RAGE_SPEED = 1.10
EXEC_RAGE_WALK_SPEED = 360
# 폭주 주먹 1: 질풍 3연권 (정권 -> 훅 -> 폭발 어퍼컷). 1·2타는 점프로 넘고 3타 어퍼컷은 뒤로 물러나 피한다.
EXEC_FIST_RANGE = 250
EXEC_FIST_WINDUP_1 = 0.56
EXEC_FIST_WINDUP_2 = 0.50
EXEC_FIST_WINDUP_3 = 0.60
EXEC_FIST_STRIKE_TIME = 0.14
EXEC_FIST_STEP_1 = 72
EXEC_FIST_STEP_2 = 80
EXEC_FIST_STEP_3 = 64
EXEC_FIST_REACH = 185
EXEC_FIST_H = 92
EXEC_UPPERCUT_REACH = 190
EXEC_UPPERCUT_H = 215
EXEC_FIST_RECOVER = 1.10
# 폭주 주먹 2: 유성 강하권 (상공 도약 -> 추적 -> 고정 -> 낙하 + 양방향 바닥 충격파)
EXEC_DIVE_WINDUP = 0.48
EXEC_DIVE_RISE_TIME = 0.28
EXEC_DIVE_TRACK_TIME = 0.62
EXEC_DIVE_LOCK_TIME = 0.48
EXEC_DIVE_FALL_TIME = 0.18
EXEC_DIVE_IMPACT_W = 176
EXEC_DIVE_IMPACT_H = 125
EXEC_DIVE_SHOCK_SPEED = 440
EXEC_DIVE_RECOVER = 1.20
# 폭주 주먹 3: 대지 분쇄 연타 (지면 1타 양방향 충격파 -> 2타 붉은 불기둥 4개)
EXEC_EARTH_WINDUP_1 = 0.56
EXEC_EARTH_GAP = 0.56
EXEC_EARTH_PILLAR_COUNT = 4
EXEC_EARTH_PILLAR_SPREAD = 240
EXEC_EARTH_RECOVER = 1.10
# 폭주 주먹 4: 심연 파동권 (압축 화염권탄 발사. 준비 동작 중 일섬으로 맞히면 파훼 그로기!)
EXEC_FIST_WAVE_WINDUP = 0.74
EXEC_FIST_WAVE_SPEED = 540
EXEC_FIST_WAVE_W = 96
EXEC_FIST_WAVE_H = 62
EXEC_FIST_WAVE_RECOVER = 0.90
EXEC_COUNTER_GROGGY = 1.45
# 최후의 일격(HP 15%): 불릿 타임 맞베기
EXEC_DUEL_HP_RATIO = 0.15
# 처치 연출(boss.Executor.fall). 보스는 화면 왼쪽에서 EXEC_FIN_BOSS_X에 서고, 플레이어는 오른쪽에서 주먹과 칼을 맞부딪힌다.
EXEC_FIN_BOSS_X = 500
EXEC_FIN_CLASH_TIME = 0.34
EXEC_FIN_CLASH_HIT_STOP = 0.05
EXEC_FIN_CLASH_SHAKE = (0.14, 7)
# 보스가 왼쪽 위로 뛰어오르는 거리와 높이(px), 그동안 플레이어가 웅크리는 자리(보스에서 오른쪽으로 px)
EXEC_FIN_LEAP_BACK = 90
EXEC_FIN_LEAP_HEIGHT = 190
EXEC_FIN_LEAP_TIME = 0.42
EXEC_FIN_PLAYER_X = 230
# 내리꽂는 주먹과 베어 올린 칼이 맞부딪히는 자리(플레이어 앞으로, 땅 위로 px)와 그때의 슬로 모션(실제 시간, 시간 배율)
EXEC_FIN_IMPACT_X = 70
EXEC_FIN_IMPACT_Y = 105
EXEC_FIN_DIVE_TIME = 0.16
EXEC_FIN_SLOW = (2.4, 0.1)
EXEC_FIN_IMPACT_HIT_STOP = 0.15
EXEC_FIN_IMPACT_SHAKE = (0.45, 14)
EXEC_FIN_IMPACT_FLASH = (0.45, 0.15)
# crit-hit은 기준점이 터지는 가운데보다 이만큼(그림 px) 아래에 있다.
EXEC_FIN_CRIT_SCALE = 2.4
EXEC_FIN_CRIT_PIVOT = 38
# 잘린 팔과 날아가는 몸(px/s, 앞이 +, 위가 +), 도는 빠르기(rad/s), 중력, 핏방울 간격(초)
EXEC_FIN_ARM_VELOCITY = (-70, 460)
EXEC_FIN_ARM_SPIN = 9
EXEC_FIN_FLY_VELOCITY = (-200, 260)
EXEC_FIN_FLY_SPIN = 2.2
EXEC_FIN_GRAVITY = 1400
EXEC_FIN_BLOOD_INTERVAL = 0.05
EXEC_FIN_LAND_SHAKE = (0.3, 10)
EXEC_FIN_DOWN_TIME = 0.75
EXEC_FIN_RISE_TIME = 0.4
# 일어나 남은 팔로 달려드는 시간과 빠르기. 다 달려들기 전에 플레이어가 초속발도로 몸 뒤 EXEC_FIN_IAI_PASS까지 지나친다.
# 뒤로 떨어져 눕는 윗몸과 겹치지 않을 만큼 멀리 지나친다.
EXEC_FIN_LUNGE_TIME = 0.42
EXEC_FIN_LUNGE_SPEED = 380
EXEC_FIN_IAI_PASS = 230
# 몸통이 갈릴 때의 흔들림과 슬로 모션, 보스전이 끝나기까지의 시간
EXEC_FIN_SPLIT_SHAKE = (0.4, 12)
EXEC_FIN_SPLIT_SLOW = (1.8, 0.2)
EXEC_FIN_SPLIT_TIME = 1.1
# 갈린 몸이 떨어지는 그림(exec_fin_upper_fall, exec_fin_lower_fall)의 프레임마다 머무는 시간. 다 재생하면 마지막 프레임(누운 몸)에 머문다.
# 윗몸은 첫 프레임에서 베기선을 따라 미끄러지고, 아랫몸은 첫 프레임에서 잠시 버티다 무릎이 꺾인다.
EXEC_FIN_UPPER_FALL = (0.3, 0.07, 0.07, 0.1, 0.08, 0.08)
EXEC_FIN_LOWER_FALL = (0.55, 0.07, 0.07, 0.08, 0.08, 0.08, 0.08)
# 바닥에 닿는 프레임
EXEC_FIN_UPPER_LAND_FRAME = 4
EXEC_FIN_LOWER_LAND_FRAME = 5
EXEC_FIN_LAND_DUST_SCALE = 1.1
EXEC_DUEL_DAMAGE_RATIO = 0.12

# 최종 보스(final_boss.FinalBoss): 프롤로그의 그림자 검사. 스테이지 3 보스를 쓰러뜨리면 심연의 옥좌에 나타난다.
# 그림은 256 칸을 1배로 그리며 발은 칸 아래에서 8칸 위다.
FINAL_HP = 1800
FINAL_W = 60
FINAL_H = 150
# 옥좌에 앉은 발의 자리(보스방 왼쪽 끝에서 x, 높이 y)
FINAL_THRONE = (640, 196)
# --- 등장 연출(초) ---
# 갈린 몸이 쓰러진 뒤 독백이 나오기까지, 독백, 그림자가 옥좌에 서서히 생겨나는 시간, 그림자가 본모습으로 바뀌는 시간, 바라보는 시간
FINAL_MONOLOGUE_DELAY = 0.6
FINAL_MONOLOGUE_TIME = 3.4
FINAL_MANIFEST_TIME = 2.6
FINAL_REVEAL_TIME = 0.7
FINAL_GAZE_TIME = 1.6
# 화면이 어두워졌다 밝아지는 시간과, 밝아진 뒤 고요한 시간
FINAL_FADE_TIME = 0.5
FINAL_STILL_TIME = 0.8
# 옥좌에서 일어나는 시간, 싸울 자리로 잔상을 남기며 내려서는 시간, 내려선 뒤 숨 고르는 시간(합쳐 1.4초)
FINAL_STAND_TIME = 0.85
FINAL_STEP_TIME = 0.2
FINAL_LAND_TIME = 0.35
# 칼을 바닥에 내리꽂는 시간과 꽂히는 순간, 화로가 붙고 배경이 바뀌는 시간
FINAL_SLAM_TIME = 0.8
FINAL_SLAM_HIT = 0.45
FINAL_IGNITE_TIME = 0.6
FINAL_IGNITE_SHAKE = (0.6, 16)
FINAL_IGNITE_FLASH = (0.75, 0.5)
FINAL_BANNER_TIME = 2.6
# 꺼진 화로의 불 밝기와 크기 배율
FINAL_DIM_FLAMES = 0.18
FINAL_DIM_FLAME_SCALE = 0.55
# 그림자가 생겨날 때 옥좌로 모여드는 보랏빛 연기(초당)
FINAL_SMOKE_RATE = 40
# --- 전투 ---
FINAL_RAGE_RATIO = 0.5
FINAL_RAGE_SPEED = 1.2
# 빈틈(recover, groggy)이 아닐 때 받는 피해 배율. 가만히 선 채(idle) 맞으면 칼로 막는다.
FINAL_ARMOR_RATE = 0.5
FINAL_IDLE_TIME = 0.55
FINAL_RECOVER_TIME = 0.8
FINAL_PATTERN = ('slash', 'wave', 'slash', 'iai', 'shield')
# 잔상을 남기며 순식간에 옮겨 가는 시간과 잔상이 남는 시간
FINAL_STEP_DASH = 0.12
FINAL_GHOST_TIME = 0.25
# 베기 연격: 플레이어 앞 FINAL_SLASH_GAP에 내려서서 예고 뒤 FINAL_SLASH_COUNT번 벤다. (닿는 거리, 높이)
FINAL_SLASH_GAP = 120
FINAL_SLASH_COUNT = 2
FINAL_SLASH_WINDUP = 0.42
FINAL_SLASH_STRIKE = 0.14
FINAL_SLASH_FOLLOW = 0.22
FINAL_SLASH_REACH = 170
FINAL_SLASH_H = 130
# 참격: 기를 모으는 시간, 보랏빛 불길이 땅을 기어가는 빠르기와 판정(폭, 높이). 폭주하면 두 번 날린다.
FINAL_WAVE_CHARGE = 0.95
FINAL_WAVE_RELEASE = 0.45
FINAL_WAVE_GAP = 0.5
FINAL_WAVE_SPEED = 620
FINAL_WAVE_W = 90
FINAL_WAVE_H = 60
FINAL_WAVE_SCALE = 2
# 초속발도: 사라진 뒤 플레이어 둘레에 베기선을 예고하고, 반대쪽에 나타나며 그 선을 벤다. (예고 시간, 베기선 반 폭, 높이)
FINAL_IAI_VANISH = 0.18
FINAL_IAI_MARK = 0.62
FINAL_IAI_HALF_W = 230
FINAL_IAI_H = 70
FINAL_IAI_PASS = 150
FINAL_IAI_CUT = 0.3
# 방어막: 켜져 있는 동안 베기를 튕겨 낸다.
FINAL_SHIELD_TIME = 2.0
FINAL_SHIELD_SCALE = 3.6
FINAL_GROGGY_TIME = 2.4
FINAL_GROGGY_DAMAGE_RATE = 1.4
# --- 잔상 섬광전(final_boss.FlashDuel) ---
# 두 검사가 잔상만 남기고 사라지면, 보스가 나타날 자리에 잔상이 비친다. W A S D로 조준선을 옮겨 제한 시간 안에 J로 맞받아친다.
# SPACE를 누르는 동안 조준선이 빨라진다. 회차가 지날수록 제한 시간이 줄고 잔상이 멀리 나타난다.
# 섬광전이 시작되는 HP 비율과, 차례마다 회차별 (제한 시간, 조준선에서 잔상까지 가장 짧은 거리, 가장 먼 거리)
FINAL_DUEL_HP = (0.72, 0.38)
FINAL_DUEL_ROUNDS = (
    ((1.9, 240, 400), (1.7, 280, 480), (1.5, 320, 560), (1.35, 360, 620), (1.25, 380, 660)),
    ((1.5, 300, 480), (1.38, 330, 540), (1.26, 350, 590), (1.16, 370, 620), (1.1, 390, 640), (1.04, 400, 660)),
)
FINAL_CURSOR_SPEED = 520
FINAL_CURSOR_BOOST = 1250
# 조준선이 잔상 가운데에서 이만큼 안에 있으면 맞받아친다.
FINAL_DUEL_RADIUS = 62
# 잔상 가운데가 나타날 수 있는 화면 안 영역(왼쪽, 아래, 오른쪽, 위)
FINAL_DUEL_AREA = (110, 190, 1170, 540)
# 빗나가게 베면 조준선이 이만큼 굳는다(초). J를 마구 누르지 못하게 한다.
FINAL_DUEL_WHIFF = 0.25
FINAL_DUEL_ENTER = 0.9
FINAL_DUEL_EXIT = 0.6
FINAL_DUEL_CLASH_TIME = 0.42
FINAL_DUEL_MISS_TIME = 0.5
# 이만큼 놓치면 섬광전이 끝나고 보스가 다시 싸운다. 맞받아칠 때마다 보스 HP를 이 비율만큼 깎고, 다 맞받아치면 그로기에 빠진다.
FINAL_DUEL_MAX_MISS = 2
FINAL_DUEL_HIT_DAMAGE = 0.02
FINAL_DUEL_DIM = 0.55
# 배경에 스치는 잔상 빛줄기 간격(초)
FINAL_DUEL_STREAK_GAP = 0.07
# --- 최후의 일격(초) ---
# 두 검사가 화면 양 끝(화로 안쪽)으로 물러나 서는 자리(보스방 왼쪽 끝에서 x)
FINAL_FIN_LEFT = 250
FINAL_FIN_RIGHT = 1030
FINAL_FIN_PART_TIME = 0.4
FINAL_FIN_CHARGE_TIME = 1.8
FINAL_FIN_RELEASE_TIME = 0.32
# 두 참격이 가운데에서 부딪히기까지의 시간
FINAL_FIN_WAVE_TIME = 0.42
FINAL_FIN_BURST_SHAKE = (0.7, 20)
FINAL_FIN_BURST_FLASH = (0.95, 0.6)
# 터지자마자 서로를 향해 질주해 지나치는 시간과, 지나쳐 멈추는 자리(보스방 왼쪽 끝에서 x)
FINAL_FIN_RUSH_TIME = 0.26
FINAL_FIN_PLAYER_END = 1000
FINAL_FIN_BOSS_END = 280
FINAL_FIN_CROSS_SLOW = (1.4, 0.12)
FINAL_FIN_HOLD_TIME = 1.4
FINAL_FIN_BLEED_TIME = 1.0
FINAL_FIN_DEATH_TIME = 1.2
FINAL_FIN_FADE_TIME = 2.2
FINAL_FIN_LINE_TIME = 3.6
FINAL_FIN_MOTE_RATE = 60

WITCH_HP = 1000
WITCH_W = 90
WITCH_H = 170
# 지면 위 높이. 땅에서 베면 닿지 않고, 저중력 점프(250px)나 발판에서는 닿는다.
WITCH_FLOAT_Y = 170
# 강림: 이 높이까지 떠올라 플레이어 위를 쫓다가(AIM), 자리를 굳히고(LOCK) 내리꽂힌 뒤 땅에 머문다(LAND).
WITCH_DESCENT_Y = 330
WITCH_DESCENT_RISE_SPEED = 600
# 보스전 플레이어 이동 속도(360)보다 빨라 달려서 떨쳐 내지 못하고, 자리를 굳힌 뒤에 비켜야 한다.
WITCH_DESCENT_TRACK_SPEED = 700
WITCH_DESCENT_AIM_TIME = 0.9
# 굳힌 뒤 떨어지는 0.21초까지 더해 약 0.5초 안에 착지 범위(220px) 밖으로 걸어 나갈 수 있다.
WITCH_DESCENT_LOCK_TIME = 0.3
WITCH_DESCENT_FALL_SPEED = 1600
WITCH_DESCENT_W = 220
WITCH_DESCENT_H = 70
WITCH_DESCENT_SHAKE_TIME = 0.25
WITCH_DESCENT_SHAKE_AMP = 8
WITCH_DESCENT_LAND_TIME = 1.4
WITCH_RETURN_SPEED = 250
# 스테이지 2 보스 진입 연출. 도망쳤던 빗자루 마녀가 위에서 날아와 균열의 마녀에게 울며 애원하고,
# 플레이어를 가리키며 처치해 달라고 호소한 뒤 달아나면 보스전이 시작된다.
WITCH_INTRO_SWOOP_TIME = 0.55
WITCH_INTRO_PLEAD_TIME = 1.75
WITCH_INTRO_POINT_TIME = 1.65
WITCH_INTRO_BOSS_REACT = 0.55
WITCH_INTRO_RETREAT_TIME = 0.6
WITCH_INTRO_OFFSET_X = -175
WITCH_INTRO_OFFSET_Y = 145
WITCH_INTRO_LETTERBOX_H = 56
WITCH_INTRO_LETTERBOX_TIME = 0.35
# 남은 HP가 이 비율까지 깎일 때마다 포털을 열고 추억의 차원(봄, 여름, 가을, 겨울 순)으로 도망친다.
WITCH_FLEE_HP = (0.75, 0.5, 0.3, 0.15)
WITCH_FLEE_SPEED = 420
WITCH_BLINK_FX_SCALE = 3
WITCH_REAPPEAR_IDLE_TIME = 2
# 균열의 마녀 기술. 도망친 횟수(flee_count)가 단계이고, 단계마다 기술 순서(WITCH_PATTERNS)와 세기(WITCH_PHASES)가 바뀐다.
# 'throw' 부적 부챗살, 'foxfire' 여우불, 'summon' 여우 정령, 'seal' 부적 결계, 'descent' 강림이다.
# 강림 뒤 땅에 머무는 동안이 가장 크게 벨 수 있는 틈이라 단계마다 두 번씩 넣는다.
WITCH_PATTERNS = (
    ('throw', 'descent', 'foxfire', 'descent'),
    ('summon', 'throw', 'descent', 'foxfire', 'descent'),
    ('foxfire', 'seal', 'descent', 'summon', 'throw', 'descent'),
    ('seal', 'throw', 'summon', 'descent', 'foxfire', 'seal', 'descent'),
    ('summon', 'seal', 'foxfire', 'descent', 'throw', 'seal', 'descent'),
)
# idle: 기술 사이에 떠서 쉬는 시간(초), talismans: 한 번에 날리는 부적 수, volleys: 부채를 휘두르는 횟수,
# foxfire: 여우불 수, foxes: 한 번에 부르는 여우 정령 수, seals: 부적 결계 수
WITCH_PHASES = (
    {'idle': 1.3, 'talismans': 3, 'volleys': 1, 'foxfire': 3, 'foxes': 1, 'seals': 2},
    {'idle': 1.2, 'talismans': 4, 'volleys': 1, 'foxfire': 3, 'foxes': 1, 'seals': 2},
    {'idle': 1.1, 'talismans': 5, 'volleys': 1, 'foxfire': 4, 'foxes': 2, 'seals': 3},
    {'idle': 1.0, 'talismans': 5, 'volleys': 2, 'foxfire': 4, 'foxes': 2, 'seals': 3},
    {'idle': 0.9, 'talismans': 6, 'volleys': 2, 'foxfire': 5, 'foxes': 2, 'seals': 3},
)
# 부채를 휘두르는 동작 길이(throw 7프레임, 12fps)와 부적이 손을 떠나는 때(초)
WITCH_THROW_TIME = 0.75
WITCH_THROW_RELEASE = 0.38
# 몸통 가운데에서 부채와 방울을 든 손까지(px). 마녀의 y는 판정 아래끝이다.
WITCH_HAND_X = 70
WITCH_HAND_Y = 130
WITCH_TALISMAN_SPEED = 340
# 부적 사이 각도(라디안). 플레이어 앞 500px에서 부적 사이 틈이 몸 폭보다 조금 넓다.
WITCH_TALISMAN_SPREAD = 0.2
WITCH_TALISMAN_SCALE = 3
WITCH_TALISMAN_SIZE = 28
# 여우불: 둘레를 도는 반지름(px)과 빠르기(라디안/초), 첫 발사까지 도는 시간, 하나씩 쏘는 간격, 다 쏜 뒤 쉬는 시간(초)
WITCH_FOXFIRE_ORBIT_R = 130
WITCH_FOXFIRE_ORBIT_SPEED = 3.2
WITCH_FOXFIRE_ORBIT_TIME = 0.9
WITCH_FOXFIRE_INTERVAL = 0.32
WITCH_FOXFIRE_RECOVER = 0.5
WITCH_FOXFIRE_SPEED = 400
# 쏜 뒤 이 시간 동안 초당 이 각도(라디안)까지 플레이어 쪽으로 휜다.
WITCH_FOXFIRE_HOMING = 0.4
WITCH_FOXFIRE_TURN = 2.4
WITCH_FOXFIRE_SCALE = 1.5
WITCH_FOXFIRE_SIZE = 30
# 여우 소환: 진을 플레이어에게서 띄우는 거리와 아레나 끝에서 띄우는 거리(px), 진에서 여우가 나오기까지의 시간,
# 소환진 이펙트 재생 속도, 시전 시간(초), 한 번에 살아 있을 수 있는 여우 수
WITCH_SUMMON_GAP = 330
WITCH_SUMMON_EDGE = 90
WITCH_SUMMON_DELAY = 1.0
WITCH_SUMMON_FX_SPEED = 2.2
WITCH_SUMMON_TIME = 0.9
WITCH_MAX_FOXES = 3
# 부적 결계: 기둥 폭과 높이, 부적 사이 간격(px), 붙은 뒤 터지기까지의 시간, 기둥 이펙트(foxfire-pillar)가 솟기까지 먼저 띄워 둘 시간, 판정 시간(초)
WITCH_SEAL_W = 90
WITCH_SEAL_H = 300
WITCH_SEAL_SPREAD = 230
WITCH_SEAL_WARNING = 1.1
WITCH_SEAL_ERUPT = 0.55
# 기둥이 하얗게 솟아 있는 동안 판정이 남는다.
WITCH_SEAL_HIT_TIME = 0.7
# 처치: 뒤로 젖혀지며 내려앉는 시간, 무릎 꿇은 채 머무는 시간(초), 무릎 꿇은 그림의 치맛자락이 바닥에 닿는 판정 아래끝 높이(px), 느린 시간(초)
WITCH_DEFEAT_TIME = 1.0
WITCH_DEFEAT_HOLD = 0.6
WITCH_KNEEL_Y = 36
WITCH_DEFEAT_SLOW_TIME = 0.8
# 흩어지기 시작하고 이만큼(초) 뒤에 빛이 떠오른다.
WITCH_LIGHT_DELAY = 0.5
# 마녀에게서 얻은 빛을 빨아들인 뒤 스테이지 3 모습으로 바뀌고 스킬 창이 뜰 때까지의 시간(초). 수문장(ASCEND_END_TIME)보다 짧게 끊는다.
WITCH_ASCEND_END_TIME = 1.9
# 첫 등장: 여우불이 모여드는 시간, 나타난 뒤 손가락질까지의 시간, 하얀빛이 걷히는 시간(초), 화면 번쩍임 세기와 시간, 흔들림
WITCH_APPEAR_GATHER = 1.3
WITCH_APPEAR_HOLD = 1.3
WITCH_APPEAR_WHITE_FADE = 0.4
WITCH_APPEAR_FLASH = 0.55
WITCH_APPEAR_FLASH_TIME = 0.35
WITCH_APPEAR_SHAKE = (0.45, 12)
# 마녀가 불러내는 여우 정령(fox_magic.SpiritFox)
SPIRIT_FOX_GOLD = 6
SPIRIT_FOX_W = 70
SPIRIT_FOX_H = 56
SPIRIT_FOX_SPEED = 260
SPIRIT_FOX_EMERGE_TIME = 0.35
SPIRIT_FOX_LIFE = 7
SPIRIT_FOX_POUNCE_RANGE = 230
SPIRIT_FOX_CROUCH_TIME = 0.45
SPIRIT_FOX_LEAP_SPEED = 520
SPIRIT_FOX_LEAP_TIME = 0.42
SPIRIT_FOX_LAND_TIME = 0.3
SPIRIT_FOX_POUNCE_COOLDOWN = 0.9
RIFT_PORTAL_GROW_TIME = 0.5
RIFT_PORTAL_SETTLE_TIME = 0.3
RIFT_PORTAL_BURST_SHAKE = (0.3, 8)
# 포털이 다 열린 뒤 플레이어 중심이 포털 중심에서 이 거리(px) 안에 있으면 F로 들어간다.
RIFT_PORTAL_REACH = 70
# 포털을 아레나 양 끝에서 이만큼 안쪽에 연다. 장벽이나 화면 밖에 열려 들어가지 못하는 일이 없게 한다.
RIFT_PORTAL_EDGE_GAP = 160
# 추억의 차원 공간. 청크 관리자는 카메라 왼쪽 밖의 물체를 지우고 오른쪽 끝에 다음 구간을 이으므로, 아레나와 멀리 떨어진 왼쪽에 둔다.
DIMENSION_X = -30000
DIMENSION_FADE_TIME = 0.5
# 날씨 효과(320x180을 4배로 그림)의 바닥이 지면 높이에 오도록 올려 그리는 높이.
DIMENSION_FLOOR_SHIFT = 88
# dimension-tear-{계절}(transitions/slash-wipe)는 14~32번 프레임에서 화면을 다 덮고, 33번 프레임부터 두 번째 칼날이 덮개를 가른다.
DIMENSION_TEAR_SWAP_FRAME = 20
DIMENSION_TEAR_SPLIT_FRAME = 33
DIMENSION_TEAR_SHAKE = (0.3, 8)
# 기믹을 풀고 균열이 열리기까지 쉬는 시간과, 균열(dimension-seam)의 바닥이 지면에서 떠 있는 높이, 베는 판정 크기.
DIMENSION_SEAM_DELAY = 0.8
DIMENSION_SEAM_Y = 16
DIMENSION_SEAM_W = 70
DIMENSION_SEAM_H = 190
# 추억의 차원 기믹(memories.py). 들어온 뒤 제목을 읽는 동안 기믹이 쉬고, 제목은 조금 더 남는다.
MEMORY_START_DELAY = 1.5
MEMORY_TITLE_TIME = 3.5
# 봄: 꿈속 동료(memories.COMRADE_WAVES)가 물결마다 양옆에서 나온다. 매복 검사(2번)보다 한 번 더 맞아야 쓰러지고,
# 나타날 때와 쓰러질 때 하는 말이 LINE_TIME 동안 머리 위에 뜬다.
SPRING_WAVE_DELAY = 1.2
SPRING_SPAWN_MARGIN = 90
SPRING_COMRADE_OPACITY = 0.88
SPRING_COMRADE_HP = 3
# 꿈속 동료의 첫 번째, 두 번째 베기는 게이지 절반 폭의 초록 칸이고, 마지막 베기는 SWORDSMAN_GAUGE_ZONE 폭이다.
SPRING_COMRADE_WIDE_ZONE = 0.5
SPRING_LINE_TIME = 2.8
# 여름: 반딧불을 SUMMER_GOAL마리 잡으면 풀린다. 한 번에 SUMMER_FIREFLY_MAX마리까지 떠 있다.
SUMMER_GOAL = 10
SUMMER_FIREFLY_MAX = 4
SUMMER_FIREFLY_SPAWN_TIME = 0.8
SUMMER_FIREFLY_SPEED = 70
# 지면 위 높이. 위쪽은 2단 점프나 일섬으로만 닿는다.
SUMMER_FIREFLY_HEIGHT = (150, 430)
SUMMER_FIREFLY_MARGIN = 90
SUMMER_FIREFLY_RISE_Y = 30
SUMMER_FIREFLY_SIZE = 44
# 그림자 손은 이 간격으로 플레이어 발밑에 경고를 띄우고, 경고 뒤 HIT 구간(초) 동안 움켜쥔다. 웅덩이가 먼저 열려 0.35초 뒤에 손이 솟는다.
SUMMER_HAND_INTERVAL = 1.7
SUMMER_HAND_WARNING = 0.5
SUMMER_HAND_HIT = (0.35, 1.75)
SUMMER_HAND_W = 160
SUMMER_HAND_H = 130
SUMMER_DARKNESS = 0.5
# 가을: 라운드마다 기억할 등불 순서의 길이. 등불 셋의 자리(차원 왼쪽 끝에서 잰 x, 지면 위 가운데 높이)는 맨땅, 2단 점프, 점프로 닿는다.
AUTUMN_ROUNDS = (3, 4, 5)
AUTUMN_ORB_SPOTS = ((260, 70), (640, 330), (1020, 190))
AUTUMN_ORB_R = 48
AUTUMN_ORB_DIM = 0.65
AUTUMN_ORB_LIT_SCALE = 1.25
AUTUMN_SHOW_TIME = 0.55
AUTUMN_SHOW_GAP = 0.3
AUTUMN_HIT_GLOW = 0.4
AUTUMN_PAUSE_TIME = 1.2
# 낙엽 귀신은 평소 이 간격으로 IDLE_MAX마리까지 깨어나고, 순서를 틀리면 MISTAKE마리가 더 깨어난다(최대 MAX마리).
AUTUMN_GHOST_INTERVAL = 7
AUTUMN_GHOST_IDLE_MAX = 2
AUTUMN_GHOST_MAX = 4
AUTUMN_MISTAKE_GHOSTS = 2
AUTUMN_GHOST_SPEED = 70
AUTUMN_GHOST_SWAY = 14
AUTUMN_GHOST_SWAY_SPEED = 3
AUTUMN_GHOST_SIZE = 56
AUTUMN_GHOST_MARGIN = 70
AUTUMN_GHOST_HEIGHT = (180, 360)
# 겨울: 눈보라 정령 셋(차원 왼쪽 끝에서 잰 x)은 쳐낸 눈덩이에 WINTER_SPIRIT_HP번 맞으면 흩어진다.
WINTER_SPIRIT_X = (260, 700, 1060)
WINTER_SPIRIT_HP = 2
WINTER_SPIRIT_W = 70
WINTER_SPIRIT_H = 150
WINTER_SPIRIT_MUZZLE_Y = 140
WINTER_SPIRIT_DRIFT = 70
WINTER_SPIRIT_DRIFT_SPEED = 0.9
WINTER_SPIRIT_FLASH = 0.25
# 정령을 겹쳐 그릴 때 두 번째 장의 시각을 이만큼(초) 어긋나게 해 바람결이 촘촘해 보이게 한다.
WINTER_SPIRIT_LAYER_OFFSET = 0.5
WINTER_FIRST_THROW = 1.0
WINTER_THROW_STAGGER = 0.8
WINTER_THROW_INTERVAL = 2.4
WINTER_SNOWBALL_SPEED = 300
# 돌풍은 GUST_INTERVAL 동안 잠잠하다가 GUST_WARNING 뒤 GUST_TIME 동안 플레이어를 민다. 방향은 번갈아 바뀐다.
WINTER_GUST_INTERVAL = 6
WINTER_GUST_WARNING = 1
WINTER_GUST_TIME = 2.5
# 보스전 이동 속도(360)의 절반쯤이라 걸어서 버틸 수 있다.
WINTER_GUST_PUSH = 170
BLINK_FX_SPEED = 3

# 스테이지 2 중간 보스 전 중력 반전 구간. 바닥과 천장(공중 조각 또는 최상단)이 짧은 길이로 번갈아 생성되며 SPACE로 중력을 뒤집어 건넌다.
GRAVITY_FLIP_SPEED = 240
GRAVITY_FLIP_HINT_TIME = 3.0
# 공중 중간에 떠 있는 작은 천장 조각의 아랫면 높이 범위(px)와 등장 비율
GRAVITY_FLIP_FLOAT_Y = (430, 520)
GRAVITY_FLIP_FLOAT_CHANCE = 0.55
# 짧은 발판, 보통 발판, 약간 긴 발판의 길이 범위(px). 자주 반전하도록 전반적으로 짧고 불규칙하게 섞는다.
GRAVITY_FLIP_TIERS = ((200, 290), (330, 460))
GRAVITY_FLIP_RAPID_LEN = (200, 300)
# 점프(W), 슬라이딩(S), 까마귀 처치 구간 길이 범위(px)와 착지 뒤 첫 배치까지의 여유 거리
GRAVITY_FLIP_JUMP_LEN = (820, 960)
GRAVITY_FLIP_SLIDE_LEN = (600, 740)
GRAVITY_FLIP_CROW_LEN = (640, 860)
GRAVITY_FLIP_OBSTACLE_OFFSET = 270
GRAVITY_FLIP_CROW_GAP = 210
GRAVITY_FLIP_CROW_Y = 62
# 중력 반전 구간에서 오른쪽에서 날아와 플레이어를 공격하는 플라즈마 불꽃(pixelfx projectiles/plasma-shot)
PLASMA_FIRST_DELAY = 2.0
PLASMA_INTERVAL = (2.6, 4.0)
PLASMA_WARNING_TIME = 0.7
PLASMA_WARNING_BLINK = 22
PLASMA_SHOT_SPEED = 420
PLASMA_SHOT_W = 44
PLASMA_SHOT_H = 34
PLASMA_FX_SCALE = 1.5

# 스테이지 2의 중간 보스 '빗자루 마녀'. 달리기 구간을 이 비율만큼 달리면 나타난다.
# 버티는 동안에는 벨 수 없다. MIDBOSS_TIME초를 버티면 반격 단계가 열리고, 튕겨 낸 탄에 맞아 기절한 마녀를 불릿 타임에 J+K 동시 입력으로 베어 쓰러뜨린다.
# 놓치면 마녀는 달아난다. 버티는 시간은 달린 시간에 넣지 않는다.
MIDBOSS_STAGE = 1
MIDBOSS_PROGRESS = 0.5
MIDBOSS_TIME = 35
# 개발자 테스트의 '마녀 격파'는 버틸 시간을 이만큼만 남기고 시작한다.
MIDBOSS_DEV_END_TIME = 3
# 마녀를 벤 플레이어가 마녀 중심에서 이만큼 지나간 자리에 선다.
BROOM_CUT_PASS = 90
# 마녀를 벤 뒤 도망가는 연출. 비틀거리다 등반 구간 위에서 전기 마법을 걸고 위쪽 하늘로 달아난다.
BROOM_FLEE_STAGGER = 0.45
BROOM_FLEE_RECOIL = 60
BROOM_FLEE_LEAD_SPEED = 1100
BROOM_FLEE_ESCAPE = 0.9
BROOM_FLEE_ESCAPE_SPEED_Y = 950
MIDBOSS_INTRO_TIME = 1.5
# 마녀 등장 연출. 중력 반전 구간을 빠져나와 땅에 서면 화면이 멈추고 마녀가 날아 들어온다. 마녀가 손가락을 모아 마법을 걸면
# 화면이 픽셀 조각(pixelfx transitions/pixel-dissolve)으로 덮였다 걷히고, 덮인 동안 배경이 밤하늘로 바뀌며 바닥이 걷힌다.
MIDBOSS_SPELL_WINDUP = 0.8
# pixel-dissolve가 화면을 빈틈없이 덮고 있는 0.87~1.17초의 가운데.
MIDBOSS_DISSOLVE_COVER = 1.03
# 마녀전이 끝나면 밤하늘이 이 시간 동안 걷히며 스테이지 배경으로 돌아온다.
MIDBOSS_SKY_FADE = 1.0
# 마녀전에는 바닥을 걷어 내므로 플레이어는 화면 아래 끝(이 높이)까지 날 수 있고, 마녀의 공격도 여기까지 닿는다.
MIDBOSS_FLOOR_Y = 0
MIDBOSS_LEAVE_TIME = 1.2
# 중간 보스전 동안은 중력이 사라져 W, A, S, D로 화면 안을 날아다닌다.
FLY_SPEED = 480
# 마녀 앞까지만 날 수 있다. 오른쪽에서 들어오는 장벽과 파편이 닿기 전에 볼 시간이 남는다.
FLY_MAX_SCREEN_X = SCREEN_W - 290
# 탄막 사이를 빠져나갈 수 있도록 비행 중에는 몸 가운데만 맞는다.
FLY_HITBOX_W = 36
FLY_HITBOX_H = 60
# 버틸 시간이 절반 남으면 공격이 거세진다. 아래에서 값이 둘인 것은 (전반, 후반)이다.
MIDBOSS_RAGE_RATIO = 0.5
# 공격과 공격 사이에 쉬는 시간. 전기 장벽과 전기장은 겹치면 피할 길이 없어 하나씩만 나온다.
MIDBOSS_WAVE_REST = (1.0, 0.3)
MIDBOSS_FIRST_WAVE = 1.0
BROOM_SCREEN_X = SCREEN_W - 150
BROOM_HOVER_Y = 420
BROOM_HOVER_AMP = 180
BROOM_HOVER_SPEED = 0.8
# 마녀 그림의 중심에서 잰 손가락 끝의 위치다. 시전 그림에서 앞으로 찌른 프레임 기준이다.
BROOM_MUZZLE_X = -116
BROOM_MUZZLE_Y = 36
# 마녀는 다른 공격이 나오는 동안에도 이 간격(최소, 최대)으로 탄을 쏜다.
# 쏘기 전 BROOM_CAST_TIME초 동안 손가락을 들어 모으고, 쏜 뒤 BROOM_CAST_RECOVER초 동안 찌른 손을 거둔다.
BROOM_SHOT_INTERVAL = ((1.4, 2.2), (0.9, 1.5))
BROOM_CAST_TIME = 0.35
BROOM_CAST_RECOVER = 0.3
BROOM_SHOT_SPEED = 340
# 부채꼴 탄. 플레이어를 겨눈 탄을 가운데 두고 퍼진다. 500px 거리에서 탄 사이가 100px로, 비행 판정(60px)이 빠져나갈 수 있다.
BROOM_FAN_COUNT = (5, 7)
BROOM_FAN_SPREAD = 0.2
# 같은 방향으로 빠르기가 다른 탄을 쏴 차례로 닿게 한다.
BROOM_AIMED_SPEEDS = (300, 400, 500)
# 왼쪽으로 흩뿌리는 탄.
BROOM_SCATTER_COUNT = 6
BROOM_SCATTER_ANGLE = 0.6
BROOM_SCATTER_SPEED = (240, 420)
# 반짝이는 탄은 베면 REFLECTED_SPEED로 마녀 쪽으로 튕겨 나가고, 못 튕기는 탄(검은 탄, 균열 파편)에 닿으면 터진다.
# 터진 자리에서 이 반경 안의 못 튕기는 탄을 가까운 순서로 SPARK_BURST_MAX개까지만 지운다. 전기 장벽과 전기장은 지우지 못한다.
SPARK_BURST_RADIUS = 200
SPARK_BURST_MAX = 5
# 반격 단계. 탄막과 함정이 걷히고, 마녀는 운석을 떨어뜨리며 반짝이는 탄만 하나씩 플레이어를 겨눠 쏜다.
# 반격 단계에서 튕겨 낸 탄은 마녀를 쫓아가 맞고, BROOM_STUN_HITS번 맞은 마녀는 기절해 불릿 타임이 열린다.
BROOM_STUN_HITS = 5
# 반격을 알리는 동안은 공격하지 않는다.
COUNTER_START_DELAY = 1.5
COUNTER_SHOT_INTERVAL = (1.2, 1.8)
# 튕겨 낸 탄이 마녀에게 닿는 범위. 빗자루를 뺀 몸통이다.
BROOM_HIT_W = 110
BROOM_HIT_H = 170
# 운석은 위 왼쪽에서 비스듬히 날아와 바닥에 부딪힌다. 그때 플레이어가 있던 자리를 지나도록 겨누고, 떨어지기 전 METEOR_WARNING초 동안 지나갈 길이 깜빡인다.
METEOR_INTERVAL = (0.8, 1.3)
METEOR_WARNING = 0.6
METEOR_WARNING_BLINK = 24
METEOR_SIZE = 44
# 반격 단계의 별똥별 마법. 화면 가로 1/3쯤 되는 구역(플레이어 근처)을 STAR_FALL_WARNING초 동안 깜빡여 알린 뒤, 그 구역에 별똥별이 쏟아진다.
# 별 하나하나에 판정이 있어 구역을 빠져나가거나 별 사이로 피할 수 있다.
STAR_FALL_FIRST_DELAY = 2.5
STAR_FALL_INTERVAL = (3.2, 4.2)
STAR_FALL_WARNING = 1.0
STAR_FALL_WARNING_BLINK = 18
STAR_FALL_AIM_JITTER = 100
STAR_HIT_SIZE = 28
# 균열 파편 무리. 화면 오른쪽에서 무작위 높이로 쏟아진다.
# 잇달아 나오는 파편은 높이를 ORB_MIN_GAP 이상 벌려 세로로 늘어선 벽이 되지 않게 한다.
ORB_SIZE = 40
ORB_SPEED = (300, 560)
ORB_DRIFT = 60
ORB_MIN_GAP = 150
SWARM_TIME = 5
SWARM_INTERVAL = (0.14, 0.1)
# 무리가 끝난 뒤 남은 파편이 지나갈 시간.
SWARM_CLEAR_TIME = 1.5
# 전기 장벽. 틈 하나를 남기고 화면 높이를 막은 채 오른쪽에서 밀려온다.
# 다음 틈은 FENCE_SHIFT(최소, 최대)만큼 위나 아래에 있다. 장벽 사이 시간(후반 0.9초) 동안 540px를 움직일 수 있다.
FENCE_COUNT = (3, 4)
FENCE_SPEED = (340, 420)
FENCE_SPACING = (460, 380)
FENCE_GAP = 200
FENCE_SHIFT = (120, 280)
FENCE_W = 36
# 전기장. 화면 위아래에서 밀려 들어와 통로만 남기고 덮었다가 물러난다. 통로로는 파편이 날아온다.
# 화면 끝에 붙어 있으면 밀려오자마자 닿으므로, 덮일 자리를 경고 시간 동안 먼저 깜빡여 보여 준다.
PRESS_CORRIDOR = (240, 200)
PRESS_WARNING = 0.8
PRESS_WARNING_OPACITY = 0.3
PRESS_WARNING_BLINK = 18
PRESS_IN_TIME = 1.2
PRESS_HOLD_TIME = 2.6
PRESS_OUT_TIME = 0.6
PRESS_ORB_INTERVAL = 0.55
# 이보다 얕게 덮일 쪽은 내지 않는다.
PRESS_MIN_DEPTH = 30

# 스테이지 2 중간 보스 뒤의 수직 발판 등반 구간. 가로가 고정된 채 A, D와 W로 작은 발판을 밟고 올라가 아래에서 치솟는 전기를 피한다.
# 발판 등반 1차(수동)가 끝나는 진행 비율. 이후 자동 달리기 발판 등반이 1.0까지 이어진다.
CLIMB_PROGRESS_END = 0.75
# 카메라가 전기를 따라 올라갈 때 화면 아래쪽에 보이는 전기 높이(px)
CLIMB_ELECTRIC_SCREEN_H = 65
CLIMB_TOP_MARGIN = 40
# 착지한 발판 아래로 남겨 두는 화면 여유 높이(px). 위쪽 500px로 높은 천장 발판을, 아래쪽 220px로 복귀 발판을 미리 볼 수 있다.
CLIMB_VIEW_BELOW = 220
CLIMB_CAMERA_CATCH_UP = 9
# 마녀가 등반 구간 위에서 전기 마법을 거는 시간(초)과 화면 기준 위치(x, y)
CLIMB_CAST_TIME = 1.1
CLIMB_WITCH_POS = (980, 450)
# 등반 구간 배경 전환. 마녀가 위로 도망치고 올라갈수록 달과 구름 밤하늘로 자연스럽게 바뀌고,
# 정상에 가까워지면(CLIMB_FOG_START ~ CLIMB_FOG_END) 안개가 겹쳐 깔린다.
CLIMB_CLOUDS_END = 0.25
CLIMB_FOG_START = 0.65
CLIMB_FOG_END = 0.92
CLIMB_BG_FADE = 1.6
# 아래에서 올라오는 전기의 일정한 상승 속도(px/초)와 정상 도달 뒤 물러나는 속도
CLIMB_ELECTRIC_SPEED = 250
CLIMB_ELECTRIC_RETREAT = 900
# 치솟는 전기의 그림(chunk_manager.RiftElectric). 몸통 번개는 이 빠르기로 바뀌고, 윗면 띠는 옆으로 천천히 흐른다.
ELECTRIC_FPS = 12
ELECTRIC_DRIFT = 40
# 윗면 띠 아래로 몸통 타일이 시작되는 깊이(px). 띠의 아래쪽이 몸통 위로 녹아든다.
ELECTRIC_BODY_GAP = 24
ELECTRIC_GLOW_H = 90
# 윗면에서 튀어 오르는 불티의 간격(초), 오르는 속도(px/초), 수명(초)
ELECTRIC_SPARK_INTERVAL = 0.018
ELECTRIC_SPARK_SPEED = (60, 220)
ELECTRIC_SPARK_LIFE = (0.25, 0.6)
# 윗면에서 위로 솟는 긴 번개의 간격(초), 높이(px), 보이는 시간(초)
ELECTRIC_ARC_INTERVAL = (0.12, 0.35)
ELECTRIC_ARC_HEIGHT = (40, 110)
ELECTRIC_ARC_TIME = 0.16
# 마지막 발판 중심에서 정상 바닥 왼쪽 끝까지의 가로 거리, 높이 차, 정상 바닥 길이(px).
# 정상 바닥은 자동 질주 등반의 활주로를 겸해, 내려서서 1초 남짓 달리면 바로 첫 발판으로 뛴다.
CLIMB_SUMMIT_DX = 240
CLIMB_SUMMIT_DY = 340
CLIMB_SUMMIT_LENGTH = 900
# 앞 발판 중심에서 잰 (가로 이동 dx, 높이 차 dy, 발판 폭, 종류).
# 종류가 'floor'면 위로 점프해 밟는 일반 발판(윗면 기준), 'ceiling'이면 SPACE 중력 반전으로 아랫면에 거꾸로 착지하는 천장 발판(아랫면 기준)이다.
# 천장 발판에서는 거꾸로 선 시점에서 아래로 떨어질수록(월드 +y) 더 높은 천장 발판에 착지하며 올라가고, 마지막 천장에서 다시 SPACE로 반전해 일반 발판으로 복귀한다.
# 스테이지 2 저중력(0.6)에서 1단 점프 최대 높이는 250px, 2단 점프는 약 495px다.
CLIMB_STEPS = (
    # 구간 1: 정중력 도입 (1단 점프 상승)
    (290, 190, 150, 'floor'),
    (310, 200, 145, 'floor'),
    (310, 205, 145, 'floor'),
    (330, 210, 165, 'floor'),
    # 구간 2: 첫 번째 중력 반전 (SPACE로 높은 천장 착지 -> 천장을 따라 낙하하며 상승 -> SPACE로 일반 발판 복귀)
    (160, 440, 185, 'ceiling'),
    (260, 230, 170, 'ceiling'),
    (-230, 230, 165, 'ceiling'),
    (260, 240, 170, 'ceiling'),
    (260, 240, 175, 'ceiling'),
    (220, -160, 185, 'floor'),
    # 구간 3: 정중력 도약 (1단·2단 점프 교차 + 지그재그)
    (310, 205, 140, 'floor'),
    (420, 355, 140, 'floor'),
    (-220, 210, 140, 'floor'),
    (420, 360, 165, 'floor'),
    # 구간 4: 두 번째 중력 반전 (연속 천장 낙하 상승 + 지그재그 -> 안개 속에서 일반 발판 복귀)
    (160, 450, 185, 'ceiling'),
    (260, 240, 165, 'ceiling'),
    (260, 240, 165, 'ceiling'),
    (-230, 230, 165, 'ceiling'),
    (260, 240, 165, 'ceiling'),
    (260, 240, 175, 'ceiling'),
    (220, -160, 185, 'floor'),
    # 구간 5: 안개 속 최후의 정중력 질주 -> 정상
    (310, 210, 135, 'floor'),
    (430, 365, 135, 'floor'),
    (310, 215, 135, 'floor'),
    (420, 365, 140, 'floor'),
)

# 스테이지 2 수동 발판 등반 뒤의 자동 달리기 발판 등반 구간. A, D 없이 자동으로 달리며 점프·2단 점프·중력 반전을 섞어 올라간다.
AUTO_CLIMB_SPEED_SCALE = 1.3
AUTO_CLIMB_ACCEL_TIME = 0.4
AUTO_CLIMB_RUNWAY = 700
AUTO_CLIMB_HINT_TIME = 3.0
AUTO_CLIMB_VIEW_BELOW = 160
AUTO_CLIMB_SUMMIT_GAP = 640
AUTO_CLIMB_SUMMIT_DY = 330
AUTO_CLIMB_SUMMIT_LENGTH = 1600
# 앞 발판 오른쪽 끝에서 잰 (빈 간격 gap, 높이 차 dy, 발판 폭, 종류).
AUTO_CLIMB_STEPS = (
    # 구간 1: 자동 질주 도입 (1단 점프 -> 2단 점프)
    (410, 150, 200, 'floor'),
    (420, 165, 200, 'floor'),
    (640, 320, 230, 'floor'),
    (420, 155, 210, 'floor'),
    # 구간 2: 첫 중력 반전 상승 (천장 전환 -> 천장 낙하 상승 -> 천장 점프 -> 바닥 복귀)
    (130, 390, 220, 'ceiling'),
    (170, 195, 210, 'ceiling'),
    (610, 160, 240, 'ceiling'),
    (20, -195, 230, 'floor'),
    # 구간 3: 점프·2단 점프·중력 반전 교차
    (640, 330, 230, 'floor'),
    (130, 390, 220, 'ceiling'),
    (20, -190, 220, 'floor'),
    (420, 165, 200, 'floor'),
    (130, 390, 220, 'ceiling'),
    (170, 195, 220, 'ceiling'),
    (20, -190, 230, 'floor'),
    # 구간 4: 공중 연계 (점프 후 중력 반전 -> 천장 점프 -> 반전 후 공중 점프)
    (640, 330, 230, 'floor'),
    (310, 460, 250, 'ceiling'),
    (610, 160, 240, 'ceiling'),
    (480, -100, 260, 'floor'),
    # 구간 5: 질주 등반 마무리
    (420, 160, 200, 'floor'),
    (640, 335, 230, 'floor'),
    (130, 390, 220, 'ceiling'),
    (170, 195, 220, 'ceiling'),
    (20, -190, 230, 'floor'),
    # 구간 6: 스페이스바 연타 반전 구간 (짧은 발판 연속 왕복 상승 -> 정상)
    (105, 270, 140, 'ceiling'),
    (65, -210, 140, 'floor'),
    (105, 270, 140, 'ceiling'),
    (65, -210, 140, 'floor'),
    (105, 270, 135, 'ceiling'),
    (65, -210, 135, 'floor'),
    (100, 260, 135, 'ceiling'),
    (60, -200, 135, 'floor'),
    (100, 260, 130, 'ceiling'),
    (60, -200, 190, 'floor'),
)

# 개발자 테스트에서는 이만큼의 골드로 시작해 강화와 스킬을 모두 살 수 있다.
DEV_GOLD = 99_999_999

# 5단계 능력치의 공통 비용이다. 초반은 첫 모음으로 바로 살 수 있게 싸고 후반으로 갈수록 비싸다.
STAT_COSTS = (40, 80, 140, 220, 320)
STATS = {
    'hp': {'name': '체력', 'effect': '최대 HP +1', 'base': 3, 'step': 1, 'costs': (80, 200, 400), 'format': '{:.0f}칸'},
    'attack': {'name': '공격력', 'effect': '보스에게 주는 베기 피해 +3', 'base': 10, 'step': 3, 'costs': STAT_COSTS, 'format': '{:.0f}'},
    'attack_speed': {'name': '공격 속도', 'effect': '베기 후딜레이 -0.02초', 'base': 0.25, 'step': -0.02, 'costs': STAT_COSTS, 'format': '{:.2f}초'},
    'dash_recharge': {'name': '일섬 충전', 'effect': '충전 시간 -0.4초', 'base': 4.0, 'step': -0.4, 'costs': STAT_COSTS, 'format': '{:.1f}초'},
    'gold_gain': {'name': '골드 획득', 'effect': '얻는 골드 +10%', 'base': 0, 'step': 0.1, 'costs': STAT_COSTS, 'format': '+{:.0%}'},
}

# 스킬트리. 갈래마다 1단계는 처음부터, 2단계는 보스 1 처치 후, 3단계는 보스 2 처치 후에 열린다. requires가 있으면 그 스킬을 먼저 배워야 한다.
# slot은 같은 단계에 노드가 둘일 때 위아래 자리다. 값은 1단계 150~400G(스테이지 1을 한두 판 달려 모으는 골드),
# 2단계 400~700G(보스 1 첫 처치 200G와 스테이지 2의 1.5배 골드), 3단계 800~1000G(스테이지 3의 2배 골드와 보스 2 첫 처치 400G)로 잡았다.
SKILLS = {
    'wave': {'name': '참격 (K)', 'branch': 'sword', 'tier': 1, 'slot': 0, 'cost': 250, 'requires': None,
             'desc': 'K를 누르고 있으면 자세를 잡고 기를 모아 1단(0.35초), 2단(0.8초), 3단(1.3초)이 되고, 떼면 땅을 기는 불길을 내보낸다. '
                     '불길은 처음 닿은 적 하나만 쓰러뜨리고 그 뒤의 적은 기절시킨다. 단이 오를수록 불길이 크고 멀리 가며, 3단은 탄까지 지운다. '
                     '보스에게 공격력의 1, 2, 4배 피해. 쿨타임 1.5초.'},
    'wave2': {'name': '참격 숙련', 'branch': 'sword', 'tier': 2, 'slot': 0, 'cost': 500, 'requires': 'wave',
              'desc': '기를 모으는 시간이 40% 줄고, 검기가 보스에게 주는 피해가 1.5배가 된다.'},
    'wave3': {'name': '참격 극의', 'branch': 'sword', 'tier': 3, 'slot': 0, 'cost': 900, 'requires': 'wave2',
              'desc': '3단 참격이 돌과 상자, 가시 같은 장애물까지 부수며 날아가고, 3단 검기의 보스 피해가 공격력의 4배에서 7배가 된다.'},
    'iai': {'name': '초속발도 (L)', 'branch': 'iai', 'tier': 1, 'slot': 0, 'cost': 400, 'requires': None,
            'desc': '적 코앞(160px 안)에서 L로 눈 깜짝할 새 파고들어 베고 적 뒤에 선다. 칼을 칼집에 넣는 순간 적이 쓰러지고, '
                    '보스는 공격력의 6배 피해를 입는다. 파고들고 칼을 넣는 동안은 무적이다. 쿨타임 10초.'},
    'insight': {'name': '심안', 'branch': 'iai', 'tier': 1, 'slot': 1, 'cost': 150, 'requires': None,
                'desc': '검사와 해골, 꿈속 동료의 머리 위 타이밍 게이지에서 초록 칸이 1.5배 넓어져 베기를 맞히기 쉬워진다.'},
    'iai2': {'name': '발도 숙련', 'branch': 'iai', 'tier': 2, 'slot': 0, 'cost': 600, 'requires': 'iai',
             'desc': '초속발도의 쿨타임이 10초에서 6초로 줄고, 파고드는 길에 있는 적도 모두 함께 벤다.'},
    'iai3': {'name': '잔영 발도', 'branch': 'iai', 'tier': 3, 'slot': 0, 'cost': 1000, 'requires': 'iai2',
             'desc': '칼을 넣은 뒤 벤 자리에 잔상이 남아 한 번 더 벤다. 남은 적을 쓰러뜨리고 보스에게 공격력의 4배 피해를 더 준다.'},
    'shield': {'name': '방어막 (O)', 'branch': 'guard', 'tier': 1, 'slot': 0, 'cost': 300, 'requires': None,
               'desc': 'O로 2초 동안 몸 둘레에 방어막을 둘러 모든 피해를 막는다. 방어막에 닿은 탄은 사라진다. 쿨타임 20초.'},
    'bloodlust': {'name': '피의 갈망', 'branch': 'guard', 'tier': 1, 'slot': 1, 'cost': 150, 'requires': None,
                  'desc': '적을 10명이 아니라 6명 처치할 때마다 HP를 1칸 회복한다.'},
    'revive': {'name': '부활', 'branch': 'guard', 'tier': 2, 'slot': 0, 'cost': 700, 'requires': None,
               'desc': 'HP가 다 떨어지거나 낭떠러지에 떨어져도 한 판에 한 번 최대 HP의 1/3로 되살아난다. 낭떠러지에서는 빛과 함께 솟아오른다.'},
    'shield2': {'name': '반격 방어막', 'branch': 'guard', 'tier': 3, 'slot': 0, 'cost': 900, 'requires': 'shield',
                'desc': '방어막이 3초로 길어지고 쿨타임이 14초로 줄며, 방어막에 닿은 일반 적을 튕겨 쓰러뜨린다.'},
    'charge': {'name': '일섬 충전 +1', 'branch': 'move', 'tier': 1, 'slot': 0, 'cost': 250, 'requires': None,
               'desc': '일섬 최대 충전이 2회에서 3회로 늘어난다.'},
    'dive': {'name': '급강하', 'branch': 'move', 'tier': 1, 'slot': 1, 'cost': 200, 'requires': None,
             'desc': '공중에서 S로 수직 낙하한다. 착지 충격파(좌우 150px)로 지상 적을 처치하고, 보스에게는 베기 2배 피해를 준다.'},
    'blink': {'name': '점멸', 'branch': 'move', 'tier': 2, 'slot': 0, 'cost': 400, 'requires': None,
              'desc': '일섬 대상이 없으면 앞으로 200px 순간이동한다. 충전을 1회 쓰며 낭떠러지 보험이 된다.'},
    'air_jump': {'name': '허공 딛기', 'branch': 'move', 'tier': 3, 'slot': 0, 'cost': 800, 'requires': None,
                 'desc': '공중 점프를 한 번 더 할 수 있다. 3단 점프로 넓은 낭떠러지와 높은 발판을 넘는다.'},
}
BRANCH_NAMES = {'sword': '검술', 'iai': '발도', 'guard': '수호', 'move': '기동'}
# 겨울 차원 정령이 깨질 때의 얼음 파편 효과(ice-shatter)
SHATTER_FX_SPEED = 2.5
SHATTER_FX_SCALE = 1

# 참격. K를 누른 시간이 단마다 이 시간을 넘으면 1~3단이 된다. 참격 숙련은 시간에 MASTERY_CHARGE_RATE를 곱한다.
WAVE_CHARGE_TIMES = (0.35, 0.8, 1.3)
WAVE_MASTERY_CHARGE_RATE = 0.6
# 단마다 (보스 피해 배율(공격력에 곱한다), 기어가는 거리 px, 판정 너비와 높이 px, 뒤의 적이 기절하는 시간 초)
WAVE_LEVELS = ((1, 460, 70, 52, 1.2), (2, 680, 96, 78, 1.6), (4, 920, 130, 104, 2.0))
WAVE_MASTERY_DAMAGE = 1.5
WAVE_FINAL_DAMAGE = 7
WAVE_SPEED = 900
WAVE_COOLDOWN = 1.5
# 불길 그림(wave-fire-s<스테이지>-l<단>)의 배율과, 지나간 자리에 남아 사그라드는 불길의 간격(px), 남는 시간(초), 배율
WAVE_FIRE_SCALE = 2
WAVE_START_GAP = 40
# 잔불은 불길이 이만큼(px) 나아간 뒤부터 남긴다. 그 전에 남기면 시전한 플레이어를 덮는다.
WAVE_TRAIL_START = 150
WAVE_TRAIL_GAP = 56
WAVE_TRAIL_TIMES = (0.18, 0.32, 0.55)
WAVE_TRAIL_SCALE = 1.3
# 3단 불길이 기어가는 동안 땅이 울리는 세기
WAVE_FINAL_RUMBLE = (0.05, 3)
# K를 떼고 땅을 내리베는 동작(wave_release)의 길이(초)
WAVE_RELEASE_TIME = 0.35
# 기를 모으는 동안 등 뒤의 기운(wave-aura-s<스테이지>)과 스테이지 3의 노란 불똥(wave-sparks-s3)의 단마다 배율.
# 불똥은 2단부터 튄다.
WAVE_AURA_SCALES = (0.6, 0.8, 1.0)
WAVE_SPARK_LEVEL = 2
# 단이 오를 때의 화면 흔들림과 머리 위에 떠오르는 'n단' 글자
WAVE_LEVELUP_SHAKE = (0.08, 3)
WAVE_LEVEL_TEXT_TIME = 0.6
WAVE_LEVEL_TEXT_RISE = 30
WAVE_LEVEL_TEXT_SIZE = 26
WAVE_LEVEL_COLORS = ((200, 150, 220), (255, 96, 96), (255, 214, 90))

# 초속발도. 보는 쪽 몸 앞에서 적 몸까지의 틈이 IAI_RANGE 안이고 높이 차가 IAI_RANGE_Y 안인 코앞의 적에게만 쓴다.
# 파고들어 적 몸 뒤로 IAI_BEHIND만큼 지나 선 뒤 칼을 넣는다(sheathe 동작).
IAI_RANGE = 160
IAI_RANGE_Y = 140
IAI_BEHIND = 50
IAI_COOLDOWN = 10
IAI_MASTERY_COOLDOWN = 6
IAI_SHEATHE_TIME = 0.55
# 칼집 소리(iai_sheathe)에서 칼이 들어가기 시작해 코등이가 찰칵 맞물리기까지의 시간. 맞물리는 순간이 칼을 다 넣는 순간에 오게 그만큼 먼저 튼다.
IAI_SHEATHE_SOUND_LEAD = 0.22
IAI_BOSS_DAMAGE = 6
# 베기선(skill-iai-cut)은 벤 적 위에 크게 그린다.
IAI_CUT_SCALE = 2.6
IAI_HIT_STOP = 0.06
IAI_CLICK_HIT_STOP = 0.1
IAI_CLICK_SHAKE = (0.25, 9)
IAI_CLICK_FLASH = (0.3, 0.12)
# 잔영 발도: 칼을 넣고 이만큼 뒤 잔상이 벤 자리를 한 번 더 벤다.
IAI_ECHO_DELAY = 0.35
IAI_ECHO_TIME = 0.18
IAI_ECHO_DAMAGE = 4
IAI_ECHO_OPACITY = 0.55

# 방어막과 반격 방어막. 방어막 그림(holy/divine-shield)은 기본 캐릭터(24×38) 기준이라 플레이어 몸집에 맞춰 키운다.
SHIELD_TIME = 2
SHIELD_COOLDOWN = 20
SHIELD_COUNTER_TIME = 3
SHIELD_COUNTER_COOLDOWN = 14
SHIELD_FX_SCALE = 2.6
SHIELD_BLOCK_FX_SCALE = 1.5

# 부활. 최대 HP에 이 비율을 곱해 반올림한 칸(적어도 1칸)으로 되살아난다.
REVIVE_HP_RATIO = 1 / 3
REVIVE_INVINCIBLE = 2.5
# 낭떠러지에 떨어지면 화면 아래에서 이 속도로 솟구친다. 1단 점프의 1.5배 속도라 2.25배 높이까지 올라 땅 위로 돌아온다.
REVIVE_LAUNCH_SPEED = JUMP_SPEED * 1.5
REVIVE_FX_SPEED = 2
REVIVE_FX_SCALE = 2.6
REVIVE_FLASH = (0.5, 0.3)
REVIVE_SHAKE = (0.3, 8)

# 피의 갈망을 배우면 COMBO_HEAL 대신 이만큼 처치할 때마다 HP를 1칸 회복한다.
BLOODLUST_HEAL = 6
# 심안을 배우면 타이밍 게이지의 초록 칸이 이 배율만큼 넓어진다.
INSIGHT_ZONE_RATE = 1.5

INVINCIBLE_TIME = 1.5
HIT_STUN_TIME = 0.3
GAME_OVER_TIME = 0.5
GAME_OVER_TIME_SCALE = 0.25
# 마지막 보스가 쓰러지는 장면을 보여 준 뒤 결과 화면으로 넘어간다.
CLEAR_TIME = 1.5

# 판정이 살아 있는 시간. 이후 공격 속도 능력치의 시간까지는 다음 베기를 막는 후딜레이다.
SWORD_TIME = 0.1
SWORD_REACH = 100
SWORD_H = 120
# 베기 게이지는 노리는 몬스터가 베기 사거리보다 이만큼 더 멀 때부터 그 몬스터 위에 나타난다. 달리기 속도로 약 0.5초다.
SLASH_GAUGE_LEAD = 220
# 게이지가 허용 범위에 들었을 때 베어 처치하면 보통 베기보다 오래 멈추고 크게 흔들리며 화면이 하얗게 번쩍인다.
PERFECT_HIT_STOP = 0.1
PERFECT_SHAKE_TIME = 0.22
PERFECT_SHAKE_AMP = 10
PERFECT_FLASH_OPACITY = 0.4
PERFECT_FLASH_TIME = 0.12
PERFECT_FX_SCALE = 3
# 이전 베기를 시작한 뒤 이 시간 안에 다시 베면 기본 베기 동작이 다음 동작으로 이어진다.
SLASH_COMBO_WINDOW = 0.6
BLINK_DISTANCE = 200

DASH_RANGE = 400
DASH_TIME = 0.15
DASH_MAX_CHARGES = 2
DASH_HANG_TIME = 0.3
DIVE_SPEED = 1400
DIVE_REACH = 150
DIVE_BOSS_DAMAGE_RATIO = 2
DIVE_HIT_STOP = 0.06
DIVE_SHAKE_TIME = 0.25
DIVE_SHAKE_AMP = 9

# 낭떠러지 뒤에 착지할 자리를 비운다.
CHUNK_MARGIN = 300

# 돌과 상자의 크기는 스테이지마다 다르다(STAGES의 low_size).
HIGH_OBSTACLE_W = 150
# 슬라이딩 높이(50)는 지나가고 서 있는 높이(100)는 부딪힌다.
HIGH_OBSTACLE_CLEARANCE = 70
# 스테이지 1 장애물의 판정 크기는 PixelLab 그림(tools/make_castle_obstacle_art.py) 크기의 2배다. 그림을 바꾸면 함께 고친다.
# 가시 바닥. 낮지만 넓어 너무 일찍 뛰면 끝에 걸린다.
SPIKES_W = 160
SPIKES_H = 44
# 방책. 1단 점프 높이(150)보다 높아 2단 점프로만 넘는다.
BARRICADE_W = 78
BARRICADE_H = 232
# 매달린 통나무. pillar와 같은 높이에 길게 걸려 있어 오래 슬라이딩해야 한다. 스테이지 1 속도로 0.7초라 슬라이딩 최대 시간(1초) 안에 지나간다.
# 2단 점프로 통나무 위(170)에 머무는 거리는 약 300px이라 통나무(290)와 몸 폭(60)을 함께 넘을 수는 없다.
BEAM_W = 290
BEAM_H = 100
# 굴러오는 바위. 화면에 들어오면 굴러오기 시작해 제자리의 돌보다 빨리 다가온다.
BOULDER_SIZE = 80
BOULDER_SPEED = 220
# 낙석. 플레이어가 TRIGGER_TIME초 거리 안에 오면 천장에서 떨어져 FALL_TIME초 뒤 땅에 박히고, 그 뒤에는 돌처럼 뛰어넘는다.
RUBBLE_W = 96
RUBBLE_H = 68
RUBBLE_TRIGGER_TIME = 0.8
RUBBLE_FALL_TIME = 0.45
RUBBLE_WARNING_H = 8
RUBBLE_SHAKE_TIME = 0.15
RUBBLE_SHAKE_AMP = 5
# 내리닫이 쇠창살문. 열려 있을 때 아래 끝(470)은 2단 점프 머리 높이(약 400)보다 높아 닿지 않는다.
# 플레이어가 TRIGGER_TIME초 거리 안에 오면 RATTLE_TIME초 떨린 뒤 DROP_TIME초 만에 떨어져 pillar처럼 슬라이딩 틈만 남긴다.
PORTCULLIS_W = 112
PORTCULLIS_OPEN_CLEARANCE = 470
PORTCULLIS_TRIGGER_TIME = 0.9
PORTCULLIS_RATTLE_TIME = 0.2
PORTCULLIS_DROP_TIME = 0.25
PORTCULLIS_RATTLE_AMP = 3
PORTCULLIS_SHAKE_TIME = 0.12
PORTCULLIS_SHAKE_AMP = 6
# 천장에 매달린 진자 도끼. 남은 거리로 흔들림을 정해 플레이어가 닿는 순간 날이 가장 낮게(pillar와 같은 70) 지나간다.
# 날은 W×H 상자, LENGTH는 축에서 날 중심까지다. 그림(tools/make_castle_obstacle_art.py)은 축에서 날 아래 끝까지 LENGTH + H/2로 조립한다.
# SWING_DEG만큼 기울면 날 아래 끝이 서 있는 머리보다 높아져, 맞는 때는 지나가는 순간뿐이다. 사슬에 닿아도 맞으므로 뛰어넘을 수 없다.
# 축은 화면 위 바깥에 두어 사슬이 화면 밖에서 내려오게 한다. 화면 안에 두면 사슬 끝이 하늘에 떠 보인다.
# SWING_DEG는 날이 좌우로 약 260px 휩쓸게 맞춘 값이다.
PENDULUM_W = 88
PENDULUM_H = 70
PENDULUM_PIVOT_Y = SCREEN_H + 60
PENDULUM_LENGTH = 555
PENDULUM_SWING_DEG = 28
PENDULUM_PERIOD = 1.6

# 1단 점프 체공 거리는 약 250px, 2단 점프는 약 440px다.
PIT_W_SHORT = 160
PIT_W_LONG = 360

# 일섬을 다 쓴 직후에 진입해도 1회가 충전되도록 충전 시간만큼 평지를 둔다 (DS-8).
CLIFF_RUN_UP_TIME = STATS['dash_recharge']['base']
# 평지가 보장하는 일섬 1회와 공중 점프로 건널 수 있는 폭이다. 2단 점프만으로는 못 건넌다.
CLIFF_W = 600
# 낭떠러지 시작점 기준 (x, 지면 위 높이). 간격은 사거리 400px 안이다 (DS-7).
# 두 번째는 공중 점프 궤적 위에 두어, 일섬 1회로 건널 때 부딪히지 않고 2회를 아낀 플레이어만 베러 올라간다.
CLIFF_FAMILIARS = ((220, 200), (450, 450))

PLATFORM_H = 24
# 스테이지 2 등반 구간과 보스방의 떠다니는 돌 발판(obstacle.FloatRock). 발이 석판 윗변보다 이만큼 안쪽에 닿아 보인다.
FLOAT_ROCK_SINK = 4
FLOAT_ROCK_GLOW_SPEED = 2.4
# 밑에서 떠다니는 자갈이 위아래로 흔들리는 폭(px)과 빠르기
FLOAT_ROCK_BOB = 4
FLOAT_ROCK_BOB_SPEED = 2.0
# 청크 E는 건널 수 없는 배치가 나오지 않도록 직접 설계한다 (MP-5). 높이는 모두 지면 위 기준이다.
# 낮은 중력에서 1단 점프는 높이 250px, 평지 기준 체공 거리 약 530px다. 사역마 간격은 사거리 400px 안이다.
ISLAND_CHUNKS = {
    'E1': {
        'length': 2800,
        'pits': ((400, 2100),),
        'platforms': ((700, 1000, 100), (1300, 1600, 220), (1900, 2200, 100)),
        'familiars': ((1150, 300), (1450, 360), (1750, 300), (2350, 200)),
    },
    'E2': {
        'length': 2800,
        'pits': ((500, 1900),),
        'platforms': ((1150, 1850, 60),),
        'familiars': ((680, 220), (1000, 300), (2000, 300), (2300, 220)),
    },
    'E3': {
        'length': 2800,
        'pits': ((300, 2150),),
        'platforms': ((500, 800, 40), (1000, 1250, 260), (1450, 1750, 40), (1950, 2200, 260)),
        'familiars': ((900, 260), (1125, 400), (1350, 280), (1850, 260), (2320, 240)),
    },
}
# 달리기 구간의 패턴 조각. 난이도를 바꾸려면 여기의 목록과 간격만 고치면 된다.
# (종류, x) 목록이고 x는 조각 시작에서 잰 거리(px)다. x와 구덩이 폭에 스테이지 속도를 곱하므로 대응할 시간은 스테이지마다 같다.
#   rock: 낮은 장애물, 점프           pillar: 높은 장애물, 슬라이딩
#   pit: 1단 점프로 넘는 구덩이       pit_long: 2단 점프로 넘는 구덩이
#   grunt: 달려와 베는 근접병         goblin: 웅크렸다가 달려드는 고블린
#   swordsman: 상단·가로베기 검사, U 또는 I로 막는다
#   mage: 지상 마법사                 mage_high: 발판 위 마법사
#   bat: 서 있으면 부딪히는 사역마    bat_high: 점프하면 부딪히는 사역마
#   spikes: 가시 바닥, 길게 점프      barricade: 방책, 2단 점프
#   beam: 매달린 통나무, 긴 슬라이딩  boulder: 굴러오는 바위, 점프
#   rubble: 천장에서 떨어지는 낙석, 땅에 박힌 뒤 점프
#   portcullis: 다가가면 떨어지는 쇠창살문, 슬라이딩
#   axe: 닿는 순간 가장 낮게 지나가는 진자 도끼, 슬라이딩
# 속도 400px/s에서 100px은 0.25초다. 1단 점프는 체공 0.64초(254px), 2단 점프는 약 1.1초(440px)다.
# 만들 때 지킬 것: 슬라이딩 중에는 공격할 수 없으므로 pillar, beam 바로 뒤에 grunt, goblin을 두면 피할 수 없다.
# 천장까지 막는 pillar 앞에 mage_high 발판을 두면 발판에 착지했을 때 넘을 수 없다. 고블린은 스테이지 속도와 상관없이 650px/s로 달린다.
# boulder는 적어 둔 x보다 약 235px 앞에서, goblin은 약 200px 앞에서 만난다. 조각의 첫 요소로 쓸 때는 x를 그만큼 띄워
# 앞 조각의 pillar, beam 바로 뒤에서 만나지 않게 한다. boulder가 굴러오는 길에는 구덩이나 다른 장애물을 두지 않는다.
# barricade는 연달아 넘을 수 없으므로 조각의 마지막 요소로 두지 않는다. 앞 조각의 rock을 넘고 착지한 뒤 2단 점프할 거리가
# 모자라지 않도록 첫 요소로 쓸 때는 x를 100 띄운다(rock과 barricade 사이는 360 이상이어야 넘는다).
# axe는 축(x + 44)을 지나는 순간 슬라이딩 중이어야 하고, 점프하면 사슬에 걸린다. 앞뒤 120px 안에는 다른 장애물을 두지 않는다.
# 슬라이딩은 최대 1초라 portcullis, axe를 400px 안에 둘을 이어 두면 한 번 일어섰다가 다시 슬라이딩해야 한다.
PATTERNS = {
    # 스테이지 1의 도입. 구덩이 없이 평지로 이어진다. 장애물과 몬스터를 1~1.5초 간격으로 섞어 조작과 골드 획득을 익힌다.
    'easy': (
        (('grunt', 160), ('grunt', 500)),
        (('bat', 0), ('bat', 340)),
        (('rock', 0), ('grunt', 520)),
        (('rock', 0), ('bat', 420)),
        (('pillar', 0), ('bat', 440)),
        (('spikes', 0), ('grunt', 560)),
        (('beam', 0), ('bat', 580)),
        (('barricade', 100), ('bat', 680)),
        (('rock', 0), ('goblin', 600)),
        (('rock', 0), ('mage', 620)),
        (('bat', 0), ('bat_high', 320), ('rock', 720)),
        (('rock', 0), ('rock', 400)),
        (('rubble', 0), ('rubble', 440)),
        (('rock', 0), ('boulder', 700)),
        (('portcullis', 0), ('bat', 460)),
        (('rock', 0), ('portcullis', 420)),
        (('axe', 0), ('bat', 460)),
        (('rock', 0), ('axe', 440)),
    ),
    # 스테이지 1의 중반(매복 전까지). 입력 셋에서 넷, 0.7~0.9초 간격으로 장애물과 몬스터를 번갈아 대응한다.
    'castle': (
        (('rock', 0), ('spikes', 360), ('grunt', 900)),
        (('rock', 0), ('pillar', 280), ('rock', 560), ('bat', 960)),
        (('portcullis', 0), ('bat', 380), ('axe', 740)),
        (('axe', 0), ('spikes', 340), ('portcullis', 740)),
        (('rubble', 0), ('pillar', 280), ('grunt', 780)),
        (('barricade', 100), ('bat', 660), ('axe', 1000)),
        (('beam', 0), ('rock', 440), ('goblin', 1020)),
        (('spikes', 0), ('bat', 420), ('pillar', 760), ('bat', 1140)),
        (('rock', 0), ('bat_high', 400), ('rock', 800), ('grunt', 1320)),
        (('rock', 0), ('rock', 280), ('boulder', 800)),
        (('portcullis', 0), ('portcullis', 300), ('rock', 620)),
        (('axe', 0), ('axe', 340), ('bat', 720)),
        (('rubble', 0), ('bat', 380), ('rubble', 740)),
        (('bat', 0), ('grunt', 380), ('pillar', 680)),
        (('rock', 0), ('mage', 620), ('rock', 980)),
        (('grunt', 160), ('rock', 500), ('bat', 880)),
        (('goblin', 260), ('bat', 540), ('pillar', 880)),
        (('grunt', 160), ('bat_high', 440), ('goblin', 1020)),
    ),
    # 스테이지 1의 후반(매복 뒤). 입력 넷에서 다섯, 0.45~0.7초 간격으로 쉬지 않고 이어지고 2단 점프도 섞는다.
    'castle_rush': (
        (('rock', 0), ('rock', 150), ('spikes', 500), ('portcullis', 860)),
        (('barricade', 100), ('pillar', 460), ('rock', 740), ('axe', 1060)),
        (('spikes', 0), ('rock', 270), ('beam', 500), ('rock', 930)),
        (('rubble', 0), ('rubble', 250), ('pillar', 500), ('portcullis', 800)),
        (('axe', 0), ('rock', 300), ('axe', 600), ('spikes', 900)),
        (('beam', 0), ('barricade', 560), ('spikes', 920), ('portcullis', 1240)),
        (('pillar', 0), ('rock', 260), ('pillar', 480), ('boulder', 1040)),
        (('portcullis', 0), ('rock', 300), ('portcullis', 560), ('rock', 860)),
        (('boulder', 300), ('boulder', 540), ('spikes', 740)),
        (('rock', 0), ('pillar', 250), ('rock', 530), ('pillar', 780), ('rock', 1060)),
        (('axe', 0), ('axe', 300), ('axe', 600), ('rock', 900)),
        (('spikes', 0), ('portcullis', 380), ('rubble', 700), ('axe', 1000)),
        (('barricade', 100), ('beam', 640), ('rock', 1100)),
    ),
    # 입력 둘에서 셋, 0.5~0.8초 간격으로 이어 간다.
    'normal': (
        (('rock', 0), ('goblin', 120), ('bat', 200)),
        (('rock', 0), ('pillar', 340)),
        (('pillar', 0), ('grunt', 480), ('rock', 700)),
        (('goblin', 0), ('pillar', 200)),
        (('bat', 0), ('rock', 180), ('bat_high', 300)),
        (('pit', 0), ('goblin', 400), ('rock', 560)),
        (('rock', 0), ('rock', 300), ('grunt', 620)),
        (('mage', 0), ('pillar', 260)),
        (('mage_high', 0), ('grunt', 200), ('rock', 420)),
    ),
    # 입력 셋 이상, 0.3~0.6초 간격이거나 2단 점프를 요구한다.
    'hard': (
        (('rock', 0), ('rock', 140), ('goblin', 420)),
        (('pillar', 0), ('pillar', 260), ('rock', 560)),
        (('goblin', 0), ('goblin', 120), ('goblin', 240)),
        (('pit_long', 0), ('bat_high', 170), ('rock', 560)),
        (('rock', 0), ('bat_high', 130), ('rock', 300), ('bat', 470)),
        (('grunt', 0), ('rock', 170), ('grunt', 330), ('pillar', 520)),
        (('mage', 0), ('rock', 180), ('mage_high', 420), ('goblin', 660)),
        (('pit', 0), ('pillar', 380), ('goblin', 440)),
    ),
}
# 조각과 조각 사이의 빈 거리는 STAGES의 pattern_gap이다. 1단 점프 체공 거리보다 길어 앞 조각에서 착지할 자리는 남긴다.
# 낭떠러지는 조각 사이에 끼우는 휴식 구간이다. 앞에 4초 평지를 두므로 조각 몇 개마다 넣을지가 곧 쉬는 빈도다.
CLIFF_EVERY_MIN = 6
CLIFF_EVERY_MAX = 9
BAT_H = 100
BAT_HIGH_H = 220
MAGE_PLATFORM_H = 130
MAGE_PLATFORM_HALF_W = 200

GRUNT_W = 60
GRUNT_H = 90
GRUNT_SPEED = 160
GRUNT_SIGHT = 600
GRUNT_ATTACK_RANGE = 240
GRUNT_WINDUP_TIME = 0.25
GRUNT_ATTACK_TIME = 0.15
GRUNT_RECOVER_TIME = 0.4
GRUNT_ATTACK_REACH = 50
GRUNT_GOLD = 5

# 스테이지 1 검사. 상단 내려베기는 R(상단 막기), 가로베기는 F(중단 막기)로만 막힌다.
# First Cut처럼 예비 동작은 길게 보여 주고 타격은 한 프레임으로 짧게 끝낸다.
SWORDSMAN_W = 60
SWORDSMAN_H = 104
SWORDSMAN_SPEED = 120
SWORDSMAN_SIGHT = 700
# 검사 중심에서 플레이어 중심까지 이 거리 안이면 칼이 닿는다.
SWORDSMAN_REACH = 130
SWORDSMAN_WINDUP_TIME = 0.7
SWORDSMAN_STRIKE_TIME = 0.1
SWORDSMAN_RECOVER_TIME = 0.4
# 막히면 칼에 밀려 BLOCK_PUSH만큼 물러나 STUN_TIME 동안 기절한다. 기절한 동안 베면 처치 골드에 STUN_BONUS를 더 준다.
SWORDSMAN_BLOCK_HIT_STOP = 0.1
SWORDSMAN_BLOCK_SHAKE_TIME = 0.15
SWORDSMAN_BLOCK_SHAKE_AMP = 6
# 막는 거리(REACH)에서 이만큼 밀려나도 제자리 베기(SWORD_REACH + PLAYER_W / 2 + SWORDSMAN_W / 2)가 닿게 짧게 둔다.
SWORDSMAN_BLOCK_PUSH = 20
SWORDSMAN_STUN_TIME = 1.0
# 일섬(SPACE)에 맞으면 베이지 않고 기절하며, 플레이어 중심에서 이 거리(px)까지 PUSH_SPEED로 밀려난다. 베기 사거리 안이다.
SWORDSMAN_DASH_STUN_GAP = 100
SWORDSMAN_PUSH_SPEED = 900
SWORDSMAN_GOLD = 8
SWORDSMAN_STUN_BONUS = 4
# SWORDSMAN_HP번 베어야 죽는다. 벨 때마다 머리 위 타이밍 게이지의 커서가 초록 칸 안에 있어야 맞고, 밖이면 빗나간다(MISS).
SWORDSMAN_HP = 2
# 커서가 게이지 한쪽 끝에서 반대쪽 끝까지 가는 시간
SWORDSMAN_GAUGE_SWEEP_TIME = 0.6
# 초록 칸의 폭(게이지 폭에 대한 비율). 한 번 휘두를 때마다 무작위 위치로 옮긴다.
SWORDSMAN_GAUGE_ZONE = 0.2
# 초록 칸 앞뒤로 커서가 이 시간(초) 동안 움직이는 만큼은 칸 밖이어도 맞은 것으로 본다. 화면에 보이는 칸은 그대로다.
SWORDSMAN_GAUGE_GRACE = 0.05
SWORDSMAN_MISS_TIME = 0.5

# 스테이지 1의 중간 매복. 달리기 구간을 이 비율만큼 달리면 카메라가 멈추고 플레이어가 화면 가운데에 선 뒤,
# 양옆에서 검사가 3명씩 나와 모두 처치할 때까지 A, D로 이동하며 싸운다.
AMBUSH_STAGE = 0
AMBUSH_PROGRESS = 0.5
# 포위 연출. 번개가 치고, 왼쪽 검사들이 먼저 다음에 오른쪽 검사들이 한 명씩 걸어 들어와 멈춘 뒤 잠깐 대치하고 싸움이 시작된다.
# 시간은 등장 연출이 시작된 때부터 잰다(초).
AMBUSH_ENTER_START = 0.3
AMBUSH_SIDE_GAP = 0.6
AMBUSH_ROW_GAP = 0.15
AMBUSH_ENTER_TIME = 1.0
AMBUSH_STANDOFF_TIME = 0.8
AMBUSH_THUNDER_SHAKE = (0.5, 9)
AMBUSH_STANDOFF_SHAKE = (0.2, 4)
# 번개 섬광의 (끝나는 시각, 흰 화면 불투명도). 두 번 번쩍인 뒤 흐려진다.
AMBUSH_FLASH = ((0.05, 0.85), (0.1, 0.15), (0.16, 0.7))
AMBUSH_FLASH_FADE = 0.35
# 플레이어가 가운데로 가는 동안 위아래에서 들어오는 검은 띠의 높이(px)와 들어오고 나가는 시간.
AMBUSH_LETTERBOX_H = 64
AMBUSH_LETTERBOX_TIME = 0.4
# 화면 밖에서 걸어 들어와 멈추는 자리. 왼쪽 끝에서의 거리(px)이며 오른쪽은 대칭이다.
AMBUSH_STOP_X = (120, 220, 320)
AMBUSH_SPAWN_MARGIN = 100

# 매복이 다가오면 비가 내리기 시작해 스테이지 1이 끝날 때까지 이어진다. 배경은 흐린 그림으로 서서히 바뀐다.
RAIN_BACKGROUND = ('assets/bg/phase1_far_rain.png', 'assets/bg/phase1_near_rain.png')
RAIN_FADE_TIME = 3
# 성 안처럼 지붕 아래에서 들리는 빗소리 크기 배율
RAIN_INDOOR_VOLUME = 0.3
# (그림, 빗줄기 수, 낙하 속도 범위(px/초), 불투명도, 카메라를 따라 흐르는 비율). 원경은 배경 뒤, 근경은 캐릭터 앞에 그린다.
RAIN_FAR = ('assets/bg/rain_far.png', 160, (650, 850), 0.45, 0.35)
RAIN_NEAR = ('assets/bg/rain_near.png', 70, (1300, 1600), 0.6, 1.0)
# 낙하 속도에 곱하는 가로 속도. 빗줄기 그림의 기울기(가로 1 : 세로 4)와 같다.
RAIN_WIND = -0.25
RAIN_SPLASH_FPS = 18
# 매복을 클리어한 뒤 스테이지 1이 끝날 때까지 빗속 하늘에 번개가 친다.
LIGHTNING_BOLTS = ('assets/bg/lightning_0.png', 'assets/bg/lightning_1.png', 'assets/bg/lightning_2.png')
LIGHTNING_GLOW = 'assets/bg/lightning_glow.png'
# 클리어 뒤 첫 번개까지의 시간과 그 뒤 번개 사이의 시간 범위(초).
LIGHTNING_FIRST_DELAY = 0.8
LIGHTNING_INTERVAL = (3.5, 7.5)
# 번개 줄기 가운데가 놓일 화면 x 범위. 원경과 같은 비율로 카메라를 따라 흐른다.
LIGHTNING_X = (180, SCREEN_W - 180)
# 번쩍임의 (끝나는 시각, 밝기). 두 번 번쩍인 뒤 줄기는 빨리, 하늘빛은 천천히 사라진다.
LIGHTNING_FLASH = ((0.05, 1.0), (0.1, 0.25), (0.17, 0.85))
LIGHTNING_BOLT_FADE = 0.15
LIGHTNING_GLOW_FADE = 0.5
# 밝기가 1일 때 배경 위에 겹치는 하늘빛의 불투명도. 캐릭터보다 먼저 그려 배경만 밝힌다.
LIGHTNING_GLOW_OPACITY = 0.35
# 번쩍인 뒤 이만큼 지나 천둥이 울리며 화면이 약하게 흔들린다.
LIGHTNING_THUNDER_DELAY = 0.35
LIGHTNING_THUNDER_SHAKE = (0.5, 3)
# 같은 쪽에서 다가오는 검사들이 한 자리에 겹치지 않도록 유지하는 최소 간격(px).
AMBUSH_ENEMY_SPACING = 90

# 매복의 검사를 모두 처치하면 우두머리 검귀가 오른쪽에서 뛰어들어 분노한 뒤, 화면 오른쪽에 서서 함께 달리며 참격을 날린다.
# 매복이 끝나고 이만큼(px) 더 달린 뒤 나타난다. 그동안 카메라가 플레이어를 화면 1/4 자리로 되돌린다.
LORD_RUN_IN = 300
# 검귀가 서는 화면 x(몸 중심)와, 화면 밖에서 뛰어올라 이 자리에 내려앉는 시간(초)과 높이(px)
LORD_SCREEN_X = 1060
LORD_ENTER_TIME = 0.6
LORD_ENTER_HEIGHT = 160
# 등장 연출. 내려앉아 노려보는 시간과 얼굴 클로즈업 뒤 포효하는 시간(초)
LORD_GLARE_TIME = 0.5
LORD_ROAR_TIME = 1.4
# 피할 수 있는 참격. 칼을 드는 시간, 휘두른 자세로 멈추는 시간, 거두는 시간(초). 참격 사이에는 한 번 뒤로 뛴다.
LORD_WINDUP_TIME = 0.5
LORD_STRIKE_TIME = 0.12
LORD_RECOVER_TIME = 0.3
# 필살기 사이에 휘두르는 참격 수 범위
LORD_SLASH_COUNT = (3, 4)
# 참격이 날아가는 속도(px/초). 플레이어가 달리는 속도(500)와 합쳐 약 0.8초 만에 닿는다.
LORD_WAVE_SPEED = 380
# 참격은 가로로 긴 검풍 띠다. (판정 폭, 바닥에서 아래 끝, 위 끝). 낮은 참격은 바닥을 스쳐 점프로,
# 높은 참격은 슬라이딩(높이 50) 위를 지나가 슬라이딩으로 피한다. 띠가 길어 다 지나가는 데 0.28초 걸리는데,
# 1단 점프(150)로는 높은 참격 위 끝(130)보다 0.23초밖에 높이 있지 못해 넘지 못한다.
LORD_WAVE_LOW = (190, 0, 46)
LORD_WAVE_HIGH = (190, 64, 130)
# 검귀 몸 중심에서 참격 그림 가운데가 나오는 곳까지의 거리(px)
LORD_WAVE_START = 140
# 필살기. 기를 모으는 시간과, 그동안 화면 오른쪽 밖에서 나타나는 잡몹 검사의 등장 시각(초)
LORD_CHARGE_TIME = 5.0
LORD_FOOTMAN_TIMES = (0.4, 1.5, 2.6)
LORD_FOOTMAN_GOLD = 3
# 잡몹 검사는 달려오는 플레이어가 쉽게 베도록 매복 검사(SWORDSMAN_REACH 130)보다 바짝 다가와서야 칼이 떨어지고,
# 베기가 맞는 몸은 플레이어 쪽으로 HIT_BONUS만큼 넓다. 몸 중심 간격 220px부터 60px까지(약 0.32초) 벨 수 있다.
LORD_FOOTMAN_REACH = 60
LORD_FOOTMAN_HIT_BONUS = 60
# 필살 참격을 맞받아친 참격에 이만큼 맞으면 쓰러진다.
LORD_HP = 3
LORD_GOLD = 60

# 스테이지 3 심연 폭주(abyss.Rampage). 처치할 때마다 게이지가 1칸(일섬이나 게이지 처치는 2칸) 차고, GOAL칸이 차면 TIME초 동안 폭주한다.
RAMPAGE_STAGE = 2
RAMPAGE_GOAL = 10
RAMPAGE_TIME = 5
RAMPAGE_SPEED = 1.35
RAMPAGE_END_INVINCIBLE = 0.6
RAMPAGE_START_SHAKE = (0.35, 10)
RAMPAGE_SMASH_SHAKE = (0.12, 6)
RAMPAGE_VIGNETTE = 0.7
RAMPAGE_PULSE_SPEED = 9
RAMPAGE_BANNER_TIME = 1.2
# 스테이지 3 심연의 눈 추격전(abyss.AbyssChase). 달리기 중반에서 시작한다.
ABYSS_STAGE = 2
ABYSS_PROGRESS = 0.42
ABYSS_RISE_TIME = 1.2
ABYSS_INTRO_TIME = 2.6
ABYSS_RISE_SHAKE = (0.8, 7)
# 화면에서 어둠의 오른쪽 가장자리 x. 공격을 준비하는 동안 LUNGE만큼 더 밀고 들어온다.
ABYSS_WALL_EDGE = 230
ABYSS_WALL_LUNGE = 50
ABYSS_GAP = 0.6
ABYSS_ATTACKS = (3, 4)
ABYSS_WAVE_WINDUP = 0.75
# 물결은 플레이어보다 이만큼(px/s) 빨리 화면 왼쪽 밖에서 날아와 약 0.5초 뒤 플레이어에게 닿는다.
ABYSS_WAVE_SPEED = 620
ABYSS_WAVE_START_X = -100
ABYSS_WARN_W = 520
# 바닥 촉수는 플레이어 앞(LEAD초 동안 달릴 거리)부터 GAP 간격으로 COUNT개 솟는다. 경고 뒤 HIT 구간(초) 동안 솟아 있다.
ABYSS_TENDRIL_COUNT = 2
ABYSS_TENDRIL_LEAD = 1.3
ABYSS_TENDRIL_GAP = 420
ABYSS_TENDRIL_WARNING = 0.6
ABYSS_TENDRIL_HIT = (0.35, 2.3)
ABYSS_TENDRIL_W = 170
ABYSS_TENDRIL_H = 110
ABYSS_TENDRIL_STATE_TIME = 2.2
# 눈은 화면 SPAWN_X에 나타나 APPROACH(px/s)로 다가오고, 화면 BITE_X에 닿으면 문다. 지면 위 Y 높이(가운데)에 떠 있다.
ABYSS_EYE_SPAWN_X = 1000
ABYSS_EYE_BITE_X = PLAYER_SCREEN_X + 100
ABYSS_EYE_APPROACH = 260
ABYSS_EYE_Y = 80
ABYSS_EYE_R = 52
ABYSS_EYE_SCALE = 2.2
ABYSS_EYE_BOB = 10
ABYSS_EYE_BOB_SPEED = 4
# 어둠 속에 떠 있는 눈의 자리. 가장자리에서 IN만큼 안쪽, 지면 위 WALL_Y 높이다.
ABYSS_EYE_WALL_IN = 130
ABYSS_EYE_WALL_Y = 330
ABYSS_HITS = 3
ABYSS_GOLD = 100
ABYSS_DEFEAT_SHAKE = (0.6, 12)
ABYSS_RETREAT_TIME = 1.5
ABYSS_CLEAR_TEXT_TIME = 1.0

# 스테이지 3 두 번째 기믹: 혈월 강림(abyss.BloodEclipse). 심연의 눈을 물리친 뒤 후반부에 하늘에 붉은 일식이 열린다.
# 공중과 지상의 혈인 구체를 베거나 일섬으로 깨뜨리면 일섬이 충전되고 다가오는 붉은 운석을 쳐낸다.
ECLIPSE_STAGE = 2
ECLIPSE_PROGRESS = 0.72
ECLIPSE_RISE_TIME = 1.6
ECLIPSE_DURATION = 22.0
ECLIPSE_GOAL = 6
ECLIPSE_GOLD = 120
ECLIPSE_SIGIL_INTERVAL = 2.2
ECLIPSE_SIGIL_HEIGHTS = (82, 185, 290)
ECLIPSE_SIGIL_R = 48
ECLIPSE_SIGIL_SCALE = 1.65
ECLIPSE_METEOR_INTERVAL = 2.0
ECLIPSE_METEOR_WARNING = 0.85
ECLIPSE_METEOR_LEAD = 0.82
ECLIPSE_METEOR_W = 112
ECLIPSE_METEOR_H = 112
ECLIPSE_METEOR_HIT_TIME = 0.28
ECLIPSE_GEYSER_INTERVAL = 2.9
ECLIPSE_GEYSER_WARNING = 0.72
ECLIPSE_GEYSER_LEAD = 1.15
ECLIPSE_GEYSER_W = 92
ECLIPSE_GEYSER_H = 185
ECLIPSE_GEYSER_HIT_TIME = 0.42
ECLIPSE_CLEAR_TIME = 1.8

# 스테이지 3 보스 루트(abyss_route.AbyssRoute): 성채 대문(진입 맵) -> 심연의 회랑 + 전초 리듬 시련(보스로 가는 맵) -> 심연의 옥좌(보스 결투 맵).
ABYSS_GATE_RUN_UP = SCREEN_W
ABYSS_GATE_PORTAL_X = 524
ABYSS_GATE_PORTAL_Y = 6
ABYSS_GATE_BRAZIERS = ((440, 2), (596, 2))
ABYSS_GATE_PORTAL_ENTER_W = 48
ABYSS_CORRIDOR_TILES = 2
ABYSS_CORRIDOR_TORCHES = ((216, 123), (425, 120))
ABYSS_CORRIDOR_ALTAR_X = 430
ABYSS_CORRIDOR_ALTAR_REACH = 120
ABYSS_BOSS_BRAZIERS = ((86, 26), (554, 26))
ABYSS_BOSS_PLAYER_X = 200
ABYSS_BOSS_SPAWN_X = 990
ABYSS_FADE_TIME = 0.35
# 전초 리듬 시련(심연의 시련 · 붉은 진혼곡)
TRIAL_BPM_ACT1 = 112
TRIAL_BPM_ACT2 = 124
TRIAL_ACT1_WAVES = (('grunt', 'bat', 'grunt'), ('bat', 'grunt', 'bat'))
TRIAL_ACT2_BEATS = 24
TRIAL_WAVE_SPEED = 560
TRIAL_PILLAR_WARNING = 0.72
TRIAL_PILLAR_HIT_TIME = 0.38
TRIAL_PILLAR_W = 94
TRIAL_PILLAR_H = 380
TRIAL_CORE_LIFE = 1.55
TRIAL_CORE_R = 50
TRIAL_SAFE_W = 240
TRIAL_ACT3_GUARDS = 2
TRIAL_CLEAR_GOLD = 150
TRIAL_HEAL_X = 640
TRIAL_PORTAL_X = 1110
TRIAL_PORTAL_REACH = 75
LORD_HIT_TIME = 0.7
LORD_DEATH_FPS = 8

# 필살 참격 맞받아치기. 검귀가 필살 참격을 날리는 순간부터 시간이 CLASH_SCALE배로 느려지고, 아래 시간은 모두 실제 시간(초)이다.
CLASH_SCALE = 0.1
CLASH_LEAD_TIME = 0.7
# 세 번 힘을 모은다. 번마다 커서가 게이지 아래 끝에서 위 끝까지 오르는 시간과 초록 칸 높이(게이지에 대한 비율)
CLASH_SWEEP_TIMES = (1.0, 0.85, 0.7)
CLASH_ZONES = (0.22, 0.18, 0.15)
# 초록 칸이 놓이는 범위(게이지 아래 끝에서 잰 비율)
CLASH_ZONE_RANGE = (0.35, 0.95)
# 이만큼 맞추면 필살 참격을 막아 내고(피해 없음), 세 번 다 맞추면 되받아쳐 검귀를 벤다. 그보다 적으면 HP가 1칸 준다.
CLASH_BLOCK_HITS = 2
# 한 번 모은 뒤 다음 게이지가 오르기 시작할 때까지 쉬는 시간
CLASH_BEAT_TIME = 0.4
# 검귀의 필살 참격은 세 번을 끝까지 기다렸을 때 앞 끝이 플레이어 몸 중심에서 이 거리(px)에 닿게 다가온다.
CLASH_STOP_GAP = 240
# 플레이어 참격이 나가는 속도와, 맞부딪혀 이긴 참격이 상대에게 날아가는 속도(px/실제 초)
CLASH_PLAYER_WAVE_SPEED = 1000
CLASH_WIN_SPEED = 1800
CLASH_DIM_OPACITY = 0.45
# 맞부딪친 뒤 느린 시간이 제 속도로 돌아오는 시간
CLASH_RECOVER_TIME = 0.6
CLASH_SHAKES = ((0.2, 4), (0.25, 7), (0.3, 11))
CLASH_IMPACT_SHAKE = (0.6, 18)
# 2단으로 막을 때 두 참격이 맞닿아 밀어붙이는 시간과, 그 뒤 함께 사라지는 시간
CLASH_GRIND_TIME = 0.45
CLASH_VANISH_TIME = 0.35
CLASH_VANISH_SHAKE = (0.35, 14)

# 스테이지 1 원석 뒤의 성문, 복도, 보스방. 그림 좌표는 원본 픽셀(화면의 절반)이며 x는 그림 왼쪽 끝, y는 바닥에서 잰다.
# 원석 구간이 끝난 뒤 성문 그림(한 화면 폭) 왼쪽 끝까지 달리는 거리(px). 카메라가 성문 그림에 맞춰 멈추면 A, D로 걷는다.
CASTLE_GATE_RUN_UP = SCREEN_W
CASTLE_CORRIDOR_TILES = 4
# 복도의 진화의 허수아비에서 보스방 그림 왼쪽 끝까지의 거리(px). 허수아비 앞(ALTAR_STOP_GAP)에 선 플레이어가 화면 1/4에 있으면
# 화면 오른쪽 끝은 허수아비에서 SCREEN_W * 3 / 4 - ALTAR_STOP_GAP(830) 앞이므로, 그보다 멀어야 보스방과 보스가 보이지 않는다.
CASTLE_ALTAR_GAP = 900
# 보스방에서 카메라가 멈췄을 때 장벽이 놓이는 화면 x. 카메라가 먼저 멈춘 뒤 플레이어가 화면 1/4에서 이만큼 더 걸어 들어가야
# 보스와 BOSS_ENGAGE_GAP만큼 가까워져 보스전이 시작된다. 장벽(WALL_W)은 화면 안에 다 들어온다.
CASTLE_HALL_ENTRY = 60
CASTLE_HALL_WALL_X = PLAYER_SCREEN_X + CASTLE_HALL_ENTRY + BOSS_ENGAGE_GAP + BOSS_WALL_GAP
CASTLE_DOOR_CENTER = (436, 62)
CASTLE_DOOR_FPS = 12
CASTLE_TORCHES = ((352, 64), (524, 64))
# 복도 그림 한 칸(기둥 두 개)마다 기둥에 거는 횃불. x는 칸 왼쪽 끝에서 잰다.
CASTLE_CORRIDOR_TORCHES = ((19, 144), (191, 144))
# 보스방 화로(pixelfx fire/brazier, shadow 팔레트)의 다리가 닿는 자리. 그림 속 원래 화로 자리로, 안쪽 둘은 바닥 더 깊이 있다.
# 오른쪽 앞 화로는 장벽(CASTLE_HALL_WALL_X)에 가리지 않게 원래 자리(553)보다 안쪽에 둔다.
CASTLE_HALL_BRAZIERS = ((85, 20), (144, 42), (495, 42), (540, 20))
CASTLE_PORTAL_X = 443
# 문이 다 열린 뒤 포털이 작게 나타나는 시간, 커지려다 버티는 시간, 터진 뒤 가라앉는 시간(초)
CASTLE_PORTAL_APPEAR = 0.3
CASTLE_PORTAL_STRUGGLE = 2.4
CASTLE_PORTAL_BURST_AT = CASTLE_PORTAL_APPEAR + CASTLE_PORTAL_STRUGGLE
CASTLE_PORTAL_SETTLE = 0.35
# portal-burst(pixelfx arcane/mana-burst) 시트에서 하얗게 터지는 7번째 프레임의 시각(30fps)
CASTLE_BURST_FLASH = 7 / 30
# portal_open 소리가 시작해 '펑' 하고 뚫리기까지의 시간(초). 포털이 터지는 순간에 맞춘다.
PORTAL_OPEN_SOUND_LEAD = 1.55
CASTLE_BURST_Y = 8
CASTLE_BURST_SHAKE = (0.3, 10)
# 포털이 다 열린 뒤 플레이어 중심이 포털 중심에서 이 거리(px) 안에 들어오면 들어간다.
CASTLE_PORTAL_ENTER_W = 30
CASTLE_FADE_TIME = 0.35
# 보스방 오른쪽에 이어지는 뒤편. 보스전이 끝나면 A, D로 걸어 들어가 분수에서 HP를 채우고 돌문의 포털로 스테이지 2에 들어간다.
# 좌표는 왼쪽 끝 기둥을 잘라 낸 그림(assets/bg/castle_hall_back.png) 기준이다.
CASTLE_BACK_FOUNTAIN = (190, 8)
CASTLE_BACK_TORCHES = ((312, 100), (452, 100))
# 돌문 문턱 가운데. 포털 바닥이 문턱에 닿는다. 카메라가 뒤편에 멈추면 성문 포털처럼 작게 나타나 버티다 터지며 열린다.
CASTLE_BACK_PORTAL = (382, 48)
# 포털이 다 열린 뒤 플레이어 중심이 포털 중심에서 이 거리(px) 안에 있으면 F로 들어간다.
CASTLE_BACK_PORTAL_REACH = 60
# 플레이어 중심이 분수 중심에서 이 거리(px) 안에 있으면 F로 마셔 HP를 CASTLE_FOUNTAIN_HEAL칸 채운다. 한 번만 마실 수 있다.
CASTLE_FOUNTAIN_REACH = 90
CASTLE_FOUNTAIN_HEAL = 2
# 뒤편 끝에서 스테이지 2가 시작되는 곳까지의 빈 거리(px). 카메라가 뒤편에서 멈추므로 보이지 않는다.
CASTLE_EXIT_GAP = SCREEN_W

# 스테이지 2 보스 앞뒤 구간(sanctuary_route.SanctuaryRoute): 자동 질주 등반의 정상 -> 결계 미궁 -> 균열의 방 -> 무너진 회랑.
# 정상에 내려선 뒤 A, D로 걷는 산정의 길이(px, 정상 바닥 왼쪽 끝에서). 이만큼 바닥을 잇고 카메라는 그 끝에서 멈춘다.
SANCTUARY_SUMMIT_LENGTH = 2600
# 산정 바닥 왼쪽 끝에서 이만큼(px) 걸어가면 위화감을 느끼고 멈춰 선다.
SANCTUARY_UNEASE_X = 1150
# 위화감 연출의 시각(초): 뒤를 돌아보고, 다시 앞을 보고, 발밑에 결계가 그려지고, 결계가 열려 떨어진다. 떨어진 뒤 이만큼 지나 암전된다.
SANCTUARY_LOOK_BACK = 0.55
SANCTUARY_LOOK_FRONT = 1.25
SANCTUARY_CIRCLE_AT = 1.7
SANCTUARY_RIFT_AT = 2.9
SANCTUARY_CIRCLE_FADE = 0.5
SANCTUARY_DROP_FADE_DELAY = 0.2
SANCTUARY_DROP_FADE_TIME = 0.55
# 위화감을 느낄 때 머리 위에 뜨는 '!?'의 높이(px)와 떠 있는 시간(초)
SANCTUARY_UNEASE_MARK_Y = 130
SANCTUARY_UNEASE_MARK_TIME = (0.15, 2.6)
# 입구 문과 무너진 회랑 돌문의 가운데(그림 왼쪽 끝에서, 화면 px). 플레이어가 이 거리(px) 안에서 F로 들어간다.
SANCTUARY_EXIT_DOOR_X = 919
# 무너진 회랑 돌문의 붉은 포털은 문틀 안(가로 148px, 문턱에서 높이 232px)을 채우게 키우고 문턱 위에 세운다.
SANCTUARY_EXIT_PORTAL_SCALE = 2.4
SANCTUARY_EXIT_PORTAL_Y = 3
SANCTUARY_DOOR_REACH = 70
SANCTUARY_PROMPT_Y = 230

# 결계 미궁(maze_route.Maze). 구역은 화면 한 칸(SCREEN_W)씩 늘어놓은 그림이고, 구역 사이는 이만큼 비워 옆 구역이 보이지 않게 한다.
MAZE_AREA_GAP = SCREEN_W
# (이름, 화면 위 표시 이름, 칸마다 그림). 그림 이름 끝의 '~'는 좌우로 뒤집어 그린다.
MAZE_AREAS = (
    ('upper', '신사 회랑', ('witch_sanctuary_corridor', 'maze_corridor_door', 'maze_corridor_stairs', 'maze_corridor_door', 'maze_corridor_stairs')),
    ('store', '먼지 쌓인 창고', ('maze_storeroom',)),
    ('crypt1', '지하 묘실', ('maze_crypt',)),
    ('ossuary', '해골 납골당', ('maze_crypt', 'maze_crypt~')),
    ('passage', '깊은 회랑', ('maze_passage_door', 'maze_passage_stairs', 'maze_passage~', 'maze_passage_door')),
    ('crypt2', '지하 묘실', ('maze_crypt',)),
    ('sanctum', '봉인의 방', ('maze_sanctum',)),
)
# 두 구역을 잇는 문과 계단: (구역, 구역 왼쪽 끝에서 잰 x, 종류, 구역, x, 종류). 종류는 'door' 문, 'down' 내려가는 계단, 'up' 올라가는 계단이다.
MAZE_LINKS = (
    ('upper', SCREEN_W + 640, 'door', 'store', 280, 'door'),
    ('upper', 2 * SCREEN_W + 640, 'down', 'crypt1', 280, 'up'),
    ('upper', 3 * SCREEN_W + 640, 'door', 'passage', 396, 'door'),
    ('upper', 4 * SCREEN_W + 640, 'down', 'ossuary', 280, 'up'),
    ('passage', SCREEN_W + 396, 'down', 'crypt2', 280, 'up'),
    ('passage', 3 * SCREEN_W + 396, 'door', 'sanctum', 290, 'door'),
)
# 회랑에서 깨어나는 자리(신사 회랑 왼쪽 끝에서)
MAZE_WAKE_X = 360
# 이만큼(px) 안에서 F로 문과 계단을 지난다. 문을 지나는 암전 시간(초)
MAZE_DOOR_REACH = 70
MAZE_FADE_TIME = 0.3
# 보물상자(pickups/chest-open)와 길 안내 정령(critters/wisp) 그림의 배율. 원래 크기가 작아 배경보다 크게 그린다.
MAZE_FX_SCALE = 3
# 보물상자가 놓인 방과 자리(구역 왼쪽 끝에서), F로 여는 거리, 주는 골드(스테이지 골드 배율을 곱한다), 뚜껑이 열려 동전이 튀는 시각(초)
MAZE_CHESTS = (('store', 900),)
MAZE_CHEST_REACH = 110
MAZE_CHEST_GOLD = 40
MAZE_CHEST_COIN_AT = 0.85
# 해골방: (구역, 들어와 이 x를 지나면 해골이 솟기 시작한다, 해골마다 (x, 지난 뒤 솟는 시각), 다 쓰러뜨리면 보물상자가 나타나는 x 또는 None).
# x는 구역 왼쪽 끝에서 잰다. 해골이 다 쓰러질 때까지 그 구역의 문과 계단은 봉인된다.
# 지하 묘실 둘과 해골 납골당은 잘못 고른 갈림길이고, 깊은 회랑은 봉인의 방으로 가는 길목이라 반드시 지난다.
MAZE_SKELETON_ROOMS = (
    ('crypt1', 460, ((780, 0.0), (1000, 0.35), (1180, 0.7)), None),
    ('crypt2', 460, ((780, 0.0), (1000, 0.35), (1180, 0.7)), None),
    ('ossuary', 520, ((820, 0.0), (1060, 0.3), (1300, 0.6), (1700, 1.5), (1950, 1.8)), 1500),
    ('passage', 2 * SCREEN_W + 200, ((2 * SCREEN_W + 700, 0.0), (2 * SCREEN_W + 950, 0.4), (SCREEN_W + 1000, 0.8)), None),
)
# 길 안내 정령. 플레이어가 신사 회랑에서 이 x(구역 왼쪽 끝에서)를 지나면 그 앞(SPIRIT_APPEAR_X)에 나타난다.
SPIRIT_TRIGGER_X = int(SCREEN_W * 1.5)
SPIRIT_APPEAR_X = 2 * SCREEN_W + 200
# 정령이 들어가는 문(구역, x)과 마지막에 소멸하는 자리. 봉인의 방 제단 위다.
SPIRIT_ROUTE = (('upper', 3 * SCREEN_W + 640), ('passage', 3 * SCREEN_W + 396), ('sanctum', 980))
# 플레이어가 이 거리(px) 안에 오면 다음 자리로 날아가고, 문을 지난 뒤에는 문에서 이만큼 앞에서 기다린다.
SPIRIT_LEAD_DIST = 430
SPIRIT_SPEED = 300
SPIRIT_DOOR_AHEAD = 150
SPIRIT_FADE_TIME = 0.5
# 정령이 마지막 자리에 닿은 뒤 플레이어가 이 거리 안에 오면 소멸하고, 그 자리에 포털이 작게 나타나 커진다.
SPIRIT_VANISH_DIST = 420
SPIRIT_VANISH_SCALE = 1.5
# 정령 그림(critters/wisp)의 바닥에서 몸통 가운데까지 높이(그림 px). 소멸하는 빛을 몸통에 맞춘다.
SPIRIT_BODY_Y = 36
# 봉인의 방 허수아비 자리와 제단 윗면 높이(px). 포털은 제단 위에 선다.
MAZE_ALTAR_X = 620
MAZE_PORTAL_Y = 44
# 길 안내 포털과 스테이지 3 입구의 붉은 포털이 작게 나타나 다 커질 때까지 걸리는 시간(초)
GROWING_PORTAL_TIME = 1.6

# 결계 미궁의 해골. 땅에서 솟아 다가와 녹슨 칼을 내려벤다.
SKELETON_W = 54
SKELETON_H = 100
# 검사처럼 머리 위 타이밍 게이지의 초록 칸에 맞춰 이만큼 베어야 쓰러진다.
SKELETON_HP = 2
SKELETON_RISE_TIME = 0.8
SKELETON_SPEED = 130
SKELETON_ATTACK_RANGE = 120
SKELETON_WINDUP_TIME = 0.5
SKELETON_STRIKE_TIME = 0.16
SKELETON_RECOVER_TIME = 0.55
# 내려벨 때 칼이 닿는 몸 앞 거리(px)
SKELETON_REACH = 95
SKELETON_GOLD = 8
# 균열의 방 화로 위 여우불(그림 원본 px, 바닥선 위 높이)
SANCTUARY_HALL_FLAMES = ((218, 50), (420, 50))
# 균열의 방에서 마녀가 떠 있는 자리(방 왼쪽 끝에서). 둥근 달문 바로 오른쪽 앞이다.
SANCTUARY_WITCH_X = 820
# 균열의 방의 떠다니는 돌 발판 (방 왼쪽 끝에서 왼쪽, 오른쪽, 지면 위 높이)
SANCTUARY_PLATFORMS = ((150, 370, 130), (500, 740, 250))
# 무너진 회랑 끝에서 스테이지 3이 시작되는 곳까지의 빈 거리(px)
SANCTUARY_EXIT_GAP = SCREEN_W

GOBLIN_W = 50
# 1단 점프(150)로 여유 있게 넘도록 낮다.
GOBLIN_H = 60
# 웅크리는 동안에도 플레이어가 달려와 가까워지므로, 달려드는 모습이 보일 만큼 멀리서 알아챈다.
GOBLIN_SIGHT = 700
GOBLIN_WINDUP_TIME = 0.5
GOBLIN_CHARGE_SPEED = 650
GOBLIN_GOLD = 7

FAMILIAR_SIZE = 56
FAMILIAR_FLOAT = 12
FAMILIAR_FLOAT_SPEED = 2.5
FAMILIAR_GOLD = 6
FAMILIAR_DASH_BONUS = 2

MAGE_W = 60
MAGE_H = 100
MAGE_SIGHT = 900
MAGE_FIRE_INTERVAL = 2.0
MAGE_CAST_TIME = 0.4
# 탄 높이를 슬라이딩 높이(50)보다 위에 두어 슬라이딩으로도 피할 수 있게 한다.
MAGE_MUZZLE_Y = 80
MAGE_GOLD = 10
MAGE_REFLECT_BONUS = 5
BULLET_SPEED = 300
REFLECTED_SPEED = 900
BULLET_SIZE = 28
PARRY_GOLD = 1

# 베기 처치의 멈춤과 흔들림은 pixelfx sword-slash의 수치를 쓴다. 그 값은 서 있는 캐릭터 기준이라
# 계속 달리는 게임에서 그대로 쓰면 흐름이 끊겨 줄여 쓴다.
SLASH_HIT_STOP_RATIO = 0.5
DASH_HIT_STOP = 0.05
DASH_SHAKE_TIME = 0.14
DASH_SHAKE_AMP = 5
HURT_HIT_STOP = 0.1
HURT_SHAKE_TIME = 0.25
HURT_SHAKE_AMP = 7
CUT_HIT_STOP = 0.2
KNOCKBACK_SPEED = 500
BLINK_HZ = 12
BLINK_OPACITY = 0.35
TRAIL_TIME = 0.14
TRAIL_OPACITY = 0.45

COMBO_HEAL = 10

# 처치 한 번에 튀어나오는 동전의 최대 개수. 골드 액수와 상관없이 화면이 동전으로 덮이지 않게 한다.
COIN_MAX = 12
COIN_POP_TIME = 0.4
COIN_POP_SPEED_X = 220
COIN_POP_SPEED_Y = 460
COIN_GRAVITY = 1400
COIN_ABSORB_SPEED = 900
COIN_ABSORB_ACCEL = 4000
