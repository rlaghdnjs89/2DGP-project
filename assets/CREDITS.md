# 에셋 출처

| 파일 | 출처 | 라이선스 |
|---|---|---|
| `fonts/Galmuri11.ttf` | [Galmuri](https://github.com/quiple/galmuri), Lee Minseo | SIL OFL 1.1 (`fonts/Galmuri-OFL.txt`) |
| `player/`, `monster/`(보스, 중간 보스와 그 공격, 탄), `map/`(지면, 스테이지 2 발판 제외), `ui/` | 이 프로젝트의 `tools/make_art.py`가 코드로 그림 (Claude와 함께 작성) | 프로젝트 소유 |
| `map/ground_phase*`, `map/platform_phase2`, `map/platform_cap_phase2` | 생성형 AI(Google Gemini)로 만든 지면 그림에서 걷는 면 아래 120px 띠를 잘라 좌우 반전본을 이어 붙임. 발판은 떠 있는 석판의 앞줄을 잘라 만듦 | 프로젝트 소유 |
| `monster/grunt_*`, `goblin_*`, `familiar_*`, `mage_*` | 생성형 AI(Google Gemini)로 만든 시트에서 초록 배경을 지우고 프레임별로 잘라 줄임. 사망 프레임은 첫 프레임을 조각내 만듦 | 프로젝트 소유 |
| `bg/` | 생성형 AI(Google Gemini)로 만든 그림을 1280×720으로 줄이고 근경의 초록 배경을 투명하게 바꾸고 색을 옅게 함. 원경은 좌우 반전본을 이어 붙임 | 프로젝트 소유 |
| `fx/sword-slash` | [pixelfx](https://github.com/patch-gg/pixelfx), `melee/sword-slash`를 `--sheet --no-actor --bg none`으로 렌더링 | MIT, Patch, Hugo Duprez |
| `sound/` | 이 프로젝트의 `tools/make_audio.py`가 코드로 합성함 (Claude와 함께 작성). 아래 징 녹음과 비명 녹음 말고는 녹음을 쓰지 않음 | 프로젝트 소유 |
| `sound/boss_intro_*`, `boss_death`, `final_reveal`, `final_ignite`, `evolve`, `skill_learn`, `victory`에 섞은 징 소리 | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:240382_the-very-real-horst_chinese-gong-finish-session-2014-06-10-29-143.wav), the_very_Real_Horst | CC0 1.0 |
| `sound/scream_*` (잡몹 검사의 단말마) | [OpenGameArt "grunts of male death and pain"](https://opengameart.org/content/grunts-male-death-and-pain), thebardofblasphemy. 세 구간을 잘라 씀 | CC0 1.0 |
| `music/title` | "Ishikari Lore" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/prologue` | "Tempting Secrets" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/hideout` | "Senbazuru" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/run1` | "Mountain Emperor" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/lord` | "Clash Defiant" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/castle` | "Oppressive Gloom" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/boss1` | "Death and Axes" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/run2` | "Big Mojo" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/midboss` | "Unholy Knight" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/maze` | "Rites" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/boss2` | "Black Vortex" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/memory` | "Finding Movement" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/run3` | "Stormfront" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/abyss` | "Ghostpocalypse - 7 Master" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/abyss_route` | "Dark Times" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/boss3` | "Killers" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/final_intro`, `music/final` | "Final Battle of the Dark Wizards" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/clear` | "Heroic Age" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `music/calm` | "Ripples" Kevin MacLeod ([incompetech.com](https://incompetech.com)). `tools/make_audio.py`로 반복 구간을 잘라 이음매 없이 이어 붙임 | Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/ |
| `fx/impact-frame`, `fx/parry`, `fx/hit-spark`, `fx/crit-hit` | pixelfx, `impacts/`의 같은 이름 효과를 같은 방법으로 렌더링 | MIT, Patch, Hugo Duprez |
| `bg/phase1_far_rain`, `bg/phase1_near_rain`, `bg/rain_*` | 이 프로젝트의 `tools/make_rain_art.py`가 만듦. 비 배경은 `bg/phase1_*`를 흐리게 하고 어두운 빗안개 색으로 바꿈, 빗줄기와 물보라는 코드로 그림 (Claude와 함께 작성) | 프로젝트 소유 |
| `fx/level-up`, `fx/shield-block` | pixelfx, `ui/level-up`, `impacts/shield-block`을 같은 방법으로 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/spin-slash`, `fx/thrust`, `fx/double-slash` | pixelfx, `melee/`의 같은 이름 효과를 같은 방법으로 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/heavy-landing` | pixelfx, `impacts/heavy-landing`을 같은 방법으로 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/sword-slash-fire`, `-ice`, `-bolt` | pixelfx, `melee/sword-slash`를 같은 방법에 `--opts`의 `palette`로 색만 바꿔 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/ice-shatter` | pixelfx, `ice/ice-shatter`를 같은 방법에 `--fps 15`를 더해 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/zap-hit` | pixelfx, `lightning/zap-hit`을 같은 방법으로 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/ground-slam` | pixelfx, `impacts/ground-slam`을 같은 방법에 `--fps 15`를 더해 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/divine-shield`, `fx/resurrection` | pixelfx, `holy/divine-shield`, `holy/resurrection`을 `tools/make_skill_fx_art.py`로 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/skill-wave`, `fx/skill-iai-cut`, `fx/skill-wave-charge`, `fx/rampage-flames`, `player/stage3/*_aura`, `player/stage3/*_eyes` | PixelLab VFX Creator(MCP `vfx_workbench`)의 `wave_slash`, `dash_slash`, `orbit_motes`, `aura_flames` 부품으로 만든 시트(`tools/fx_src/skills`)를 `tools/make_skill_fx_art.py`가 게임 시트로 옮김. 몸 테두리와 눈빛은 스테이지 3 그림에서 코드로 그림 (Claude와 함께 작성) | PixelLab 이용 약관에 따라 생성자 소유 |
| `player/stage*/sheathe` | PixelLab(`animate_image_pixminimax`)으로 각 스테이지의 베기 끝 자세에서 대기 자세까지 칼을 칼집에 넣는 동작을 만들어 `tools/make_player_art.py`로 옮김 | PixelLab 이용 약관에 따라 생성자 소유 |
| `fx/flame-pillar` | pixelfx, `fire/flame-pillar`를 같은 방법에 `--fps 15`를 더해 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/blink-out`, `fx/blink-in`, `fx/black-hole` | pixelfx, `arcane/blink-out`, `arcane/blink-in`, `shadow/black-hole`을 같은 방법에 `--fps 15`를 더해 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/hammer-smash`, `fx/charge-up`, `fx/implosion`, `fx/plasma-explosion` | pixelfx, `melee/hammer-smash`, `lightning/charge-up`, `explosions/implosion`, `explosions/plasma-explosion`을 같은 방법으로 렌더링 | MIT, Patch, Hugo Duprez |
| `monster/boss_*` (봉인의 수문장, `boss_wave` 제외) | [PixelLab](https://pixellab.ai) `create_image_pro_flash`로 사용자의 디자인을 참고해 그리고 `edit_image_pro_flash`로 망치를 내려 든 자세로 고친 뒤 `animate_image_pixminimax`로 움직이고(처형 연출의 방패가 갈라진 자세도 `edit_image_pro_flash`로 그림) `tools/make_boss1_art.py`로 정리함. 원본은 `tools/monster_src/boss1/` | PixelLab 이용 약관에 따라 생성자 소유 |
| `monster/comrade_*` (봄 차원의 꿈속 동료 무진, 한결, 서린) | [PixelLab](https://pixellab.ai) `create_image_pro_flash`로 3단계 주인공을 적 크기로 줄인 그림을 스타일로 줘서 디자인하고 `animate_image_pixminimax`로 움직인 뒤 `tools/make_comrade_art.py`로 정리함. 원본은 `tools/monster_src/comrades/` | PixelLab 이용 약관에 따라 생성자 소유 |
| `monster/swordsman_*` | [PixelLab](https://pixellab.ai) `create_image_pro_flash`로 디자인하고 `animate_image_pixminimax`로 움직인 뒤 `tools/make_swordsman_art.py`로 정리함. 원본은 `tools/monster_src/swordsman/` | PixelLab 이용 약관에 따라 생성자 소유 |
| `map/low_rock_big`, `low_crate_big`, `spikes`, `barricade`, `beam`, `boulder`, `rubble`, `high_pillar_phase1`, `portcullis`, `pendulum` | [PixelLab](https://pixellab.ai) `create_image_pro_flash`로 스테이지 1 지면을 스타일 기준 삼아 그린 뒤 `tools/make_castle_obstacle_art.py`로 여백을 맞추고 사슬과 기둥 몸통을 이어 붙임. 원본은 `tools/map_src/stage1/` | PixelLab 이용 약관에 따라 생성자 소유 |
| `fx/thorns` | pixelfx, `nature/thorns`를 같은 방법에 `--opts`의 `glow`를 주황·빨강으로, `soil`을 회보라 돌 색으로 바꾸고 `last`를 0.75, `span`을 80으로 주어 렌더링. 마지막 가시 크기 배율 `last`와 가시 간격 `span` 옵션은 이 프로젝트를 위해 pixelfx 저장소의 `thorns.js`에 더함(Claude와 함께 작성) | MIT, Patch, Hugo Duprez |
| `fx/sunburst` | pixelfx, `holy/sunburst`를 `--sheet --no-actor --bg none`으로 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/dimension-*`, `fx/memory-*` | pixelfx, `weather/cherry-blossoms`, `weather/fireflies`, `weather/falling-leaves`, `weather/blizzard`, `transitions/slash-wipe`, `arcane/portal`(가늘고 길게), `shadow/grasping-hands`, `arcane/arcane-orb`(빨강·금빛·파랑), `critters/ghost`(주황), `holy/feather-burst`(분홍 꽃잎), `ice/blizzard-vortex`(남보라)를 `tools/render_dimension_fx.mjs`로 투명 배경에 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/abyss-eye`, `fx/abyss-tendrils` | pixelfx, `shadow/void-orb`, `shadow/shadow-tendrils`를 `tools/render_abyss_fx.mjs`로 투명 배경에 렌더링 | MIT, Patch, Hugo Duprez |
| `monster/abyss_wall`, `monster/abyss_wave`, `ui/rampage_vignette` | 이 프로젝트의 `tools/make_abyss_art.py`가 코드로 그림. 촉수 물결은 검귀의 참격(`monster/lord_slash`)을 남보라로 바꿔 칠하고 뒤집음 (Claude와 함께 작성) | 프로젝트 소유 |
| `monster/firefly`, `monster/bullet_snow` | 이 프로젝트의 `tools/make_dimension_art.py`가 코드로 그림 (Claude와 함께 작성) | 프로젝트 소유 |
| `fx/holy-pillar` | pixelfx, `holy/holy-pillar`를 같은 방법으로 렌더링 | MIT, Patch, Hugo Duprez |
| `player/stage1/charge_glow`, `player/stage2/charge_glow` | 이 프로젝트의 `tools/make_player_glow.py`가 같은 폴더의 `charge`를 금빛 실루엣으로 바꿔 만듦 (Claude와 함께 작성) | 원본 그림과 같음 |
| `fx/earth-spike` | pixelfx, `nature/earth-spike`를 `fx/dirt-explosion`과 같은 방법으로 회보라 돌 색으로 바꿔 렌더링. 보스 동작 시간은 `moves/earth-stomp`의 act를 따름 | MIT, Patch, Hugo Duprez |
| `fx/dirt-explosion` | pixelfx, `explosions/dirt-explosion`을 같은 방법에 `--opts`의 `palette`로 성 바닥의 회보라 돌 색으로 바꿔 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/parry-red` | pixelfx, `impacts/parry`를 같은 방법에 `--opts`의 `palette`로 붉게 바꿔 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/star-fall-sky`, `fx/meteor-sky` | pixelfx, `arcane/star-fall`을 `height` 290·`slant` 0.2·`land` false로, `fire/meteor`를 `drop` 1.8·`land` false로 주어 `tools/render_sky_fx.mjs`로 렌더링(그림판을 넓혀 하늘에서 떨어져 땅에 닿지 않고 아래로 빠져나가게 함). `height`, `slant`, `drop`, `land` 옵션은 이 프로젝트를 위해 pixelfx 저장소의 `star-fall.js`, `meteor.js`에 더함(Claude와 함께 작성) | MIT, Patch, Hugo Duprez |
| `fx/plasma-shot-shadow`, `fx/plasma-shot-volt` | pixelfx, `projectiles/plasma-shot`을 같은 방법에 `--opts`의 `palette`로 pixelfx의 `shadow`, `volt` 색을 주어 렌더링 | MIT, Patch, Hugo Duprez |
| `fx/pixel-dissolve`, `fx/starry-sky` | pixelfx, `transitions/pixel-dissolve`를 `palette`로 pixelfx의 `arcane` 색을 주어, `weather/shooting-stars`를 `meteors` false(별똥별 없이)로 미리보기 밤하늘(`bg` sky)까지 구워 넣어 `tools/render_midboss_fx.mjs`로 렌더링. `meteors` 옵션은 이 프로젝트를 위해 pixelfx 저장소의 `shooting-stars.js`에 더함(Claude와 함께 작성) | MIT, Patch, Hugo Duprez, Sprite Fusion(sparkle) |
| `fx/blood-spray` | pixelfx 저장소에 이 프로젝트용으로 새로 작성한 `impacts/blood-spray`(Claude와 함께 작성)를 `--sheet --no-actor --bg none`으로 렌더링. 방울 처리는 pixelfx `nature/_lib.js`의 Drops를 씀 | MIT, Patch, Hugo Duprez (Drops), 효과 자체는 프로젝트 소유 |
| `map/castle_gate`, `map/castle_gate_door`, `bg/castle_corridor`, `bg/castle_hall` | [PixelLab](https://pixellab.ai) `create_image_pro`로 스테이지 1 화면을 스타일 기준 삼아 성문, 복도, 보스방을 그리고, 닫힌 문은 `inpaint_image_pro_flash`, 문이 열리는 동작은 `animate_image_pixminimax`로 만듦. `tools/make_castle_route_art.py`가 성문의 하늘을 지우고 그림 속 빗줄기를 지우며 복도의 반복 구간을 자름. 원본은 `tools/map_src/stage1/route/` | PixelLab 이용 약관에 따라 생성자 소유 |
| `fx/torch`, `fx/castle-portal-*`, `fx/portal-burst` | pixelfx, `fire/torch`, `arcane/portal`(`--fps 15`, 크기별 `width`, `height`), `arcane/mana-burst`를 `--sheet --no-actor --bg none`으로 렌더링. 포털과 폭발은 `--opts`의 `palette`로 크림슨으로 바꿈. `tools/make_castle_route_art.py`가 여백을 자름 | MIT, Patch, Hugo Duprez |
| `map/scarecrow` | [PixelLab](https://pixellab.ai) `create_image_pro`로 성문 돌벽을 스타일 기준 삼아 그리고 `animate_image_pixminimax`로 부적과 지푸라기가 날리게 움직인 뒤 `tools/make_scarecrow_art.py`로 붉은 폭발이 터진 프레임을 버리고 바닥에 맞춤. 원본은 `tools/map_src/scarecrow/` | PixelLab 이용 약관에 따라 생성자 소유 |
| `map/training_dummy` | [PixelLab](https://pixellab.ai) `create_image_pixflux`로 그린 스킬 수련장의 허수아비. 게임에서 그대로 씀 | PixelLab 이용 약관에 따라 생성자 소유 |
| `fx/spirit-flame` | pixelfx, `fire/spirit-flame`을 `--sheet --no-actor --bg none --fps 15`로 렌더링. `tools/make_scarecrow_art.py`가 여백을 자름 | MIT, Patch, Hugo Duprez |
| `fx/brazier-shadow` | pixelfx, `fire/brazier`를 `--sheet --no-actor --bg none --fps 15`에 `--opts`의 `palette`를 `PAL.shadow`로 바꿔 렌더링. `tools/make_castle_route_art.py`가 여백을 자름 | MIT, Patch, Hugo Duprez |
| `bg/castle_hall`의 화로 자리 | [PixelLab](https://pixellab.ai) `inpaint_image_pro_flash`로 원래 화로를 지운 빈 바닥과 벽 조각. 원본은 `tools/map_src/stage1/route/hall_*_empty.png` | PixelLab 이용 약관에 따라 생성자 소유 |
| `prologue/bg`, `prologue/boss_*`, `prologue/hero_kneel*`, `prologue/hero_collapse*` | [PixelLab](https://pixellab.ai) `create_image_pro`로 스테이지 3 원경을 스타일 기준 삼아 최후의 결전 배경을 그리고, `create_image_pro_flash`로 스테이지 3 주인공을 체형 기준 삼아 그림자 최종보스를 그린 뒤, 보스 동작과 주인공이 무릎 꿇고 쓰러지는 동작을 `animate_image_pixminimax`로 움직임. `tools/make_prologue_art.py`가 프레임을 고르고 그림자로 물든 주인공 그림을 만듦. 원본은 `tools/prologue_src/` | PixelLab 이용 약관에 따라 생성자 소유 |
| `prologue/ember`, `mote`, `smoke`, `seal`, `violet`, `streak_gold`, `streak_violet` | 이 프로젝트의 `tools/make_prologue_art.py`가 코드로 그림 (Claude와 함께 작성) | 프로젝트 소유 |
