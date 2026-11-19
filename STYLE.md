# Blade Shift 아트 스타일 가이드 (STYLE.md)

게임 그림을 새로 만들거나 바꿀 때 지키는 기준이다. `create-game-assets` 스킬의 순서(조사 → 기술 프레임 → 시각 체계 → 매니페스트)를 따랐다.
생성 백엔드는 **PixelLab MCP**다. 규칙과 수치가 이 문서와 다르면 이 문서를 고치고 나서 작업한다.

---

## 0. 현황 진단 (2026-11-20 조사)

`assets/`의 PNG 142개(이펙트 34개 제외)를 실측하고, 그리는 코드(`sprite.py`, `player.py`, `monster.py`, `boss.py`, `midboss.py`, `obstacle.py`)를 확인했다.

| 묶음 | 만든 방법 | 화면 배율 | 색 수 | 문제 |
|---|---|---|---|---|
| 보스·중간 보스·탄·장애물·UI (`tools/make_art.py`) | 코드로 그림 | 2배 (`SPRITE_SCALE`) | 2~15색 | 밀도는 맞다. 외곽선 `#1a1020`, 광원 규칙 없음 |
| 플레이어 stage1/2 (PixelLab → `make_player_art.py`) | 192px 생성 후 높이 100px로 축소 | **1배** | 3,000~9,500색 | 축소 리샘플로 픽셀 격자가 무너졌다. 반투명 가장자리 수천 px |
| 일반 몬스터 grunt·goblin·mage·familiar (Gemini) | 축소 | **1배** | 1,000~9,400색 | 플레이어와 같은 문제 |
| 배경 `bg/` (Gemini) | 1280×720 축소 | **1배** | 7,000~38,000색 | stage1 원경 명도 0.62로 캐릭터보다 밝다 |
| 지면 `ground_phase*`, stage2 발판 (Gemini) | 잘라 붙임 | **1배** | 600~21,000색 | 다른 지형 오브젝트(2배, 4~7색)와 밀도가 다르다 |
| 이펙트 `fx/` (pixelfx, MIT) | 렌더링 | 2~5배 | 시트마다 다름 | 3·4·5배로 그리는 효과가 있어 밀도가 섞인다 |
| `assets/player/*.png` (최상위 10개) | 코드로 그림 | — | — | **코드에서 쓰지 않는다** (`PlayerArt`는 `stage<N>/`만 읽는다) |

결론: 화면 1px = 그림 1px인 그림과 화면 2px = 그림 1px인 그림이 한 화면에 섞여 있다. 아래 규칙으로 **전부 2배 밀도**로 통일한다.

---

## 1. 기술 프레임

| 항목 | 값 |
|---|---|
| 엔진 | pico2d (SDL2). 확대는 SDL 기본값인 최근접(nearest)이다. 렌더 힌트를 바꾸지 않는다 |
| 화면 | 1280×720 |
| **논리 해상도** | **640×360**. 그림 1px = 화면 2×2px (`config.SPRITE_SCALE = 2`) |
| 시점 | 정측면(side view), 횡스크롤. 플레이어는 오른쪽으로 달린다 |
| 기본 방향 | 플레이어는 오른쪽(east), 적은 왼쪽(west)을 보게 그린다. 반대 방향은 코드가 좌우 반전한다 |
| 알파 | 0 또는 255만 쓴다. 반투명은 그림에 굽지 않고 코드의 `opacity`로 처리한다 |
| 포맷 | PNG RGBA, 프레임은 가로 한 줄 스트립, 프레임 사이 여백 없음 |
| 기준점 | 지상 캐릭터는 발바닥이 프레임 맨 아래 1px 위(아래 여백 1px). 비행체·탄은 프레임 중심 |
| 파일 이름 | `<대상>_<동작>.png`, 플레이어는 `player/stage<N>/<동작>.png`. 기존 이름을 그대로 써서 코드 경로를 바꾸지 않는다 |

---

## 2. 기준 그리드 (규칙 1)

모든 그림은 **같은 픽셀 밀도(그림 1px = 화면 2px)** 로 그리고 2배로만 그린다. 그림을 리샘플로 늘이거나 줄이지 않는다.

### 2-1. 캐릭터 캔버스

| 대상 | 캔버스 (그림 px) | 몸 높이 (그림 px) | 화면 높이 | 근거 |
|---|---|---|---|---|
| 플레이어 (stage1~3) | **64×64** | 50 | 100 | `PLAYER_H = 100` |
| 플레이어 공격·이동 동작 (slash, cut, dash, charge) | **96×64** 허용 | 50 | 100 | 칼끝이 64를 넘는다. 발 기준점과 몸 위치는 64×64와 같게 둔다 |
| 플레이어 slide | 64×64 | ≤ 25 | ≤ 50 | `SLIDE_H = PLAYER_H × 0.5` |
| 일반 몬스터 (grunt, goblin, mage, familiar) | **64×64** | 히트박스 높이 ÷ 2 | 히트박스 높이 | 예: grunt 90 → 45px |
| 보스·중간 보스 (수문장, 마녀, 집행자, 빗자루 마녀) | **96×96** | ≤ 92 | ≤ 184 | 위아래 2px씩 여백 |

- 한 캐릭터의 모든 동작은 같은 캔버스, 같은 몸 높이, 같은 발 위치로 그린다. 프레임마다 키가 변하면 반려한다.
- 사망 연출은 그 캐릭터 캔버스를 그대로 쓴다. 조각이 캔버스 밖으로 나가면 코드 이펙트로 처리한다.

### 2-2. 배경·타일·오브젝트

| 대상 | 크기 (그림 px) | 화면 크기 |
|---|---|---|
| 타일 기본 단위 | **16×16** (지형), **32×32** (큰 지형 블록) | 32, 64 |
| 지면 띠 `ground_phase*` | 가로로 이어지는 높이 **60** (`GROUND_TOP 120 ÷ 2`), 윗면은 16px 타일 한 줄 | 높이 120 |
| 발판 `platform_phase*`, `platform_cap_phase*` | 16px 타일 단위로 이어 붙임 | |
| 장애물 | 화면 판정 크기 ÷ 2 (예: `low_size (84, 76)` → 42×38, `BOULDER_SIZE 80` → 40×40) | 판정 크기 |
| 원경 `bg/phase*_far` | **1280×360** (좌우가 이어지는 2화면 폭) | 2560×720 |
| 근경 `bg/phase*_near` | **640×360** | 1280×720 |
| UI 아이콘 | 16×16 (하트), 14×14 (동전 프레임), 10×10 (자물쇠) | 2배 |

- 지면, 발판, 장애물, 관문, 제단은 캐릭터와 같은 레이어에 있으므로 2-1과 같은 밀도다.
- 1×1 채움 텍스처(`ui/black`, `ui/white`, `ui/warning`, `monster/shock`)와 `ui/darkness`, 글꼴(Galmuri11)은 그리드 규칙에서 뺀다.

### 2-3. 이펙트

- 이펙트도 기본은 2배로 그린다.
- 화면 전체를 덮는 연출(`impact-frame` ×5)만 예외로 둔다. 그 밖에 3배 이상으로 그리는 효과(`CUT_FX_SCALE 3`, `BOSS_FX_SCALE 4`, `PERFECT_FX_SCALE` 등)는 매니페스트의 이펙트 항목에서 교체하거나 리맵할 때 2배 시트로 다시 만든다.

---

## 3. 컬러 팔레트 (규칙 2)

**게임 전체 24색.** 아래 표 밖의 색은 쓰지 않는다. 모든 결과물은 `reduce_colors`(palette_image)나 생성 도구의 `palette` 인자로 이 24색에 맞춘다.

| ID | HEX | 역할 | H | S | V |
|---|---|---|---|---|---|
| N0 | `#0d0a12` | **외곽선 전용**, 가장 깊은 그림자 | 262 | 0.44 | 0.07 |
| N1 | `#211b2b` | 깊은 그림자 | 262 | 0.37 | 0.17 |
| N2 | `#3c3549` | 그림자 | 261 | 0.27 | 0.29 |
| N3 | `#5f586b` | 중간 회색 (금속·돌 중간) | 262 | 0.18 | 0.42 |
| N4 | `#8d8798` | 밝은 회색 | 261 | 0.11 | 0.60 |
| N5 | `#c4bfcc` | 하이라이트 | 263 | 0.06 | 0.80 |
| N6 | `#f5f1e8` | 최고 하이라이트, 피격 번쩍임(`_flash`) | 42 | 0.05 | 0.96 |
| B1a | `#363c3b` | 배경 · 스테이지 1 고성 (어두움) | 170 | 0.10 | 0.24 |
| B1b | `#535c5b` | 배경 · 스테이지 1 고성 (중간) | 173 | 0.10 | 0.36 |
| B1c | `#77807e` | 배경 · 스테이지 1 고성 (밝음) | 167 | 0.07 | 0.50 |
| B2a | `#1e2230` | 배경 · 스테이지 2 균열 (어두움) | 227 | 0.38 | 0.19 |
| B2b | `#303648` | 배경 · 스테이지 2 균열 (중간) | 225 | 0.33 | 0.28 |
| B2c | `#4a5266` | 배경 · 스테이지 2 균열 (밝음) | 223 | 0.27 | 0.40 |
| B3a | `#261719` | 배경 · 스테이지 3 심연 (어두움) | 352 | 0.39 | 0.15 |
| B3b | `#40292a` | 배경 · 스테이지 3 심연 (중간) | 357 | 0.36 | 0.25 |
| B3c | `#5c4243` | 배경 · 스테이지 3 심연 (밝음) | 358 | 0.28 | 0.36 |
| C1 | `#7a1028` | 캐릭터 · 핏빛/와인 (빨강 계열의 어두운 면) | 346 | 0.87 | 0.48 |
| C2 | `#d9a07f` | 캐릭터 · 피부 | 22 | 0.41 | 0.85 |
| P1 | `#e8263d` | **포인트** · 크림슨: 플레이어 눈·칼날, HP, 위험 표시 | 353 | 0.84 | 0.91 |
| P2 | `#ff7a2e` | **포인트** · 불꽃: 화상, 집행자, 운석 | 22 | 0.82 | 1.00 |
| P3 | `#ffc93c` | **포인트** · 금: 동전, 보상, 번개 중심 | 43 | 0.76 | 1.00 |
| P4 | `#6a3be0` | **포인트** · 비전 보라: 마녀, 균열 | 257 | 0.74 | 0.88 |
| P5 | `#a070ff` | **포인트** · 연보라: 보라 계열 하이라이트 | 260 | 0.56 | 1.00 |
| P6 | `#29c8ff` | **포인트** · 전기 청록: 번개, 얼음, 패링 | 195 | 0.84 | 1.00 |

```text
#0d0a12 #211b2b #3c3549 #5f586b #8d8798 #c4bfcc #f5f1e8
#363c3b #535c5b #77807e #1e2230 #303648 #4a5266 #261719 #40292a #5c4243
#7a1028 #d9a07f #e8263d #ff7a2e #ffc93c #6a3be0 #a070ff #29c8ff
```

### 3-1. 사용 규칙

| 레이어 | 쓸 수 있는 색 | 조건 (HSV) |
|---|---|---|
| 배경 원경·근경 | 그 스테이지의 B 3색 + N0~N2 | S ≤ 0.40, V ≤ 0.50. N3 이상과 C·P는 쓰지 않는다 |
| 지면·발판·장애물 | 그 스테이지의 B 3색 + N0~N4 | 위험 장애물(가시, 장벽 봉인)만 P 1색을 허용 |
| 캐릭터·몬스터·보스 | N 전부 + C + P | 한 캐릭터는 **P를 최대 2색**까지. 실루엣 안에서 P가 차지하는 면적은 10~20% |
| 이펙트·탄 | N4~N6 + P | 배경과 겹쳐도 보여야 하므로 S ≥ 0.55인 P를 중심에 둔다 |
| UI | N + P1(HP) + P3(골드) | 글자는 코드(Galmuri11)로 그린다 |

- **명도 분리:** 배경의 가장 밝은 색(V 0.50)이 캐릭터 하이라이트(N4 0.60 이상)보다 항상 어둡다. 회색조로 바꿔도 캐릭터 실루엣이 배경에서 떨어져 보여야 한다.
- **스테이지별 포인트:** 스테이지 1 = P1, 스테이지 2 = P4·P5·P6, 스테이지 3 = P1·P2. 다른 스테이지의 포인트 색을 배경에 섞지 않는다.
- **변형 시트:** `_flash`는 실루엣 전체를 N6 한 색으로, `_rage`는 몸의 N2·N3를 C1·P1로 바꾼 리컬러로 만든다. 따로 생성하지 않고 원본에서 스크립트로 만든다.
- 디더링은 쓰지 않는다. 그라데이션은 같은 램프의 색 띠로 나눈다.

---

## 4. 광원과 외곽선 (규칙 3)

### 4-1. 광원

- **좌상단 45도 단일 광원.** 기본 방향으로 그린 그림에서 위·왼쪽 면이 밝고, 아래·오른쪽 면이 어둡다.
- 밝기 단계는 한 재질당 **3단계**(그림자 / 기본 / 하이라이트)로 끝낸다. 하이라이트는 위·왼쪽 모서리 1px 줄에만 둔다.
- 역광, 림 라이트, 두 번째 광원, 발광 재질의 반사광을 그리지 않는다. 빛나는 부분(눈, 칼날, 마법진)은 P 색을 칠할 뿐 주변을 밝히지 않는다.
- 바닥 그림자(드롭 섀도)를 그림에 굽지 않는다.
- 코드가 좌우 반전한 그림은 광원이 우상단으로 바뀐다. 이 차이는 허용한다. 반전 전용 시트를 따로 만들지 않는다.

### 4-2. 외곽선

- **바깥 실루엣에 1px N0(`#0d0a12`) 외곽선**을 두른다. 상하좌우로 이어지게(4-연결) 두르고, 모서리 대각 픽셀은 생략해도 된다.
- 안쪽 경계(팔과 몸통, 옷 겹침)는 N0이 아니라 그 재질 램프의 가장 어두운 색으로 1px 긋는다.
- 외곽선은 그림 픽셀 기준 1px이다. 화면에서는 2px로 보인다. 2px 이상 두께, 끊긴 선, 색이 다른 외곽선은 반려한다.
- **적용 대상:** 캐릭터, 몬스터, 보스, 탄, 장애물, 지면·발판 윗면, 관문, 제단, UI 아이콘.
- **예외:** 배경 원경·근경은 외곽선을 두르지 않는다(깊이감과 저대비 유지). 이펙트는 시트에 외곽선이 없으면 더하지 않는다.
- 스테이지 1 플레이어처럼 몸이 N0·N1인 캐릭터는 외곽선이 몸에 묻힌다. 이때는 P1(눈·칼날)과 N2 안쪽 하이라이트로 형태를 읽히게 하고, 배경 쪽 명도(B1)로 실루엣을 분리한다.

---

## 5. 형태·디테일·모션

- **형태:** 플레이어와 보스는 각진 실루엣(삿갓, 칼, 갑옷 모서리). 마녀 계열은 둥근 곡선과 뾰족한 모자. 함정과 위험물은 삼각형.
- **실루엣 우선순위:** 칼, 머리 장식(삿갓·머리칼), 다리 순서로 몸에서 떨어져 보여야 한다. 64px에서 칼이 몸통에 묻히면 반려한다.
- **디테일 밀도:** 얼굴은 눈 1~2px만. 옷 주름은 동작마다 같은 자리에 2~3줄. 디테일은 머리·손·무기에 모은다.
- **모션:** 빠르고 끊어지는 동작. 예비 동작 1프레임, 공격 1~2프레임, 회복 1~2프레임. 달리기는 머리 높이를 ±1px 안에서만 흔든다.
- **넣지 않는 것:** 글자, 서명, 모션 블러, 연기 잔상, 그림에 구운 검기·불꽃·불티(검기는 `fx/` 이펙트로 그린다), 바닥 그림자, 반투명 픽셀.

---

## 6. PixelLab 생산 파이프라인

### 6-1. 도구 선택

| 대상 | 도구 | 설정 |
|---|---|---|
| 캐릭터 디자인 (한 장) | `create_image_pro_flash` | 64×64 / 96×64 / 96×96 네이티브 프리셋, `no_background: true`, `palette`: 24색, `palette_name: "BladeShift24"`, `style_image`: 승인된 기준 스프라이트 |
| 캐릭터 애니메이션 | `animate_image_pixminimax` | `view: "side"`, `direction: "east"`(적은 `"west"`), 4~8프레임. 결과의 index 0은 입력 프레임이다 |
| 작은 수정 | `pixelart_workbench` (무료) | 외곽선 보정, 이펙트·잔상 지우기, 픽셀 단위 수정 |
| 색 고정 | `reduce_colors` | 한 동작의 프레임을 **한 번에** 넣고 `palette_image`에 24색 팔레트 PNG를 준다. `dithering: "none"` |
| 지면·발판 | `create_sidescroller_tileset` | `tile_size: 16` 또는 `32`, `shading: "basic shading"`, `detail: "medium detail"` |
| 장애물·관문·제단 | `create_image_pro_flash` / `create_object_pro_flash` | 판정 크기 ÷ 2 캔버스, 팔레트 고정 |
| 배경 | `image_to_pixelart_pro_flash` + 조립 | Pro Flash 캔버스 상한이 256이므로 256 이하 조각으로 만들어 이어 붙이거나, 기존 배경을 1280×360 / 640×360으로 줄인 뒤 B 팔레트로 변환한다 |
| UI 아이콘 | `create_ui_asset` 또는 `pixelart_workbench` | 16×16 이하는 직접 찍는 편이 싸고 정확하다 |
| 이펙트 리맵 | `vfx_workbench` 또는 `reduce_colors` | 기존 pixelfx 시트를 2배 밀도·P 팔레트로 맞춘다 |

- 생성 전에 `get_balance`로 잔여 생성 횟수를 확인한다. 가격은 `search_help(tool=...)`로 무료 확인한다.
- `animate_image_pixminimax`는 팔레트 인자가 없다. 생성 직후 `reduce_colors`로 24색에 맞춘다.
- 같은 묶음(한 캐릭터의 모든 동작, 한 스테이지의 지형)은 같은 `style_image`와 같은 `seed`로 만든다.

### 6-2. 프롬프트 카드

동작마다 아래 블록을 빠짐없이 채운 완성형 프롬프트를 따로 쓴다(공통 블록을 따로 빼지 않는다).

```text
ROLE/PURPOSE: production sprite for a 2D side-scrolling slash-runner, [gameplay role]
SUBJECT: [character], [action]
VIEW: pure side view, facing [east/west], full body, feet on the bottom row
ART DIRECTION: angular silhouette, 3-step cel shading, light from top-left at 45 degrees,
  1px dark outline #0d0a12 around the whole silhouette, no anti-aliasing
GAME-SCALE READ: [weapon / headgear / eyes] must read at [64x64] on a [stage] background
TECHNICAL OUTPUT: [64x64 | 96x64 | 96x96] canvas, transparent background, body [50] px tall
LOCKS: same character, proportions, costume, palette and outline as the reference sprite
EXCLUDE: text, signature, motion blur, smoke trails, slash arcs, sparks, fire, ground shadow,
  semi-transparent pixels, second character, cropped weapon
```

### 6-3. 정규화와 검사

1. 이펙트 잔상·연기 픽셀을 지우고(`pixelart_workbench` 또는 스크래치 스크립트), 몸에서 떨어진 작은 덩어리를 지운다.
2. 프레임을 같은 캔버스에 발 기준점을 맞춰 놓고 가로 스트립으로 붙인다.
3. 자동 검사:

   ```bash
   python .claude/skills/create-game-assets/scripts/asset_report.py assets/player/stage1/idle.png \
     --expect-size <W>x<H> --require-alpha --max-colors 24 --json
   ```

4. 체커보드 위 미리보기:

   ```bash
   python .claude/skills/create-game-assets/scripts/build_preview_sheet.py assets/player/stage1/*.png \
     --out <스크래치>/preview.png --columns 4 --cell-size 192
   ```

5. 게임에서 실제 배경 위에 띄워 확인한다(F1 개발 패널로 해당 스테이지·보스에서 시작).

### 6-4. 승인 기준

- 24색 밖의 색이 없다. 반투명 픽셀이 없다.
- 외곽선이 1px N0으로 끊김 없이 둘러져 있다(배경 제외).
- 하이라이트가 위·왼쪽, 그림자가 아래·오른쪽에 있다.
- 캔버스, 몸 높이, 발 기준점이 2장의 표와 같고 프레임 사이에 흔들리지 않는다.
- 실제 게임 화면, 그 스테이지의 배경 위에서 실루엣이 읽힌다.
- 출처를 `assets/CREDITS.md`에 기록했다.

---

## 7. ASSET_MANIFEST (규칙 4)

상태: `교체`(새 규칙으로 다시 만든다) · `리맵`(그림은 두고 밀도·팔레트·외곽선만 맞춘다) · `유지` · `삭제`(쓰지 않는 파일) · `신규`.
프레임 수는 현재 시트 기준이다. 교체할 때 늘리거나 줄여도 되며, 코드가 스트립 폭에서 프레임 수를 읽는 묶음(플레이어)은 코드 수정이 필요 없다.

### 7-1. 단계 A — 스타일 타깃 (먼저 승인)

| ID | 파일 | 캔버스 | 내용 |
|---|---|---|---|
| A-1 | `player/stage1/idle.png` | 64×64 ×5 | 기준 스프라이트. 이후 모든 생성의 `style_image` |
| A-2 | `bg/phase1_near.png` 일부 | 640×360 중 256×256 조각 | A-1을 올려 명도 분리를 확인 |
| A-3 | `monster/grunt_run.png` | 64×64 ×2 | 적 쪽 기준 |

세 장을 한 화면(실제 게임 배율)에 놓고 승인한 뒤 다음 단계로 간다.

### 7-2. 단계 B — 플레이어

| ID | 파일 | 현재 | 목표 캔버스 × 프레임 | 상태 |
|---|---|---|---|---|
| PL1-idle | `player/stage1/idle.png` | 184×164 ×5, 1배 | 64×64 ×4~5 | 교체 |
| PL1-run | `player/stage1/run.png` | ×8 | 64×64 ×6~8 (칼은 허리에) | 교체 |
| PL1-rise / fall | `player/stage1/rise.png`, `fall.png` | ×3, ×3 | 64×64 ×3 | 교체 |
| PL1-slide | `player/stage1/slide.png` | ×3 | 64×64 ×3, 높이 ≤ 25 | 교체 |
| PL1-slash | `player/stage1/slash.png` | ×4 | 96×64 ×4 | 교체 |
| PL1-dash | `player/stage1/dash.png` | ×3 | 96×64 ×3 | 교체 |
| PL1-charge / cut | `player/stage1/charge.png`, `cut.png` | ×5, ×6 | 96×64 ×5, ×6 | 교체 |
| PL1-hit | `player/stage1/hit.png` | ×3 | 64×64 ×3 | 교체 |
| PL2-idle / run | `player/stage2/idle.png`, `run.png` | 141×105 ×4, ×6 | 64×64 ×4, ×6 | 교체 |
| PL2-나머지 8개 | `player/stage2/{rise,fall,slide,slash,dash,charge,cut,hit}.png` | 없음 (stage1로 대체 중) | 1장과 같음 | 신규 |
| PL3-전체 10개 | `player/stage3/*.png` | 없음 | 1장과 같음 | 신규 (디자인 미정) |
| PL-legacy | `player/{idle,run,...}.png` 최상위 10개 | 코드에서 쓰지 않음 | — | 삭제 |

- 원본 디자인은 `tools/player_src/stage<N>/design.png`를 `style_image`로 쓰되, 결과는 64×64로 새로 그린다(축소 금지).
- `tools/make_player_art.py`는 지금 idle 높이를 100px로 **리샘플 축소**하고 `PlayerArt`는 1배로 그린다. 교체 시 스크립트를 "축소 없이 정렬만" 하도록 고치고 `PlayerArt`의 `Strip(..., 1)`을 2배로 바꿔야 한다(코드 작업, 이 문서 범위 밖).

### 7-3. 단계 C — 일반 몬스터

| ID | 파일 | 현재 | 목표 | 상태 |
|---|---|---|---|---|
| M-grunt | `monster/grunt_{run,windup,attack,recover,death}.png` | 262×108 ×2/1/1/1, death 262×148 ×5, 1배 | 64×64, 몸 45px | 교체 |
| M-goblin | `monster/goblin_{idle,windup,charge,death}.png` | 138×107 ×1/1/2, death ×5, 1배 | 64×64 | 교체 |
| M-mage | `monster/mage_{idle,cast,death}.png` | 152×131 ×2/2, death ×5, 1배 | 64×64 | 교체 |
| M-familiar | `monster/familiar_{float,death}.png` | 158×144 ×5, death ×5, 1배 | 64×64 (비행, 중심 기준) | 교체 |

- `monster_strip()`이 `scale=1`로 그린다. 교체 시 2배로 바꾸는 코드 작업이 따른다.

### 7-4. 단계 D — 스테이지 지형과 배경

| ID | 파일 | 현재 | 목표 | 상태 |
|---|---|---|---|---|
| T-ground1~3 | `map/ground_phase{1,2,3}.png` | 2560×120, 1배, 수천~2만 색 | 높이 60, 16px 타일 반복, 2배 | 교체 |
| T-plat1, T-plat3 | `map/platform_phase{1,3}.png`, `platform_cap_phase{1,3}.png` | 2배, 4색 | 16px 타일 | 리맵 |
| T-plat2 | `map/platform_phase2.png`, `platform_cap_phase2.png` | 1배, 1,700색 | 16px 타일 | 교체 |
| O-low | `map/low_crate{,_big,_phase3}.png`, `low_rock{,_big,_phase3}.png` | 2배, 5색 | 30×30 / 42×38 | 리맵 |
| O-high | `map/high_pillar{,_phase3}.png` | 2배, 4색 | 75×265 | 리맵 |
| O-stage1 | `map/{spikes,barricade,beam,boulder,rubble}.png` | 2배, 4~7색 | 같은 크기 | 리맵 |
| O-wall | `map/wall_{top,bottom,break,seal}.png` | 2배 | 같은 크기 | 리맵 |
| O-gate | `map/gate{,_phase3}.png` | 64×300 ×6, 반투명 4만 px | 같은 크기, 반투명 제거 | 리맵 |
| O-altar | `map/altar.png` | 80×112 ×8, 반투명 5,700 px | 같은 크기, 반투명 제거 | 리맵 |
| BG-far1~3 | `bg/phase{1,2,3}_far.png` | 2560×720, 1배 | 1280×360, 2배, B 팔레트 | 교체 |
| BG-near1~3 | `bg/phase{1,2,3}_near.png` | 1280×720, 1배, 반투명 8만~16만 px | 640×360, 2배, B 팔레트 | 교체 |

- 배경을 2배로 그리려면 `background.py`의 그리는 크기도 바꿔야 한다(코드 작업).

### 7-5. 단계 E — 보스, 중간 보스, 투사체

| ID | 파일 | 현재 | 목표 | 상태 |
|---|---|---|---|---|
| BS-warden | `monster/boss_{idle,walk,windup,attack,recover,guard,groggy,death}.png` | 172×172 ×4/6/2/2/2/2/2, death ×6, 2배 | 96×96 | 교체 |
| BS-warden-var | `monster/boss_*_flash.png`, `boss_*_rage.png` | 원본에서 파생 | 3-1 변형 규칙으로 스크립트 생성 | 교체 (파생) |
| BS-wave | `monster/boss_wave.png` | 48×40 ×4 | 같은 크기 | 리맵 |
| BS-exec | `monster/exec_{idle,walk,windup,high,low,throw,recover,groggy,death}.png` | 172×172, 2배 | 96×96 | 교체 |
| BS-exec-var | `monster/exec_*_flash.png` | 파생 | 스크립트 생성 | 교체 (파생) |
| BS-exec-sword | `monster/exec_sword.png` | 64×24 ×2 | 같은 크기 | 리맵 |
| BS-witch | `monster/witch_{float,cast,death}.png` | 96×112 ×6/3, death ×5 | 96×96 | 교체 |
| BS-witch-var | `monster/witch_*_flash.png` | 파생 | 스크립트 생성 | 교체 (파생) |
| BS-witch-circle | `monster/witch_circle.png` | 48×48 ×6 | 같은 크기 | 리맵 |
| MB-broom | `monster/broom_{fly,cast,death}.png` + `_flash` | 128×112 ×6/3, death ×5 | 96×96 | 교체 |
| PJ-bullets | `monster/bullet{,_black,_purple,_reflected}.png` | 16×16 ×4 | 같은 크기 | 리맵 |
| PJ-etc | `monster/{bullet_spark,rift_orb,meteor,bolt,ice_shard,stun_stars}.png` | 2배, 2~6색 | 같은 크기 | 리맵 |

### 7-6. 단계 F — UI와 이펙트

| ID | 파일 | 현재 | 목표 | 상태 |
|---|---|---|---|---|
| UI-heart | `ui/heart_{full,empty}.png` | 16×16, 4색 | 같은 크기, P1·N 팔레트 | 리맵 |
| UI-coin | `ui/coin.png` | 14×14 ×4, 3색 | 같은 크기, P3·N 팔레트 | 리맵 |
| UI-lock | `ui/lock.png` | 10×10 | 같은 크기 | 리맵 |
| UI-fill | `ui/{black,white,warning}.png`, `monster/shock.png`, `ui/darkness.png` | 채움 텍스처 | — | 유지 |
| UI-font | `fonts/Galmuri11.ttf` | OFL | — | 유지 |
| FX-all | `fx/*.png` 34종 (+ JSON) | pixelfx MIT, 2~5배 | 2배 밀도, P 팔레트 | 리맵 (후순위) |

### 7-7. 집계

| 상태 | 파일 수 (대략) |
|---|---|
| 교체 | 플레이어 12 + 몬스터 16 + 보스·중간 보스 원본 26 + 지형·배경 11 = 약 65 (파생 `_flash`·`_rage` 32개는 스크립트로) |
| 신규 | 플레이어 stage2 8 + stage3 10 = 18 |
| 리맵 | 지형 오브젝트 약 20, 투사체 11, UI 4, 이펙트 34 |
| 삭제 | `player/` 최상위 10 |

---

## 8. 미결 사항

| 항목 | 내용 | 제안 |
|---|---|---|
| 보스 판정 크기 | 96×96 캔버스에서 보스 몸은 최대 화면 184px. `BOSS_H 210`, `EXEC_H 190`보다 작다 | 판정을 184 이하로 낮추고 관련 수치(`BOSS_STRIKE_H` 등)를 함께 점검한다. 바꾸지 않으려면 보스만 128×128 예외를 둔다 |
| 1배 → 2배 코드 변경 | `PlayerArt`, `monster_strip`, `background.py`, `make_player_art.py`가 1배 전제 | 묶음을 교체할 때 같은 커밋에서 바꾼다 |
| 팔레트 파일 | `reduce_colors`의 `palette_image`로 쓸 24색 PNG가 없다 | `assets/palette.png`(24×1)를 만들어 둔다 |
| 이펙트 배율 | 3~5배로 그리는 효과가 있다 | 단계 F에서 2배 시트로 다시 렌더링하고 `*_FX_SCALE` 상수를 정리한다 |
| 스테이지 3 플레이어 | 디자인이 정해지지 않았다 | 스테이지 2 디자인을 `style_image`로 두고 "어둠에서 더 풀려난" 방향으로 설계 |
