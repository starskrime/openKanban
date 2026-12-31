"use strict";
(function () {
  var KEY = "kanban-token-" + location.port;
  var token = "";
  try {
    var q = new URLSearchParams(location.search).get("token");
    if (q) { sessionStorage.setItem(KEY, q); history.replaceState(null, "", "/" + location.hash); }
    token = sessionStorage.getItem(KEY) || "";
  } catch (e) { token = q || ""; }

  var $ = function (id) { return document.getElementById(id); };
  var seq = 0, applied = 0, fails = 0, timer = null, inflight = false;
  var lessonsDlg = null, lessonsAt = 0, refreshLessons = function () {};
  var forbidden = false, offline = false, data = null, shownStr = null, shownPlace = null, latestStr = null;
  var project = "", toastTimer = null, forceNext = false, pendingReload = false, savedKey = null, fallback = "";

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function withCode(parent, parts) {
    parts.forEach(function (p, i) { parent.appendChild(i % 2 ? el("code", null, p) : document.createTextNode(p)); });
    return parent;
  }
  var SVG = "http://www.w3.org/2000/svg";
  var ICONS = {
    running: "M3 2l8 4-8 4z", pausing: "M3 2h2v8H3zM7 2h2v4H7z", paused: "M3 2h2.5v8H3zM6.5 2H9v8H6.5z",
    idle: "M6 3a3 3 0 100 6 3 3 0 000-6z",
    offline: "M6 1a5 5 0 100 10A5 5 0 006 1zm0 2a3 3 0 110 6 3 3 0 010-6z"
  };
  function icon(kind) {
    var s = document.createElementNS(SVG, "svg");
    s.setAttribute("viewBox", "0 0 12 12"); s.setAttribute("aria-hidden", "true");
    var p = document.createElementNS(SVG, "path");
    p.setAttribute("d", ICONS[kind] || ICONS.offline); s.appendChild(p);
    return s;
  }

  function homeToast() {
    var t = $("toast"), want = pane && pane.open ? pane : lessonsDlg && lessonsDlg.open ? lessonsDlg : document.body;
    if (t.parentNode !== want) want.appendChild(t);
  }
  function toast(msg, isError) {
    var t = $("toast");
    homeToast();
    t.textContent = msg;
    t.className = "toast" + (isError ? " toast--error" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.textContent = ""; }, Math.max(4000, msg.length * 60));  // long enough to read
  }

  function api(path, body) {
    var opt = { headers: { "X-Token": token }, cache: "no-store" };
    if (body) { opt.method = "POST"; opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
    return fetch(path, opt).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, body: j }; });
    });
  }

  // ---- flow metrics strip (read-only numbers; no scores, no judging colours)
  var FLOW_KEY = "kanban-flow-shown", flowHead = "";
  function span(sec) {
    if (sec == null) return "–";
    if (sec < 3600) return Math.round(sec / 60) + " min";
    if (sec < 172800) return (sec / 3600).toFixed(1) + " h";
    return (sec / 86400).toFixed(1) + " days";
  }
  function pct(x) { return x == null ? "–" : Math.round(x * 100) + "%"; }
  function flowItems(w, days) {
    var d = "in the last " + days + " days";
    return [
      ["Shipped", String(w.shipped.n), w.shipped.per_week + " per week", w.shipped, "Cards shipped " + d + ", and the weekly rate."],
      ["Median cycle", span(w.cycle.median), "In flight to Shipped", w.cycle, "Middle time from a card entering flight (Doing) to being Shipped, " + d + ". Half of the cards were faster."],
      ["Blocked share", pct(w.blocked.share), span(w.blocked.seconds) + " blocked", w.blocked, "Share of cycle time that cards sat in Blocked, " + d + "."],
      ["Fix-round rate", pct(w.fix_rounds.rate), "approximate", w.fix_rounds, "Share of shipped cards whose story lists a fix wave, " + d + ". An approximation read from the story text."]
    ];
  }
  function drawFlow(m) {
    var box = $("flow"), list = $("flow-list");
    list.textContent = "";
    var w = m.window;
    $("flow-title").textContent = "Last " + m.days + " days: " + [w.shipped.n + " shipped",
      w.cycle.median == null ? "" : "median cycle " + span(w.cycle.median),
      w.blocked.share == null ? "" : pct(w.blocked.share) + " of the time blocked",
      w.fix_rounds.rate == null ? "" : pct(w.fix_rounds.rate) + " needed fixes"].filter(Boolean).join(" \u00b7 ");
    flowItems(w, m.days).forEach(function (it) {
      var li = el("li", "flow__item");
      li.title = it[4];
      li.appendChild(el("span", "flow__label", it[0]));
      li.appendChild(el("strong", "flow__value", it[1]));
      li.appendChild(el("span", "flow__sub", it[2]));
      li.appendChild(el("span", "flow__n", "n=" + it[3].n + (it[3].few ? ", too few cards" : "")));
      li.appendChild(el("span", "sr-only", ". " + it[4] + " Sample size " + it[3].n + (it[3].few ? ", too few cards to trust." : ".")));
      list.appendChild(li);
    });
    $("flow-note").textContent = "From the git history of backlog.md. Not a score; Claude does not use it.";
    box.hidden = false;
  }
  function loadFlow() {
    if (forbidden || document.hidden) return;
    api("/api/metrics" + (flowHead ? "?head=" + encodeURIComponent(flowHead) : "")).then(function (r) {
      if (r.status === 200 && r.body.window) { flowHead = r.body.head || ""; drawFlow(r.body); }
    }).catch(function () {});
  }
  (function () {
    var box = $("flow");
    try { if (localStorage.getItem(FLOW_KEY) === "1") box.open = true; } catch (e) {}
    box.addEventListener("toggle", function () { try { localStorage.setItem(FLOW_KEY, box.open ? "1" : "0"); } catch (e) {} });
    loadFlow();
    setInterval(loadFlow, 60000);
  })();

  // ---- since you last looked: events the board logged (shipped, blocked, gate) after the time you dismissed them
  (function () {
    var SEEN = "kanban-digest-seen-" + location.port, box = $("digest"), list = $("digest-list"), now = 0;
    var LABEL = { shipped: "Shipped", blocked: "Blocked", gate: "Needs your approval" };
    function seen() { try { return parseFloat(localStorage.getItem(SEEN)) || 0; } catch (e) { return 0; } }
    function remember(t) { try { localStorage.setItem(SEEN, String(t)); } catch (e) {} }
    function poll() {
      if (forbidden || document.hidden) return;
      var since = seen();
      api("/api/digest?since=" + since).then(function (r) {
        if (r.status !== 200) return;
        now = r.body.now;
        if (!since) { remember(now); return; }
        list.textContent = "";
        (r.body.events || []).forEach(function (e) {
          var li = el("li");
          li.appendChild(el("strong", null, (LABEL[e.event] || e.event) + ": "));
          li.appendChild(document.createTextNode(e.title + (e.detail ? " \u2014 " + e.detail : "")));
          list.appendChild(li);
        });
        box.hidden = !list.children.length;
      }).catch(function () {});
    }
    $("digest-dismiss").addEventListener("click", function () { remember(now || Date.now() / 1000); box.hidden = true; list.textContent = ""; });
    poll();
    setInterval(poll, 10000);
  })();

  // ---- polling
  function schedule() {
    clearTimeout(timer);
    if (document.hidden || forbidden) return;
    timer = setTimeout(load, 2000);
  }
  function load() {
    if (inflight) return;
    inflight = true;
    var mine = ++seq;
    api("/api/board").then(function (r) {
      inflight = false;
      if (pendingReload) { pendingReload = false; return load(); }
      if (mine < seq) return schedule();
      if (r.status === 403) return showForbidden();
      if (r.status !== 200) throw new Error("status " + r.status);
      applied = mine; fails = 0; offline = false;
      $("alert").textContent = "";
      var str = JSON.stringify(r.body);
      latestStr = str; data = r.body; project = r.body.project || project;
      $("updated").textContent = "Updated " + new Date().toLocaleTimeString([], { hour12: false });
      var g = $("graph");
      g.hidden = !r.body.graph;
      if (r.body.graph) g.href = "/graph?token=" + encodeURIComponent(token);
      draw(false);
      paneSync();
      if (Date.now() - lessonsAt > 10000) refreshLessons();
      schedule();
    }).catch(function () {
      inflight = false;
      if (pendingReload) { pendingReload = false; return load(); }
      if (mine < seq) return schedule();
      fails++;
      if (fails >= 3) { offline = true; $("alert").textContent = "Board server stopped — run /kanban web again"; $("updated").textContent = "";
        if (!data) { $("loading").textContent = "Board server stopped — run /kanban web again"; setPill("offline", "Offline"); document.title = "● Offline — Kanban"; } }
      else $("alert").textContent = "Reconnecting…";
      draw(true);
      schedule();
    });
  }
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) clearTimeout(timer);
    else if (!forbidden) { clearTimeout(timer); load(); }
  });

  function showForbidden() {
    forbidden = true; clearTimeout(timer);
    $("loading").hidden = false; $("loading").textContent = "Open the link Claude printed when it ran /kanban web.";
    $("cols").hidden = true;
    $("actions").textContent = "";
    $("sentence").textContent = "";
    $("alert").textContent = ""; $("updated").textContent = "";
    setPill("offline", "Not connected");
    document.title = "● Not connected — Kanban";
  }

  // ---- drawing
  function setPill(kind, word) {
    var p = $("pill");
    p.className = "pill pill--" + kind;
    p.textContent = "";
    p.appendChild(icon(kind));
    p.appendChild(el("span", null, word));
  }
  function formOpen() { return !!document.querySelector("#main .inline-form, #confirm .confirm"); }
  function menuOpen() {
    return !!document.querySelector(".menu__list:popover-open");
  }
  function focusInActions() {
    var a = document.activeElement;
    return menuOpen() || !!(a && a.closest && a.closest(".card__actions") && a.closest("main"));
  }
  // Running with nothing in Doing and a card ready: the board waits for Start, so it shows Idle, not Running.
  function readyToStart() { return !!data && data.state === "running" && !flying().length && !!data.pickable && !data.working; }
  // Every in-flight card (each carries its column id in .col); the limit is how many may run at once.
  function flying() { return (data && data.cards) || []; }
  var COL_ID = { "Doing": "doing", "Ready for review": "review", "QA": "qa" };  // pane_data's card.column -> the board's column id
  function colId(c) { return COL_ID[c.column] || "doing"; }
  function limitN() { return (data && data.limit) || 1; }
  // Each card's title and column: what the card-actions focus hold must not freeze.
  function placeOf(d) { return JSON.stringify([d.backlog, d.cards, d.blocked].map(function (l) { return (l || []).map(function (c) { return c.title + "|" + (c.column || ""); }); })); }
  function draw(force) {
    if (!data || forbidden || dragging) return;
    var state = offline ? "offline" : readyToStart() ? "idle" : data.state;
    var str = latestStr + "|" + (offline ? "off" : "on");
    if (!force && str === shownStr) return;
    // focus left on a card's buttons (the Start just pressed) holds the cards, but not once a card changed column
    if (formOpen() || (focusInActions() && !forceNext && (menuOpen() || placeOf(data) === shownPlace))) {
      // header pill/title still follow state; cards wait until the form closes
      if (str === shownStr) return;
      headerOnly(state);
      return;
    }
    var key = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.key : null;
    key = key || savedKey; var fb = fallback;
    shownStr = str; shownPlace = placeOf(data); forceNext = false; fallback = "";
    renderAll(state);
    var again = key && document.querySelector('[data-key="' + (window.CSS && CSS.escape ? CSS.escape(key) : key) + '"]');
    if (again) savedKey = null; else if (key !== savedKey) savedKey = null;
    if (!again && fb) again = fb === "hdr" ? document.querySelector("#actions button") : $(fb);
    if (again) again.focus();
  }
  document.addEventListener("focusout", function () { setTimeout(function () { if (!formOpen() && !focusInActions()) draw(false); }, 0); });

  var WORD = { idle: "Idle", running: "Running", pausing: "Pausing", paused: "Paused", offline: "Offline" };
  function headerOnly(state) {
    setPill(state, WORD[state] || state);
    document.title = "● " + (WORD[state] || state) + " · " + project + " — Kanban";
    Array.prototype.forEach.call(document.querySelectorAll("#main .card__actions button"), function (x) { x.disabled = state === "offline"; });
    $("add-card").disabled = state === "offline";
  }
  function renderAll(state) {
    $("project").textContent = project || "Kanban";
    headerOnly(state);
    renderSentence();
    renderGoals();
    renderActions(state);
    renderNote();
    $("loading").hidden = true;
    $("cols").hidden = false;
    renderNeeds(); renderBacklog(); renderNow(); renderBlocked(); renderShipped();
    Array.prototype.forEach.call(document.querySelectorAll(".col"), function (c) {
      c.classList.toggle("col--empty", !c.querySelector(".tile") && c.dataset.col !== "backlog");  // Backlog keeps room for its Add form
    });
    applyFilter();
    headerOnly(state);
  }
  function renderSentence() {
    var d = data, s = $("sentence"), t = flying().map(function (c) { return c.title; }).join(", ");
    var m;
    if (readyToStart()) m = "Ready — press Start to begin the next card";
    else if (d.state === "running") m = t ? "Running — working on " + t : "Running — waiting for the next card";
    else if (d.state === "pausing") m = "Pausing — stops after " + (t || "the current card") + " ships or blocks";
    else m = "Paused — nothing new starts until Start";
    if (s.textContent !== m) s.textContent = m;
  }
  function renderGoals() {
    var g = $("goals"), parts = [];
    if (data.goal) parts.push("Product Goal: " + data.goal);
    if (data.run_goal) parts.push("Run goal: " + data.run_goal);
    g.textContent = parts.join(" · ");
    g.hidden = !parts.length;
  }
  function button(label, cls, key, fn) {
    var b = el("button", "btn " + cls, label);
    b.type = "button"; if (key) b.dataset.key = key;
    b.addEventListener("click", fn);
    return b;
  }
  function renderActions(state) {
    var box = $("actions"); box.textContent = "";
    var dis = state === "offline";
    var list;
    var room = flying().length < limitN() && data.pickable;
    if (data.state === "running" && flying().length && room) {
      // a free slot at N>1: Pause stays, Start fills the slot
      list = [pauseMenu(box, dis), button("Start", "btn--primary", "hdr|start", function () { act(box, "/api/start", {}); })];
    } else if (data.state === "running" && (flying().length || !data.pickable || data.working)) list = [pauseMenu(box, dis)];
    else {
      var canStart = !flying().length && data.pickable && data.state !== "pausing";
      var startBtn = button("Start", "btn--primary", "hdr|start", function () { act(box, canStart ? "/api/start" : "/api/resume", {}); });
      list = data.state === "pausing" ? [button("Pause now", "btn--danger", "hdr|pausenow", askPauseNow), startBtn] : [startBtn];
    }
    list.forEach(function (b) { if (b.tagName === "BUTTON") b.disabled = dis; box.appendChild(b); });
  }
  // A button that opens a list of choices (Pause in the header, More on a card). The browser's popover closes it on Escape or a click outside
  // and draws it above a scrolling column; arrows move between the choices.
  function menuButton(label, cls, key, dis, items) {
    var wrap = el("div", "menu"), menu = el("div", "menu__list"), trig = button(label, cls, key, function () {});
    trig.setAttribute("aria-haspopup", "menu"); trig.setAttribute("aria-expanded", "false"); trig.disabled = dis;
    menu.setAttribute("role", "menu"); menu.setAttribute("popover", "auto"); trig.popoverTargetElement = menu;
    items.forEach(function (i) {
      i.setAttribute("role", "menuitem"); i.tabIndex = -1; i.menuOpener = trig;
      i.addEventListener("click", function () { menu.hidePopover(); }, true);  // closed first, so a form the choice opens keeps the focus
      menu.appendChild(i);
    });
    menu.addEventListener("beforetoggle", function (e) {
      var r = trig.getBoundingClientRect();
      if (e.newState === "open") { menu.style.left = r.left + "px"; menu.style.top = r.bottom + 4 + "px"; }
    });
    menu.addEventListener("toggle", function (e) {
      var open = e.newState === "open", r = trig.getBoundingClientRect();
      trig.setAttribute("aria-expanded", open ? "true" : "false");
      if (!open) { setTimeout(function () { draw(false); }, 0); return; }
      menu.style.left = Math.max(8, Math.min(r.left, window.innerWidth - menu.offsetWidth - 8)) + "px";
      if (r.bottom + 4 + menu.offsetHeight > window.innerHeight) menu.style.top = Math.max(8, r.top - menu.offsetHeight - 4) + "px";
      items[0].focus();
    });
    wrap.addEventListener("keydown", function (e) {
      var k = e.key, at = items.indexOf(document.activeElement), n = items.length;
      var to = k === "ArrowDown" ? (at + 1) % n : k === "ArrowUp" ? (at + n - 1) % n : k === "Home" ? 0 : k === "End" ? n - 1 : -1;
      if (at >= 0 && to >= 0) { e.preventDefault(); items[to].focus(); }
      else if (at < 0 && k === "ArrowDown") { e.preventDefault(); menu.showPopover(); }
    });
    wrap.addEventListener("focusout", function (e) { if (e.relatedTarget && !wrap.contains(e.relatedTarget)) menu.hidePopover(); });
    wrap.appendChild(trig); wrap.appendChild(menu);
    return wrap;
  }
  function pauseMenu(box, dis) {
    return menuButton("Pause", "btn--secondary", "hdr|pause", dis, [
      button("Pause on next ticket", "btn--secondary", "hdr|pausenext", function () { act(box, "/api/pause", { now: false }); }),
      button("Pause now", "btn--danger", "hdr|pausenow", askPauseNow)]);
  }
  window.addEventListener("scroll", function () { var m = document.querySelector(".menu__list:popover-open"); if (m) m.hidePopover(); }, true);  // it is placed once, so it does not follow
  // One main button per card (none on a card Claude works on), the rest behind More.
  function cardButtons(row, c, all) {
    if (all[0]) row.appendChild(all[0]);
    if (all.length < 2) return;
    var more = menuButton("More", "btn--secondary", c.title + "|more", false, all.slice(1));
    more.firstChild.setAttribute("aria-label", "More actions for " + c.title);
    row.appendChild(more);
  }
  function refocus(b) { (b.menuOpener || b).focus(); }
  var START_MSG = "", startAt = 0, noteTimer = null;
  function renderNote() {
    clearTimeout(noteTimer);
    if (!startAt || (data && flying().length)) { startAt = 0; START_MSG = ""; $("start-note").textContent = ""; return; }
    var late = Date.now() - startAt >= 120000;
    $("start-note").textContent = late ? "Nothing started yet. Open Claude Code in this project and run /kanban start." : START_MSG;
    if (!late) noteTimer = setTimeout(renderNote, 120000 - (Date.now() - startAt) + 50);
  }
  function askPauseNow() {
    var c = $("confirm"); c.textContent = "";
    var box = el("div", "panel confirm"); box.setAttribute("role", "group"); box.setAttribute("aria-label", "Confirm pause now");
    box.appendChild(el("p", null, "Stop work now? Claude stops at its next step and saves the current card so Start can pick it up."));
    var row = el("div", "card__actions");
    var keep = button("Keep running", "btn--secondary", "", closeConfirm);
    row.appendChild(button("Pause now", "btn--danger", "", function () { closeConfirm(true); act(row, "/api/pause", { now: true }); }));
    row.appendChild(keep);
    box.appendChild(row);
    box.addEventListener("keydown", function (e) { if (e.key === "Escape") closeConfirm(); });
    c.appendChild(box);
    keep.focus();
  }
  function askStartAdded(title, slug) {
    var c = $("confirm"); c.textContent = "";
    var box = el("div", "panel confirm"); box.setAttribute("role", "group"); box.setAttribute("aria-label", "Start the new card");
    box.appendChild(el("p", null, "Start " + title + " now? Not now leaves it in Backlog."));
    var row = el("div", "card__actions");
    var later = button("Not now", "btn--secondary", "", closeConfirm);
    row.appendChild(button("Start", "btn--primary", "", function () { closeConfirm(true); act(row, "/api/start", { slug: slug }); }));
    row.appendChild(later);
    box.appendChild(row);
    box.addEventListener("keydown", function (e) { if (e.key === "Escape") closeConfirm(); });
    c.appendChild(box);
    later.focus();
  }
  function closeConfirm(skipFocus) {
    $("confirm").textContent = "";
    if (skipFocus !== true) { var b = ["hdr|pausenow", "hdr|pause", "hdr|start"].map(function (k) { return document.querySelector('[data-key="' + k + '"]'); }).filter(function (x) { return x && x.offsetParent; })[0]; if (b) b.focus(); }
    draw(false);
  }

  function chips(parent, c) {
    var m = el("div", "meta");
    if (c.phase && c.phase !== "?") m.appendChild(el("span", "chip", "Phase: " + c.phase + (c.next_step ? " \u00b7 next: " + c.next_step : "")));
    if (c.size && c.size !== "?") m.appendChild(el("span", "chip", "Size: " + c.size));
    if (c.asked) {
      var days = Math.floor((Date.now() - new Date(c.asked + "T00:00:00").getTime()) / 864e5);
      var txt = days <= 0 ? "asked today" : days === 1 ? "asked 1 day ago" : "asked " + days + " days ago";
      var ch = el("span", "chip", txt);
      var d = new Date(c.asked + "T00:00:00");
      ch.title = isNaN(d) ? c.asked : d.toLocaleDateString(undefined, { dateStyle: "full" });
      m.appendChild(ch);
    }
    if (c.hold) m.appendChild(el("span", "badge", typeof c.hold === "string" && c.hold && c.hold !== "Held" ? "Held: " + c.hold : "Held"));
    if (m.childNodes.length) parent.appendChild(m);
  }

  var INFLIGHT_COLS = ["doing", "review", "qa"];  // Claude moves cards into these; the user may take one out
  function inflightCol(c) { return INFLIGHT_COLS.indexOf(c) !== -1; }
  var query = "", searchTimer = null;
  function listOf(col) { return document.querySelector('.col[data-col="' + col + '"] .col__list'); }
  function tile(c, hay, from) {
    var li = el("li", "tile");
    li.dataset.title = c.title;
    li.dataset.slug = c.slug || "";
    li._hay = hay.filter(Boolean).join("\n").toLowerCase();
    var open = el("button", "tile__open", c.title);
    open.type = "button";
    open.dataset.key = "open|" + (c.slug || c.title);
    open.addEventListener("click", function () {
      document.dispatchEvent(new CustomEvent("card:open", { detail: { slug: c.slug } }));
    });
    var h = el("h3", "tile__title"); h.appendChild(open);
    if (from) {
      li.classList.add("tile--movable"); li.dataset.from = from;
      var g = el("button", "tile__drag"); g.type = "button"; g.tabIndex = -1; g.setAttribute("aria-hidden", "true");
      g.setAttribute("aria-label", "Move " + c.title); g.appendChild(gripIcon());
      var head = el("div", "tile__head"); head.appendChild(g); head.appendChild(h); li.appendChild(head);
    } else li.appendChild(h);
    return li;
  }
  function cardHay(c) { return [c.title, c.quote, c.prompt, c.phase, c.size]; }
  function emptyItem(list, text) {
    var li = el("li", "col__empty empty");
    if (Array.isArray(text)) withCode(li, text); else li.textContent = text;
    list.appendChild(li);
  }

  function renderNow() {
    INFLIGHT_COLS.forEach(function (col) {
      var list = listOf(col); list.textContent = "";
      var here = flying().filter(function (c) { return colId(c) === col; });
      if (here.length) here.forEach(function (c) { renderInflight(list, c, col); });
      else if (col === "doing") emptyItem(list, ["Idle. Run ", "/kanban start", " in Claude Code."]);
      else emptyItem(list, "Nothing here.");
    });
  }
  function count(n) { return n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1000 ? Math.round(n / 1000) + "k" : String(n); }
  function outMsg(title) { heldOpen = true; return "Took " + title + " out. It is on hold in Backlog and its branch is kept. To go on: Respond, Release to build, then To top or Start."; }
  function renderInflight(list, d, col) {
    var li = tile(d, cardHay(d), d.shipping ? null : col); li.classList.add("tile--doing");
    chips(li, d);
    var total = d.plan_total || d.done_total, done = d.plan_total ? d.plan_done : d.done_checked;  // the plan's tasks when it has them, else the card's own list
    if (total > 0) {
      var p = el("progress", "progress"); p.max = total; p.value = done;
      p.setAttribute("aria-label", "Progress");
      li.appendChild(p);
      li.appendChild(el("p", "status", done + " of " + total + (d.plan_total ? " tasks" : " steps") + " done"));
    }
    if (d.step) { var s = el("p"); s.appendChild(el("strong", null, "Step: ")); s.appendChild(document.createTextNode(d.step)); li.appendChild(s); }
    if (d.next_action) { var n = el("p"); n.appendChild(el("strong", null, "Next action: ")); n.appendChild(document.createTextNode(d.next_action)); li.appendChild(n); }
    var facts = [d.agent && "Agent: " + d.agent, d.tokens && count(d.tokens) + " tokens so far", d.last_activity != null && "active " + d.last_activity + " min ago"].filter(Boolean);
    if (facts.length || d.stuck) {
      var a = el("p", "status", facts.join(" · "));
      if (d.tokens) a.title = "Everything this card's agents read and wrote, cached reads included.";
      if (d.stuck) a.appendChild(el("span", "badge badge--warn", "Stuck: " + d.stuck));
      li.appendChild(a);
    }
    if (d.shipping) li.appendChild(el("p", "status", "Shipping now, so it cannot be moved until that is done."));
    else {
      var row = el("div", "card__actions");
      var out = button("To Backlog", "btn--secondary", d.title + "|out", function () { move(row, d.title, col, "backlog", outMsg(d.title)); });
      out.setAttribute("aria-label", "Take " + d.title + " out, to Backlog");
      var blk = button("Block…", "btn--secondary", d.title + "|block", function () { openBlock(li, blk, d.title); });
      blk.setAttribute("aria-label", "Block " + d.title);
      cardButtons(row, d, [null, out, blk]);
      li.appendChild(row);
    }
    list.appendChild(li);
  }

  // What moves a blocked card on: Approve its gate, answer its hold, or say the wait is over. `at` keeps the focus keys of the two places apart.
  function blockedMain(card, row, c, at) {
    var out = [];
    if (c.gate) {
      var ap = button("Approve " + c.gate, "btn--primary", c.title + "|approve" + at, function () {
        mark("backlog-h"); busy(row, true);
        api("/api/approve", { slug: c.slug, gate: c.gate }).then(function (r) { handle(r, row, "Approved " + c.gate + " on " + c.title); })
          .catch(function () { busy(row, false); toast("Could not reach the board server.", true); });
      });
      ap.setAttribute("aria-label", "Approve " + c.gate + " on " + c.title);
      out.push(ap);
    }
    if (c.hold) out.push(respondButton(card, row, c, at));
    var un = button(at ? "Done, carry on" : "Unblock", "btn--secondary", c.title + "|unblock" + at, function () {
      move(row, c.title, "blocked", "backlog", "Moved " + c.title + " to Backlog");
    });
    un.setAttribute("aria-label", (at ? "Done, carry on with " : "Unblock ") + c.title);
    if (!at || !out.length) out.push(un);
    return out;
  }
  // First on the page: every blocked card that waits on the user, with the one button that moves it on.
  function renderNeeds() {
    var list = $("needs-list"), mine = data.blocked.filter(function (c, i) { c.wait = data.blocked_waits[i] || ""; return /^(you|user)\b/i.test(c.wait); });
    list.textContent = "";
    mine.forEach(function (c) {
      var li = el("li", "needs__item"), row = el("div", "card__actions"), what = el("p", "needs__what");
      var open = el("button", "tile__open", c.title); open.type = "button"; open.dataset.key = "open|needs|" + c.slug;
      open.addEventListener("click", function () { document.dispatchEvent(new CustomEvent("card:open", { detail: { slug: c.slug, key: open.dataset.key } })); });
      what.appendChild(open); what.appendChild(document.createTextNode(": " + c.wait.replace(/^(you|user)\b:? */i, "")));
      blockedMain(li, row, c, "|needs").forEach(function (b) { row.appendChild(b); });
      li.appendChild(what); li.appendChild(row); list.appendChild(li);
    });
    $("needs-h").textContent = "Needs you (" + mine.length + ")";
    $("needs").hidden = !mine.length;
  }
  function renderBlocked() {
    var list = listOf("blocked"); list.textContent = "";
    if (!data.blocked.length) { emptyItem(list, "Nothing is waiting on you."); return; }
    data.blocked.forEach(function (c, i) {
      var card = tile(c, cardHay(c), "blocked");
      chips(card, c);
      var w = data.blocked_waits[i];
      if (w) card.appendChild(el("p", null, "Waits on " + w));
      var row = el("div", "card__actions");
      cardButtons(row, c, blockedMain(card, row, c, "").concat(editRemove(card, c, "blocked")));
      card.appendChild(row);
      list.appendChild(card);
    });
  }

  var heldOpen = false;
  function renderBacklog() {
    var list = listOf("backlog"); list.textContent = "";
    if (!data.backlog.length) { emptyItem(list, ["Backlog is empty. Add a card with ", "/kanban backlog add <task>", "."]); return; }
    var held = el("details", "held"), heldList = el("ol", "held__list"), ready = 0;
    data.backlog.forEach(function (c, i) {
      var card = tile(c, cardHay(c), c.hold ? null : "backlog");
      chips(card, c);
      var row = el("div", "card__actions"), all = [];
      // the rule: every card not on HOLD shows Start in every board state; the server says why when it can't start it now
      if (!c.hold) {
        var go = button("Start", "btn--secondary", c.title + "|start", function () { act(row, "/api/start", { slug: c.slug }); });
        go.setAttribute("aria-label", "Start only " + c.title); all.push(go);
      } else all.push(respondButton(card, row, c, ""));
      if (i > 0 && !c.hold) {
        var top = button("To top", "btn--secondary", c.title + "|top", function () {
          move(row, c.title, "backlog", "backlog-top", "Moved " + c.title + " to the top");
        });
        top.setAttribute("aria-label", "Move " + c.title + " to top"); all.push(top);
      }
      var blk = button("Block…", "btn--secondary", c.title + "|block", function () { openBlock(card, blk, c.title); });
      blk.setAttribute("aria-label", "Block " + c.title); all.push(blk);
      cardButtons(row, c, all.concat(editRemove(card, c, "backlog")));
      card.appendChild(row);
      if (c.hold) heldList.appendChild(card); else { list.appendChild(card); ready++; }
    });
    if (!ready) emptyItem(list, "No card is ready to start.");
    if (heldList.childNodes.length) {  // ideas on HOLD wait for the user's word: kept apart, so the list above is what can start
      var sum = el("summary", null, "Held ideas (" + heldList.childNodes.length + ")"), li = el("li");
      sum.dataset.key = "held";
      sum.addEventListener("click", function () { heldOpen = !held.open; });
      held.open = heldOpen; held.append(sum, heldList); li.appendChild(held); list.appendChild(li);
    }
  }

  function renderShipped() {
    var list = listOf("shipped"); list.textContent = "";
    var items = data.shipped || [];
    if (!items.length) { emptyItem(list, "Nothing shipped yet."); return; }
    items.forEach(function (s) {
      var li = tile({ title: s.title, slug: s.slug }, [s.title, s.clause, s.version]);
      li.classList.add("tile--shipped");
      var m = el("div", "meta");
      if (s.title.replace(/^v/, "") !== s.version) m.appendChild(el("span", "chip", "v" + s.version));
      if (s.date) m.appendChild(el("span", "chip", s.date));
      li.appendChild(m);
      if (s.clause) li.appendChild(el("p", "tile__clause", s.clause));
      list.appendChild(li);
    });
  }

  // ---- search
  function applyFilter() {
    var q = query.trim().toLowerCase(), all = 0, hit = 0, was = document.activeElement;
    Array.prototype.forEach.call(document.querySelectorAll(".col"), function (col) {
      var tiles = col.querySelectorAll(".tile"), shown = 0, held = col.querySelector(".held"), heldShown = 0, list = col.querySelector(".col__list");
      Array.prototype.forEach.call(tiles, function (t) {
        var ok = !q || t._hay.indexOf(q) !== -1;
        t.hidden = !ok; if (ok) { shown++; if (held && held.contains(t)) heldShown++; }
      });
      if (held) {
        held.parentNode.hidden = !heldShown; held.open = q ? true : heldOpen;  // a search looks inside the group too
        held.firstChild.textContent = "Held ideas (" + heldShown + ")";
      }
      all += tiles.length; hit += shown;
      var h = col.querySelector("h2");
      h.textContent = h.textContent.replace(/ \(\d+\)$/, "") + " (" + (shown - heldShown) + ")";
      var none = list.querySelector(".col__nomatch");
      if (tiles.length && !shown) {
        if (!none) { none = el("li", "col__empty empty col__nomatch", "No cards match."); list.appendChild(none); }
      } else if (none) none.remove();
    });
    $("search-status").textContent = hit + " of " + all + " cards";
    if (was && was.closest && was.closest(".tile[hidden]")) $("search").focus();
  }
  (function () {
    var inp = $("search");
    inp.addEventListener("input", function () {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(function () { query = inp.value; applyFilter(); }, 100);
    });
    inp.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && inp.value) { e.preventDefault(); clearTimeout(searchTimer); inp.value = ""; query = ""; applyFilter(); }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
      var t = e.target, tag = t && t.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (t && t.isContentEditable)) return;
      e.preventDefault(); inp.focus(); inp.select();
    });
  })();
  function respondButton(card, row, c, at) {
    var b = button("Respond", "btn--primary", c.title + "|respond" + at, function () { openRespond(card, row, b, c); });
    b.setAttribute("aria-label", "Respond to the hold on " + c.title);
    return b;
  }
  function openRespond(card, row, trigger, c) {
    var title = c.title;
    if (card.querySelector(".inline-form")) return;
    var f = el("form", "inline-form");
    var field = el("div", "field"), err = el("p", "form-error");
    var id = "reply-" + Math.random().toString(36).slice(2);
    var lab = el("label", null, "Your reply or proposal"); lab.htmlFor = id;
    var ta = el("textarea"); ta.id = id; ta.rows = 3; ta.maxLength = 1000;
    field.appendChild(lab); field.appendChild(ta);
    var save = el("button", "btn btn--secondary", "Save note"); save.type = "button";
    var rel = el("button", "btn btn--primary", "Release to build"); rel.type = "button";
    var no = el("button", "btn btn--secondary", "Cancel"); no.type = "button";
    f.appendChild(field); f.appendChild(err); f.appendChild(save); f.appendChild(rel); f.appendChild(no);
    function close() { f.remove(); refocus(trigger); draw(false); }
    function send(release) {
      var note = ta.value.trim();
      if (!note && !release) { err.textContent = "Write a note first, or release the card."; ta.focus(); return; }
      err.textContent = "";
      [save, rel, no].forEach(function (x) { x.disabled = true; });
      api("/api/hold", { slug: c.slug, title: title, note: note, release: release }).then(function (r) {
        if (r.status === 403) return showForbidden();
        if (r.status !== 200 || (r.body && r.body.error)) {
          [save, rel, no].forEach(function (x) { x.disabled = false; });
          err.textContent = errText(r); return;
        }
        f.remove(); toast(release ? "Released " + title + " to build" : "Saved your note on " + title); after();
      }).catch(function () { [save, rel, no].forEach(function (x) { x.disabled = false; }); err.textContent = "Could not reach the board server."; });
    }
    save.addEventListener("click", function () { send(false); });
    rel.addEventListener("click", function () { send(true); });
    no.addEventListener("click", close);
    f.addEventListener("submit", function (e) { e.preventDefault(); });
    f.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.stopPropagation(); close(); } });
    card.appendChild(f);
    ta.focus();
  }
  function editRemove(card, c, column) {
    var e = button("Edit", "btn--secondary", c.title + "|edit", function () { openEdit(card, e, c, column); });
    e.setAttribute("aria-label", "Edit " + c.title);
    var r = button("Remove", "btn--danger", c.title + "|remove", function () { openRemove(card, r, c, column); });
    r.setAttribute("aria-label", "Remove " + c.title);
    return [e, r];
  }
  function formBusy(f, on) { Array.prototype.forEach.call(f.querySelectorAll("button"), function (b) { b.disabled = on; }); f.setAttribute("aria-busy", on ? "true" : "false"); }
  function openEdit(card, trigger, c, column) {
    var open = card.querySelector(".inline-form");
    if (open) { var first = open.querySelector("input,textarea,button"); if (first) first.focus(); return; }
    var f = el("form", "inline-form edit-form"), err = el("p", "form-error"), uid = Math.random().toString(36).slice(2);
    err.setAttribute("role", "alert"); f.noValidate = true; f.setAttribute("role", "group"); f.setAttribute("aria-label", "Edit " + c.title);
    var tf = el("div", "field"), tl = el("label", null, "Title"); tl.htmlFor = "et-" + uid;
    var ti = el("input"); ti.id = "et-" + uid; ti.type = "text"; ti.maxLength = 120; ti.value = c.title; ti.autocomplete = "off";
    tf.appendChild(tl); tf.appendChild(ti);
    var pf = el("div", "field"), pl = el("label", null, "Prompt"); pl.htmlFor = "ep-" + uid;
    var pi = el("textarea"); pi.id = "ep-" + uid; pi.rows = 5; pi.maxLength = 1000; pi.value = c.prompt || "";
    pf.appendChild(pl); pf.appendChild(pi);
    var save = el("button", "btn btn--primary", "Save"); save.type = "submit";
    var no = el("button", "btn btn--secondary", "Cancel"); no.type = "button";
    f.appendChild(tf); f.appendChild(pf); f.appendChild(err); f.appendChild(save); f.appendChild(no);
    function close() { f.remove(); refocus(trigger); draw(false); }
    no.addEventListener("click", close);
    f.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); } });
    f.addEventListener("submit", function (e) {
      e.preventDefault(); err.textContent = "";
      var body = { slug: c.slug, was: c.title };
      if (ti.value !== c.title) body.title = ti.value;
      if (pi.value !== (c.prompt || "")) body.prompt = pi.value;
      if (!ti.value.trim()) { err.textContent = "The title cannot be empty."; ti.focus(); return; }
      if (body.title === undefined && body.prompt === undefined) { close(); return; }
      formBusy(f, true);
      api("/api/edit", body).then(function (r) {
        if (r.status === 403) return showForbidden();
        if (r.status !== 200 || (r.body && r.body.error)) { formBusy(f, false); err.textContent = errText(r); ti.focus(); return; }
        savedKey = (body.title !== undefined ? ti.value.trim() : c.title) + "|more"; fallback = (column || "backlog") + "-h";
        f.remove();
        var was = openSlug === c.slug;
        if (was && r.body.slug && r.body.slug !== c.slug) {
          openSlug = r.body.slug; openerKey = "open|" + openSlug;
          try { history.replaceState(null, "", location.pathname + location.search + "#card=" + encodeURIComponent(openSlug)); } catch (x) { /* ignore */ }
        }
        toast((r.body && r.body.message) || "Saved " + c.title); after();
        if (was) fetchCard(openSlug, true);
      }).catch(function () { formBusy(f, false); err.textContent = "Could not reach the board server."; });
    });
    card.appendChild(f);
    ti.focus();
  }
  function openAdd(trigger) {
    var open = document.querySelector("#main .add-form");
    if (open) { open.querySelector("textarea").focus(); return; }
    var other = document.querySelector("#main .inline-form");
    if (other) {
      var first = other.querySelector("input, textarea, select, button");
      if (first) first.focus();
      toast("Finish or cancel the open form first.");
      return;
    }
    var f = el("form", "inline-form edit-form add-form"), err = el("p", "form-error"), uid = Math.random().toString(36).slice(2);
    err.setAttribute("role", "alert"); f.noValidate = true; f.setAttribute("role", "group"); f.setAttribute("aria-label", "Add a card to Backlog");
    var wf = el("div", "field"), wl = el("label", null, "Your words"); wl.htmlFor = "aw-" + uid;
    var wi = el("textarea"); wi.id = "aw-" + uid; wi.rows = 5; wi.maxLength = 4000; wi.required = true;
    wf.appendChild(wl); wf.appendChild(wi);
    var tf = el("div", "field"), tl = el("label", null, "Title (optional)"); tl.htmlFor = "at-" + uid;
    var ti = el("input"); ti.id = "at-" + uid; ti.type = "text"; ti.maxLength = 120; ti.autocomplete = "off"; ti.placeholder = "Made from your words when empty";
    tf.appendChild(tl); tf.appendChild(ti);
    var save = el("button", "btn btn--primary", "Add"); save.type = "submit";
    var no = el("button", "btn btn--secondary", "Cancel"); no.type = "button";
    f.appendChild(wf); f.appendChild(tf); f.appendChild(err); f.appendChild(save); f.appendChild(no);
    function close() { f.remove(); refocus(trigger); draw(false); }
    no.addEventListener("click", close);
    f.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); } });
    wi.addEventListener("keydown", function (e) { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); f.requestSubmit(); } });
    f.addEventListener("submit", function (e) {
      e.preventDefault(); err.textContent = "";
      if (!wi.value.trim()) { err.textContent = "Write your words first."; wi.focus(); return; }
      formBusy(f, true);
      api("/api/add", { words: wi.value, title: ti.value }).then(function (r) {
        if (r.status === 403) return showForbidden();
        if (r.status !== 200 || (r.body && r.body.error)) { formBusy(f, false); err.textContent = errText(r); (r.status === 409 ? ti : wi).focus(); return; }
        f.remove(); refocus(trigger); toast("Added " + ((r.body && r.body.title) || "the card") + " to Backlog."); after();
        // a running board picks the card up by itself; ask only when nothing is in flight and the Lead is idle
        if (r.body && r.body.slug && data && !flying().length && !data.working) askStartAdded(r.body.title, r.body.slug);
      }).catch(function () { formBusy(f, false); err.textContent = "Could not reach the board server."; });
    });
    trigger.closest(".col").insertBefore(f, trigger.closest(".col").querySelector(".col__list"));
    wi.focus();
  }
  $("add-card").addEventListener("click", function () { openAdd(this); });
  function openRemove(card, trigger, c, column) {
    var open = card.querySelector(".inline-form");
    if (open) { var first = open.querySelector("input,textarea,button"); if (first) first.focus(); return; }
    var f = el("form", "inline-form pane__confirm"), err = el("p", "form-error");
    err.setAttribute("role", "alert"); f.setAttribute("role", "group"); f.setAttribute("aria-label", "Confirm remove");
    var msg = el("p", null, "Remove " + c.title + "? Git history keeps it.");
    var go = el("button", "btn btn--danger", "Remove"); go.type = "submit";
    var keep = el("button", "btn btn--secondary", "Keep"); keep.type = "button";
    f.appendChild(msg); f.appendChild(err); f.appendChild(go); f.appendChild(keep);
    function close() { f.remove(); refocus(trigger); draw(false); }
    keep.addEventListener("click", close);
    f.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); } });
    f.addEventListener("submit", function (e) {
      e.preventDefault(); err.textContent = ""; formBusy(f, true);
      api("/api/remove", { slug: c.slug, from: column, title: c.title }).then(function (r) {
        if (r.status === 403) return showForbidden();
        if (r.status !== 200 || (r.body && r.body.error)) { formBusy(f, false); err.textContent = errText(r); keep.focus(); return; }
        f.remove(); if (openSlug === c.slug) closeCard();
        mark(column + "-h"); toast("Removed " + c.title + "."); after();
      }).catch(function () { formBusy(f, false); err.textContent = "Could not reach the board server."; });
    });
    card.appendChild(f);
    keep.focus();
  }
  function openBlock(card, trigger, title) {
    if (card.querySelector(".inline-form")) return;
    var f = el("form", "inline-form"), err = el("p", "form-error"); err.setAttribute("role", "alert");
    var field = el("div", "field");
    var id = "reason-" + Math.random().toString(36).slice(2);
    var lab = el("label", null, "What does it wait for?"); lab.htmlFor = id;
    var inp = el("input"); inp.type = "text"; inp.id = id; inp.required = true; inp.maxLength = 200; inp.autocomplete = "off";
    field.appendChild(lab); field.appendChild(inp);
    var go = el("button", "btn btn--primary", "Block card"); go.type = "submit";
    var no = el("button", "btn btn--secondary", "Cancel"); no.type = "button";
    f.appendChild(field); f.appendChild(err); f.appendChild(go); f.appendChild(no);
    function close() { f.remove(); refocus(trigger); draw(false); }
    no.addEventListener("click", close);
    f.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.stopPropagation(); close(); } });
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      var reason = inp.value.trim();
      if (!reason) { inp.setCustomValidity("Say what the card waits for."); inp.reportValidity(); inp.setCustomValidity(""); return; }
      err.textContent = ""; formBusy(f, true);
      // its column now: Claude may have moved it on since the form opened
      api("/api/move", { title: title, from: (locate(card.dataset.slug) || {}).col || "", to: "blocked", reason: reason }).then(function (r) {
        if (r.status === 403) return showForbidden();
        if (r.status !== 200 || (r.body && r.body.error)) { formBusy(f, false); err.textContent = errText(r); inp.focus(); after(); return; }
        f.remove(); mark("blocked-h"); toast("Moved " + title + " to Blocked"); after();
      }).catch(function () { formBusy(f, false); err.textContent = "Could not reach the board server."; });
    });
    card.appendChild(f);
    inp.focus();
  }

  // ---- actions
  function busy(row, on) {
    row.querySelectorAll("button").forEach(function (b) { b.disabled = on; });
  }
  function after() { shownStr = null; forceNext = true; clearTimeout(timer); if (inflight) pendingReload = true; else load(); }
  function mark(fb) {
    var a = document.activeElement;
    savedKey = a && a.dataset && a.dataset.key || null; fallback = fb;
  }
  function fail(msg) { toast(msg, true); after(); }
  function errText(r) {
    var b = r.body || {}, m = b.error || b.message || "Something went wrong. Try again.";
    if (r.status === 409 && /uncommitted/.test(m)) m = DRAG_MSG.busy;
    return m;
  }
  function handle(r, row, okMsg) {
    if (r.status === 403) return showForbidden();
    var b = r.body || {};
    if (r.status !== 200 || b.error || b.ok === false) { fail(errText(r)); return; }
    toast(okMsg || b.message || "Done");
    after();
  }
  function act(row, path, body, okMsg) {
    mark("hdr"); busy(row, true);
    api(path, body).then(function (r) {
      handle(r, row, okMsg);
      if (path === "/api/start" && r.status === 200 && r.body && r.body.ok) { START_MSG = r.body.message || ""; startAt = Date.now(); renderNote(); }
    })
      .catch(function () { busy(row, false); toast("Could not reach the board server.", true); });
  }
  function move(row, title, from, to, msg) {
    mark("backlog-h"); busy(row, true);
    api("/api/move", { title: title, from: from, to: to }).then(function (r) { handle(r, row, msg); })
      .catch(function () { busy(row, false); toast("Could not reach the board server.", true); });
  }

  // ---- drag and drop (Pointer Events: mouse, touch, pen)
  var dragging = false, drag = null, suppressUntil = 0, dropLine = null;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  var DRAG_MSG = { busy: "Claude is writing to the board; try again in a moment.", doing: "Only Claude moves a card into Doing, Ready for review or QA. You can take one out, to Backlog or Blocked.", shipped: "Shipped is set when Claude ships a card." };

  function gripIcon() {
    var s = document.createElementNS(SVG, "svg");
    s.setAttribute("viewBox", "0 0 10 16"); s.setAttribute("aria-hidden", "true");
    [[2, 3], [8, 3], [2, 8], [8, 8], [2, 13], [8, 13]].forEach(function (p) {
      var c = document.createElementNS(SVG, "circle");
      c.setAttribute("cx", p[0]); c.setAttribute("cy", p[1]); c.setAttribute("r", "1.4"); s.appendChild(c);
    });
    return s;
  }
  function visibleTiles(list, skip) {
    return Array.prototype.filter.call(list.querySelectorAll(":scope > .tile"), function (t) { return !t.hidden && t !== skip; });
  }
  // where would a drop at (x, y) land? -> {col, ok, before, line:{y,left,width}, noop}
  function dropTarget(x, y) {
    var under = document.elementFromPoint(x, y), col = under && under.closest ? under.closest(".col") : null;
    var out = { col: col ? col.dataset.col : null, ok: false };
    if (!col) return out;
    var from = drag.from;
    if (inflightCol(out.col) || out.col === "shipped") return out;
    if (out.col === "blocked") { out.ok = from !== "blocked"; return out; }
    out.ok = true;
    if (inflightCol(from)) return out;  // it goes on hold, below the list: no place to choose
    var list = col.querySelector(".col__list"), tiles = visibleTiles(list, drag.tile), before = null;
    for (var i = 0; i < tiles.length; i++) {
      var r = tiles[i].getBoundingClientRect();
      if (y < r.top + r.height / 2) { before = tiles[i]; break; }
    }
    out.before = before;
    var lr = list.getBoundingClientRect(), ly;
    if (before) ly = before.getBoundingClientRect().top - 4;
    else if (tiles.length) ly = tiles[tiles.length - 1].getBoundingClientRect().bottom + 4;
    else ly = lr.top + 2;
    out.line = { y: ly, left: lr.left, width: lr.width };
    if (from === "backlog") {
      var ns = drag.tile.nextElementSibling;
      while (ns && (ns.hidden || !ns.classList.contains("tile"))) ns = ns.nextElementSibling;
      if ((before || null) === (ns || null) ) out.noop = true;
    }
    return out;
  }
  function showTarget(t) {
    Array.prototype.forEach.call(document.querySelectorAll(".col"), function (c) {
      c.classList.toggle("col--over", !!t.ok && c.dataset.col === t.col && !t.noop);
    });
    document.body.classList.toggle("dnd-no", !!t.col && !t.ok && (inflightCol(t.col) || t.col === "shipped"));
    if (!dropLine) { dropLine = el("div", "dropline"); dropLine.setAttribute("aria-hidden", "true"); document.body.appendChild(dropLine); }
    if (t.line && t.ok && !t.noop) {
      dropLine.style.display = "block";
      dropLine.style.top = Math.round(t.line.y - 1) + "px"; dropLine.style.left = Math.round(t.line.left) + "px"; dropLine.style.width = Math.round(t.line.width) + "px";
    } else dropLine.style.display = "none";
  }
  function startDrag(e) {
    var d = drag, r = d.tile.getBoundingClientRect();
    d.active = true; dragging = true;
    d.dx = d.x0 - r.left; d.dy = d.y0 - r.top; d.rect = r;
    var g = d.tile.cloneNode(true);
    Array.prototype.forEach.call(g.querySelectorAll("[data-key],[id]"), function (n) { n.removeAttribute("data-key"); n.removeAttribute("id"); });
    g.classList.add("tile--ghost"); g.setAttribute("aria-hidden", "true"); g.setAttribute("inert", "");
    g.style.width = r.width + "px"; g.style.left = "0"; g.style.top = "0";
    document.body.appendChild(g); d.ghost = g;
    d.tile.classList.add("tile--dragging");
    document.body.classList.add("dnd");
    Array.prototype.forEach.call(document.querySelectorAll(".col"), function (c) {
      var k = c.dataset.col;
      c.classList.toggle("col--fixed", inflightCol(k) || k === "shipped");
      c.classList.toggle("col--allowed", (k === "backlog") || (k === "blocked" && d.from !== "blocked"));
    });
    try { d.tile.setPointerCapture(d.id); } catch (err) { /* ignore */ }
    var sel = window.getSelection && window.getSelection(); if (sel) sel.removeAllRanges();
    d.raf = requestAnimationFrame(autoScroll);
  }
  function place(x, y) {
    var d = drag;
    d.ghost.style.transform = "translate(" + Math.round(x - d.dx) + "px," + Math.round(y - d.dy) + "px)" + (reduceMotion.matches ? "" : " rotate(1.5deg)");
    d.target = dropTarget(x, y);
    showTarget(d.target);
  }
  function autoScroll() {
    var d = drag;
    if (!d || !d.active) return;
    var EDGE = 64, MAX = 18, did = false, under = document.elementFromPoint(d.x, d.y);
    var sc = under && under.closest ? under.closest(".col") : null;
    function speed(pos, lo, hi) {
      if (pos < lo + EDGE) return -Math.ceil(MAX * Math.min(1, (lo + EDGE - pos) / EDGE));
      if (pos > hi - EDGE) return Math.ceil(MAX * Math.min(1, (pos - (hi - EDGE)) / EDGE));
      return 0;
    }
    if (sc && sc.scrollHeight > sc.clientHeight + 1 && getComputedStyle(sc).overflowY !== "visible") {
      var cr = sc.getBoundingClientRect(), v = speed(d.y, cr.top, cr.bottom), before = sc.scrollTop;
      if (v) { sc.scrollTop += v; did = sc.scrollTop !== before; }
    }
    if (!did) {
      var w = speed(d.y, 0, window.innerHeight), py = window.pageYOffset;
      if (w) { window.scrollBy(0, w); did = window.pageYOffset !== py; }
    }
    if (did) place(d.x, d.y);
    d.raf = requestAnimationFrame(autoScroll);
  }
  function endDrag(snap) {
    var d = drag; if (!d) return;
    window.removeEventListener("pointermove", onDragMove, true);
    window.removeEventListener("pointerup", onDragUp, true);
    window.removeEventListener("pointercancel", onDragCancel, true);
    window.removeEventListener("blur", onDragCancel);
    d.tile.removeEventListener("lostpointercapture", onDragCancel);
    document.removeEventListener("keydown", onDragKey, true);
    document.removeEventListener("selectstart", noSelect, true);
    drag = null;
    if (!d.active) return;
    suppressUntil = Date.now() + 80;
    cancelAnimationFrame(d.raf);
    try { d.tile.releasePointerCapture(d.id); } catch (err) { /* ignore */ }
    document.body.classList.remove("dnd", "dnd-no");
    Array.prototype.forEach.call(document.querySelectorAll(".col"), function (c) { c.classList.remove("col--over", "col--allowed", "col--fixed"); });
    if (dropLine) dropLine.style.display = "none";
    d.tile.classList.remove("tile--dragging");
    if (snap) Array.prototype.forEach.call(d.tile.querySelectorAll("button:disabled"), function (b) { b.disabled = false; });
    var g = d.ghost;
    if (snap && !reduceMotion.matches) {
      var r = d.tile.getBoundingClientRect();
      g.style.transition = "transform .16s ease-out, opacity .16s";
      g.style.transform = "translate(" + Math.round(r.left) + "px," + Math.round(r.top) + "px)"; g.style.opacity = "0.4";
      setTimeout(function () { g.remove(); }, 180);
    } else g.remove();
    dragging = false;
    draw(false);
  }
  function noSelect(e) { e.preventDefault(); }
  function onDragMove(e) {
    var d = drag;
    if (!d || e.pointerId !== d.id || d.cancelled) return;
    if (e.pointerType === "mouse" && e.buttons === 0) { endDrag(d.active); return; }
    d.x = e.clientX; d.y = e.clientY;
    try {
      if (!d.active) {
        if (Math.abs(e.clientX - d.x0) + Math.abs(e.clientY - d.y0) < 6) return;
        startDrag(e);
      }
      e.preventDefault();
      place(e.clientX, e.clientY);
    } catch (err) { d.cancelled = true; endDrag(true); }
  }
  function onDragUp(e) {
    var d = drag;
    if (!d || e.pointerId !== d.id) return;
    if (!d.active) { endDrag(false); return; }
    if (d.cancelled) { endDrag(false); return; }
    var t = dropTarget(e.clientX, e.clientY);
    endDrag(!(t.ok && !t.noop));
    dropOn(d, t);
  }
  function onDragCancel(e) {
    if (!drag || (e.pointerId != null && e.pointerId !== drag.id)) return;
    if (e.type === "lostpointercapture" && e.target !== drag.tile) return;  // touch: the handle hands its capture to the tile, and that event bubbles
    if (drag.active) { drag.cancelled = true; endDrag(true); } else endDrag(false);
  }
  function onDragKey(e) {
    if (e.key !== "Escape" || !drag || !drag.active) return;
    e.preventDefault(); e.stopPropagation();
    drag.cancelled = true; endDrag(true);
  }
  function dropOn(d, t) {
    var title = d.title;
    if (t.col === d.from && inflightCol(t.col)) return;
    if (inflightCol(t.col) || t.col === "shipped") { toast(t.col === "shipped" ? DRAG_MSG.shipped : DRAG_MSG.doing); return; }
    if (!t.ok || t.noop || !t.col) return;
    if (t.col === "blocked") {
      var live = Array.prototype.filter.call(document.querySelectorAll(".tile"), function (n) { return n.dataset.title === title; })[0];
      if (!live) { toast("That card changed; try again."); return; }
      d.tile = live;
      var blk = d.tile.querySelector('[data-key="' + (window.CSS && CSS.escape ? CSS.escape(title + "|block") : title + "|block") + '"]');
      if (blk) { d.tile.scrollIntoView({ block: "nearest" }); openBlock(d.tile, blk, title); }
      else toast("That card can't be blocked right now.");
      return;
    }
    var now = inflightCol(d.from) && locate(d.tile.dataset.slug), from = now && inflightCol(now.col) ? now.col : d.from;  // Claude may have moved it on during the drag
    var body = { title: title, from: from, to: "backlog" }, where = "to the bottom of Backlog";
    if (t.before) { body.before = t.before.dataset.title; where = "before " + body.before; }
    d.tile.classList.add("tile--pending");
    Array.prototype.forEach.call(d.tile.querySelectorAll("button"), function (b) { b.disabled = true; });
    mark("backlog-h");
    api("/api/move", body).then(function (r) {
      if (r.status === 403) return showForbidden();
      var b = r.body || {};
      if (r.status !== 200 || b.error || b.ok === false) {
        fail(errText(r)); return;
      }
      toast(inflightCol(d.from) ? outMsg(title) : "Moved " + title + " " + where);
      after();
    }).catch(function () { fail("Could not reach the board server."); });
  }
  function onDown(e) {
    if (drag && !drag.active) endDrag(false);
    if (drag || e.button > 0 || !e.isPrimary) return;
    var tile = e.target.closest && e.target.closest(".tile--movable");
    if (!tile) return;
    var handle = e.target.closest(".tile__drag");
    if (tile.querySelector(".inline-form")) return;
    if (!handle) {
      if (e.pointerType !== "mouse" || inflightCol(tile.dataset.from)) return;  // a card in flight moves by its handle only: its text can be selected, and a slip stops no agent
      if (e.target.closest(".inline-form, .card__actions, input, textarea, select, a")) return;
    }
    drag = { id: e.pointerId, tile: tile, title: tile.dataset.title, from: tile.dataset.from, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, active: false };
    window.addEventListener("pointermove", onDragMove, true);
    window.addEventListener("pointerup", onDragUp, true);
    window.addEventListener("pointercancel", onDragCancel, true);
    window.addEventListener("blur", onDragCancel);
    tile.addEventListener("lostpointercapture", onDragCancel);
    document.addEventListener("keydown", onDragKey, true);
    document.addEventListener("selectstart", noSelect, true);
  }
  document.addEventListener("pointerdown", onDown);
  document.addEventListener("click", function (e) {
    if (Date.now() < suppressUntil) { e.preventDefault(); e.stopPropagation(); }
  }, true);
  document.addEventListener("contextmenu", function (e) { if (drag && drag.active) e.preventDefault(); });

  // ---- details panel
  var pane = $("panel"), paneBody = $("panel-body"), paneTitle = $("panel-title"), paneMeta = $("panel-meta");
  var openSlug = "", openSig = null, retryKeep = false, pushed = false, paneSeq = 0, openerKey = "";
  var COLNAME = { backlog: "Backlog", doing: "Doing", review: "Ready for review", qa: "QA", blocked: "Blocked", shipped: "Shipped" };

  // tiny markdown: paragraphs, - lists (nested by indent), fenced code, # headings, `code`, **bold**; textContent only
  function inline(parent, text) {
    text.split(/(`[^`]+`|\*\*[^*]+\*\*)/).forEach(function (p) {
      if (!p) return;
      if (p.length > 2 && p.charAt(0) === "`" && p.slice(-1) === "`") parent.appendChild(el("code", null, p.slice(1, -1)));
      else if (p.length > 4 && p.slice(0, 2) === "**" && p.slice(-2) === "**") parent.appendChild(el("strong", null, p.slice(2, -2)));
      else parent.appendChild(document.createTextNode(p));
    });
  }
  function pre(lines) { return el("pre", null, lines.join("\n")); }
  function markdown(text) {
    var box = el("div", "md"), lines = String(text || "").replace(/\r/g, "").split("\n");
    var para = [], stack = [], code = null, lastLi = null;
    function flush() {
      if (!para.length) return;
      var p = el("p");
      para.forEach(function (t, i) { if (i) p.appendChild(document.createElement("br")); inline(p, t); });
      box.appendChild(p); para = [];
    }
    function endList() { stack = []; lastLi = null; }
    lines.forEach(function (raw) {
      if (code) {
        if (/^\s*```/.test(raw)) { box.appendChild(pre(code)); code = null; } else code.push(raw);
        return;
      }
      if (/^\s*```/.test(raw)) { flush(); endList(); code = []; return; }
      var li = /^(\s*)([-*]|\d+\.) +(.*)$/.exec(raw), h = /^(#{1,6}) +(.*)$/.exec(raw);
      if (!raw.trim()) { flush(); endList(); return; }
      if (li) {
        flush();
        var ind = li[1].replace(/\t/g, "    ").length;
        while (stack.length && stack[stack.length - 1].ind > ind) stack.pop();
        var isOl = /\d/.test(li[2]), sib = null;
        if (stack.length && stack[stack.length - 1].ind === ind && stack[stack.length - 1].ol !== isOl) { sib = stack.pop(); }
        if (!stack.length || stack[stack.length - 1].ind < ind) {
          var ul = el(isOl ? "ol" : "ul");
          var host = sib ? sib.host : (stack.length && lastLi ? lastLi : null);
          if (host) host.appendChild(ul); else box.appendChild(ul);
          stack.push({ ind: ind, ul: ul, ol: isOl, host: host });
        }
        lastLi = el("li"); inline(lastLi, li[3]);
        stack[stack.length - 1].ul.appendChild(lastLi);
      } else if (h) {
        flush(); endList();
        var hh = el("h" + Math.min(6, h[1].length + 3)); inline(hh, h[2]); box.appendChild(hh);
      } else if (lastLi && /^\s+\S/.test(raw)) {
        lastLi.appendChild(document.createTextNode(" " + raw.trim()));
      } else { endList(); para.push(raw.trim()); }
    });
    if (code) box.appendChild(pre(code));
    flush();
    return box;
  }

  function locate(slug) {
    if (!data) return null;
    var hit = null;
    function scan(col, list) { (list || []).forEach(function (c) { if (c && c.slug === slug && !hit) hit = { col: col, card: c }; }); }
    flying().forEach(function (c) { scan(colId(c), [c]); }); scan("blocked", data.blocked); scan("backlog", data.backlog); scan("shipped", data.shipped);
    return hit;
  }
  function sigFor(slug) {
    if (!data) return null;
    var h = locate(slug);
    return h ? [h.col, h.card.phase || "", h.card.plan_done || 0, h.card.done_checked || 0, h.card.done_total || 0, h.card.step || "", h.card.next_action || "", h.card.stuck || ""].join("|") : "gone";
  }

  function when(s) {
    var d = new Date(s);
    return isNaN(d) ? s : d.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
  }
  function section(frag, title, node) {
    var s = el("section", "pane__sec"); s.appendChild(el("h3", null, title)); s.appendChild(node); frag.appendChild(s);
  }
  // Done lines "- [x] item" / "- [ ] item" as read-only checkboxes, with "x of y done" above; DOM nodes and textContent only
  function doneSection(frag, text) {
    if (!text || !text.trim() || text.trim().toLowerCase() === "none") return;
    var boxes = text.split("\n").filter(function (l) { return /^\s*- \[[ xX]\]/.test(l); });
    if (!boxes.length) return mdSection(frag, "Done", text);
    var ticked = 0, wrap = el("div"), ul = null, plain = [];
    function flush() { if (plain.length) { wrap.appendChild(markdown(plain.join("\n"))); plain = []; } }
    text.split("\n").forEach(function (line) {
      var m = /^(\s*)- \[([ xX])\]\s*(.*)$/.exec(line);
      if (!m) { if (ul) ul = null; plain.push(line); return; }
      flush();
      if (!ul) { ul = el("ul", "checklist"); wrap.appendChild(ul); }
      var li = el("li"), cb = el("input"), on = m[2] !== " ";
      cb.type = "checkbox"; cb.checked = on; cb.disabled = true; cb.setAttribute("aria-label", m[3]);
      if (on) ticked++;
      li.style.marginLeft = Math.min(Math.floor(m[1].length / 2), 4) + "rem";
      li.appendChild(cb); li.appendChild(document.createTextNode(" ")); li.appendChild(el("span", null, m[3])); ul.appendChild(li);
    });
    flush();
    wrap.insertBefore(el("p", "status", ticked + " of " + boxes.length + " done"), wrap.firstChild);
    section(frag, "Done", wrap);
  }
  function mdSection(frag, title, text) { if (text && text.trim() && text.trim().toLowerCase() !== "none") section(frag, title, markdown(text)); }

  function stepsBlock(d) {
    var exp = (d.fields && d.fields.steps_expected) || [], text = (d.sections && d.sections.steps) || "", logged = [];
    text.split("\n").forEach(function (line) {
      var m = /^- (\d+) (\S+) \u2014 (.*?)(?: \u2014 (.*))?$/.exec(line.trim());
      if (m) logged.push({ name: m[2], when: m[3], note: m[4] || "", used: false });
    });
    if (!logged.length) return el("p", "status", "Steps not recorded for this card");
    var ul = el("ul", "pane__steps"), next = false;
    function row(name, e) {
      var state = !e ? (next ? "pending" : "next") : e.when === "SKIPPED" ? "skipped" : e.when === "ADOPTED" ? "adopted" : "done";
      if (state === "next") next = true;
      var li = el("li", "step step--" + state);
      li.appendChild(el("span", "step__mark", state === "done" ? "[x]" : state === "skipped" ? "[-]" : state === "adopted" ? "[a]" : "[ ]"));
      li.appendChild(el("strong", "step__name", " " + name));
      var label = state === "next" ? "next" : state === "adopted" ? "adopted" : state === "skipped" ? "skipped" : e ? e.when : "";
      if (label) li.appendChild(el("span", "status", " " + label));
      if (e && e.note) li.appendChild(el("span", "step__note", ": " + e.note));
      ul.appendChild(li);
    }
    exp.forEach(function (name) {
      var e = null;
      for (var i = 0; i < logged.length; i++) if (!logged[i].used && logged[i].name === name) { e = logged[i]; e.used = true; break; }
      row(name, e);
    });
    logged.forEach(function (e) { if (!e.used) row(e.name, e); });
    return ul;
  }

  function cardActions(d) {
    if (inflightCol(d.column)) { var b1 = el("div", "pane__actions"); b1.appendChild(el("p", "status", "Claude is working on this card.")); return b1; }
    if (d.column === "shipped") { var b2 = el("div", "pane__actions"); b2.appendChild(el("p", "status", "Shipped cards are history.")); return b2; }
    return null;
  }

  // "Done when": the Accept items as a list; a Backlog card gets an Edit control (one item per line, up to 3). DOM and textContent only.
  // A typed draft survives the live refresh (acceptDraft); focus returns to the Edit button after Cancel or Save.
  var acceptDraft = null, acceptRefocus = false;
  function acceptProblem(list) {
    if (list.length > 3) return "There are " + list.length + " statements; the most is 3. Remove " + (list.length - 3) + ".";
    for (var i = 0; i < list.length; i++) {
      var n = i + 1;
      if (list[i].length > 200) return "Statement " + n + " is " + list[i].length + " characters; the most is 200.";
      if (list[i].indexOf('"') >= 0) return "Statement " + n + " has a double quote; remove it.";
      if (list[i].indexOf(";") >= 0) return "Statement " + n + " has a semicolon; remove it or split it into two lines.";
    }
    return "";
  }
  function acceptSection(frag, d) {
    var items = d.accept || [], editable = d.column === "backlog", sec = el("section", "pane__sec accept"), slug = openSlug;
    if (!items.length && !editable) return;
    if (acceptDraft && acceptDraft.slug !== slug) acceptDraft = null;
    sec.appendChild(el("h3", null, "Done when"));
    var box = el("div");
    function show() {
      acceptDraft = null; box.textContent = "";
      if (items.length) { var ul = el("ul"); items.forEach(function (t) { ul.appendChild(el("li", null, t)); }); box.appendChild(ul); }
      else box.appendChild(el("p", "status", "Nothing written yet."));
      if (d.accept_invalid) box.appendChild(el("p", "form-error", "These statements break the rules (at most 3, no double quotes, 200 characters each). Edit them to fix."));
      if (editable) {
        var eb = button("Edit", "btn--secondary btn--sm", d.title + "|accept", function () { edit(items.join("\n")); });
        box.appendChild(eb);
        if (acceptRefocus) { acceptRefocus = false; Promise.resolve().then(function () { if (eb.isConnected) eb.focus(); }); }
      }
    }
    function edit(text) {
      box.textContent = "";
      var f = el("form", "inline-form"), err = el("p", "form-error"), uid = Math.random().toString(36).slice(2);
      err.setAttribute("role", "alert"); f.noValidate = true;
      var lab = el("label", null, "One checkable statement per line (up to 3)"); lab.htmlFor = "ac-" + uid;
      var ta = el("textarea"); ta.id = "ac-" + uid; ta.rows = 4; ta.value = text;
      var save = el("button", "btn btn--primary", "Save"); save.type = "submit";
      var no = el("button", "btn btn--secondary", "Cancel"); no.type = "button";
      if (d.accept_invalid) err.textContent = "These statements break the rules: fix them, then Save. Nothing is dropped for you.";
      f.appendChild(lab); f.appendChild(ta); f.appendChild(err); f.appendChild(save); f.appendChild(no);
      function cancel() { acceptRefocus = true; show(); }
      ta.addEventListener("input", function () { acceptDraft = { slug: slug, text: ta.value }; });
      no.addEventListener("click", cancel);
      f.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); cancel(); } });
      f.addEventListener("submit", function (e) {
        e.preventDefault(); err.textContent = "";
        var list = ta.value.split("\n").map(function (x) { return x.trim(); }).filter(Boolean), why = acceptProblem(list);
        if (why) { err.textContent = why; ta.focus(); return; }
        formBusy(f, true);
        api("/api/edit", { slug: slug, was: d.title, accept: list }).then(function (r) {
          if (r.status === 403) return showForbidden();
          if (r.status !== 200 || (r.body && r.body.error)) { formBusy(f, false); err.textContent = errText(r); ta.focus(); return; }
          acceptDraft = null; acceptRefocus = true; toast("Saved " + d.title); after();
          if (slug === openSlug) fetchCard(slug, true);
        }).catch(function () { formBusy(f, false); err.textContent = "Could not reach the board server."; });
      });
      box.appendChild(f);
      if (!acceptDraft) ta.focus();
    }
    show();
    if (editable && acceptDraft && acceptDraft.slug === slug) { var keep = acceptDraft.text; edit(keep); acceptDraft = { slug: slug, text: keep }; }
    sec.appendChild(box); frag.appendChild(sec);
  }

  function followUp(d) {
    var sec = el("section", "pane__sec followup"), uid = Math.random().toString(36).slice(2), slug = openSlug;
    sec.appendChild(el("h3", null, "Follow up"));
    if (d.followups && d.followups.length) {
      var fl = el("ul", "followup__list");
      d.followups.forEach(function (x) { fl.appendChild(el("li", null, x.title + " (" + (COLNAME[x.column] || x.column) + ")")); });
      var fh = el("h4", null, "Follow-ups"); fh.id = "fl-" + uid;
      fl.setAttribute("aria-labelledby", fh.id); sec.appendChild(fh); sec.appendChild(fl);
    }
    var f = el("form", "followup__form"), err = el("p", "form-error");
    err.setAttribute("role", "alert"); f.noValidate = true;
    var fs = el("fieldset", "followup__kind"), lg = el("legend", null, "What is it?");
    fs.appendChild(lg);
    [["feature", "Feature"], ["bug", "Bug"]].forEach(function (k) {
      var lab = el("label", "followup__opt"), r = el("input"); r.type = "radio"; r.name = "kind-" + uid; r.value = k[0]; r.checked = k[0] === "feature";
      lab.appendChild(r); lab.appendChild(el("span", null, k[1])); fs.appendChild(lab);
    });
    var wf = el("div", "field"), wl = el("label", null, "What should change?"); wl.htmlFor = "fw-" + uid;
    var wi = el("textarea"); wi.id = "fw-" + uid; wi.rows = 4; wi.maxLength = 4000; wi.required = true;
    wf.appendChild(wl); wf.appendChild(wi);
    var go = el("button", "btn btn--primary", "Add follow-up"); go.type = "submit";
    var no = el("button", "btn btn--secondary", "Cancel"); no.type = "button";
    var row = el("div", "card__actions"); row.appendChild(go); row.appendChild(no);
    f.appendChild(fs); f.appendChild(wf); f.appendChild(err); f.appendChild(row);
    no.addEventListener("click", function () { wi.value = ""; err.textContent = ""; });
    wi.addEventListener("keydown", function (e) { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); f.requestSubmit(); } });
    f.addEventListener("submit", function (e) {
      e.preventDefault(); err.textContent = "";
      if (!wi.value.trim()) { err.textContent = "Write what should change first."; wi.focus(); return; }
      var kind = f.querySelector("input[type=radio]:checked");
      formBusy(f, true);
      api("/api/followup", { slug: slug, kind: kind ? kind.value : "feature", words: wi.value }).then(function (r) {
        if (r.status === 403) return showForbidden();
        if (r.status !== 200 || (r.body && r.body.error)) { formBusy(f, false); err.textContent = errText(r); wi.focus(); return; }
        wi.value = ""; toast("Follow-up added to Backlog"); after();
        if (slug === openSlug && pane.open) fetchCard(slug, true);
      }).catch(function () { formBusy(f, false); err.textContent = "Could not reach the board server."; });
    });
    sec.appendChild(f);
    return sec;
  }

  function renderCard(d, keep) {
    var top = paneBody.scrollTop, story = el("div", "dm__story"), facts = el("div", "dm__facts"), dec = el("div"), evi = el("div"), tim = el("div"), x = d.fields || {}, s = d.sections || {};
    var hadFocus = tabsEl.contains(document.activeElement), oldFu = keep ? paneBody.querySelector(".followup") : null, fuTa = oldFu && oldFu.querySelector("textarea");
    if (!(fuTa && fuTa.value)) oldFu = null;
    var fuFocus = oldFu && oldFu.contains(document.activeElement) ? document.activeElement : null;
    paneTitle.textContent = d.title;
    paneMeta.textContent = "";
    paneMeta.appendChild(el("span", "chip", COLNAME[d.column] || d.column));
    if (x.size) paneMeta.appendChild(el("span", "chip", "Size: " + x.size));
    if (x.phase) paneMeta.appendChild(el("span", "chip", "Phase: " + x.phase));
    if (x.branch) paneMeta.appendChild(el("span", "chip", "Branch: " + x.branch));
    if (x.hold) paneMeta.appendChild(el("span", "badge", "Held: " + x.hold));
    if (x.waits) paneMeta.appendChild(el("span", "badge", "Waits on " + x.waits));
    var acts = cardActions(d); if (acts) story.appendChild(acts);
    if (d.quote) {
      var q = el("blockquote", "pane__quote", d.quote); section(story, "Your words", q);
      if (d.column === "backlog" || d.column === "blocked") story.appendChild(el("p", "status", "Your original words stay as written."));
    }
    mdSection(story, "Prompt", d.prompt);
    acceptSection(story, d);
    if (d.notes && d.notes.length) { var nl = el("ul"); d.notes.forEach(function (n) { nl.appendChild(el("li", null, n)); }); section(story, "Your notes", nl); }
    mdSection(dec, "Notes", s.notes);
    mdSection(dec, "Decisions", s.decisions);
    mdSection(dec, "Open findings", s.open_findings);
    mdSection(evi, "Tests", s.tests);
    if (s.evidence && s.evidence.trim() && (d.column === "shipped" || inflightCol(d.column))) mdSection(evi, "Evidence", s.evidence);
    if (d.column === "shipped" || inflightCol(d.column)) mdSection(evi, "Retro", s.retro);
    if (d.column === "shipped" || d.changelog || d.legacy) {
      var rel = el("div");
      if (s.release && s.release.trim()) rel.appendChild(markdown(s.release));
      if (d.changelog && d.changelog.trim()) { rel.appendChild(el("h4", null, "Changelog")); rel.appendChild(markdown(d.changelog)); }
      if (d.legacy) rel.appendChild(el("p", "status", "No per-card story before 0.3.0."));
      if (rel.childNodes.length) section(evi, "Release", rel);
    }
    if (d.timeline && d.timeline.length) {
      var ul = el("ul", "pane__timeline");
      d.timeline.forEach(function (t) {
        var li = el("li");
        li.appendChild(el("span", "status", when(t.date) + " "));
        li.appendChild(document.createTextNode(t.subject + " "));
        li.appendChild(el("code", null, t.sha));
        ul.appendChild(li);
      });
      section(tim, "Timeline", ul);
    }
    if (d.plan_tasks && d.plan_tasks.length) {
      var ol = el("ul", "pane__tasks");
      d.plan_tasks.forEach(function (t) { ol.appendChild(el("li", null, "Task " + t.n + ": " + t.title)); });
      section(facts, "Plan tasks", ol);
    }
    section(facts, "Steps" + (x.framework ? " (" + (x.framework === "none" ? "plain" : x.framework) + ")" : ""), stepsBlock(d));
    doneSection(facts, s.done);
    if (x.spec || x.plan) {
      var paths = el("div");
      if (x.spec) { var a = el("p"); a.appendChild(document.createTextNode("Spec: ")); a.appendChild(el("code", null, x.spec)); paths.appendChild(a); }
      if (x.plan) { var b = el("p"); b.appendChild(document.createTextNode("Plan: ")); b.appendChild(el("code", null, x.plan)); paths.appendChild(b); }
      section(facts, "Files", paths);
    }
    paneBody.textContent = "";
    if (d.truncated) story.appendChild(el("p", "status", "Some parts were shortened."));
    if (!story.querySelector(".pane__sec") && !facts.querySelector(".pane__sec") && !dec.childNodes.length && !evi.childNodes.length && !tim.childNodes.length && !d.legacy) story.appendChild(el("p", "empty", "Nothing recorded for this card yet."));
    if (d.column === "shipped" && !d.legacy) story.appendChild(d.can_follow_up ? (oldFu || followUp(d)) : el("p", "status", "No story was kept for this card, so it cannot take a follow-up."));
    renderTabs([["overview", "Overview", story], ["tasks", "Tasks", facts], ["decisions", "Decisions", dec], ["evidence", "Evidence and Release", evi], ["timeline", "Timeline", tim], ["diff", "Diff", diffPanel(d)]], hadFocus);
    if (fuFocus) fuFocus.focus();
    paneBody.scrollTop = keep ? top : 0;
    Array.prototype.forEach.call(paneBody.querySelectorAll("pre"), function (p) { if (p.scrollWidth > p.clientWidth) p.tabIndex = 0; });
  }

  // Diff: what an in-flight card changed so far. The last answer shows at once while the new one loads.
  // It is asked for only while its tab is open, and again at every refresh, as the files change without the card changing.
  var diffs = {}, diffLoad = null;
  function diffPanel(d) {
    var box = el("div"), slug = openSlug;
    if (!inflightCol(d.column)) return box;
    function show(text) {
      box.textContent = "";
      if (!text) { box.appendChild(el("p", "empty", "No change on the branch yet.")); return; }
      var p = el("pre", "diff"); p.tabIndex = 0; p.setAttribute("aria-label", "Changes on the branch");
      text.split("\n").forEach(function (l) {
        p.appendChild(el("span", /^\+(?!\+\+ )/.test(l) ? "diff__add" : /^-(?!-- )/.test(l) ? "diff__del" : /^(@@|diff )/.test(l) ? "diff__at" : "", l + "\n"));
      });
      box.appendChild(p);
    }
    if (slug in diffs) show(diffs[slug]); else box.appendChild(el("p", "empty", "Loading the changes…"));
    diffLoad = box.load = function () {
      api("/api/diff?slug=" + encodeURIComponent(slug)).then(function (r) {
        if (r.status !== 200) throw r;
        if (diffs[slug] === r.body.diff && box.querySelector(".diff")) return;
        diffs[slug] = r.body.diff; show(r.body.diff);
      }).catch(function () { if (!(slug in diffs)) { box.textContent = ""; box.appendChild(el("p", "form-error", "Could not read the changes.")); } });
    };
    return box;
  }

  // tabs: a tab whose panel is empty is left out; the chosen one is kept while the window is open (reset in openCard)
  var curTab = "", tabsEl = document.createElement("div");
  tabsEl.className = "dm__tabs"; tabsEl.setAttribute("role", "tablist"); tabsEl.setAttribute("aria-label", "Card sections"); tabsEl.hidden = true;
  paneBody.parentNode.insertBefore(tabsEl, paneBody);
  function renderTabs(defs, refocus) {
    var live = defs.filter(function (t) { return t[2].childNodes.length; }), tabs = [];
    tabsEl.textContent = "";
    if (!live.length) { live = [defs[0]]; }
    var sel = live.some(function (t) { return t[0] === curTab; }) ? curTab : live[0][0];
    function pick(key, focus) {
      curTab = key;
      tabs.forEach(function (b) { var on = b.dataset.tab === key; b.setAttribute("aria-selected", on ? "true" : "false"); b.tabIndex = on ? 0 : -1; if (on && focus) b.focus(); });
      live.forEach(function (t) { t[2].hidden = t[0] !== key; if (t[0] === key && t[2].load) t[2].load(); });
      paneBody.scrollTop = 0;
    }
    live.forEach(function (t, i) {
      var b = el("button", "dm__tab", t[1]), p = t[2];
      b.type = "button"; b.id = "ctab-" + t[0]; b.dataset.tab = t[0];
      b.setAttribute("role", "tab"); b.setAttribute("aria-controls", "cpanel-" + t[0]);
      p.id = "cpanel-" + t[0]; p.setAttribute("role", "tabpanel"); p.tabIndex = 0; p.setAttribute("aria-labelledby", b.id);
      b.addEventListener("click", function () { pick(t[0], false); });
      b.addEventListener("keydown", function (e) {
        var n = e.key === "ArrowRight" ? (i + 1) % live.length : e.key === "ArrowLeft" ? (i + live.length - 1) % live.length : e.key === "Home" ? 0 : e.key === "End" ? live.length - 1 : -1;
        if (n < 0) return;
        e.preventDefault(); pick(live[n][0], true);
      });
      tabs.push(b); tabsEl.appendChild(b); paneBody.appendChild(p);
    });
    tabsEl.hidden = live.length < 2;
    pick(sel, false);
    var curB = tabs.filter(function (b) { return b.dataset.tab === sel; })[0];
    if (curB && curB.scrollIntoView) curB.scrollIntoView({ inline: "nearest", block: "nearest" });
    if (refocus) { var cur = tabs.filter(function (b) { return b.dataset.tab === sel; })[0]; if (cur) cur.focus(); }
  }

  function fetchCard(slug, keep) {
    var mine = ++paneSeq;
    openSig = sigFor(slug); openAt = Date.now();
    api("/api/card?slug=" + encodeURIComponent(slug)).then(function (r) {
      if (mine !== paneSeq || slug !== openSlug) return;
      if (r.status === 404) { closeCard(); toast("That card is no longer on the board."); return; }
      if (r.status === 403) return showForbidden();
      if (r.status !== 200) throw new Error("status " + r.status);
      var str = JSON.stringify(r.body);
      if (keep && (str === lastCard || paneBusy())) { if (curTab === "diff" && diffLoad) diffLoad(); return; }
      lastCard = str;
      renderCard(r.body, keep);
    }).catch(function () {
      if (mine !== paneSeq) return;
      if (keep) { openSig = null; retryKeep = true; return; }
      tabsEl.hidden = true;
      paneBody.textContent = "";
      paneBody.appendChild(el("p", "empty", "Could not load this card."));
      var retry = button("Try again", "btn--secondary", "", function () { showLoading(); fetchCard(slug, false); });
      paneBody.appendChild(retry);
    });
  }
  function showLoading() {
    tabsEl.hidden = true;
    paneBody.textContent = "";
    paneBody.appendChild(el("p", "empty", "Loading…"));
  }

  function openCard(slug, fromHash) {
    if (!slug || (slug === openSlug && pane.open)) return;
    openSlug = slug; openerKey = "open|" + slug; curTab = "";
    if (!fromHash) {
      try {
        var h = "#card=" + encodeURIComponent(slug);
        if (location.hash !== h) {
          if (pane.open) history.replaceState(null, "", location.pathname + location.search + h);
          else { location.hash = h; pushed = true; }
        }
      } catch (e) { /* ignore */ }
    }
    var loc = locate(slug);
    paneTitle.textContent = loc ? loc.card.title : "Card";
    paneMeta.textContent = "";
    if (!pane.open) pane.showModal();
    homeToast();
    showLoading();
    paneTitle.focus();
    fetchCard(slug, false);
  }
  function closeCard() {
    if (pushed && /^#card=/.test(location.hash)) {
      pushed = false;
      try { history.back(); setTimeout(function () { if (pane.open) closeCard(); }, 300); return; } catch (e) { /* fall through */ }
    }
    pushed = false;
    var had = pane.open;
    if (pane.open) pane.close();
    homeToast();
    openSlug = ""; openSig = null; retryKeep = false; paneSeq++;
    if (/^#card=/.test(location.hash)) { try { history.replaceState(null, "", location.pathname + location.search); } catch (e) { /* ignore */ } }
    if (had) {
      var b = [openerKey, openerKey.replace("open|needs|", "open|")].map(function (k) { return document.querySelector('[data-key="' + (window.CSS && CSS.escape ? CSS.escape(k) : k) + '"]'); }).filter(Boolean)[0];
      if (b && !b.closest(".tile[hidden]")) b.focus(); else $("search").focus();
    }
  }
  var openAt = 0, lastCard = "";
  // the live refresh must not rebuild the window under the reader: a selection or focus inside it (a follow-up form, any input) holds it
  function paneBusy() {
    var a = document.activeElement, sel = window.getSelection && window.getSelection();
    if (a && a !== paneBody && paneBody.contains(a) && !a.closest(".followup")) return true;
    return !!(sel && !sel.isCollapsed && sel.anchorNode && paneBody.contains(sel.anchorNode));
  }
  function paneSync() {
    if (!openSlug || !pane.open) return;
    var s = sigFor(openSlug);
    if (s === null) return;
    if (openSig === null) { if (retryKeep) { retryKeep = false; fetchCard(openSlug, true); } else openSig = s; return; }
    var h = locate(openSlug);
    if (paneBusy()) return;
    if (s !== openSig || (h && inflightCol(h.col) && Date.now() - openAt > 9000)) fetchCard(openSlug, true);
  }
  function hashSlug() {
    var m = /^#card=(.+)$/.exec(location.hash);
    if (!m) return "";
    try { return decodeURIComponent(m[1]); } catch (e) { return ""; }
  }
  function onHash() {
    var s = hashSlug();
    if (s) openCard(s, true); else if (pane.open) closeCard();
  }
  document.addEventListener("card:open", function (e) { openCard(e.detail && e.detail.slug, false); if (e.detail && e.detail.key) openerKey = e.detail.key; });
  window.addEventListener("hashchange", onHash);
  $("panel-close").addEventListener("click", function () { closeCard(); });
  pane.addEventListener("cancel", function (e) { e.preventDefault(); closeCard(); });
  var downOnPane = false;
  pane.addEventListener("pointerdown", function (e) { downOnPane = e.target === pane; });
  pane.addEventListener("click", function (e) { if (e.target === pane && downOnPane) closeCard(); downOnPane = false; });
  pane.addEventListener("close", function () { if (openSlug) closeCard(); });

  // ---- lessons: candidates the user accepts or rejects (text only; the agent never decides)
  (function () {
    var dlg = $("lessons"), body = $("lessons-body"), btn = $("lessons-btn"), count = $("lessons-count"), seqL = 0;
    lessonsDlg = dlg;
    function setCount(n) { count.hidden = !n; count.textContent = n ? String(n) : ""; }
    refreshLessons = function () {
      lessonsAt = Date.now();
      api("/api/lessons").then(function (r) { if (r.status === 200) setCount((r.body.candidates || []).length); }).catch(function () {});
    };
    function candidate(c, err) {
      var row = el("li", "lesson"), uid = "ls-" + c.id;
      var lab = el("label", "sr-only", "Lesson text"); lab.htmlFor = uid;
      var inp = el("input"); inp.type = "text"; inp.id = uid; inp.maxLength = 160; inp.value = c.text;
      var cards = el("p", "status", c.count + (c.count === 1 ? " card: " : " cards: ") + c.cards.join(", "));
      var acts = el("div", "card__actions");
      function go(action) {
        err.textContent = "";
        var all = body.querySelectorAll("button"); Array.prototype.forEach.call(all, function (b) { b.disabled = true; });
        var msg = { action: action, id: c.id }; if (action === "accept") msg.text = inp.value;
        api("/api/lessons", msg).then(function (r) {
          if (r.status === 403) return showForbidden();
          if (r.status !== 200 || (r.body && r.body.error)) { Array.prototype.forEach.call(all, function (b) { b.disabled = false; }); err.textContent = errText(r); inp.focus(); return; }
          toast(action === "accept" ? "Lesson accepted" : "Lesson rejected");
          loadLessons(true);
        }).catch(function () { Array.prototype.forEach.call(all, function (b) { b.disabled = false; }); err.textContent = "Could not reach the board server."; });
      }
      acts.appendChild(button("Accept", "btn--primary btn--sm", "", function () { go("accept"); }));
      acts.appendChild(button("Reject", "btn--secondary btn--sm", "", function () { go("reject"); }));
      row.appendChild(lab); row.appendChild(inp); row.appendChild(cards); row.appendChild(acts);
      return row;
    }
    function render(d) {
      var keep = body.scrollTop;
      body.textContent = "";
      var err = el("p", "form-error"); err.setAttribute("role", "alert");
      var cs = d.candidates || [], ac = d.accepted || [];
      var list = el("ul", "lessons");
      cs.forEach(function (c) { list.appendChild(candidate(c, err)); });
      if (!cs.length) list = el("p", "empty", "No candidates yet. They appear when a card ships with a retro.");
      section(body, "Candidates", list);
      body.firstChild.appendChild(err);
      var al = el("ul", "lessons lessons--done");
      ac.forEach(function (a) { var li = el("li", null, a.text); li.appendChild(el("span", "status", " " + a.id + (a.cards.length ? " (" + a.cards.join(", ") + ")" : ""))); al.appendChild(li); });
      section(body, "Accepted (" + d.used + "/" + d.cap + ")", ac.length ? al : el("p", "empty", "Nothing accepted yet."));
      $("lessons-meta").textContent = "";
      if (d.rejected) $("lessons-meta").appendChild(el("span", "chip", d.rejected + " rejected"));
      setCount(cs.length);
      body.scrollTop = keep;
    }
    function loadLessons(keep) {
      var mine = ++seqL;
      lessonsAt = Date.now();
      api("/api/lessons").then(function (r) {
        if (mine !== seqL) return;
        if (r.status === 403) return showForbidden();
        if (r.status !== 200) throw new Error("status " + r.status);
        render(r.body);
      }).catch(function () {
        if (mine !== seqL) return;
        body.textContent = "";
        body.appendChild(el("p", "empty", "Could not load the lessons."));
        body.appendChild(button("Try again", "btn--secondary", "", function () { loadLessons(false); }));
      });
    }
    btn.addEventListener("click", function () {
      if (dlg.open) return;
      body.textContent = ""; body.appendChild(el("p", "empty", "Loading…"));
      dlg.showModal(); homeToast(); $("lessons-title").focus();
      loadLessons(false);
    });
    $("lessons-close").addEventListener("click", function () { dlg.close(); });
    var downOn = false;
    dlg.addEventListener("pointerdown", function (e) { downOn = e.target === dlg; });
    dlg.addEventListener("click", function (e) { if (e.target === dlg && downOn) dlg.close(); downOn = false; });
    dlg.addEventListener("close", function () { homeToast(); seqL++; btn.focus(); refreshLessons(); });
    refreshLessons();
  })();

  // ---- start
  $("config-btn").addEventListener("click", function () {
    window.open("/setup?token=" + encodeURIComponent(token), "_blank", "noopener");
  });
  if (!token) showForbidden(); else { load(); if (hashSlug()) openCard(hashSlug(), true); }
})();
