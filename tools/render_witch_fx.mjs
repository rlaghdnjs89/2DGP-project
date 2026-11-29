// 스테이지 2 보스(균열의 마녀, 구미호 무녀)의 기술 이펙트를 렌더링한다. tools/make_witch_fx_art.py가 불러 빈 여백을 자른다.
// foxfire: 보랏빛 여우불(fire/spirit-flame). 균열의 방 화로 위에서 일렁인다.
// foxfire-ball: 꼬리를 끄는 보랏빛 여우불 덩이(fire/fireball). 등장 때 모여들고, 여우불 마법으로 날아간다. 게임이 날아가는 쪽으로 돌려 그린다.
// fox-summon-circle: 여우 정령이 나오는 바닥의 마법진(arcane/magic-circle-cast).
// foxfire-pillar: 부적 결계가 터지며 솟는 보랏빛 불기둥(fire/flame-pillar).
// foxfire-burst: 여우불이 터지는 자리(arcane/mana-burst).
import { join } from "node:path";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = process.argv[2];
const FOXFIRE = ["#0a0418", "#1e0a3a", "#3a1466", "#5a2296", "#7e38c8", "#a65ef0", "#cc96ff", "#ecd4ff", "#ffffff"];
const PILLAR = ["#1e0a3a", "#3a1466", "#5a2296", "#7e38c8", "#a65ef0", "#cc96ff", "#e4c0ff", "#f4e4ff", "#ffffff"];
const ARCANE = ["#140a26", "#2b1252", "#481c88", "#6b2cc0", "#9a48ec", "#c684ff", "#ecc8ff", "#ffffff"];
const VARIANTS = [
  { id: "fire/spirit-flame", name: "foxfire", options: { palette: FOXFIRE }, margin: 12 },
  { id: "fire/fireball", name: "foxfire-ball", options: { palette: FOXFIRE, radius: 6 }, margin: 8 },
  { id: "arcane/magic-circle-cast", name: "fox-summon-circle", options: { palette: ARCANE } },
  { id: "fire/flame-pillar", name: "foxfire-pillar", options: { palette: PILLAR, stone: "#2a2140", height: 150 } },
  { id: "arcane/mana-burst", name: "foxfire-burst", options: { palette: ARCANE } },
];

for (const v of VARIANTS) {
  const fx = await loadEffect(v.id);
  const margin = v.margin ?? 0;
  const r = renderFrames(fx, { bg: "none", actor: false, options: v.options, margin });
  const sheet = spriteSheet(fx, r, v.name);
  const [px, py] = sheet.json.meta.pixelfx.pivot;
  sheet.json.meta.pixelfx.pivot = [px + margin, py + margin];
  save(join(OUT, `${v.name}.png`), sheet.png);
  save(join(OUT, `${v.name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(v.name, r.n, "frames", r.w + "x" + r.h);
}
