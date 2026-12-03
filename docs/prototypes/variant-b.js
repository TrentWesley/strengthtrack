/* Variant B — Compact training log. THROWAWAY PROTOTYPE CODE.
   No cards: full-width rows with hairline dividers, tabular numbers,
   the set number doubles as the completion toggle, text-only tabs,
   panels open as full-screen pages with a Back link. */

const VariantB = (() => {
  const opt = (list, cur, placeholder) => `<option value="">${placeholder}</option>` +
    list.map(x => `<option ${x === cur ? "selected" : ""}>${x}</option>`).join("");
  const err = k => (state.formErrors[k] ? `<div class="b-err">${esc(state.formErrors[k])}</div>` : "");
  const inv = k => (state.formErrors[k] ? " is-invalid" : "");

  function render() {
    if (!isAppScreen()) return auth() + confirm() + toastEl();
    const o = state.overlay;
    // Panels replace the screen (full-screen page) instead of floating over it.
    if (o && o.type !== "confirm") return `<div class="b-shell">${panel(o)}</div>${toastEl()}`;
    return `<div class="b-shell">${header()}<main class="b-main">${screen()}</main>${tabs()}</div>${confirm()}${toastEl()}`;
  }

  /* ---------- auth ---------- */
  function auth() {
    const reg = state.screen === "register", a = state.auth;
    return `<div class="b-auth">
      <div class="b-wordmark">STRENGTHTRACK</div>
      <div class="b-rule"></div>
      <h1 class="b-auth-title">${reg ? "Register" : "Log in"}</h1>
      <div class="b-field"><label for="b-email">Email</label>
        <input id="b-email" class="form-control b-input${inv("email")}" type="email" autocomplete="email" data-f="auth" data-k="email" value="${esc(a.email)}">${err("email")}</div>
      <div class="b-field"><label for="b-pw">Password</label>
        <input id="b-pw" class="form-control b-input${inv("password")}" type="password" data-f="auth" data-k="password" value="${esc(a.password)}">${err("password")}</div>
      ${reg ? `<div class="b-field"><label for="b-pw2">Confirm password</label>
        <input id="b-pw2" class="form-control b-input${inv("password2")}" type="password" data-f="auth" data-k="password2" value="${esc(a.password2)}">${err("password2")}</div>
        <p class="b-note">Minimum 8 characters.</p>` : ""}
      <button class="btn b-btn-primary w-100 mt-3" data-act="${reg ? "register" : "login"}">${reg ? "Create account" : "Log in"}</button>
      <div class="b-auth-foot"><a href="#" class="b-link" data-act="nav" data-a="${reg ? "login" : "register"}">${reg ? "Have an account? Log in" : "Create an account"}</a>
        ${reg ? "" : `<span class="b-note">Forgot password? Contact the administrator.</span>`}</div>
    </div>`;
  }

  /* ---------- header & tabs ---------- */
  function header() {
    const s = state.screen;
    const back = (label, act, a = "", b = "") => `<a href="#" class="b-back" data-act="${act}" data-a="${a}" data-b="${b}">‹ ${label}</a>`;
    if (s === "workout") {
      const w = DB.active, done = w.items.reduce((n, i) => n + i.sets.filter(x => x.done).length, 0), all = w.items.reduce((n, i) => n + i.sets.length, 0);
      return `<header class="b-header b-header-workout">
        <div class="b-hrow"><span class="b-htitle text-truncate">${esc(w.name)}</span>
          <button class="btn b-btn-primary b-btn-sm" data-act="finish">Finish</button></div>
        <div class="b-hrow b-hmeta"><span>${fmtTime(w.start)} · ${done}/${all} sets · <span class="${savedRecently() ? "b-saved" : ""}">${savedRecently() ? "Saved" : "Autosave on"}</span></span>
          <span><a href="#" class="b-link" data-act="toggleReorder">${state.reorder ? "Done" : "Reorder"}</a> · <a href="#" class="b-link b-danger" data-act="discard">Discard</a></span></div>
      </header>`;
    }
    const titles = { home: "Workout", history: "History", exercises: "Exercises", account: "Account", "tpl-edit": state.tplDraft?.id ? "Edit template" : "New template",
      session: "Workout", "ex-detail": "Exercise", "ex-form": state.exDraft?.id ? "Edit exercise" : "New exercise" };
    const backs = { "tpl-edit": back("Workout", "nav", "home"), session: back("History", "nav", "history"), "ex-detail": back("Exercises", "nav", "exercises"),
      "ex-form": state.exDraft?.id ? back("Exercise", "nav", "ex-detail", state.exDraft.id) : back("Exercises", "nav", "exercises"), account: back("Workout", "tab", "workout") };
    return `<header class="b-header">${backs[s] ? `<div class="b-hrow">${backs[s]}</div>` : ""}
      <div class="b-hrow"><span class="b-htitle">${titles[s]}</span>${s === "account" ? "" : `<a href="#" class="b-link" data-act="nav" data-a="account">Account</a>`}</div></header>`;
  }
  function tabs() {
    const t = tabOf(), tab = (k, label) => `<button class="b-tab ${t === k ? "active" : ""}" data-act="tab" data-a="${k}">${label}</button>`;
    return `<nav class="b-tabs">${tab("workout", "Workout")}${tab("history", "History")}${tab("exercises", "Exercises")}</nav>`;
  }
  function screen() {
    switch (state.screen) {
      case "home": return home();
      case "workout": return workout();
      case "tpl-edit": return tplEdit();
      case "history": return history();
      case "session": return session();
      case "exercises": return exercises();
      case "ex-detail": return exDetail(state.params.id);
      case "ex-form": return exForm();
      case "account": return account();
    }
    return "";
  }

  /* ---------- workout home ---------- */
  function home() {
    const resume = DB.active ? `<a href="#" class="b-banner" data-act="resume"><span>In progress: <b>${esc(DB.active.name)}</b> · ${fmtTime(DB.active.start)}</span><span>Resume ›</span></a>` : "";
    return `${resume}
      <div class="b-sechead"><span>Templates</span><a href="#" class="b-link" data-act="tplNew">+ New</a></div>
      ${DB.templates.map(t => {
        const ex = t.items.map(i => exById(i.exerciseId)), archived = ex.some(e => e.archived);
        return `<div class="b-row b-tpl">
          <div class="flex-grow-1 min-w-0">
            <div class="b-row-title">${esc(t.name)} <span class="b-dim">${t.items.length} ex · ${t.items.reduce((n, i) => n + +i.sets, 0)} sets</span></div>
            <div class="b-dim text-truncate">${ex.map(e => (e.archived ? `<s>${esc(e.name)}</s>` : esc(e.name))).join(" · ")}</div>
            ${archived ? `<div class="b-warn">Contains an archived exercise</div>` : ""}
          </div>
          <details class="b-menu"><summary aria-label="Template options">${ICON.more}</summary><div class="b-menu-list">
            <button data-act="tplEdit" data-a="${t.id}">Edit</button><button class="b-danger" data-act="tplDelete" data-a="${t.id}">Delete</button></div></details>
          <button class="btn b-btn-outline b-btn-sm" data-act="start" data-a="${t.id}" ${DB.active ? "disabled" : ""}>Start</button>
        </div>`;
      }).join("")}
      <div class="b-row"><a href="#" class="b-link ${DB.active ? "disabled" : ""}" data-act="startEmpty">Start an empty workout</a></div>`;
  }

  /* ---------- active workout (logbook) ---------- */
  function workout() {
    const w = DB.active;
    const body = w.items.map((it, i) => {
      const e = exById(it.exerciseId), prev = prevPerf(it.exerciseId), badges = provisionalBadges(it);
      const ctrl = state.reorder ? `<span class="b-reorder">
          <a href="#" data-act="moveEx" data-a="${i}" data-b="-1" class="${i === 0 ? "disabled" : ""}">${ICON.up}</a>
          <a href="#" data-act="moveEx" data-a="${i}" data-b="1" class="${i === w.items.length - 1 ? "disabled" : ""}">${ICON.down}</a>
          <a href="#" class="b-danger" data-act="removeEx" data-a="${i}">${ICON.x}</a></span>`
        : `<a href="#" class="b-link" data-act="openHistory" data-a="${e.id}">History</a>`;
      return `<section class="b-ex">
        <div class="b-ex-head"><div class="min-w-0"><div class="b-ex-name text-truncate">${esc(e.name)}</div>
          <div class="b-dim">${target(it) ? esc(target(it)) + " · " : ""}${prev ? "prev " + fmtDate(prev.session.date) : "no previous"}</div></div>${ctrl}</div>
        <div class="b-grid b-colhead"><span>#</span><span>Prev</span><span>lb</span><span>Reps</span><span>RPE</span><span></span></div>
        ${it.sets.map((s, j) => row(it, i, s, j, prev, badges.get(s) || [])).join("")}
        <div class="b-ex-foot"><a href="#" class="b-link" data-act="addSet" data-a="${i}">+ Set</a><a href="#" class="b-link b-dim" data-act="removeSet" data-a="${i}">− Set</a></div>
      </section>`;
    }).join("");
    return (body || `<p class="b-note p-3">No exercises yet.</p>`) +
      `<div class="b-row"><a href="#" class="b-link" data-act="openPicker" data-a="active">+ Add exercise</a></div>
       <p class="b-note px-3">Tap a set number to mark it done. Progress saves automatically.</p>`;
  }
  function row(it, i, s, j, prev, badge) {
    const p = prev && prev.byPos[j], errs = state.errors[`${i}-${j}`];
    const field = (k, mode, ph) => `<input id="w${k}-${i}-${j}" class="b-cell" inputmode="${mode}" autocomplete="off" data-f="set" data-a="${i}" data-b="${j}" data-k="${k}" value="${esc(s[k])}" placeholder="${ph}" aria-label="${k}">`;
    return `<div class="b-grid b-set ${s.done ? "done" : ""} ${errs ? "invalid" : ""}">
        <button class="b-num" data-act="check" data-a="${i}" data-b="${j}" aria-label="${s.done ? "Uncheck" : "Complete"} set ${j + 1}">${s.done ? ICON.check : j + 1}</button>
        <span class="b-prev">${p ? fmtSet(p) : "—"}</span>
        ${field("w", "decimal", "")}${field("r", "numeric", it.repMin ? String(it.repMin) : "")}${field("rpe", "decimal", "")}
        <a href="#" class="b-vid ${s.video ? "has" : ""}" data-act="openVideo" data-a="${i}" data-b="${j}" aria-label="Video">${ICON.video}</a>
      </div>
      ${badge.length ? `<div class="b-pr">PR · ${badge.join(", ")}</div>` : ""}
      ${errs ? `<div class="b-err b-err-row">${errs.map(esc).join(" ")}</div>` : ""}`;
  }

  /* ---------- template editor ---------- */
  function tplEdit() {
    const t = state.tplDraft;
    return `<div class="b-field"><label for="tname">Name</label><input id="tname" class="form-control b-input${inv("name")}" data-f="tpl" data-k="name" value="${esc(t.name)}">${err("name")}</div>
      <div class="b-grid-tpl b-colhead"><span>Exercise</span><span>Sets</span><span>Reps</span><span>RPE</span><span></span></div>
      ${t.items.map((it, n) => {
        const e = exById(it.exerciseId), f = (k, mode) => `<input id="t${k}-${n}" class="b-cell" inputmode="${mode}" data-f="tpl" data-a="${n}" data-k="${k}" value="${esc(it[k])}">`;
        return `<div class="b-grid-tpl b-tplrow">
          <span class="text-truncate ${e.archived ? "b-warn" : ""}">${e.archived ? `<s>${esc(e.name)}</s>` : esc(e.name)}</span>
          ${f("sets", "numeric")}
          <span class="b-pair">${f("repMin", "numeric")}–${f("repMax", "numeric")}</span>
          <span class="b-pair">${f("rpeMin", "decimal")}–${f("rpeMax", "decimal")}</span>
          <span class="b-reorder"><a href="#" data-act="tplMove" data-a="${n}" data-b="-1">${ICON.up}</a><a href="#" data-act="tplMove" data-a="${n}" data-b="1">${ICON.down}</a><a href="#" class="b-danger" data-act="tplRemove" data-a="${n}">${ICON.x}</a></span>
        </div>${err("i" + n)}`;
      }).join("")}${err("items")}
      <div class="b-row"><a href="#" class="b-link" data-act="openPicker" data-a="tpl">+ Add exercise</a></div>
      <p class="b-note px-3">Same number in both boxes = single target. RPE is optional.</p>
      <div class="px-3"><button class="btn b-btn-primary w-100" data-act="tplSave">Save template</button>
      ${t.id ? `<button class="btn b-btn-danger-text w-100 mt-1" data-act="tplDelete" data-a="${t.id}">Delete template</button>` : ""}</div>`;
  }

  /* ---------- history ---------- */
  function history() {
    const groups = {};
    finishedSessions().forEach(s => { const k = d(s.date).toLocaleDateString("en-US", { month: "long", year: "numeric" }); (groups[k] = groups[k] || []).push(s); });
    return Object.entries(groups).map(([m, list]) => `<div class="b-sechead"><span>${m}</span><span>${list.length} workouts</span></div>` +
      list.map(s => `<a href="#" class="b-row b-hist" data-act="nav" data-a="session" data-b="${s.id}">
        <span class="b-day"><b>${d(s.date).getDate()}</b>${d(s.date).toLocaleDateString("en-US", { weekday: "short" })}</span>
        <span class="flex-grow-1 min-w-0"><span class="b-row-title">${esc(s.name)}</span>
          <span class="b-dim d-block text-truncate">${s.items.slice(0, 2).map(i => `${esc(exById(i.exerciseId).name)} ${fmtSet(i.sets[0]).replace(/ @.*/, "")}`).join(" · ")}</span></span>
        <span class="b-dim text-end">${sessionSets(s)} sets<br>${duration(s)}</span></a>`).join("")).join("") || `<p class="b-note p-3">No finished workouts yet.</p>`;
  }
  function session() {
    const s = DB.sessions.find(x => x.id === state.params.id);
    if (!s) return `<p class="b-note p-3">Workout not found.</p>`;
    return `<div class="b-row"><div><div class="b-row-title">${esc(s.name)}</div><div class="b-dim">${fmtDateLong(s.date)} · ${fmtTime(s.start)}–${fmtTime(s.end)} · ${sessionSets(s)} sets</div></div></div>
      ${s.items.map((it, i) => `<section class="b-ex"><div class="b-ex-head"><div class="b-ex-name">${esc(exById(it.exerciseId).name)}</div></div>
        ${it.sets.map((x, j) => `<div class="b-logline"><span class="b-dim">${j + 1}</span><span class="flex-grow-1">${fmtSet(x)}</span>
          <a href="#" class="b-vid ${x.video ? "has" : ""}" data-act="openVideo" data-a="${i}" data-b="${j}" data-c="${s.id}" aria-label="Video">${ICON.video}</a></div>`).join("")}</section>`).join("")}
      <div class="b-row gap-3"><a href="#" class="b-link" data-act="sessEdit">Edit workout</a><a href="#" class="b-link b-danger" data-act="sessDelete" data-a="${s.id}">Delete workout</a></div>`;
  }

  /* ---------- exercises ---------- */
  function exercises() {
    const f = state.filters, list = libraryExercises(), groups = {};
    list.forEach(e => (groups[e.muscle] = groups[e.muscle] || []).push(e));
    return `<div class="b-filters">
        <input id="fq" class="form-control b-input" placeholder="Search" data-f="filter" data-k="q" value="${esc(f.q)}">
        <div class="d-flex gap-2 mt-2"><select id="fm" class="form-select b-input" data-f="filter" data-k="muscle">${opt(MUSCLES, f.muscle, "Muscle")}</select>
          <select id="fe" class="form-select b-input" data-f="filter" data-k="equipment">${opt(EQUIPMENT, f.equipment, "Equipment")}</select></div>
        <div class="d-flex justify-content-between mt-2"><label class="b-check"><input id="fa" type="checkbox" data-f="filter" data-k="archived" ${f.archived ? "checked" : ""}> Archived</label>
          <a href="#" class="b-link" data-act="exNew">+ Custom exercise</a></div></div>
      ${Object.entries(groups).sort().map(([m, xs]) => `<div class="b-sechead"><span>${m}</span><span>${xs.length}</span></div>` +
        xs.map(e => `<a href="#" class="b-row b-exrow" data-act="nav" data-a="ex-detail" data-b="${e.id}"><span class="flex-grow-1">${esc(e.name)}</span>
          <span class="b-dim">${e.equipment}${e.custom ? (e.archived ? " · archived" : " · custom") : ""}</span></a>`).join("")).join("")
        || `<p class="b-note p-3">No exercises match.</p>`}`;
  }
  function exDetail(id, inPanel) {
    const e = exById(id);
    if (!e) return `<p class="b-note p-3">Exercise not found.</p>`;
    const r = officialRecords(id), recent = lastSessions(id);
    const rec = (label, val, date, note = "") => `<div class="b-kv"><span>${label}${note ? ` <span class="b-dim">${note}</span>` : ""}</span><span>${val}</span><span class="b-dim">${date ? fmtDate(date) : ""}</span></div>`;
    return `<div class="b-row"><div class="flex-grow-1"><div class="b-row-title">${esc(e.name)}</div>
        <div class="b-dim">${e.muscle} · ${e.equipment}${e.custom ? " · custom" : ""}${e.archived ? " · archived" : ""}</div>
        ${e.description ? `<div class="b-dim mt-1">${esc(e.description)}</div>` : ""}</div>
        ${e.custom && !inPanel ? `<span class="d-flex flex-column align-items-end gap-1"><a href="#" class="b-link" data-act="exEdit" data-a="${e.id}">Edit</a>
          ${e.archived ? `<a href="#" class="b-link" data-act="exRestore" data-a="${e.id}">Restore</a>` : `<a href="#" class="b-link b-danger" data-act="exRemove" data-a="${e.id}">Delete</a>`}</span>` : ""}</div>
      <div class="b-sechead"><span>Personal records</span><span>lb</span></div>
      ${rec("Heaviest", r.heaviest == null ? "—" : fmtW(r.heaviest), r.dates.heaviest)}
      ${rec("1RM", fmtE1rm(r.e1rm), r.dates.e1rm, "estimated")}
      ${rec("Most reps", r.mostReps ?? "—", r.dates.mostReps)}
      <div class="b-rmline">${Array.from({ length: 12 }, (_, n) => `<span><i>${n + 1}RM</i>${r.byReps[n + 1] == null ? "—" : fmtW(r.byReps[n + 1])}</span>`).join("")}</div>
      <div class="b-sechead"><span>Last 5 workouts</span><span></span></div>
      ${recent.length ? recent.map(x => `<div class="b-logline"><span class="b-dim b-date">${fmtDate(x.session.date)}</span><span class="flex-grow-1">${x.sets.map(t => `<span class="b-nw">${fmtSet(t)}</span>`).join(", ")}</span></div>`).join("")
        : `<div class="b-logline b-dim">—</div>`}`;
  }
  function exForm() {
    const x = state.exDraft;
    return `<div class="b-field"><label for="xn">Name</label><input id="xn" class="form-control b-input${inv("name")}" data-f="ex" data-k="name" value="${esc(x.name)}">${err("name")}</div>
      <div class="b-field"><label for="xm">Muscle group</label><select id="xm" class="form-select b-input${inv("muscle")}" data-f="ex" data-k="muscle">${opt(MUSCLES, x.muscle, "—")}</select>${err("muscle")}</div>
      <div class="b-field"><label for="xe">Equipment</label><select id="xe" class="form-select b-input${inv("equipment")}" data-f="ex" data-k="equipment">${opt(EQUIPMENT, x.equipment, "—")}</select>${err("equipment")}</div>
      <div class="b-field"><label for="xd">Description (optional)</label><textarea id="xd" class="form-control b-input" rows="2" data-f="ex" data-k="description">${esc(x.description)}</textarea></div>
      <div class="px-3"><button class="btn b-btn-primary w-100" data-act="exSave">Save</button>
      ${x.id ? `<button class="btn b-btn-danger-text w-100 mt-1" data-act="exRemove" data-a="${x.id}">Delete (archives if used)</button>` : ""}</div>`;
  }
  function account() {
    return `<div class="b-row"><span class="b-dim">Email</span><span>trent@example.com</span></div>
      <a href="#" class="b-row" data-act="pwChange"><span>Change password</span><span class="b-dim">›</span></a>
      <a href="#" class="b-row" data-act="logout"><span>Log out</span><span class="b-dim">›</span></a>
      <a href="#" class="b-row b-danger" data-act="acctDelete"><span>Delete account</span></a>
      <p class="b-note p-3">No email password recovery. The administrator can reset a forgotten password.</p>`;
  }

  /* ---------- panels: full-screen pages ---------- */
  function page(title, backLabel, body) {
    return `<header class="b-header"><div class="b-hrow"><a href="#" class="b-back" data-act="closeOverlay">‹ ${backLabel}</a></div>
      <div class="b-hrow"><span class="b-htitle text-truncate">${title}</span></div></header><main class="b-main b-main-panel">${body}</main>`;
  }
  function panel(o) {
    const backLabel = state.screen === "workout" ? "Back to workout" : state.screen === "session" ? "Back to workout" : "Back";
    if (o.type === "history") return page(esc(exById(o.exerciseId).name), backLabel, `<p class="b-note px-3 pt-2">Your workout stays open. Nothing is lost.</p>${exDetail(o.exerciseId, true)}`);
    if (o.type === "picker") {
      const used = o.target === "active" ? DB.active.items.map(i => i.exerciseId) : state.tplDraft.items.map(i => i.exerciseId);
      return page("Add exercise", "Cancel", `<div class="b-filters"><input id="pq" class="form-control b-input" placeholder="Search" data-f="picker" value="${esc(state.pickerQ)}"></div>
        ${pickerExercises().map(e => used.includes(e.id) ? `<div class="b-row b-dim"><span>${esc(e.name)}</span><span>added</span></div>`
          : `<a href="#" class="b-row" data-act="pick" data-a="${e.id}"><span>${esc(e.name)}</span><span class="b-dim">${e.equipment}</span></a>`).join("")}`);
    }
    if (o.type === "video") {
      const it = ctxSession(o).items[o.item], s = it.sets[o.set], e = exById(it.exerciseId);
      const input = `<input id="vf" type="file" accept=".mp4,.mov,video/mp4,video/quicktime" data-f="video" hidden>`;
      return page("Video", backLabel, `<div class="b-row"><div><div class="b-row-title">${esc(e.name)} — set ${o.set + 1}</div><div class="b-dim">${s.w ? fmtSet(s) : "not logged yet"}</div></div></div>
        ${o.error ? `<div class="b-err px-3 py-2">${esc(o.error)}</div>` : ""}
        ${s.video ? `${s.video.url ? `<video class="b-video" src="${s.video.url}" controls playsinline></video>`
            : `<div class="b-video b-video-ph">${ICON.play}<span>Sample video (no file in prototype)</span></div>`}
          <div class="b-row"><span>${esc(s.video.name)}</span><span class="b-dim">${(s.video.size / 1048576).toFixed(1)} MB</span></div>
          <div class="b-row gap-3"><label for="vf" class="b-link mb-0">Replace</label><a href="#" class="b-link b-danger" data-act="videoRemove">Remove</a></div>`
          : `<div class="b-row"><label for="vf" class="b-link mb-0">Choose video…</label><span class="b-dim">MP4/MOV ≤ 100 MB</span></div>`}
        ${input}<p class="b-note px-3">Private to your account.</p>`);
    }
    return "";
  }
  function confirm() {
    const o = state.overlay;
    if (!o || o.type !== "confirm") return "";
    return `<div class="b-scrim"></div><div class="b-actionsheet" role="alertdialog">
      <div class="b-as-title">${esc(o.title)}</div><div class="b-as-body">${esc(o.body)}</div>
      ${o.title === "Delete account?" ? `<div class="px-3 pb-2"><input id="cpw" class="form-control b-input" type="password" placeholder="Password"></div>` : ""}
      <button class="b-as-btn ${o.danger ? "b-danger" : ""}" data-act="confirmYes">${esc(o.label)}</button>
      <button class="b-as-btn b-dim" data-act="confirmNo">Cancel</button></div>`;
  }
  function toastEl() {
    return state.toast ? `<div class="b-toast ${state.toast.kind}">${esc(state.toast.msg)}</div>` : "";
  }
  return { render };
})();
