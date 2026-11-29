// 스테이지 2 중간 보스전과 수직 등반 구간에 쓰는 화면 전체 효과를 assets/fx에 시트로 만든다.
// pixel-dissolve: 마녀가 마법을 걸면 화면을 덮었다 걷히는 전환. 마녀의 보라색(PAL.arcane)으로 칠한다.
// starry-sky: 전환 뒤 마녀전 내내 원경에 깔리는 밤하늘. weather/shooting-stars에서 별똥별을 빼고(meteors false) 별과 은하수만 그린다.
// climb-clouds: 마녀가 위로 도망치고 등반할 때 원경에 깔리는 달과 구름 밤하늘(weather/clouds).
// climb-fog: 등반 정상에 가까워질 때 겹쳐 깔리는 안개(weather/fog). 달과 구름이 비치도록 투명 배경으로 렌더링한다.
// 배경으로 쓰는 시트는 미리보기의 밤하늘(bg sky)까지 구워 넣는다.
//
//   node tools/render_midboss_fx.mjs   (pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = join(fileURLToPath(new URL(".", import.meta.url)), "..", "assets", "fx");
const ARCANE = ["#140a26", "#2b1252", "#481c88", "#6b2cc0", "#9a48ec", "#c684ff", "#ecc8ff", "#ffffff"];
const VARIANTS = [
  { id: "transitions/pixel-dissolve", name: "pixel-dissolve", bg: "none", options: { palette: ARCANE } },
  { id: "weather/shooting-stars", name: "starry-sky", bg: "sky", baked: true, options: { meteors: false } },
  { id: "weather/clouds", name: "climb-clouds", bg: "sky", baked: true },
  { id: "weather/fog", name: "climb-fog", bg: "none" },
];

for (const v of VARIANTS) {
  const fx = await loadEffect(v.id);
  const r = renderFrames(fx, { bg: v.bg, actor: false, options: v.options });
  if (v.baked) r.frames.forEach((f) => (f.clear = f.color));
  const sheet = spriteSheet(fx, r, v.name);
  save(join(OUT, `${v.name}.png`), sheet.png);
  save(join(OUT, `${v.name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(v.name, r.n, "frames", r.w + "x" + r.h);
}
