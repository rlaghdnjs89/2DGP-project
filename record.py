import json
import os

import config

PATH = 'save.json'
VERSION = 2


def default_data():
    # prologue_seen: 게임 시작 프롤로그를 끝까지 보거나 건너뛰었는지. 처음 시작할 때 한 번만 보여 준다.
    return {'version': VERSION, 'gold': 0, 'stats': {name: 0 for name in config.STATS}, 'skills': [], 'bosses': [], 'best_stage': 0, 'best_clear_time': None,
            'prologue_seen': False}


data = default_data()
# 개발자 테스트 중에는 진짜 기록을 여기 맡겨 두고, 테스트 기록은 저장하지 않는다.
real_data = None
# 테스트에서 고른 강화는 게임을 끄기 전까지 다음 테스트에도 남는다.
dev_data = None


def load():
    global data
    data = default_data()
    try:
        with open(PATH, encoding='utf-8') as f:
            loaded = json.load(f)
        if loaded['version'] == VERSION:
            data.update(loaded)
    # 첫 실행이면 파일이 없고, 사용자가 고치거나 쓰다 끊기면 내용이 깨져 있을 수 있다.
    except (OSError, ValueError, KeyError, TypeError):
        pass
    # 스킬트리를 바꾸기 전의 기록에 남은 옛 스킬과 원소 각인은 버린다.
    data['skills'] = [skill for skill in data['skills'] if skill in config.SKILLS]
    data.pop('element', None)


def start_dev():
    """골드가 무제한이고 모든 보스를 잡아 스킬트리 3단계까지 열린 테스트 기록으로 바꾼다."""
    global data, real_data, dev_data
    if real_data is None:
        real_data = data
    if dev_data is None:
        dev_data = default_data()
        dev_data['bosses'] = list(range(len(config.STAGES)))
    dev_data['gold'] = config.DEV_GOLD
    data = dev_data


def end_dev():
    global data, real_data
    if real_data is not None:
        data = real_data
        real_data = None


def reset_dev():
    global dev_data
    dev_data = None


def is_dev():
    return real_data is not None


def save():
    if is_dev():
        return
    # 쓰는 도중에 꺼져도 이전 기록이 남도록 임시 파일에 쓰고 바꿔치기한다.
    temp = PATH + '.tmp'
    with open(temp, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    os.replace(temp, PATH)


def stat(name):
    info = config.STATS[name]
    return info['base'] + info['step'] * data['stats'][name]


def next_stat_cost(name):
    """다음 단계의 비용. 최대 단계면 None이다."""
    costs = config.STATS[name]['costs']
    level = data['stats'][name]
    return costs[level] if level < len(costs) else None


def buy_stat(name):
    cost = next_stat_cost(name)
    if cost is None or data['gold'] < cost:
        return False
    data['gold'] -= cost
    data['stats'][name] += 1
    save()
    return True


def has_skill(skill_id):
    return skill_id in data['skills']


def skill_lock_reason(skill_id):
    """아직 살 수 없는 이유. 살 수 있으면 None이다."""
    info = config.SKILLS[skill_id]
    # 보스 번호는 스테이지 순서이고, 2단계는 보스 1(0번), 3단계는 보스 2(1번)가 연다.
    if info['tier'] > 1 and info['tier'] - 2 not in data['bosses']:
        return f'보스 {info["tier"] - 1} 처치 후 해금'
    need = info['requires']
    if need and not has_skill(need):
        return f'먼저 배워야 하는 스킬: {config.SKILLS[need]["name"]}'
    return None


def buy_skill(skill_id):
    cost = config.SKILLS[skill_id]['cost']
    if has_skill(skill_id) or skill_lock_reason(skill_id) or data['gold'] < cost:
        return False
    data['gold'] -= cost
    data['skills'].append(skill_id)
    save()
    return True


def forget_skill(skill_id):
    """개발자 테스트에서 배운 스킬을 지워 다른 조합을 시험한다. 이 스킬을 먼저 배워야 하는 스킬도 함께 지운다."""
    data['skills'].remove(skill_id)
    for skill in [skill for skill in data['skills'] if config.SKILLS[skill]['requires'] == skill_id]:
        forget_skill(skill)


def reset():
    global data
    data = default_data()
    save()
