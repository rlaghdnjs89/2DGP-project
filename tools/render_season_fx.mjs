// 스테이지 2 보스(균열의 마녀)가 도망칠 때 여는 포털과, 차원을 찢는 균열·칼날 전환을 봄·여름·가을·겨울 색으로 렌더링한다.
// 포털은 큰 크기에서 소용돌이 위쪽과 빛 번짐이 캔버스 끝에서 잘렸으므로 여백(margin)을 두고 렌더링한다.
// 여백이 있으면 pixelfx가 가장자리를 흐리게 하지 않으므로 tools/make_season_fx_art.py가 가장자리를 흐리고 빈 곳을 잘라 assets/fx에 넣는다.
//
//   python tools/make_season_fx_art.py   (이 스크립트를 부른다. pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
import { join } from "node:path";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = process.argv[2];
const MARGIN = 48;
// 어두운 색에서 흰색까지 8단계. 봄은 벚꽃, 여름은 반딧불 연둣빛, 가을은 단풍, 겨울은 얼음.
const PALETTES = {
  spring: ["#1a0612", "#3d0c28", "#6e1a4a", "#a82e72", "#e0569e", "#ff8cc4", "#ffcce4", "#ffffff"],
  summer: ["#04140c", "#0a2e1a", "#0f5228", "#1c7a36", "#38a84a", "#7cd85a", "#d4ff96", "#ffffff"],
  autumn: ["#1a0a04", "#3d1806", "#6e2c0a", "#a84a10", "#e0721a", "#ffa63a", "#ffd88c", "#ffffff"],
  winter: ["#060e1a", "#0c1e3d", "#12386e", "#1a5ea8", "#2a8ae0", "#5ac0ff", "#b4ecff", "#ffffff"],
};
const SPARKS = {
  spring: ["#fff0f6", "#ffc4dc", "#ff8cbc", "#e0569e"],
  summer: ["#f6ffd0", "#e0ff8a", "#a8e85a", "#5aa83a"],
  autumn: ["#fff3a6", "#ffe26b", "#ff8a2a", "#f2561d"],
  winter: ["#ffffff", "#d8f4ff", "#8ad8ff", "#3a9ae8"],
};
// 칼날이 화면을 덮는 어두운 덮개도 계절 빛이 살짝 돌게 한다.
const INK = { spring: "#1c0a16", summer: "#07160c", autumn: "#180c06", winter: "#081224" };
// dimension.py의 RiftPortal이 쓰는 크기(%). 100%는 가로 반지름 30, 세로 반지름 44다.
const SIZES = [10, 15, 20, 25, 30, 35, 40, 45, 100, 105, 110, 115];
const PORTAL = [30, 44];

async function emit(id, name, options, margin = 0, fps) {
  const fx = await loadEffect(id);
  const r = renderFrames(fx, { bg: "none", actor: false, options, margin, fps });
  const sheet = spriteSheet(fx, r, name);
  // spriteSheet은 여백을 모르고 원래 기준점을 적으므로 여백만큼 옮긴다.
  const [px, py] = sheet.json.meta.pixelfx.pivot;
  sheet.json.meta.pixelfx.pivot = [px + margin, py + margin];
  save(join(OUT, `${name}.png`), sheet.png);
  save(join(OUT, `${name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(name, r.n, "frames", r.w + "x" + r.h);
}

for (const [season, palette] of Object.entries(PALETTES)) {
  for (const size of SIZES) {
    const options = { palette, width: Math.round((PORTAL[0] * size) / 100), height: Math.round((PORTAL[1] * size) / 100) };
    await emit("arcane/portal", `rift-portal-${season}-${size}`, options, MARGIN, 15);
  }
  await emit("arcane/mana-burst", `rift-portal-burst-${season}`, { palette });
  await emit("arcane/portal", `dimension-seam-${season}`, { palette, width: 10, height: 62 }, MARGIN);
  await emit("transitions/slash-wipe", `dimension-tear-${season}`, { palette, sparks: SPARKS[season], color: INK[season] });
}
