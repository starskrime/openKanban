"use strict";
(function () {
  var KEY = "kanban-token-" + location.port;
  var token = "";
  try {
    var q = new URLSearchParams(location.search).get("token");
    if (q) { sessionStorage.setItem(KEY, q); history.replaceState(null, "", "/"); }
    token = sessionStorage.getItem(KEY) || "";
  } catch (e) { token = q || ""; }

  var $ = function (id) { return document.getElementById(id); };
  var seq = 0, applied = 0, fails = 0, timer = null, inflight = false;
  var forbidden = false, offline = false, data = null, shownStr = null, latestStr = null;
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
    offline: "M6 1a5 5 0 100 10A5 5 0 006 1zm0 2a3 3 0 110 6 3 3 0 010-6z"
  };
  function icon(kind) {
    var s = document.createElementNS(SVG, "svg");
    s.setAttribute("viewBox", "0 0 12 12"); s.setAttribute("aria-hidden", "true");
    var p = document.createElementNS(SVG, "path");
    p.setAttribute("d", ICONS[kind] || ICONS.offline); s.appendChild(p);
    return s;
  }

  function toast(msg, isError) {
    var t = $("toast");
    t.textContent = msg;
    t.className = "toast" + (isError ? " toast--error" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.textContent = ""; }, 4000);
  }

  function api(path, body) {
    var opt = { headers: { "X-Token": token }, cache: "no-store" };
    if (body) { opt.method = "POST"; opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
    return fetch(path, opt).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, body: j }; });
    });
  }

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
      draw(false);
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
  function focusInActions() {
    var a = document.activeElement;
    return !!(a && a.closest && a.closest(".card__actions") && a.closest("main"));
  }
  function draw(force) {
    if (!data || forbidden) return;
    var state = offline ? "offline" : data.state;
    var str = latestStr + "|" + (offline ? "off" : "on");
    if (!force && str === shownStr) return;
    if (formOpen() || (focusInActions() && !forceNext)) {
      // header pill/title still follow state; cards wait until the form closes
      if (str === shownStr) return;
      headerOnly(state);
      return;
    }
    var key = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.key : null;
    key = key || savedKey; var fb = fallback;
    shownStr = str; forceNext = false; savedKey = null; fallback = "";
    renderAll(state);
    var again = key && document.querySelector('[data-key="' + (window.CSS && CSS.escape ? CSS.escape(key) : key) + '"]');
    if (!again && fb) again = fb === "hdr" ? document.querySelector("#actions button") : $(fb);
    if (again) again.focus();
  }
  document.addEventListener("focusout", function () { setTimeout(function () { if (!formOpen() && !focusInActions()) draw(false); }, 0); });

  var WORD = { running: "Running", pausing: "Pausing", paused: "Paused", offline: "Offline" };
  function headerOnly(state) {
    setPill(state, WORD[state] || state);
    document.title = "● " + (WORD[state] || state) + " · " + project + " — Kanban";
    Array.prototype.forEach.call(document.querySelectorAll("#main .card__actions button"), function (x) { x.disabled = state === "offline"; });
  }
  function renderAll(state) {
    $("project").textContent = project || "Kanban";
    headerOnly(state);
    renderSentence();
    renderActions(state);
    $("loading").hidden = true;
    $("cols").hidden = false;
    renderBacklog(); renderNow(); renderBlocked(); renderShipped();
    applyFilter();
    headerOnly(state);
  }
  function renderSentence() {
    var d = data, s = $("sentence"), t = d.doing ? d.doing.title : "";
    var m;
    if (d.state === "running") m = t ? "Running — working on " + t : "Running — waiting for the next card";
    else if (d.state === "pausing") m = "Pausing — stops after " + (t || "the current card") + " ships or blocks";
    else m = "Paused — nothing new starts until Resume";
    if (s.textContent !== m) s.textContent = m;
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
    var list = [];
    if (data.state === "running") list = [
      button("Pause", "btn--secondary", "hdr|pause", function () { act(box, "/api/pause", { now: false }); }),
      button("Pause now", "btn--danger", "hdr|pausenow", askPauseNow)];
    else if (data.state === "pausing") list = [
      button("Pause now", "btn--danger", "hdr|pausenow", askPauseNow),
      button("Resume", "btn--primary", "hdr|resume", function () { act(box, "/api/resume", {}); })];
    else list = [button("Resume", "btn--primary", "hdr|resume", function () { act(box, "/api/resume", {}); })];
    list.forEach(function (b) { b.disabled = dis; box.appendChild(b); });
  }
  function askPauseNow() {
    var c = $("confirm"); c.textContent = "";
    var box = el("div", "panel confirm"); box.setAttribute("role", "group"); box.setAttribute("aria-label", "Confirm pause now");
    box.appendChild(el("p", null, "Stop work now? Claude stops at its next step and saves the current card so Resume can pick it up."));
    var row = el("div", "card__actions");
    var keep = button("Keep running", "btn--secondary", "", closeConfirm);
    row.appendChild(button("Pause now", "btn--danger", "", function () { closeConfirm(true); act(row, "/api/pause", { now: true }); }));
    row.appendChild(keep);
    box.appendChild(row);
    box.addEventListener("keydown", function (e) { if (e.key === "Escape") closeConfirm(); });
    c.appendChild(box);
    keep.focus();
  }
  function closeConfirm(skipFocus) {
    $("confirm").textContent = "";
    if (skipFocus !== true) { var b = document.querySelector('[data-key="hdr|pausenow"]'); if (b) b.focus(); }
    draw(false);
  }

  function chips(parent, c) {
    var m = el("div", "meta");
    if (c.phase && c.phase !== "?") m.appendChild(el("span", "chip", "Phase: " + c.phase));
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

  var query = "", searchTimer = null;
  function listOf(col) { return document.querySelector('.col[data-col="' + col + '"] .col__list'); }
  function tile(c, hay) {
    var li = el("li", "tile");
    li.dataset.slug = c.slug || "";
    li._hay = hay.filter(Boolean).join("\n").toLowerCase();
    var open = el("button", "tile__open", c.title);
    open.type = "button";
    open.dataset.key = "open|" + (c.slug || c.title);
    open.addEventListener("click", function () {
      document.dispatchEvent(new CustomEvent("card:open", { detail: { slug: c.slug } }));
    });
    var h = el("h3", "tile__title"); h.appendChild(open); li.appendChild(h);
    return li;
  }
  function cardHay(c) { return [c.title, c.quote, c.prompt, c.phase, c.size]; }
  function emptyItem(list, text) {
    var li = el("li", "col__empty empty");
    if (Array.isArray(text)) withCode(li, text); else li.textContent = text;
    list.appendChild(li);
  }

  function renderNow() {
    var d = data.doing, list = listOf("doing"); list.textContent = "";
    if (!d) { emptyItem(list, ["Idle. Run ", "/kanban start", " in Claude Code."]); return; }
    var li = tile(d, cardHay(d)); li.classList.add("tile--doing");
    chips(li, d);
    if (d.plan_done > 0) {
      var p = el("progress", "progress"); p.max = d.plan_total; p.value = d.plan_done;
      p.setAttribute("aria-label", "Plan progress");
      li.appendChild(p);
      li.appendChild(el("p", "status", d.plan_done + " of " + d.plan_total + " tasks"));
    } else if (d.plan_total > 0) li.appendChild(el("p", "status", d.plan_total + " tasks planned"));
    if (d.step) { var s = el("p"); s.appendChild(el("strong", null, "Step: ")); s.appendChild(document.createTextNode(d.step)); li.appendChild(s); }
    if (d.next_action) { var n = el("p"); n.appendChild(el("strong", null, "Next action: ")); n.appendChild(document.createTextNode(d.next_action)); li.appendChild(n); }
    list.appendChild(li);
  }

  function renderBlocked() {
    var list = listOf("blocked"); list.textContent = "";
    if (!data.blocked.length) { emptyItem(list, "Nothing is waiting on you."); return; }
    data.blocked.forEach(function (c, i) {
      var card = tile(c, cardHay(c));
      chips(card, c);
      var w = data.blocked_waits[i];
      if (w) card.appendChild(el("p", null, "Waits on " + w));
      var row = el("div", "card__actions");
      row.appendChild(button("Unblock", "btn--secondary", c.title + "|unblock", function () {
        move(row, c.title, "blocked", "backlog", null, "Moved " + c.title + " to Backlog");
      }));
      row.lastChild.setAttribute("aria-label", "Unblock " + c.title);
      card.appendChild(row);
      list.appendChild(card);
    });
  }

  function renderBacklog() {
    var list = listOf("backlog"); list.textContent = "";
    if (!data.backlog.length) { emptyItem(list, ["Backlog is empty. Add a card with ", "/kanban backlog add <task>", "."]); return; }
    data.backlog.forEach(function (c, i) {
      var card = tile(c, cardHay(c));
      chips(card, c);
      var row = el("div", "card__actions");
      if (i > 0) row.appendChild(button("To top", "btn--secondary", c.title + "|top", function () {
        move(row, c.title, "backlog", "backlog-top", null, "Moved " + c.title + " to the top");
      })).setAttribute("aria-label", "Move " + c.title + " to top");
      var blk = button("Block…", "btn--secondary", c.title + "|block", function () { openBlock(card, row, blk, c.title); });
      blk.setAttribute("aria-label", "Block " + c.title);
      row.appendChild(blk);
      card.appendChild(row);
      list.appendChild(card);
    });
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
      var tiles = col.querySelectorAll(".tile"), shown = 0, list = col.querySelector(".col__list");
      Array.prototype.forEach.call(tiles, function (t) {
        var ok = !q || t._hay.indexOf(q) !== -1;
        t.hidden = !ok; if (ok) shown++;
      });
      all += tiles.length; hit += shown;
      var h = col.querySelector("h2");
      h.textContent = h.textContent.replace(/ \(\d+\)$/, "") + " (" + shown + ")";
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
  function openBlock(card, row, trigger, title) {
    if (card.querySelector(".inline-form")) return;
    var f = el("form", "inline-form");
    var field = el("div", "field");
    var id = "reason-" + Math.random().toString(36).slice(2);
    var lab = el("label", null, "What does it wait for?"); lab.htmlFor = id;
    var inp = el("input"); inp.type = "text"; inp.id = id; inp.required = true; inp.maxLength = 200; inp.autocomplete = "off";
    field.appendChild(lab); field.appendChild(inp);
    var go = el("button", "btn btn--primary", "Block card"); go.type = "submit";
    var no = el("button", "btn btn--secondary", "Cancel"); no.type = "button";
    f.appendChild(field); f.appendChild(go); f.appendChild(no);
    function close() { f.remove(); trigger.focus(); draw(false); }
    no.addEventListener("click", close);
    f.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.stopPropagation(); close(); } });
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      var reason = inp.value.trim();
      if (!reason) { inp.setCustomValidity("Say what the card waits for."); inp.reportValidity(); inp.setCustomValidity(""); return; }
      f.remove();
      move(row, title, "backlog", "blocked", reason, "Moved " + title + " to Blocked");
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
  function handle(r, row, okMsg) {
    if (r.status === 403) return showForbidden();
    var b = r.body || {};
    if (r.status !== 200 || b.error || b.ok === false) { fail(b.error || b.message || "Something went wrong. Try again."); return; }
    toast(okMsg || b.message || "Done");
    after();
  }
  function act(row, path, body) {
    mark("hdr"); busy(row, true);
    api(path, body).then(function (r) { handle(r, row); })
      .catch(function () { busy(row, false); toast("Could not reach the board server.", true); });
  }
  function move(row, title, from, to, reason, msg) {
    mark(to === "blocked" ? "blocked-h" : "backlog-h"); busy(row, true);
    var body = { title: title, from: from, to: to };
    if (reason) body.reason = reason;
    api("/api/move", body).then(function (r) { handle(r, row, msg); })
      .catch(function () { busy(row, false); toast("Could not reach the board server.", true); });
  }

  // ---- start
  if (!token) showForbidden(); else load();
})();
