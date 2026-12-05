"""블레이드 시프트 스토리 및 인게임 대사 데이터.

대화형 시트나 컷신 연출을 추가할 때 그대로 불러다 쓸 수 있도록 장면·상황별로 모아 둔다.
"""
import random

# 프롤로그 (스테이지 1 시작 전 — 완전한 모습의 주인공 vs 최종보스)
PROLOGUE_DIALOGUES = (
    {'beat': '대치', 'speaker': '최종보스', 'text': '또 그 눈빛이군. 언제나 모든 빛을 독차지하고, 아래를 내려다보는 영웅의 눈빛...'},
    {'beat': '대치', 'speaker': '주인공', 'text': '질투에 눈이 멀어 심연에 손을 대다니, 검을 잡은 자로서 부끄럽지 않나.'},
    {'beat': '대치', 'speaker': '최종보스', 'text': '정정당당함 따윈 승자의 변명일 뿐. 오늘, 네가 쌓아 올린 전설을 내 것으로 삼겠다!'},
    {'beat': '함정', 'speaker': '주인공', 'text': '크윽...! 이 기운은... 몸이 움직이지 않아...!'},
    {'beat': '함정', 'speaker': '최종보스', 'text': '혼자서 모든 영광을 누릴 순 없지. 네 영혼도, 네 검술도, 네 이름마저— 전부 내놓아라!'},
    {'beat': '강탈', 'speaker': '최종보스', 'text': '하하하! 보아라! 전설의 검사는 죽었다. 이제 남은 건 빛 하나 없는 그림자뿐!'},
    {'beat': '강탈', 'speaker': '주인공', 'text': '아직... 끝나지 않았어... 설령 껍데기만 남더라도...'},
)

# 최종 보스 — 스테이지 3 보스(심연의 집행자)를 쓰러뜨린 뒤의 독백과, 옥좌에 나타난 그림자 검사와의 대화
FINAL_MONOLOGUE = '"하아... 하아... 집행자까지 쓰러뜨렸다. 이제 이 옥좌 너머에, 녀석이..."'
FINAL_SENSE_LINE = '"...!! 이 기척은...!"'
FINAL_DIALOGUES = (
    {'speaker': '최종보스', 'text': '기어이 여기까지 올라왔군. 빛 한 줌 남지 않은 그림자 주제에.'},
    {'speaker': '주인공', 'text': '그림자라도 상관없다. 네가 훔쳐 간 것을 되찾으러 왔을 뿐이다.'},
    {'speaker': '최종보스', 'text': '되찾는다? 네 빛도, 네 검술도, 이제 전부 내 안에서 타오르고 있다. 보아라, 이 힘을!'},
    {'speaker': '주인공', 'text': '빼앗은 빛으로 휘두르는 검은 무겁기만 할 뿐이다. 그 검으로는 나를 벨 수 없다.'},
    {'speaker': '최종보스', 'text': '...좋다. 그 눈빛, 이번에야말로 영원히 꺼 주마!'},
    {'speaker': '주인공', 'text': '와라. 이 일격으로 모든 것을 끝낸다.'},
)
FINAL_LAST_WORDS = {'speaker': '최종보스', 'text': '...하, 하하... 끝까지... 그 빛은... 내 것이 되어 주지 않는군...'}
FINAL_VICTORY_LINE = {'speaker': '주인공', 'text': '...잘 가라. 빼앗긴 것은, 전부 돌려받았다.'}

# 스테이지 1 시작 — 첫 시작(프롤로그 직후) 누워 있다가 일어날 때 고정 독백
WAKEUP_FIRST_LINE = '"그림자만 남았다면... 그림자째로 베어 넘길 뿐이다."'

# 스테이지 1 재시작 — 일반 사망 후 무작위 독백 풀
WAKEUP_RETRY_LINES = (
    '"으... 다시 한 번 더..."',
    '"쉬고 있을 시간이 없어..."',
    '"모든 걸 되찾을 때까지..."',
    '"베고 나아가면 그뿐이다..."',
    '"몇 번이고 다시 일어선다..."',
    '"끝이 보이지 않는 밤이라도, 베고 나아가면 그뿐이다."',
    '"...또다시 이 자리인가. 검은 아직 내 손에 있다."',
    '"이 빗소리도 이제 익숙하군... 다시 달릴 시간이다."',
)

# 스테이지 1 재시작 — 직전 판의 사망 원인·진행도에 따른 상황별 독백
WAKEUP_CONTEXT_LINES = {
    'boss_1': (
        '"거대한 방패와 망치라... 틈만 보이면 단숨에 뚫어주마."',
        '"둔중한 일격에 당할 순 없지. 다음엔 그 방패째로 가른다."',
        '"고작 수문장 따위에게 여기서 막힐 내가 아니다..."',
    ),
    'stage2_witch_or_boss': (
        '"이상한 요술 또한 베면 그만이다."',
        '"탄막이든 균열이든... 틈을 파고들어 베어 넘기면 그뿐."',
        '"눈속임에 당했군. 다음엔 그 요술의 근원까지 베어주마."',
    ),
    'stage2_fall': (
        '"발밑이 없다면, 적을 밟고서라도 건너가면 그만이다..."',
        '"가벼워진 몸에 흔들렸군. 이번엔 발을 헛디디지 않아."',
    ),
    'stage3_abyss': (
        '"이제 거의 다 왔는데... 이대로 끝낼 순 없어."',
        '"심연이 아무리 거세도, 내 검을 막진 못한다."',
    ),
    'final_boss': (
        '"기다려라... 곧 네 목 앞까지 다시 닿을 테니."',
        '"내 힘을 두른 채 잘도 날뛰는군. 이번엔 전부 되찾아주마."',
        '"눈앞에서 놓쳤을 뿐... 다음엔 네놈을 베고 끝낸다."',
    ),
    'upgraded': (
        '"검이 한층 날카로워졌군. 이번엔 조금 더 멀리 갈 수 있겠어."',
        '"이 힘이라면... 아까와는 다르다."',
    ),
    'quick_or_streak_death': (
        '"하... 정신 차려. 아직 몸이 완전히 돌아오지 않았을 뿐이야."',
        '"수십 번을 쓰러져도 상관없어. 단 한 번, 끝까지 베면 이긴다."',
    ),
    'post_clear': (
        '"이미 한 번 베어 넘겼던 길이다. 다시 한 번 증명해 보이지."',
    ),
}

# 스테이지 2 결계 미궁 — 산정에서 위화감을 느낄 때, 결계 아래 회랑에서 깨어날 때, 길 안내 정령을 만날 때, 막다른 방에서 해골이 솟을 때
MAZE_UNEASE_LINE = '"...뭐지, 이 위화감은. 발밑에서 무언가가..."'
MAZE_WAKE_LINE = '"...여긴 어디지. 결계 아래로 떨어진 건가."'
MAZE_SPIRIT_LINE = '"푸른 불빛...? 따라오라는 건가."'
MAZE_SKELETON_LINE = '"뼈만 남은 망령들인가. 길을 잘못 들었군."'
MAZE_AMBUSH_LINE = '"길목을 지키는 망령들... 베고 지나갈 수밖에."'
# 부활 스킬로 되살아날 때의 독백
REVIVE_LINE = '"아직... 쓰러질 수 없다."'

# 스테이지 1 검사 매복 — 포위 당한 직후 랜덤 독백
AMBUSH_STANDOFF_LINES = (
    '"양옆을 막아봤자 소용없어. 다 베고 지나간다."',
    '"그림자라 해도... 이 검을 막기엔 부족하다."',
    '"...좋은 먹잇감들이군. 검을 쥔 감각을 되살리기엔."',
    '"여섯이든 수십이든, 한꺼번에 덤벼라."',
    '"둘러싸였다고? 아니, 내가 전부 베기 좋은 자리일 뿐이다."',
)

# 스테이지 1 검사 매복 — 모두 처치한 직후 랜덤 독백
AMBUSH_CLEAR_LINES = (
    '"...몸이 조금은 풀렸군."',
    '"이 정도로 날 막을 수 있을 리가."',
    '"다음은 누구냐."',
)


def pick_line(lines, last_line=''):
    """직전과 같은 대사가 연달아 나오지 않게 후보에서 하나를 고른다."""
    pool = [line for line in lines if line != last_line] or list(lines)
    return random.choice(pool)


def pick_wakeup_line(last_run, from_prologue, cleared_before, last_line=''):
    """거처 동굴에서 깨어날 때 직전 판의 결과와 진행도에 맞는 독백을 고른다."""
    if from_prologue:
        if cleared_before:
            return pick_line(WAKEUP_CONTEXT_LINES['post_clear'], last_line)
        return WAKEUP_FIRST_LINE
    if last_run is None:
        return WAKEUP_FIRST_LINE
    if last_run['cleared']:
        return pick_line(WAKEUP_CONTEXT_LINES['post_clear'], last_line)
    stage = last_run['stage']
    if last_run['boss']:
        key = ('boss_1', 'stage2_witch_or_boss', 'final_boss')[min(stage, 2)]
        return pick_line(WAKEUP_CONTEXT_LINES[key], last_line)
    if last_run['midboss'] and stage == 1:
        return pick_line(WAKEUP_CONTEXT_LINES['stage2_witch_or_boss'], last_line)
    if last_run['fell'] and stage == 1:
        return pick_line(WAKEUP_CONTEXT_LINES['stage2_fall'], last_line)
    if stage == 2:
        return pick_line(WAKEUP_CONTEXT_LINES['stage3_abyss'], last_line)
    if last_run['upgraded']:
        return pick_line(WAKEUP_CONTEXT_LINES['upgraded'], last_line)
    if last_run['run_time'] < 20 or (last_run['death_streak'] >= 3 and last_run['death_streak'] % 3 == 0):
        return pick_line(WAKEUP_CONTEXT_LINES['quick_or_streak_death'], last_line)
    return pick_line(WAKEUP_RETRY_LINES, last_line)
