// 스테이지 2 결계 미궁(maze_route.py)에 쓰는 pixelfx 시트를 렌더링한다.
// 길 안내 정령(critters/wisp), 보물상자(pickups/chest-open), 산정 바닥에 열리는 결계, 해골이 솟는 흙먼지,
// 정령이 사라진 곳과 스테이지 3 입구에 작게 나타나 커지는 포털(청록, 진홍)과 터지는 빛이다. 정령이 소멸하는 빛은 청록 포털의 터지는 빛을 쓴다.
// 포털은 큰 크기에서 소용돌이가 캔버스 끝에서 잘리지 않게 여백을 두고 렌더링한다.
//
//   python tools/make_maze_fx_art.py   (이 스크립트를 부른다. pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
import { join } from "node:path";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = process.argv[2];
const MARGIN = 48;
// 정령과 같은 청록(critters/wisp 기본 팔레트)과 스테이지 3의 진홍. 어두운 색에서 흰색까지 8단계다.
const TEAL = ["#04141a", "#0a1f2e", "#0f3d52", "#14707e", "#1fa8a8", "#4fe0c8", "#a8fff0", "#ffffff"];
const CRIMSON = ["#1a0306", "#3d070d", "#6e0d16", "#a8141f", "#e0262e", "#ff5a4a", "#ffb0a0", "#ffffff"];
const VIOLET = ["#0e0618", "#22103a", "#3c1a66", "#5a2a96", "#8044c8", "#a878f0", "#dcc4ff", "#ffffff"];
// dimension.RiftPortal이 쓰는 크기(%). 100%는 가로 반지름 30, 세로 반지름 44다.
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

await emit("critters/wisp", "maze-wisp", undefined, 0);
await emit("pickups/chest-open", "maze-chest", undefined, 0);
await emit("arcane/rune-circle", "maze-barrier-circle", { palette: VIOLET }, MARGIN);
await emit("spawn/spawn-portal", "maze-barrier-rift", undefined, MARGIN);
await emit("explosions/dirt-explosion", "maze-skeleton-rise", undefined, 0);
for (const [season, palette] of Object.entries({ guide: TEAL, blood: CRIMSON })) {
  for (const size of SIZES) {
    const options = { palette, width: Math.round((PORTAL[0] * size) / 100), height: Math.round((PORTAL[1] * size) / 100) };
    await emit("arcane/portal", `rift-portal-${season}-${size}`, options, MARGIN, 15);
  }
  await emit("arcane/mana-burst", `rift-portal-burst-${season}`, { palette });
}
