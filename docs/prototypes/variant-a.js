/* Variant A — Minimalist cards. THROWAWAY PROTOTYPE CODE.
   Spacious cards, large touch targets, icon + label bottom tabs,
   panels open as bottom sheets over the current screen. */

const VariantA = (() => {
  const opt = (list, cur, placeholder) => `<option value="">${placeholder}</option>` +
    list.map(x => `<option ${x === cur ? "selected" : ""}>${x}</option>`).join("");
  const err = k => (state.formErrors[k] ? `<div class="a-err">${esc(state.formErrors[k])}</div>` : "");
  const inv = k => (state.formErrors[k] ? " is-invalid" : "");

  function render() {
    if (!isAppScreen()) return auth() + overlay() + toastEl();
    return `<div class="a-shell">${header()}<main class="a-main">${screen()}</main>${tabs()}</div>${overlay()}${toastEl()}`;
  }

  /* ---------- auth ---------- */
  function auth() {
    const reg = state.screen === "register", a = state.auth;
    return `<div class="a-auth">
      <div class="a-brand">${ICON.dumbbell}<span>StrengthTrack</span></div>
      <h1 class="a-auth-title">${reg ? "Create your account" : "Welcome back"}</h1>
      <p class="a-muted mb-4">${reg ? "Your workouts and videos stay private to you." : "Log in to continue your training."}</p>
      <label class="a-label" for="a-email">Email</label>
      <input id="a-email" class="form-control a-input${inv("email")}" type="email" autocomplete="email" data-f="auth" data-k="email" value="${esc(a.email)}" placeholder="you@example.com">${err("email")}
      <label class="a-label mt-3" for="a-pw">Password</label>
      <input id="a-pw" class="form-control a-input${inv("password")}" type="password" data-f="auth" data-k="password" value="${esc(a.password)}">${err("password")}
      ${reg ? `<label class="a-label mt-3" for="a-pw2">Confirm password</label>
      <input id="a-pw2" class="form-control a-input${inv("password2")}" type="password" data-f="auth" data-k="password2" value="${esc(a.password2)}">${err("password2")}
      <p class="a-hint mt-2">At least 8 characters. Avoid common passwords.</p>` : ""}
      <button class="btn a-btn-primary w-100 mt-4" data-act="${reg ? "register" : "login"}">${reg ? "Create account" : "Log in"}</button>
      <p class="a-muted text-center mt-4">${reg ? "Already have an account?" : "New to StrengthTrack?"}
        <a href="#" class="a-link" data-act="nav" data-a="${reg ? "login" : "register"}">${reg ? "Log in" : "Create an account"}</a></p>
      ${reg ? "" : `<p class="a-hint text-center">Forgot your password? Ask the administrator to reset it.</p>`}
    </div>`;
  }

  /* ---------- header & tabs ---------- */
  function header() {
    const back = (act, a = "", b = "") => `<button class="a-icon-btn" data-act="${act}" data-a="${a}" data-b="${b}" aria-label="Back">${ICON.back}</button>`;
    const acct = `<button class="a-icon-btn" data-act="nav" data-a="account" aria-label="Account">${ICON.user}</button>`;
    const s = state.screen;
    if (s === "workout") {
      const w = DB.active;
      return `<header class="a-header">
        <div class="flex-grow-1 min-w-0"><div class="a-title text-truncate">${esc(w.name)}</div>
          <div class="a-sub">Started ${fmtTime(w.start)} · <span class="${savedRecently() ? "a-saved" : ""}">${savedRecently() ? "Saved" : "Autosave on"}</span></div></div>
        <details class="a-menu"><summary class="a-icon-btn" aria-label="Workout options">${ICON.more}</summary><div class="a-menu-list">
          <button data-act="toggleReorder">${state.reorder ? "Done reordering" : "Reorder exercises"}</button>
          <button class="a-danger-text" data-act="discard">Discard workout</button></div></details>
        <button class="btn a-btn-primary a-btn-sm" data-act="finish">Finish</button></header>`;
    }
    const titles = { home: "Workout", history: "History", exercises: "Exercises", account: "Account", "tpl-edit": state.tplDraft?.id ? "Edit template" : "New template",
      session: "Workout", "ex-detail": "Exercise", "ex-form": state.exDraft?.id ? "Edit exercise" : "New exercise" };
    const backs = { "tpl-edit": back("nav", "home"), session: back("nav", "history"), "ex-detail": back("nav", "exercises"),
      "ex-form": state.exDraft?.id ? back("nav", "ex-detail", state.exDraft.id) : back("nav", "exercises"), account: back("tab", "workout") };
    return `<header class="a-header">${backs[s] || ""}<div class="a-title flex-grow-1">${titles[s]}</div>${s === "account" ? "" : acct}</header>`;
  }
  function tabs() {
    const t = tabOf(), tab = (k, icon, label) => `<button class="a-tab ${t === k ? "active" : ""}" data-act="tab" data-a="${k}">${icon}<span>${label}</span></button>`;
    return `<nav class="a-tabs">${tab("workout", ICON.dumbbell, "Workout")}${tab("history", ICON.list, "History")}${tab("exercises", ICON.book, "Exercises")}</nav>`;
  }

  function screen() {
    switch (state.screen) {
      case "home": return home();
      case "workout": return workout();
      case "tpl-edit": return tplEdit();
      case "history": return history();
      case "session": return session();
      case "exercises": return exercises();
      case "ex-detail": return exDetail();
      case "ex-form": return exForm();
      case "account": return account();
    }
    return "";
  }

  /* ---------- workout home ---------- */
  function home() {
    const resume = DB.active ? `<button class="a-card a-resume w-100 text-start" data-act="resume">
        <div><div class="a-card-title">Resume workout</div><div class="a-muted">${esc(DB.active.name)} · started ${fmtTime(DB.active.start)}</div></div><span class="a-chev">›</span></button>` : "";
    const cards = DB.templates.map(t => {
      const names = t.items.map(i => exById(i.exerciseId));
      const archived = names.filter(e => e.archived);
      return `<div class="a-card">
        <div class="d-flex align-items-start gap-2">
          <div class="flex-grow-1 min-w-0"><div class="a-card-title">${esc(t.name)}</div>
            <div class="a-muted small">${t.items.length} exercises · ${t.items.reduce((n, i) => n + +i.sets, 0)} sets</div></div>
          <details class="a-menu"><summary class="a-icon-btn" aria-label="Template options">${ICON.more}</summary><div class="a-menu-list">
            <button data-act="tplEdit" data-a="${t.id}">Edit template</button>
            <button class="a-danger-text" data-act="tplDelete" data-a="${t.id}">Delete template</button></div></details>
        </div>
        <div class="a-ex-list">${names.map(e => `<span class="${e.archived ? "a-archived" : ""}">${esc(e.name)}${e.archived ? " (archived)" : ""}</span>`).join("")}</div>
        ${archived.length ? `<div class="a-warn">Remove or replace archived exercises before starting.</div>` : ""}
        <button class="btn a-btn-secondary w-100 mt-3" data-act="start" data-a="${t.id}" ${DB.active ? "disabled" : ""}>Start workout</button>
      </div>`;
    }).join("");
    return `${resume}
      <div class="a-section-head"><h2>Templates</h2><button class="btn a-btn-ghost a-btn-sm" data-act="tplNew">+ New template</button></div>
      ${cards}
      <button class="btn a-btn-ghost w-100 mt-2" data-act="startEmpty" ${DB.active ? "disabled" : ""}>Start an empty workout</button>`;
  }

  /* ---------- active workout ---------- */
  function workout() {
    const w = DB.active;
    if (!w.items.length) return `<div class="a-empty">No exercises yet.<br>Add your first exercise to start logging.</div>
      <button class="btn a-btn-secondary w-100" data-act="openPicker" data-a="active">+ Add exercise</button>`;
    return w.items.map((it, i) => exerciseCard(it, i, w.items.length)).join("") +
      `<button class="btn a-btn-secondary w-100 mt-1" data-act="openPicker" data-a="active">+ Add exercise</button>
       <p class="a-hint text-center mt-3">Your progress saves automatically. You can close the app and resume later.</p>`;
  }
  function exerciseCard(it, i, n) {
    const e = exById(it.exerciseId), prev = prevPerf(it.exerciseId), badges = provisionalBadges(it);
    const order = state.reorder ? `<div class="a-reorder">
        <button class="a-icon-btn" data-act="moveEx" data-a="${i}" data-b="-1" ${i === 0 ? "disabled" : ""} aria-label="Move up">${ICON.up}</button>
        <button class="a-icon-btn" data-act="moveEx" data-a="${i}" data-b="1" ${i === n - 1 ? "disabled" : ""} aria-label="Move down">${ICON.down}</button>
        <button class="a-icon-btn a-danger-text" data-act="removeEx" data-a="${i}" aria-label="Remove exercise">${ICON.x}</button></div>` : "";
    const rows = it.sets.map((s, j) => setRow(it, i, s, j, prev, badges.get(s) || [])).join("");
    return `<section class="a-card a-ex">
      <div class="d-flex align-items-start gap-2">
        <div class="flex-grow-1 min-w-0">
          <div class="a-card-title">${esc(e.name)}</div>
          <div class="a-muted small">${target(it) ? esc(target(it)) + " · " : ""}${prev ? "Last: " + fmtDate(prev.session.date) : "No previous workout"}</div>
        </div>
        ${order || `<button class="a-icon-btn" data-act="openHistory" data-a="${e.id}" aria-label="History and records">${ICON.clock}</button>`}
      </div>
      <div class="a-grid a-grid-head"><span>Set</span><span>Previous</span><span>lb</span><span>Reps</span><span>RPE</span><span></span><span></span></div>
      ${rows}
      <div class="d-flex gap-2 mt-2">
        <button class="btn a-btn-ghost a-btn-sm flex-grow-1" data-act="addSet" data-a="${i}">+ Add set</button>
        <button class="btn a-btn-ghost a-btn-sm" data-act="removeSet" data-a="${i}">Remove set</button>
      </div>
    </section>`;
  }
  function setRow(it, i, s, j, prev, badge) {
    const p = prev && prev.byPos[j], errs = state.errors[`${i}-${j}`];
    const field = (k, mode, ph) => `<input id="w${k}-${i}-${j}" class="form-control a-cell" inputmode="${mode}" autocomplete="off" data-f="set" data-a="${i}" data-b="${j}" data-k="${k}" value="${esc(s[k])}" placeholder="${ph}" aria-label="${k}">`;
    return `<div class="a-grid a-row ${s.done ? "done" : ""} ${errs ? "invalid" : ""}">
        <span class="a-setno">${j + 1}</span>
        <span class="a-prev">${p ? fmtSet(p) : "—"}</span>
        ${field("w", "decimal", "")}${field("r", "numeric", it.repMin ? String(it.repMin) : "")}${field("rpe", "decimal", "")}
        <button class="a-icon-btn a-vid ${s.video ? "has" : ""}" data-act="openVideo" data-a="${i}" data-b="${j}" aria-label="Video">${ICON.video}</button>
        <button class="a-check ${s.done ? "on" : ""}" data-act="check" data-a="${i}" data-b="${j}" aria-label="${s.done ? "Uncheck set" : "Complete set"}">${ICON.check}</button>
      </div>
      ${badge.length ? `<div class="a-pr">New PR · ${badge.join(", ")}</div>` : ""}
      ${errs ? `<div class="a-err">${errs.map(esc).join(" ")}</div>` : ""}`;
  }

  /* ---------- template editor ---------- */
  function tplEdit() {
    const t = state.tplDraft;
    const items = t.items.map((it, n) => {
      const e = exById(it.exerciseId), f = (k, mode, ph) =>
        `<input id="t${k}-${n}" class="form-control a-cell" inputmode="${mode}" data-f="tpl" data-a="${n}" data-k="${k}" value="${esc(it[k])}" placeholder="${ph}">`;
      return `<div class="a-card">
        <div class="d-flex align-items-center gap-1">
          <div class="a-card-title flex-grow-1 ${e.archived ? "a-archived" : ""}">${esc(e.name)}${e.archived ? " (archived)" : ""}</div>
          <button class="a-icon-btn" data-act="tplMove" data-a="${n}" data-b="-1" ${n === 0 ? "disabled" : ""} aria-label="Move up">${ICON.up}</button>
          <button class="a-icon-btn" data-act="tplMove" data-a="${n}" data-b="1" ${n === t.items.length - 1 ? "disabled" : ""} aria-label="Move down">${ICON.down}</button>
          <button class="a-icon-btn a-danger-text" data-act="tplRemove" data-a="${n}" aria-label="Remove">${ICON.x}</button>
        </div>
        <div class="a-tpl-grid mt-2">
          <label>Sets ${f("sets", "numeric", "3")}</label>
          <label>Reps <span class="a-range">${f("repMin", "numeric", "8")}<span>–</span>${f("repMax", "numeric", "10")}</span></label>
          <label>RPE (optional) <span class="a-range">${f("rpeMin", "decimal", "")}<span>–</span>${f("rpeMax", "decimal", "")}</span></label>
        </div>${err("i" + n)}
      </div>`;
    }).join("");
    return `<label class="a-label" for="tname">Template name</label>
      <input id="tname" class="form-control a-input mb-3${inv("name")}" data-f="tpl" data-k="name" value="${esc(t.name)}" placeholder="e.g. Push Day">${err("name")}
      <p class="a-hint">For a single rep or RPE target, enter the same number in both boxes.</p>
      ${items}${err("items")}
      <button class="btn a-btn-ghost w-100 mb-3" data-act="openPicker" data-a="tpl">+ Add exercise</button>
      <button class="btn a-btn-primary w-100" data-act="tplSave">Save template</button>
      ${t.id ? `<button class="btn a-btn-danger-ghost w-100 mt-2" data-act="tplDelete" data-a="${t.id}">Delete template</button>` : ""}`;
  }

  /* ---------- history ---------- */
  function history() {
    const list = finishedSessions();
    if (!list.length) return `<div class="a-empty">No finished workouts yet.</div>`;
    return list.map(s => {
      const vids = s.items.reduce((n, i) => n + i.sets.filter(x => x.video).length, 0);
      return `<button class="a-card w-100 text-start" data-act="nav" data-a="session" data-b="${s.id}">
        <div class="d-flex justify-content-between align-items-baseline"><div class="a-card-title">${esc(s.name)}</div><div class="a-muted small">${fmtDate(s.date)}</div></div>
        <div class="a-muted small">${s.items.length} exercises · ${sessionSets(s)} sets · ${duration(s)}${vids ? ` · <span class="a-inline-icon">${ICON.video}</span>${vids}` : ""}</div>
        <div class="a-ex-list mt-2">${s.items.slice(0, 3).map(i => `<span>${esc(exById(i.exerciseId).name)}</span>`).join("")}${s.items.length > 3 ? `<span>+${s.items.length - 3} more</span>` : ""}</div>
      </button>`;
    }).join("");
  }
  function session() {
    const s = DB.sessions.find(x => x.id === state.params.id);
    if (!s) return `<div class="a-empty">Workout not found.</div>`;
    return `<div class="mb-3"><div class="a-big">${esc(s.name)}</div>
        <div class="a-muted">${fmtDateLong(s.date)} · ${fmtTime(s.start)}–${fmtTime(s.end)} · ${sessionSets(s)} sets</div></div>
      ${s.items.map((it, i) => `<div class="a-card">
        <div class="a-card-title mb-2">${esc(exById(it.exerciseId).name)}</div>
        ${it.sets.map((x, j) => `<div class="a-hist-row"><span class="a-setno">${j + 1}</span><span class="flex-grow-1">${fmtSet(x)}</span>
          <button class="a-icon-btn a-vid ${x.video ? "has" : ""}" data-act="openVideo" data-a="${i}" data-b="${j}" data-c="${s.id}" aria-label="Video">${ICON.video}</button></div>`).join("")}
      </div>`).join("")}
      <div class="d-flex gap-2"><button class="btn a-btn-secondary flex-grow-1" data-act="sessEdit">Edit workout</button>
        <button class="btn a-btn-danger-ghost" data-act="sessDelete" data-a="${s.id}">Delete</button></div>`;
  }

  /* ---------- exercises ---------- */
  function exercises() {
    const f = state.filters, list = libraryExercises();
    return `<div class="d-flex gap-2 mb-2">
        <input id="fq" class="form-control a-input" placeholder="Search exercises" data-f="filter" data-k="q" value="${esc(f.q)}">
        <button class="btn a-btn-secondary" data-act="exNew">+ New</button></div>
      <div class="d-flex gap-2 mb-2">
        <select id="fm" class="form-select a-input" data-f="filter" data-k="muscle">${opt(MUSCLES, f.muscle, "All muscles")}</select>
        <select id="fe" class="form-select a-input" data-f="filter" data-k="equipment">${opt(EQUIPMENT, f.equipment, "All equipment")}</select></div>
      <label class="a-switch mb-3"><input id="fa" type="checkbox" data-f="filter" data-k="archived" ${f.archived ? "checked" : ""}> Show archived only</label>
      ${list.length ? list.map(e => `<button class="a-card a-list-card w-100 text-start" data-act="nav" data-a="ex-detail" data-b="${e.id}">
        <div class="flex-grow-1 min-w-0"><div class="a-card-title">${esc(e.name)}</div><div class="a-muted small">${e.muscle} · ${e.equipment}</div></div>
        ${e.custom ? `<span class="a-tag">${e.archived ? "Archived" : "Custom"}</span>` : ""}<span class="a-chev">›</span></button>`).join("")
        : `<div class="a-empty">No exercises match.</div>`}
      <p class="a-hint text-center">Showing ${list.length} of 75+ built-in and custom exercises (sample).</p>`;
  }
  function exDetail() {
    const e = exById(state.params.id);
    if (!e) return `<div class="a-empty">Exercise not found.</div>`;
    return `<div class="d-flex align-items-start gap-2 mb-3"><div class="flex-grow-1"><div class="a-big">${esc(e.name)}</div>
        <div class="a-muted">${e.muscle} · ${e.equipment}${e.custom ? " · Custom" : ""}${e.archived ? " · Archived" : ""}</div></div>
        ${e.custom ? `<details class="a-menu"><summary class="a-icon-btn" aria-label="Exercise options">${ICON.more}</summary><div class="a-menu-list">
          <button data-act="exEdit" data-a="${e.id}">Edit exercise</button>
          ${e.archived ? `<button data-act="exRestore" data-a="${e.id}">Restore exercise</button>` : `<button class="a-danger-text" data-act="exRemove" data-a="${e.id}">Delete or archive</button>`}
        </div></details>` : ""}</div>
      ${e.description ? `<p class="a-muted">${esc(e.description)}</p>` : ""}
      ${recordsBlock(e.id)}
      <h2 class="a-h2 mt-4">Last 5 workouts</h2>${recentBlock(e.id)}`;
  }
  function recordsBlock(id) {
    const r = officialRecords(id);
    const reps = Array.from({ length: 12 }, (_, n) => n + 1);
    return `<h2 class="a-h2">Personal records</h2>
      <div class="a-stats">
        <div class="a-stat"><div class="a-stat-label">Heaviest</div><div class="a-stat-val">${r.heaviest == null ? "—" : fmtW(r.heaviest) + " lb"}</div></div>
        <div class="a-stat"><div class="a-stat-label">Estimated 1RM</div><div class="a-stat-val">${r.e1rm == null ? "—" : fmtE1rm(r.e1rm) + " lb"}</div><div class="a-stat-note">Estimate</div></div>
        <div class="a-stat"><div class="a-stat-label">Most reps</div><div class="a-stat-val">${r.mostReps ?? "—"}</div></div>
      </div>
      <div class="a-card a-rm"><div class="a-muted small mb-1">Best weight by reps</div>
        <div class="a-rm-grid">${reps.map(n => `<div><span>${n}RM</span><b>${r.byReps[n] == null ? "—" : fmtW(r.byReps[n])}</b></div>`).join("")}</div></div>`;
  }
  function recentBlock(id) {
    const list = lastSessions(id);
    if (!list.length) return `<div class="a-card a-muted">— No completed workouts yet.</div>`;
    return list.map(x => `<div class="a-card"><div class="d-flex justify-content-between"><span class="a-card-title">${fmtDate(x.session.date)}</span><span class="a-muted small">${esc(x.session.name)}</span></div>
      <div class="a-sets-inline">${x.sets.map(fmtSet).map(t => `<span>${t}</span>`).join("")}</div></div>`).join("");
  }
  function exForm() {
    const x = state.exDraft;
    return `<label class="a-label" for="xn">Name</label>
      <input id="xn" class="form-control a-input${inv("name")}" data-f="ex" data-k="name" value="${esc(x.name)}" placeholder="e.g. Paused Bench Press">${err("name")}
      <label class="a-label mt-3" for="xm">Muscle group</label>
      <select id="xm" class="form-select a-input${inv("muscle")}" data-f="ex" data-k="muscle">${opt(MUSCLES, x.muscle, "Choose…")}</select>${err("muscle")}
      <label class="a-label mt-3" for="xe">Equipment</label>
      <select id="xe" class="form-select a-input${inv("equipment")}" data-f="ex" data-k="equipment">${opt(EQUIPMENT, x.equipment, "Choose…")}</select>${err("equipment")}
      <label class="a-label mt-3" for="xd">Description <span class="a-muted">(optional)</span></label>
      <textarea id="xd" class="form-control a-input" rows="3" data-f="ex" data-k="description">${esc(x.description)}</textarea>
      <button class="btn a-btn-primary w-100 mt-4" data-act="exSave">Save exercise</button>
      ${x.id ? `<button class="btn a-btn-danger-ghost w-100 mt-2" data-act="exRemove" data-a="${x.id}">Delete or archive</button>
        <p class="a-hint mt-2">Exercises used in a workout or template are archived instead of deleted.</p>` : ""}`;
  }
  function account() {
    return `<div class="a-card"><div class="a-muted small">Signed in as</div><div class="a-card-title">trent@example.com</div></div>
      <div class="a-card a-list"><button data-act="pwChange">Change password <span class="a-chev">›</span></button>
        <button data-act="logout">Log out <span class="a-chev">›</span></button></div>
      <div class="a-card a-list"><button class="a-danger-text" data-act="acctDelete">Delete account</button></div>
      <p class="a-hint">Password recovery by email isn't available. If you forget your password, ask the administrator to reset it.</p>`;
  }

  /* ---------- overlays: bottom sheets ---------- */
  function sheet(title, body) {
    return `<div class="a-scrim" data-act="closeOverlay"></div><div class="a-sheet" role="dialog" aria-label="${esc(title)}">
      <div class="a-sheet-handle"></div><div class="d-flex align-items-center mb-2"><div class="a-card-title flex-grow-1">${title}</div>
      <button class="a-icon-btn" data-act="closeOverlay" aria-label="Close">${ICON.x}</button></div><div class="a-sheet-body">${body}</div></div>`;
  }
  function overlay() {
    const o = state.overlay;
    if (!o) return "";
    if (o.type === "confirm") return `<div class="a-scrim"></div><div class="a-dialog" role="alertdialog"><div class="a-card-title mb-2">${esc(o.title)}</div>
      <p class="a-muted">${esc(o.body)}</p>${o.title === "Delete account?" ? `<input id="cpw" class="form-control a-input mb-3" type="password" placeholder="Password">` : ""}
      <div class="d-flex gap-2"><button class="btn a-btn-ghost flex-grow-1" data-act="confirmNo">Cancel</button>
      <button class="btn ${o.danger ? "a-btn-danger" : "a-btn-primary"} flex-grow-1" data-act="confirmYes">${esc(o.label)}</button></div></div>`;
    if (o.type === "history") {
      const e = exById(o.exerciseId);
      return sheet(esc(e.name), `<p class="a-hint">Your workout is still open underneath. Nothing is lost.</p>${recordsBlock(e.id)}<h2 class="a-h2 mt-3">Last 5 workouts</h2>${recentBlock(e.id)}`);
    }
    if (o.type === "picker") {
      const used = o.target === "active" ? DB.active.items.map(i => i.exerciseId) : state.tplDraft.items.map(i => i.exerciseId);
      return sheet("Add exercise", `<input id="pq" class="form-control a-input mb-2" placeholder="Search exercises" data-f="picker" value="${esc(state.pickerQ)}">
        ${pickerExercises().map(e => used.includes(e.id)
          ? `<div class="a-pick disabled"><span>${esc(e.name)}</span><span class="a-muted small">Already added</span></div>`
          : `<button class="a-pick" data-act="pick" data-a="${e.id}"><span>${esc(e.name)}</span><span class="a-muted small">${e.muscle} · ${e.equipment}</span></button>`).join("")}`);
    }
    if (o.type === "video") {
      const sess = ctxSession(o), it = sess.items[o.item], s = it.sets[o.set], e = exById(it.exerciseId);
      const label = `${esc(e.name)} · Set ${o.set + 1}${s.w ? " · " + fmtSet(s) : ""}`;
      const input = `<input id="vf" type="file" accept=".mp4,.mov,video/mp4,video/quicktime" data-f="video" hidden>`;
      const body = s.video
        ? `${s.video.url ? `<video class="a-video" src="${s.video.url}" controls playsinline></video>`
            : `<div class="a-video a-video-ph">${ICON.play}<span>Sample video (no file in prototype)</span></div>`}
          <div class="a-muted small mt-2">${esc(s.video.name)} · ${(s.video.size / 1048576).toFixed(1)} MB</div>
          <div class="d-flex gap-2 mt-3"><label for="vf" class="btn a-btn-secondary flex-grow-1 mb-0">Replace</label>
          <button class="btn a-btn-danger-ghost flex-grow-1" data-act="videoRemove">Remove</button></div>${input}`
        : `<label for="vf" class="a-drop">${ICON.video}<span class="a-card-title">Attach a video</span><span class="a-muted small">MP4 or MOV, up to 100 MB</span></label>${input}`;
      return sheet(label, (o.error ? `<div class="a-err mb-2">${esc(o.error)}</div>` : "") + body +
        `<p class="a-hint mt-3">Only you can see your videos.</p>`);
    }
    return "";
  }
  function toastEl() {
    return state.toast ? `<div class="a-toast ${state.toast.kind}">${esc(state.toast.msg)}</div>` : "";
  }
  return { render };
})();
