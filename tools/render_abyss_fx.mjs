// 스테이지 3 기믹(abyss.py), 보스 루트(abyss_route.py), 보스(boss.py Executor)에 쓰는 붉은 심연 효과를 assets/fx에 시트로 만든다.
//   node tools/render_abyss_fx.mjs   (pixelfx 저장소가 C:/BladeShift/pixelfx에 있어야 한다)
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadEffect, renderFrames, spriteSheet, save } from "file:///C:/BladeShift/pixelfx/tools/lib/fxlib.mjs";

const OUT = join(fileURLToPath(new URL(".", import.meta.url)), "..", "assets", "fx");

// 스테이지 3(폭주하는 심연) 검붉은 배경과 어우러지는 크림슨 심연 팔레트
const ABYSS_CRIMSON = ["#090204", "#26050b", "#520a14", "#8a1420", "#c4242f", "#ef4444", "#ff8478", "#ffd8cc"];
const BLOOD_ECLIPSE_PEARL = ["#7a1622", "#d93640", "#ff887a", "#fff0e8"];
const BLOOD_SIGIL = ["#1e0508", "#540c16", "#961824", "#d63030", "#ff6240", "#ffa85c", "#ffe09a", "#ffffff"];
const ABYSS_FIRE = ["#1a0408", "#4d0a12", "#8e141c", "#cf2626", "#f24c2a", "#ff8438", "#ffc254", "#ffeaa0", "#ffffff"];
const EXEC_UPPERCUT_PAL = ["#26060b", "#6e101c", "#b82028", "#ee4630", "#ff8c42", "#ffd87a", "#ffffff"];
const EXEC_UPPERCUT_SPARKS = ["#fff0a8", "#ff9a4a", "#e8342e", "#9a1420"];
const EXEC_BLUNT_PAL = ["#1a060a", "#4e1018", "#941c24", "#d83834", "#ff7c52", "#ffc896", "#ffffff"];
const EXEC_SLAM_PAL = ["#1a080c", "#52141c", "#9c2426", "#e04c34", "#ff944c", "#ffe09a", "#ffffff"];

const VARIANTS = [
  // 심연의 눈 추격전 (붉은 심연 계열)
  { id: "shadow/void-orb", name: "abyss-eye", fps: 24, options: { palette: ABYSS_CRIMSON } },
  { id: "shadow/shadow-tendrils", name: "abyss-tendrils", fps: 24, options: { palette: ABYSS_CRIMSON } },
  { id: "shadow/dark-explosion", name: "abyss-explosion", fps: 20, options: { palette: ABYSS_CRIMSON } },
  { id: "arcane/blink-in", name: "abyss-blink-in", fps: 24, options: { palette: ABYSS_CRIMSON } },
  { id: "arcane/blink-out", name: "abyss-blink-out", fps: 24, options: { palette: ABYSS_CRIMSON } },

  // 혈월 강림 기믹 & 보스전 전초 리듬 시련
  { id: "shadow/eclipse", name: "blood-eclipse", fps: 15, options: { palette: ABYSS_CRIMSON, pearl: BLOOD_ECLIPSE_PEARL } },
  { id: "arcane/arcane-orb", name: "blood-sigil", fps: 20, options: { palette: BLOOD_SIGIL } },
  { id: "fire/meteor", name: "crimson-meteor", fps: 18, options: { palette: ABYSS_FIRE, stone: "#362028" } },
  { id: "fire/brazier", name: "brazier-crimson", fps: 15, options: { palette: ABYSS_FIRE } },

  // 스테이지 3 보스(심연의 집행자) 대검 & 폭주 주먹 격투 이펙트
  { id: "fire/flame-pillar", name: "abyss-flame-pillar", fps: 18, options: { palette: ABYSS_FIRE, stone: "#362028" } },
  { id: "melee/heavy-cleave", name: "exec-cleave", fps: 24, options: { palette: ABYSS_FIRE.slice(0, 8), stone: "#362028" } },
  { id: "melee/uppercut", name: "exec-uppercut", fps: 24, options: { palette: EXEC_UPPERCUT_PAL, outline: "#180408", sparks: EXEC_UPPERCUT_SPARKS } },
  { id: "fire/fire-ring", name: "exec-fire-ring", fps: 20, options: { palette: ABYSS_FIRE } },
  { id: "fire/fireball", name: "exec-fist-wave", fps: 24, options: { palette: ABYSS_FIRE, radius: 7 } },
  { id: "impacts/blunt-hit", name: "exec-blunt-hit", fps: 24, options: { palette: EXEC_BLUNT_PAL, warm: "#ff6644", dust: "#7a4448", clod: "#402228" } },
  { id: "impacts/ground-slam", name: "exec-ground-slam", fps: 20, options: { palette: EXEC_SLAM_PAL, stone: "#362028" } },
  { id: "shadow/shadow-flames", name: "exec-rage-flames", fps: 18, options: { palette: ABYSS_CRIMSON } },
];

for (const v of VARIANTS) {
  const fx = await loadEffect(v.id);
  const r = renderFrames(fx, { bg: "none", actor: false, fps: v.fps, options: v.options });
  const sheet = spriteSheet(fx, r, v.name);
  save(join(OUT, `${v.name}.png`), sheet.png);
  save(join(OUT, `${v.name}.json`), JSON.stringify(sheet.json, null, 1));
  console.log(v.name, r.n, "frames", r.w + "x" + r.h, "sheet", sheet.json.meta.size.w + "x" + sheet.json.meta.size.h);
}
