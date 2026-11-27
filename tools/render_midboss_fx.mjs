// 스테이지 2 중간 보스 등장 연출에 쓰는 화면 전체 효과 두 가지를 assets/fx에 시트로 만든다.
// pixel-dissolve: 마녀가 마법을 걸면 화면을 덮었다 걷히는 전환. 마녀의 보라색(PAL.arcane)으로 칠한다.
// starry-sky: 전환 뒤 마녀전 내내 원경에 깔리는 밤하늘. weather/shooting-stars에서 별똥별을 빼고(meteors false) 별과 은하수만 그린다.
// 시트는 보통 투명으로 나오지만 배경으로 쓰도록 미리보기의 밤하늘(bg sky)까지 구워 넣는다.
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
