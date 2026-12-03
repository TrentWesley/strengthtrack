/* StrengthTrack UI prototype — THROWAWAY CODE.
   Shared state, actions, and the comparison controls. Each variant file
   (variant-a.js, variant-b.js) renders the same state in its own layout. */

const VARIANTS = { A: { name: "Minimalist cards", view: () => VariantA }, B: { name: "Compact training log", view: () => VariantB } };

const ICON = {
  check: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  video: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10.5l5-3v9l-5-3z"/></svg>',
  clock: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
  more: '<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><circle cx="5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="19" cy="12" r="1.8"/></svg>',
  user: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20c1.3-3.6 4.2-5.5 7.5-5.5s6.2 1.9 7.5 5.5"/></svg>',
  back: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>',
  up: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 15l6-6 6 6"/></svg>',
  down: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>',
  x: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  dumbbell: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M6.5 7v10M17.5 7v10M3.5 9.5v5M20.5 9.5v5M6.5 12h11"/></svg>',
  list: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M8 7h12M8 12h12M8 17h12M4 7h.01M4 12h.01M4 17h.01"/></svg>',
  book: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M5 4.5h10.5a3 3 0 013 3v12H8a3 3 0 01-3-3z"/><path d="M5 16.5a3 3 0 013-3h10.5"/></svg>',
  play: '<svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor"><path d="M8 5.5v13l11-6.5z"/></svg>',
};

const state = {
  variant: localStorage.getItem("st-proto-variant") || "A",
  screen: "workout", params: {}, overlay: null, toast: null, errors: {}, formErrors: {},
  savedAt: 0, reorder: false, lastAction: "Prototype loaded with an active Push Day.",
  filters: { q: "", muscle: "", equipment: "", archived: false }, pickerQ: "",
  tplDraft: null, exDraft: null, auth: { email: "", password: "", password2: "" },
};

/* ---------- context helpers used by both variants ---------- */
const ctxSession = ctx => (ctx && ctx.sessionId ? DB.sessions.find(s => s.id === ctx.sessionId) : DB.active);
const isAppScreen = () => !["login", "register"].includes(state.screen);
const tabOf = () => ({ home: "workout", workout: "workout", "tpl-edit": "workout", history: "history", session: "history",
  exercises: "exercises", "ex-detail": "exercises", "ex-form": "exercises", account: "" }[state.screen] || "");
const savedRecently = () => Date.now() - state.savedAt < 1800;
function libraryExercises() {
  const f = state.filters;
  return DB.exercises.filter(e => (f.archived ? e.archived : !e.archived))
    .filter(e => !f.q || e.name.toLowerCase().includes(f.q.toLowerCase()))
    .filter(e => !f.muscle || e.muscle === f.muscle)
    .filter(e => !f.equipment || e.equipment === f.equipment)
    .sort((a, b) => a.name.localeCompare(b.name));
}
function pickerExercises() {
  const q = state.pickerQ.toLowerCase();
  return DB.exercises.filter(e => !e.archived && (!q || e.name.toLowerCase().includes(q))).sort((a, b) => a.name.localeCompare(b.name));
}

/* ---------- rendering ---------- */
const root = () => document.getElementById("app");
function render() {
  const V = VARIANTS[state.variant].view();
  const el = root();
  el.className = "st-app v" + state.variant;
  el.innerHTML = V.render();
  renderControls();
}
// Re-render after the browser has moved focus, then restore focus and caret.
function renderKeepFocus() {
  setTimeout(() => {
    const a = document.activeElement;
    const id = a && a.id && root().contains(a) ? a.id : null;
    const pos = id && "selectionStart" in a ? a.selectionStart : null;
    render();
    if (id) { const n = document.getElementById(id); if (n) { n.focus(); try { if (pos !== null) n.setSelectionRange(pos, pos); } catch (e) {} } }
  }, 0);
}
function toast(msg, kind = "info") {
  state.toast = { msg, kind };
  render();
  clearTimeout(toast.t);
  toast.t = setTimeout(() => { state.toast = null; render(); }, 2600);
}
function log(msg) { state.lastAction = msg; }
function go(screen, params = {}) { state.screen = screen; state.params = params; state.overlay = null; state.formErrors = {}; }
function confirmBox(title, body, label, onYes, danger = true) { state.overlay = { type: "confirm", title, body, label, danger, onYes }; render(); }

/* ---------- actions ---------- */
const actions = {
  nav: (a, b) => { go(a, b ? { id: +b } : {}); log(`Opened ${a}.`); },
  tab: a => {
    if (a === "workout") go(DB.active ? "workout" : "home");
    else go(a);
    log(`Tab: ${a}${a === "workout" && DB.active ? " (opens the active session)" : ""}.`);
  },
  login: () => {
    const { email, password } = state.auth;
    state.formErrors = {};
    if (!/^\S+@\S+\.\S+$/.test(email)) state.formErrors.email = "Enter a valid email address.";
    if (!password) state.formErrors.password = "Enter your password.";
    if (Object.keys(state.formErrors).length) { log("Login: validation errors shown."); return; }
    go(DB.active ? "workout" : "home"); log(`Logged in as ${email.toLowerCase()} (stub; any password works).`);
  },
  register: () => {
    const { email, password, password2 } = state.auth;
    state.formErrors = {};
    if (!/^\S+@\S+\.\S+$/.test(email)) state.formErrors.email = "Enter a valid email address.";
    if (password.length < 8) state.formErrors.password = "This password is too short. It must contain at least 8 characters.";
    else if (password !== password2) state.formErrors.password2 = "The two passwords don't match.";
    if (Object.keys(state.formErrors).length) { log("Register: validation errors shown."); return; }
    go("home"); log(`Account created for ${email.toLowerCase()} (stub).`);
  },
  logout: () => { go("login"); log("Logged out."); },

  start: a => {
    const t = DB.templates.find(x => x.id === +a);
    if (DB.active) { toast("Finish or discard your current workout first.", "error"); return; }
    const archived = t.items.map(i => exById(i.exerciseId)).filter(e => e.archived);
    if (archived.length) {
      toast(`${archived.map(e => e.name).join(", ")} is archived. Remove or replace it in this template before starting.`, "error");
      log(`Start blocked: "${t.name}" contains an archived exercise.`); return;
    }
    DB.active = buildSession(DB, t, "18:05"); go("workout"); log(`Started "${t.name}" — ${t.items.length} exercises, set rows generated.`);
  },
  startEmpty: () => {
    if (DB.active) { toast("Finish or discard your current workout first.", "error"); return; }
    DB.active = buildSession(DB, null, "18:05"); go("workout"); log("Started an empty workout.");
  },
  resume: () => { go("workout"); log("Resumed the active workout."); },

  check: (a, b) => {
    const s = DB.active.items[+a].sets[+b], key = `${a}-${b}`;
    if (s.done) { s.done = false; s.order = null; delete state.errors[key]; log(`Unchecked set ${+b + 1}. PR badges recalculated.`); }
    else {
      const errs = validateSet(s);
      if (errs.length) { state.errors[key] = errs; log(`Set ${+b + 1} not checked: ${errs.join(" ")}`); }
      else { s.done = true; s.order = ++DB.active.checkCounter; delete state.errors[key]; log(`Checked set ${+b + 1}: ${fmtSet(s)} (check #${s.order}).`); }
    }
    state.savedAt = Date.now();
  },
  addSet: a => { DB.active.items[+a].sets.push(emptySet()); state.savedAt = Date.now(); log(`Added a set to ${exById(DB.active.items[+a].exerciseId).name}.`); },
  removeSet: a => {
    const it = DB.active.items[+a];
    if (it.sets.length <= 1) { toast("An exercise needs at least one set. Remove the exercise instead.", "error"); return; }
    const last = it.sets[it.sets.length - 1];
    const doIt = () => { it.sets.pop(); state.overlay = null; state.savedAt = Date.now(); log(`Removed the last set of ${exById(it.exerciseId).name}.`); render(); };
    if (last.done || last.video) confirmBox("Remove set?", `Set ${it.sets.length} is checked or has a video. Removing it can't be undone.`, "Remove set", doIt);
    else doIt();
  },
  toggleReorder: () => { state.reorder = !state.reorder; log(state.reorder ? "Reorder mode on." : "Reorder mode off."); },
  moveEx: (a, b) => {
    const items = DB.active.items, i = +a, j = i + +b;
    if (j < 0 || j >= items.length) return;
    [items[i], items[j]] = [items[j], items[i]]; log(`Moved ${exById(items[j].exerciseId).name} ${+b < 0 ? "up" : "down"}.`);
  },
  removeEx: a => {
    const it = DB.active.items[+a], name = exById(it.exerciseId).name;
    confirmBox(`Remove ${name}?`, "Its sets in this workout will be removed. The template is not changed.", "Remove",
      () => { DB.active.items.splice(+a, 1); state.overlay = null; log(`Removed ${name} from this workout.`); render(); });
  },
  openHistory: a => { state.overlay = { type: "history", exerciseId: +a }; log(`Opened ${exById(+a).name} history. Workout progress is kept.`); },
  openVideo: (a, b, c) => { state.overlay = { type: "video", item: +a, set: +b, sessionId: c ? +c : null, error: null }; log("Opened the video attachment."); },
  openPicker: a => { state.pickerQ = ""; state.overlay = { type: "picker", target: a }; log("Opened the exercise picker."); },
  closeOverlay: () => { state.overlay = null; log("Closed the panel."); },
  pick: a => {
    const target = state.overlay.target, id = +a;
    if (target === "active") {
      DB.active.items.push({ exerciseId: id, repMin: "", repMax: "", rpeMin: "", rpeMax: "", sets: [emptySet()] });
      state.savedAt = Date.now();
    } else state.tplDraft.items.push({ exerciseId: id, sets: 3, repMin: 8, repMax: 10, rpeMin: "", rpeMax: "" });
    state.overlay = null; log(`Added ${exById(id).name}.`);
  },
  finish: () => {
    if (!DB.active.items.some(i => i.sets.some(s => s.done))) { toast("Check at least one completed set before finishing.", "error"); log("Finish blocked: no completed sets."); return; }
    const prs = activePrCount();
    confirmBox("Finish workout?", `Unchecked sets won't be saved to your history.${prs ? ` ${prs} new PR${prs > 1 ? "s" : ""} will become official.` : ""}`, "Finish", () => {
      const s = DB.active; s.finished = true; s.end = "19:12";
      s.items.forEach(i => { i.sets = i.sets.filter(x => x.done); }); s.items = s.items.filter(i => i.sets.length);
      DB.sessions.push(s); DB.active = null; state.reorder = false; go("session", { id: s.id });
      log(`Finished "${s.name}". ${prs} PR(s) now official.`); toast(`Workout saved${prs ? ` · ${prs} new PR${prs > 1 ? "s" : ""}` : ""}`, "success");
    }, false);
  },
  discard: () => confirmBox("Discard workout?", "This workout and everything logged in it will be deleted.", "Discard", () => {
    DB.active = null; state.reorder = false; go("home"); log("Discarded the active workout."); render();
  }),

  tplNew: () => { state.tplDraft = { id: null, name: "", items: [] }; go("tpl-edit"); log("New template."); },
  tplEdit: a => { const t = DB.templates.find(x => x.id === +a); state.tplDraft = JSON.parse(JSON.stringify(t)); go("tpl-edit"); log(`Editing template "${t.name}".`); },
  tplMove: (a, b) => { const it = state.tplDraft.items, i = +a, j = i + +b; if (j >= 0 && j < it.length) [it[i], it[j]] = [it[j], it[i]]; },
  tplRemove: a => { state.tplDraft.items.splice(+a, 1); },
  tplSave: () => {
    const t = state.tplDraft; state.formErrors = {};
    if (!t.name.trim()) state.formErrors.name = "Give the template a name.";
    if (!t.items.length) state.formErrors.items = "Add at least one exercise.";
    t.items.forEach((i, n) => {
      if (!(+i.sets >= 1)) state.formErrors["i" + n] = "Sets must be 1 or more.";
      else if (!(+i.repMin >= 1) || +i.repMax < +i.repMin) state.formErrors["i" + n] = "Rep target must be 1 or more, and the low end can't exceed the high end.";
      else if ((i.rpeMin === "") !== (i.rpeMax === "") || (i.rpeMin !== "" && +i.rpeMax < +i.rpeMin)) state.formErrors["i" + n] = "RPE target: fill both ends (or neither), low ≤ high.";
    });
    if (Object.keys(state.formErrors).length) { log("Template not saved: validation errors."); return; }
    if (t.id) DB.templates[DB.templates.findIndex(x => x.id === t.id)] = t; else { t.id = newId(); DB.templates.push(t); }
    go("home"); log(`Saved template "${t.name}". Past workouts are unchanged.`); toast("Template saved", "success");
  },
  tplDelete: a => {
    const t = DB.templates.find(x => x.id === +a);
    confirmBox(`Delete "${t.name}"?`, "The template will be deleted. Workouts you already logged with it stay in your history.", "Delete template", () => {
      DB.templates = DB.templates.filter(x => x !== t); go("home"); log(`Deleted template "${t.name}".`); render();
    });
  },

  exNew: () => { state.exDraft = { id: null, name: "", muscle: "", equipment: "", description: "" }; go("ex-form"); log("New custom exercise."); },
  exEdit: a => { state.exDraft = { ...exById(+a) }; go("ex-form"); log(`Editing ${exById(+a).name}.`); },
  exSave: () => {
    const x = state.exDraft; state.formErrors = {};
    const name = x.name.trim();
    if (!name) state.formErrors.name = "Enter a name.";
    else if (DB.exercises.some(e => e.id !== x.id && e.name.toLowerCase() === name.toLowerCase()))
      state.formErrors.name = `An exercise named "${name}" already exists.`;
    if (!x.muscle) state.formErrors.muscle = "Choose a muscle group.";
    if (!x.equipment) state.formErrors.equipment = "Choose an equipment type.";
    if (Object.keys(state.formErrors).length) { log("Exercise not saved: validation errors."); return; }
    x.name = name;
    if (x.id) Object.assign(exById(x.id), x); else { x.id = newId(); DB.exercises.push({ ...x, custom: true, archived: false }); }
    go("ex-detail", { id: x.id }); log(`Saved custom exercise "${name}".`); toast("Exercise saved", "success");
  },
  exRemove: a => {
    const e = exById(+a), r = exerciseRefs(e.id);
    if (r.hist || r.tpls) {
      confirmBox(`Archive ${e.name}?`, `It is used in ${r.hist} workout${r.hist === 1 ? "" : "s"} and ${r.tpls} template${r.tpls === 1 ? "" : "s"}, so it can't be deleted. Archiving hides it from pickers and keeps your history and PRs. You can restore it later.`, "Archive", () => {
        e.archived = true; go("exercises"); log(`Archived ${e.name} (referenced by history or templates).`); render();
      }, false);
    } else {
      confirmBox(`Delete ${e.name}?`, "It isn't used in any workout or template, so it will be permanently deleted.", "Delete", () => {
        DB.exercises = DB.exercises.filter(x => x !== e); go("exercises"); log(`Permanently deleted ${e.name} (no references).`); render();
      });
    }
  },
  exRestore: a => { exById(+a).archived = false; log(`Restored ${exById(+a).name}.`); toast("Exercise restored", "success"); },

  sessEdit: () => toast("Editing a past workout reuses the logging screen (not prototyped)."),
  sessDelete: a => {
    const s = DB.sessions.find(x => x.id === +a);
    confirmBox("Delete workout?", `${s.name} on ${fmtDateLong(s.date)} and its videos will be permanently deleted. PRs and previous performance will be recalculated.`, "Delete workout", () => {
      DB.sessions = DB.sessions.filter(x => x !== s); go("history"); log(`Deleted "${s.name}" (${s.date}). Records recalculated.`); render();
    });
  },
  videoRemove: () => {
    const o = state.overlay, s = ctxSession(o).items[o.item].sets[o.set];
    confirmBox("Remove video?", `${s.video.name} will be permanently deleted.`, "Remove video", () => {
      if (s.video.url) URL.revokeObjectURL(s.video.url);
      s.video = null; state.overlay = { ...o }; log("Removed the video."); render();
    });
  },
  pwChange: () => toast("Password change form (not prototyped)."),
  acctDelete: () => confirmBox("Delete account?", "Enter your password to permanently delete your account, workouts, templates, custom exercises, and videos.", "Delete account", () => {
    go("login"); log("Account deleted (stub)."); render();
  }),
  confirmYes: () => { const f = state.overlay.onYes; f(); },
  confirmNo: () => { state.overlay = null; log("Cancelled."); },
};

/* ---------- events ---------- */
document.addEventListener("click", e => {
  const el = e.target.closest("[data-act]");
  if (!el || !root().contains(el)) return;
  e.preventDefault();
  const fn = actions[el.dataset.act];
  if (!fn) return;
  fn(el.dataset.a, el.dataset.b, el.dataset.c);
  render();
});
function onField(e, final) {
  const el = e.target;
  if (!root().contains(el) || !el.dataset.f) return;
  const { f, k, a, b } = el.dataset, v = el.type === "checkbox" ? el.checked : el.value;
  if (f === "set") {
    const s = DB.active.items[+a].sets[+b];
    s[k] = v.trim();
    if (!final) return;
    const key = `${a}-${b}`;
    if (s.done) {
      const errs = validateSet(s);
      if (errs.length) { s.done = false; s.order = null; state.errors[key] = [...errs, "Set unchecked."]; log(`Edited set ${+b + 1}: now invalid, so it was unchecked.`); }
      else { delete state.errors[key]; log(`Edited checked set ${+b + 1} → ${fmtSet(s)}. PR badges recalculated.`); }
    } else log(`Saved set ${+b + 1} field "${k}".`);
    state.savedAt = Date.now(); renderKeepFocus(); setTimeout(render, 1900);
  } else if (f === "filter") { state.filters[k] = v; renderKeepFocus(); }
  else if (f === "picker") { state.pickerQ = v; renderKeepFocus(); }
  else if (f === "auth") { state.auth[k] = v; }
  else if (f === "tpl") { if (a === undefined) state.tplDraft[k] = v; else state.tplDraft.items[+a][k] = v; }
  else if (f === "ex") { state.exDraft[k] = v; }
}
document.addEventListener("input", e => onField(e, false));
document.addEventListener("change", e => {
  const el = e.target;
  if (el.dataset && el.dataset.f === "video") return onVideo(el);
  onField(e, true);
});
function onVideo(el) {
  const file = el.files[0], o = state.overlay;
  if (!file) return;
  const err = validateVideo(file);
  if (err) { o.error = err; log(`Video rejected: ${err}`); render(); return; }
  const s = ctxSession(o).items[o.item].sets[o.set];
  if (s.video && s.video.url) URL.revokeObjectURL(s.video.url);
  s.video = { name: file.name, size: file.size, url: URL.createObjectURL(file) };
  o.error = null; state.savedAt = Date.now(); log(`Attached ${file.name} (${(file.size / 1048576).toFixed(1)} MB). Plays from memory only.`); render();
}
document.addEventListener("keydown", e => {
  if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") switchVariant();
});

/* ---------- comparison controls (outside the phone) ---------- */
const JUMPS = [
  ["Login", () => go("login")],
  ["Registration", () => go("register")],
  ["Workout home & templates", () => { go("home"); }],
  ["Template editor (Push Day)", () => actions.tplEdit(1)],
  ["Active workout logging", () => { ensureActive(); go("workout"); }],
  ["Previous performance panel (during workout)", () => { ensureActive(); go("workout"); actions.openHistory(1); }],
  ["Video attachment (during workout)", () => { ensureActive(); go("workout"); actions.openVideo(0, 0); }],
  ["Workout history", () => go("history")],
  ["Past workout detail (Nov 30)", () => go("session", { id: 9 })],
  ["Video playback from history", () => { go("session", { id: 9 }); actions.openVideo(0, 2, 9); }],
  ["Exercise library", () => go("exercises")],
  ["Exercise detail: previous performance & PRs", () => go("ex-detail", { id: 1 })],
  ["Custom exercise form", () => actions.exEdit(101)],
  ["Account settings", () => go("account")],
];
function ensureActive() { if (!DB.active) { DB.active = buildSession(DB, DB.templates[0], "18:05"); log("Started Push Day for the demo."); } }
function switchVariant() {
  state.variant = state.variant === "A" ? "B" : "A";
  localStorage.setItem("st-proto-variant", state.variant);
  log(`Switched to variant ${state.variant}.`); render();
}
function renderControls() {
  document.getElementById("v-key").textContent = state.variant;
  document.getElementById("v-name").textContent = VARIANTS[state.variant].name;
  const a = DB.active;
  const lines = [
    `variant      ${state.variant} — ${VARIANTS[state.variant].name}`,
    `screen       ${state.screen}${state.overlay ? "  + panel: " + state.overlay.type : ""}`,
    `active       ${a ? `"${a.name}" — ${a.items.reduce((n, i) => n + i.sets.filter(s => s.done).length, 0)}/${a.items.reduce((n, i) => n + i.sets.length, 0)} sets checked` : "none"}`,
  ];
  if (a) a.items.forEach(it => {
    const badges = provisionalBadges(it);
    const prs = [...badges.entries()].filter(([, b]) => b.length).map(([s, b]) => `#${s.order} ${fmtSet(s)} → ${b.join(", ")}`);
    if (prs.length) lines.push(`  PR (provisional) ${exById(it.exerciseId).name}: ${prs.join(" | ")}`);
  });
  lines.push(`history      ${DB.sessions.length} completed workouts`, `last action  ${state.lastAction}`);
  document.getElementById("state").textContent = lines.join("\n");
}
function initControls() {
  const sel = document.getElementById("jump");
  sel.innerHTML = '<option value="">Jump to a screen…</option>' + JUMPS.map((j, i) => `<option value="${i}">${j[0]}</option>`).join("");
  sel.addEventListener("change", () => { if (sel.value !== "") { state.overlay = null; JUMPS[+sel.value][1](); log(`Jumped to: ${JUMPS[+sel.value][0]}.`); render(); sel.value = ""; } });
  document.getElementById("prev-v").addEventListener("click", switchVariant);
  document.getElementById("next-v").addEventListener("click", switchVariant);
  const w = document.getElementById("width");
  w.value = localStorage.getItem("st-proto-width") || "390";
  const applyW = () => { document.documentElement.style.setProperty("--phone-w", w.value + "px"); localStorage.setItem("st-proto-width", w.value); };
  w.addEventListener("change", applyW); applyW();
  document.getElementById("reset").addEventListener("click", () => { resetData(); Object.assign(state, { screen: "workout", params: {}, overlay: null, errors: {}, reorder: false }); log("Sample data reset."); render(); });
}
initControls();
render();
