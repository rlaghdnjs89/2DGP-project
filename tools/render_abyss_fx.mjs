// 스테이지 3 기믹(abyss.py)에 쓰는 효과를 assets/fx에 시트로 만든다.
// abyss-eye: 심연의 눈 추격전에서 어둠 속에 떠 있다가 앞질러 와 다가오는 거대한 눈(shadow/void-orb).
// abyss-tendrils: 어둠이 플레이어 앞 바닥에서 솟게 하는 촉수(shadow/shadow-tendrils).
//
//   node tools/render_abyss_fx.mjs   (pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = join(fileURLToPath(new URL(".", import.meta.url)), "..", "assets", "fx");
const VARIANTS = [
  { id: "shadow/void-orb", name: "abyss-eye" },
  { id: "shadow/shadow-tendrils", name: "abyss-tendrils" },
];

for (const v of VARIANTS) {
  const fx = await loadEffect(v.id);
  const r = renderFrames(fx, { bg: "none", actor: false, options: v.options });
  const sheet = spriteSheet(fx, r, v.name);
  save(join(OUT, `${v.name}.png`), sheet.png);
  save(join(OUT, `${v.name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(v.name, r.n, "frames", r.w + "x" + r.h);
}
