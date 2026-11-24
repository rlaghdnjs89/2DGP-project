"""애니메이션 프레임마다 AI가 바꾼 얼굴을 베이스(base128_v2.png)의 얼굴로 되돌린다.
모자·머리 부분을 맞춰 보며 프레임의 머리 이동량(dx, dy)을 찾고, 그만큼 옮겨서 얼굴 칸만 덮어쓴다."""
import sys
from PIL import Image

HEAD = (28, 18, 72, 50)   # 이동량을 찾을 때 비교하는 머리 영역(얼굴 칸은 뺀다)
FACE = (41, 34, 49, 46)   # 덮어쓸 얼굴 칸: 안경, 눈, 코, 입
SEARCH = 4


def diff(base, frame, dx, dy):
    bp, fp = base.load(), frame.load()
    total = 0
    for y in range(HEAD[1], HEAD[3]):
        for x in range(HEAD[0], HEAD[2]):
            if FACE[0] <= x < FACE[2] and FACE[1] <= y < FACE[3]:
                continue
            b = bp[x, y]
            if not b[3]:
                continue
            f = fp[x + dx, y + dy]
            total += sum(abs(b[k] - f[k]) for k in range(3)) if f[3] else 300
    return total


def paste(base, frame):
    best = min(((diff(base, frame, dx, dy), dx, dy) for dx in range(-SEARCH, SEARCH + 1) for dy in range(-SEARCH, SEARCH + 1)))
    _, dx, dy = best
    bp, fp = base.load(), frame.load()
    for y in range(FACE[1], FACE[3]):
        for x in range(FACE[0], FACE[2]):
            if bp[x, y][3]:
                fp[x + dx, y + dy] = bp[x, y]
    return dx, dy


if __name__ == '__main__':
    base = Image.open(sys.argv[1]).convert('RGBA')
    for path in sys.argv[2:]:
        fr = Image.open(path).convert('RGBA')
        print(path, paste(base, fr))
        fr.save(path.replace('.png', '_face.png'))
