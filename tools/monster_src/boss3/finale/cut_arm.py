"""펀치 자세와 공중 내려찍기 자세에서 앞팔을 어깨에서 잘라 팔 없는 몸과 잘린 팔로 나누고, 잘린 어깨에 피 묻은 단면을 그린다."""
from PIL import Image

# 단면(어깨 끝 몇 줄)에 칠하는 피 색. 바깥쪽이 짙다.
STUMP = ((92, 8, 14), (150, 14, 22), (205, 30, 34))


def split(name, is_arm, stump_rows):
    """is_arm(x, y)가 참인 픽셀을 팔로 떼어 내고, stump_rows의 (y, x)에 단면을 그린다."""
    src = Image.open(f'{name}256.png').convert('RGBA')
    body = src.copy()
    arm = Image.new('RGBA', src.size, (0, 0, 0, 0))
    bp, ap, sp = body.load(), arm.load(), src.load()
    for y in range(src.height):
        for x in range(src.width):
            if sp[x, y][3] and is_arm(x, y):
                ap[x, y] = sp[x, y]
                bp[x, y] = (0, 0, 0, 0)
    for y, x in stump_rows:
        # 몸 쪽으로 들어가며 단면을 3픽셀 두께로 칠한다.
        for i, color in enumerate(STUMP):
            if bp[x + i, y][3]:
                bp[x + i, y] = color + (255,)
    body.save(f'{name}_body.png')
    arm.save(f'{name}_arm.png')
    print(name, 'body', body.getbbox(), 'arm', arm.getbbox())


# 펀치: 앞으로 뻗은 팔(가로 띠)과 그 앞의 불꽃 주먹. 허리의 다른 손(x 80~90, y 170 아래)은 남긴다.
split('punch', lambda x, y: (x < 97 and 138 <= y <= 168) or (x < 78 and 128 <= y <= 176),
      [(y, 97) for y in range(144, 167)])
# 공중 내려찍기: 어깨에서 왼쪽 아래로 뻗은 팔. 투구(y 141 위)는 남긴다.
split('dive', lambda x, y: x < 95 and y > 141, [(y, 88) for y in range(138, 152)])
