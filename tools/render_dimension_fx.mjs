// 스테이지 2 보스(균열의 마녀)가 도망쳐 들어가는 추억의 차원 배경과, 그 차원을 찢고 나오는 전환을 assets/fx에 시트로 만든다.
// 차원은 봄(벚꽃), 여름(반딧불), 가을(낙엽), 겨울(눈보라) 순서로 나온다. assets/bg/bg_*.png 계절 배경 위에 겹치므로 투명 배경으로 렌더링한다.
// dimension-tear: 칼날이 화면을 덮고, 두 번째 칼날이 덮개를 갈라 연다(transitions/slash-wipe).
//
//   node tools/render_dimension_fx.mjs   (pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = join(fileURLToPath(new URL(".", import.meta.url)), "..", "assets", "fx");
const VARIANTS = [
  { id: "weather/cherry-blossoms", name: "dimension-spring" },
  { id: "weather/fireflies", name: "dimension-summer" },
  { id: "weather/falling-leaves", name: "dimension-autumn" },
  { id: "weather/blizzard", name: "dimension-winter" },
  { id: "transitions/slash-wipe", name: "dimension-tear" },
];

for (const v of VARIANTS) {
  const fx = await loadEffect(v.id);
  const r = renderFrames(fx, { bg: "none", actor: false });
  const sheet = spriteSheet(fx, r, v.name);
  save(join(OUT, `${v.name}.png`), sheet.png);
  save(join(OUT, `${v.name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(v.name, r.n, "frames", r.w + "x" + r.h);
}
