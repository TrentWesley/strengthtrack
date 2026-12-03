/* StrengthTrack UI prototype — THROWAWAY CODE.
   Shared in-memory sample data and the approved rules (previous performance,
   personal records, provisional PR badges, validation). Nothing is saved:
   reloading the page resets everything. Not production code. */

const TODAY = "2026-12-03";
const MUSCLES = ["Chest", "Back", "Shoulders", "Biceps", "Triceps", "Quads", "Hamstrings", "Glutes", "Calves", "Core"];
const EQUIPMENT = ["Barbell", "Dumbbell", "Machine", "Cable", "Bodyweight", "Other"];
const MAX_VIDEO_BYTES = 100 * 1024 * 1024;

let nextId = 1000;
const newId = () => ++nextId;

function seedData() {
  const ex = (id, name, muscle, equipment, extra = {}) =>
    ({ id, name, muscle, equipment, custom: false, archived: false, description: "", ...extra });
  const exercises = [
    ex(1, "Bench Press", "Chest", "Barbell"),
    ex(2, "Incline Dumbbell Press", "Chest", "Dumbbell"),
    ex(3, "Overhead Press", "Shoulders", "Barbell"),
    ex(4, "Dips", "Triceps", "Bodyweight"),
    ex(5, "Triceps Pushdown", "Triceps", "Cable"),
    ex(6, "Lateral Raise", "Shoulders", "Dumbbell"),
    ex(7, "Back Squat", "Quads", "Barbell"),
    ex(8, "Romanian Deadlift", "Hamstrings", "Barbell"),
    ex(9, "Leg Press", "Quads", "Machine"),
    ex(10, "Standing Calf Raise", "Calves", "Machine"),
    ex(11, "Deadlift", "Back", "Barbell"),
    ex(12, "Pull-Up", "Back", "Bodyweight"),
    ex(13, "Barbell Row", "Back", "Barbell"),
    ex(14, "Lat Pulldown", "Back", "Cable"),
    ex(15, "Hammer Curl", "Biceps", "Dumbbell"),
    ex(16, "Barbell Curl", "Biceps", "Barbell"),
    ex(17, "Hip Thrust", "Glutes", "Barbell"),
    ex(18, "Cable Crunch", "Core", "Cable"),
    ex(101, "Paused Bench Press", "Chest", "Barbell", { custom: true, description: "2-second pause on the chest." }),
    ex(102, "Safety Bar Squat", "Quads", "Other", { custom: true, description: "SSB, high bar position." }),
    ex(103, "Pin Press", "Chest", "Barbell", { custom: true, archived: true, description: "Pins set 2 inches off the chest." }),
  ];

  const item = (exerciseId, sets, repMin, repMax, rpeMin = "", rpeMax = "") =>
    ({ exerciseId, sets, repMin, repMax, rpeMin, rpeMax });
  const templates = [
    { id: 1, name: "Push Day", items: [item(1, 4, 5, 5, "8", "8"), item(3, 3, 6, 8, "7", "8"), item(2, 3, 8, 10), item(4, 3, 10, 12), item(5, 3, 12, 15)] },
    { id: 2, name: "Pull Day", items: [item(11, 3, 5, 5, "8", "8"), item(12, 4, 6, 8), item(13, 3, 8, 10), item(14, 3, 10, 12), item(15, 3, 10, 12)] },
    { id: 3, name: "Leg Day", items: [item(7, 4, 5, 5, "8", "8"), item(8, 3, 8, 8, "7", "8"), item(9, 3, 10, 12), item(10, 4, 12, 15)] },
    { id: 4, name: "Strength Block (old)", items: [item(103, 4, 3, 3, "8", "9"), item(101, 3, 3, 5)] },
  ];

  // S(weight, reps, rpe, video?) -> a completed set
  const S = (w, r, rpe = "", video = null) => ({ w: String(w), r: String(r), rpe: String(rpe), done: true, order: 0, video });
  const vid = (name, mb) => ({ name, size: Math.round(mb * 1024 * 1024), url: null });
  const sess = (id, name, date, start, end, items) => ({ id, name, date, start, end, finished: true, items });
  const si = (exerciseId, sets) => ({ exerciseId, sets });

  const sessions = [
    sess(9, "Push Day", "2026-11-30", "17:38", "18:51", [
      si(1, [S(225, 5, 8), S(225, 5, 8), S(225, 5, 8.5, vid("IMG_4821.MOV", 38.2)), S(225, 4, 9)]),
      si(3, [S(135, 8, 7.5), S(135, 7, 8), S(135, 6, 8.5)]),
      si(2, [S(70, 10), S(70, 9), S(70, 8)]),
      si(4, [S(0, 12), S(0, 11), S(0, 10)]),
      si(5, [S(60, 15), S(60, 14), S(60, 12)]),
    ]),
    sess(8, "Leg Day", "2026-11-28", "08:05", "09:12", [
      si(7, [S(275, 5, 8), S(275, 5, 8), S(275, 5, 8.5), S(275, 5, 9)]),
      si(8, [S(225, 8, 7), S(225, 8, 7.5), S(225, 8, 8)]),
      si(9, [S(360, 12), S(360, 11), S(360, 10)]),
      si(10, [S(180, 15), S(180, 14), S(180, 13), S(180, 12)]),
    ]),
    sess(7, "Pull Day", "2026-11-26", "17:45", "18:49", [
      si(11, [S(365, 5, 8, vid("IMG_4790.MOV", 51.7)), S(365, 5, 8.5), S(365, 4, 9)]),
      si(12, [S(0, 10), S(0, 8), S(0, 7), S(0, 6)]),
      si(13, [S(185, 10, 8), S(185, 9, 8.5), S(185, 8, 9)]),
      si(14, [S(150, 12), S(150, 11), S(150, 10)]),
      si(15, [S(35, 12), S(35, 11), S(35, 10)]),
    ]),
    sess(6, "Push Day", "2026-11-24", "17:40", "18:47", [
      si(1, [S(220, 5, 8), S(220, 5, 8), S(220, 5, 8.5), S(220, 5, 9)]),
      si(3, [S(130, 8, 7.5), S(130, 8, 8), S(130, 7, 8.5)]),
      si(2, [S(65, 10), S(65, 10), S(65, 9)]),
      si(4, [S(0, 12), S(0, 10), S(0, 10)]),
      si(5, [S(55, 15), S(55, 15), S(55, 13)]),
    ]),
    sess(5, "Leg Day", "2026-11-21", "08:10", "09:20", [
      si(7, [S(270, 5, 8), S(270, 5, 8), S(270, 5, 8.5), S(270, 5, 8.5)]),
      si(8, [S(215, 8, 7), S(215, 8, 7.5), S(215, 8, 8)]),
      si(9, [S(340, 12), S(340, 12), S(340, 11)]),
      si(10, [S(170, 15), S(170, 15), S(170, 14), S(170, 13)]),
    ]),
    sess(4, "Push Day", "2026-11-17", "17:35", "18:40", [
      si(1, [S(215, 5, 7.5), S(215, 5, 8), S(215, 5, 8), S(215, 5, 8.5)]),
      si(3, [S(125, 8, 7), S(125, 8, 7.5), S(125, 8, 8)]),
      si(2, [S(65, 10), S(65, 9), S(65, 8)]),
      si(4, [S(0, 11), S(0, 10), S(0, 9)]),
    ]),
    sess(3, "Heavy Bench", "2026-11-10", "18:00", "18:55", [
      si(1, [S(205, 3, 6), S(235, 2, 7.5), S(245, 3, 9), S(255, 1, 9.5, vid("IMG_4702.MOV", 22.9)), S(225, 6, 8.5)]),
      si(101, [S(185, 5, 7), S(185, 5, 7.5), S(185, 5, 8)]),
    ]),
    sess(2, "Push Day", "2026-11-03", "17:30", "18:38", [
      si(1, [S(210, 5, 8), S(210, 5, 8), S(210, 5, 8.5), S(210, 5, 9)]),
      si(103, [S(255, 3, 8), S(255, 3, 8.5), S(255, 3, 9)]),
    ]),
  ];

  const data = { exercises, templates, sessions, active: null };
  // The prototype opens with an active Push Day: Bench set 1 already checked.
  data.active = buildSession(data, templates[0], "17:42");
  const bench = data.active.items[0].sets[0];
  Object.assign(bench, { w: "230", r: "5", rpe: "8", done: true, order: 1 });
  data.active.checkCounter = 1;
  return data;
}

function buildSession(data, template, start) {
  return {
    id: newId(), name: template ? template.name : "Workout", date: TODAY, start, end: null,
    finished: false, checkCounter: 0,
    items: template ? template.items.map(i => ({
      exerciseId: i.exerciseId, repMin: i.repMin, repMax: i.repMax, rpeMin: i.rpeMin, rpeMax: i.rpeMax,
      sets: Array.from({ length: i.sets }, emptySet),
    })) : [],
  };
}
const emptySet = () => ({ w: "", r: "", rpe: "", done: false, order: null, video: null });

let DB = seedData();
const resetData = () => { DB = seedData(); };

/* ---------- lookups ---------- */
const exById = id => DB.exercises.find(e => e.id === id);
const finishedSessions = () => DB.sessions.filter(s => s.finished)
  .sort((a, b) => b.date.localeCompare(a.date) || b.start.localeCompare(a.start));

// Previous performance: most recent completed session with ≥1 checked set of this exercise.
function prevPerf(exerciseId) {
  for (const s of finishedSessions()) {
    const it = s.items.find(i => i.exerciseId === exerciseId);
    if (it && it.sets.some(x => x.done)) return { session: s, byPos: it.sets.map(x => (x.done ? x : null)) };
  }
  return null;
}
function lastSessions(exerciseId, n = 5) {
  const out = [];
  for (const s of finishedSessions()) {
    const it = s.items.find(i => i.exerciseId === exerciseId);
    if (it && it.sets.some(x => x.done)) out.push({ session: s, sets: it.sets.filter(x => x.done) });
    if (out.length === n) break;
  }
  return out;
}

/* ---------- personal records ---------- */
const emptyRecords = () => ({ heaviest: null, mostReps: null, e1rm: null, byReps: {}, dates: {} });
function epley(w, r) {
  if (w <= 0) return null;
  if (r === 1) return w;
  if (r >= 2 && r <= 10) return w * (1 + r / 30);
  return null;
}
// Applies one completed set; returns the record types it strictly beats (or establishes).
function applySet(rec, w, r, date) {
  const beats = [];
  if (rec.mostReps === null || r > rec.mostReps) { rec.mostReps = r; rec.dates.mostReps = date; beats.push("Most reps"); }
  if (w > 0) {
    if (rec.heaviest === null || w > rec.heaviest) { rec.heaviest = w; rec.dates.heaviest = date; beats.push("Heaviest"); }
    if (r <= 12 && (rec.byReps[r] === undefined || w > rec.byReps[r])) { rec.byReps[r] = w; rec.dates["r" + r] = date; beats.push(r + "RM"); }
    const e = epley(w, r);
    if (e !== null && (rec.e1rm === null || e > rec.e1rm + 1e-9)) { rec.e1rm = e; rec.dates.e1rm = date; beats.push("Est. 1RM"); }
  }
  return beats;
}
function officialRecords(exerciseId) {
  const rec = emptyRecords();
  [...finishedSessions()].reverse().forEach(s => s.items.filter(i => i.exerciseId === exerciseId)
    .forEach(i => i.sets.filter(x => x.done).forEach(x => applySet(rec, +x.w, +x.r, s.date))));
  return rec;
}
// Provisional badges: checked sets in CHECK ORDER, each compared with the official
// records plus the sets checked before it. Returns Map(set -> [record types]).
function provisionalBadges(item) {
  const rec = officialRecords(item.exerciseId);
  const map = new Map();
  item.sets.filter(s => s.done).sort((a, b) => a.order - b.order)
    .forEach(s => map.set(s, applySet(rec, +s.w, +s.r, TODAY)));
  return map;
}
function activePrCount() {
  if (!DB.active) return 0;
  return DB.active.items.reduce((n, it) => n + [...provisionalBadges(it).values()].filter(b => b.length).length, 0);
}

/* ---------- validation ---------- */
function validateSet(s) {
  const errs = [];
  if (!/^\d+(\.\d{1,2})?$/.test(s.w.trim())) errs.push("Weight must be 0 or more (up to 2 decimals).");
  if (!/^[1-9]\d*$/.test(s.r.trim())) errs.push("Reps must be a whole number, 1 or more.");
  if (s.rpe.trim() && !(/^\d+(\.5)?$/.test(s.rpe.trim()) && +s.rpe >= 1 && +s.rpe <= 10)) errs.push("RPE must be 1–10 in 0.5 steps.");
  return errs;
}
function validateVideo(file) {
  if (!/\.(mp4|mov)$/i.test(file.name)) return "Only MP4 and MOV videos are supported.";
  if (file.size > MAX_VIDEO_BYTES) return `Video is ${(file.size / 1048576).toFixed(1)} MB. The limit is 100 MB.`;
  return null;
}
// Delete only if nothing references the exercise; otherwise archive.
function exerciseRefs(exerciseId) {
  const hist = DB.sessions.filter(s => s.items.some(i => i.exerciseId === exerciseId)).length
    + (DB.active && DB.active.items.some(i => i.exerciseId === exerciseId) ? 1 : 0);
  const tpls = DB.templates.filter(t => t.items.some(i => i.exerciseId === exerciseId)).length;
  return { hist, tpls };
}

/* ---------- formatting ---------- */
const fmtW = w => String(+(+w).toFixed(2));
const fmtSet = s => `${fmtW(s.w)} × ${s.r}${s.rpe ? " @" + s.rpe : ""}`;
const range = (a, b) => (a === "" || a == null ? "" : String(a) === String(b) ? String(a) : `${a}–${b}`);
const target = it => {
  const reps = range(it.repMin, it.repMax);
  const rpe = range(it.rpeMin, it.rpeMax);
  return reps ? `${reps} reps${rpe ? " · RPE " + rpe : ""}` : "";
};
const d = iso => new Date(iso + "T12:00:00");
const fmtDate = iso => d(iso).toLocaleDateString("en-US", { month: "short", day: "numeric" });
const fmtDateLong = iso => d(iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", year: "numeric" });
const fmtTime = t => { const [h, m] = t.split(":").map(Number); return `${((h + 11) % 12) + 1}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`; };
const duration = s => { const [a, b] = [s.start, s.end].map(t => t.split(":").map(Number)); const m = (b[0] * 60 + b[1]) - (a[0] * 60 + a[1]); return `${Math.floor(m / 60)}h ${m % 60}m`; };
const sessionSets = s => s.items.reduce((n, i) => n + i.sets.filter(x => x.done).length, 0);
const fmtE1rm = v => (v == null ? "—" : String(+v.toFixed(1)));
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
