// 마녀전의 운석과 별똥별은 화면 위 밖(하늘)에서 떨어져 바닥 없는 화면 아래 끝으로 빠져나간다. 그렇게 보이도록
// pixelfx 효과를 더 높은 곳에서 땅에 닿지 않고 떨어지는 옵션으로 렌더링해 assets/fx에 시트를 만든다.
// 기준점(origin)이 화면 아래 끝에 오고, 높아진 만큼 그림판(size, origin)을 넓혀야 잘리지 않는다.
//
//   node tools/render_sky_fx.mjs   (pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = join(fileURLToPath(new URL(".", import.meta.url)), "..", "assets", "fx");
// height/slant(star-fall), drop(meteor), land(둘 다)는 이 프로젝트를 위해 pixelfx 저장소의 효과에 더한 옵션이다.
// 운석은 부딪히지 않으므로 바위가 기준점을 지나 꼬리가 빠질 만큼(duration)만 렌더링한다.
const VARIANTS = [
  { id: "arcane/star-fall", name: "star-fall-sky", options: { height: 290, slant: 0.2, land: false }, size: [232, 314], origin: [124, 310] },
  { id: "fire/meteor", name: "meteor-sky", options: { drop: 1.8, land: false }, size: [272, 312], origin: [252, 306], fps: 15, duration: 1.7 },
];

for (const v of VARIANTS) {
  const fx = await loadEffect(v.id);
  const meta = { ...fx.meta, size: v.size, origin: v.origin, duration: v.duration ?? fx.meta.duration };
  const tall = { ...fx, meta, mod: { ...fx.mod, meta } };
  const r = renderFrames(tall, { fps: v.fps, bg: "none", actor: false, options: v.options });
  const sheet = spriteSheet(tall, r, v.name);
  save(join(OUT, `${v.name}.png`), sheet.png);
  save(join(OUT, `${v.name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(v.name, r.n, "frames", r.w + "x" + r.h);
}
