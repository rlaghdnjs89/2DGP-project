// 스테이지 2 보스(균열의 마녀)가 도망쳐 들어가는 추억의 차원 배경과, 그 차원을 찢고 나오는 전환을 assets/fx에 시트로 만든다.
// 차원은 봄(벚꽃), 여름(반딧불), 가을(낙엽), 겨울(눈보라) 순서로 나온다. assets/bg/bg_*.png 계절 배경 위에 겹치므로 투명 배경으로 렌더링한다.
// dimension-tear: 칼날이 화면을 덮고, 두 번째 칼날이 덮개를 갈라 연다(transitions/slash-wipe).
// dimension-seam: 기믹을 풀면 나타나는, 베어서 차원을 찢는 균열(arcane/portal을 가늘고 길게).
// memory-*: 차원마다 나오는 추억의 존재와 장치(memories.py). 여름의 그림자 손, 가을의 기억 등불 셋과 낙엽 귀신, 겨울의 눈보라 정령.
//
//   node tools/render_dimension_fx.mjs && python tools/make_dimension_art.py   (pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
// 날씨 효과의 어두운 밤 장막과 봄의 쌓인 꽃잎 더미는 tools/make_dimension_art.py가 지운다.
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = join(fileURLToPath(new URL(".", import.meta.url)), "..", "assets", "fx");
const ORB_RED = ["#1a0606", "#3d0c0c", "#6e1414", "#a8221c", "#e0442a", "#ff7a4a", "#ffc0a0", "#ffffff"];
const ORB_GOLD = ["#1a1204", "#3d2a08", "#6e4a0e", "#a87a14", "#e0b02a", "#ffd84a", "#fff0a0", "#ffffff"];
const ORB_BLUE = ["#06101a", "#0c223d", "#14406e", "#1c66a8", "#2a96e0", "#4ac8ff", "#a0e8ff", "#ffffff"];
const LEAF_GHOST = ["#1e0d08", "#3d1a0c", "#6e2e12", "#a8481a", "#d9702a", "#f2a24a", "#ffe0a0"];
// 여름 차원의 그림자 손은 pixelfx의 PAL.leaf 팔레트로 칠한다.
const LEAF = ["#0c1a0e", "#163418", "#225224", "#357530", "#4f9a3a", "#7cc048", "#b4e070", "#e4ffb0"];
// 눈 덮인 밝은 배경에서 기본 흰 눈보라는 묻히므로 짙은 남보라에서 하늘색까지만 쓴다.
const BLIZZARD = ["#0a0820", "#1c1450", "#2e2a8a", "#3f52c4", "#4f86e8", "#6cc0ff", "#a8e6ff"];
// 꿈속 동료가 베여 쓰러지면 흩날리는 벚꽃잎(holy/feather-burst를 분홍으로).
const PETALS = ["#6e2a46", "#a8466e", "#d8789a", "#f2a8c2", "#ffc4da", "#ffe0ec"];
const VARIANTS = [
  { id: "weather/cherry-blossoms", name: "dimension-spring" },
  { id: "weather/fireflies", name: "dimension-summer" },
  { id: "weather/falling-leaves", name: "dimension-autumn" },
  { id: "weather/blizzard", name: "dimension-winter" },
  { id: "transitions/slash-wipe", name: "dimension-tear" },
  { id: "arcane/portal", name: "dimension-seam", options: { width: 10, height: 62 } },
  { id: "shadow/grasping-hands", name: "memory-shadow-hands", options: { palette: LEAF } },
  { id: "arcane/arcane-orb", name: "memory-orb-red", options: { palette: ORB_RED } },
  { id: "arcane/arcane-orb", name: "memory-orb-gold", options: { palette: ORB_GOLD } },
  { id: "arcane/arcane-orb", name: "memory-orb-blue", options: { palette: ORB_BLUE } },
  { id: "critters/ghost", name: "memory-leaf-ghost", options: { palette: LEAF_GHOST } },
  { id: "holy/feather-burst", name: "memory-comrade-petals", options: { palette: PETALS, glow: "#ffb8d2" } },
  { id: "ice/blizzard-vortex", name: "memory-blizzard-spirit", options: { palette: BLIZZARD } },
];

for (const v of VARIANTS) {
  const fx = await loadEffect(v.id);
  const r = renderFrames(fx, { bg: "none", actor: false, options: v.options });
  const sheet = spriteSheet(fx, r, v.name);
  save(join(OUT, `${v.name}.png`), sheet.png);
  save(join(OUT, `${v.name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(v.name, r.n, "frames", r.w + "x" + r.h);
}
