"use strict";
(function () {
  var KEY = "kanban-token-" + location.port;
  var token = "";
  try {
    var q = new URLSearchParams(location.search).get("token");
    if (q) { sessionStorage.setItem(KEY, q); history.replaceState(null, "", location.pathname); }
    token = sessionStorage.getItem(KEY) || "";
  } catch (e) { token = q || ""; }

  var $ = function (id) { return document.getElementById(id); };
  var BOARD = location.pathname === "/setup";  // served by the board server (Configuration button), not by serve --setup
  var skillsOff = {}, contextNow = null, contextTimer = null, contextAsk = 0;
  var S = null, project = "", baseline = "", saving = false, finished = false, pingTimer = null;

  var FRAMEWORKS = {
    superpowers: ["Superpowers", "The board follows its steps (brainstorm, plan, build, review) within the board's own limits."],
    speckit: ["GitHub Spec Kit", "Spec-driven development with specify commands. Needs uv."],
    bmad: ["BMAD Method", "Agile roles and workflows. Needs Node 20 or newer."],
    none: ["None", "No framework: Claude works from the card text alone."]
  };
  var INSTALLS = {
    superpowers: "Install or update Superpowers (a plugin install).",
    speckit: "Install or update GitHub Spec Kit with uv, then run specify init in this folder.",
    bmad: "Nothing for BMAD: the project keeps the version it has."
  };
  var ROLES = {
    orchestrator: ["Orchestrator and card agents", "The session you talk to and the one agent per card that runs every role as a skill. A session change applies from the next session."]
  };

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function setStatus(msg) { $("status").textContent = msg || ""; }

  function api(path, body) {
    var opt = { headers: { "X-Token": token }, cache: "no-store" };
    if (body) { opt.method = "POST"; opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
    return fetch(path, opt).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) { return { status: r.status, body: j }; });
    });
  }

  // ---- load
  function load() {
    $("loaderr").hidden = true; $("form").hidden = true;
    setStatus("Loading…");
    api(BOARD ? "/api/config" : "/api/setup").then(function (r) {
      if (r.status === 403) return loadFail(BOARD ? "Open the board again with /kanban web." : "Open the link Claude printed when it started setup.");
      if (r.status !== 200 || !r.body.config) return loadFail((r.body && r.body.error) || "Could not load the setup (status " + r.status + ").");
      S = r.body; project = S.project || "";
      var what = BOARD ? "Kanban configuration" : "Kanban setup";
      document.title = what + " · " + project;
      $("heading").textContent = project ? what + " · " + project : what;
      build();
      $("form").hidden = false; setStatus("");
      baseline = JSON.stringify(collect());
      if (BOARD) boardMode(); else { startPing(); measure(); }
    }).catch(function () { loadFail(BOARD ? "Could not reach the board server. Open the board again with /kanban web." : "Could not reach the setup server. It may have ended: run /kanban setup again."); });
  }
  function boardMode() {
    $("tools").parentNode.hidden = true;  // installs need the terminal
    $("skills").parentNode.hidden = true;
    $("after").parentNode.hidden = true;
    $("cancel").hidden = true;
    Array.prototype.forEach.call(document.querySelectorAll("#fw input"), function (r) { r.disabled = true; });
    $("fw").parentNode.appendChild(el("p", "help", "Change the framework with /kanban setup (it installs the framework's tools)"));
    $("save").textContent = "Save";
    var p = $("save").parentNode.appendChild(el("p", "help", "Install or update tools with /kanban setup"));
    p.id = "board-note";
  }
  function loadFail(msg) {
    setStatus("");
    $("loaderr-msg").textContent = msg; $("loaderr").hidden = false;
    $("retry").focus();
  }

  // ---- build the form
  function build() {
    var c = S.config;
    var fw = $("fw"); fw.textContent = "";
    var chosen = S.fresh ? "superpowers" : c.framework;
    S.frameworks.forEach(function (f) {
      var info = FRAMEWORKS[f] || [f, ""];
      var label = el("label", "choice"), r = el("input"), box = el("span");
      r.type = "radio"; r.name = "fw"; r.value = f; r.checked = f === chosen;
      r.setAttribute("aria-describedby", "fwd-" + f);
      var name = el("span", "choice__name", info[0]);
      if (f === "superpowers" && S.fresh) name.appendChild(el("span", "badge badge--ok", "Recommended"));
      var d = el("span", "choice__desc", info[1]); d.id = "fwd-" + f;
      box.append(name, d); label.append(r, box); fw.appendChild(label);
    });

    var tools = $("tools"); tools.textContent = "";
    Object.keys(S.tools).forEach(function (k) {
      var m = /^(.*?)\s*\((.*)\)\s*$/.exec(S.tools[k].label || k);
      var label = el("label", "choice"), b = el("input"), box = el("span");
      b.type = "checkbox"; b.value = k; b.checked = k === "graphify" && (S.fresh && S.graphify_available ? true : !!c.graphify);
      b.setAttribute("aria-describedby", "td-" + k);
      var d = el("span", "choice__desc", m ? m[2].charAt(0).toUpperCase() + m[2].slice(1) : ""); d.id = "td-" + k;
      box.append(el("span", "choice__name", m ? m[1] : k), d); label.append(b, box); tools.appendChild(label);
    });

    var skills = $("skills"); skills.textContent = ""; skillsOff = {};
    (S.skill_sets || []).forEach(function (s, i) {
      var label = el("label", "choice"), b = el("input"), box = el("span"), d = el("span"); d.id = "sd-" + i;
      b.type = "checkbox"; b.value = s.id; skillsOff[s.id] = !s.on;
      b.setAttribute("aria-describedby", d.id);
      b.addEventListener("input", function () { skillsOff[s.id] = !b.checked; });
      d.append(el("span", "choice__desc", s.about), el("span", "choice__desc", ""));
      box.append(el("span", "choice__name", s.name), d); label.append(b, box); skills.appendChild(label);
    });
    if (S.skill_error) $("err-skills").textContent = S.skill_error + ". The rest of this page can still be saved.";

    $("tests").value = c.tests || "";
    $("ship").value = (c.release || []).join("\n");
    $("block").value = (c.release_commands || []).join("\n");
    $("per-run").checked = c.release_per === "run";
    $("opt").checked = !!c.prompt_optimizer;
    $("parallel").value = c.parallel || 1;
    var nt = c.notify || {};
    $("n-bell").checked = nt.bell === true; $("n-desktop").checked = nt.desktop === true; $("n-command").value = nt.command || "";
    var gates = $("gates"); gates.textContent = "";
    Object.keys(GATE_LABEL).forEach(function (g) {
      var label = el("label", "choice"), b = el("input"); b.type = "checkbox"; b.value = g; b.checked = (c.gates || []).indexOf(g) >= 0;
      label.append(b, el("span", null, GATE_LABEL[g])); gates.appendChild(label);
    });
    checklist("ready", "ready-list", c.ready); checklist("done", "done-list", c.done);
    buildRoles(c.models);
    refresh();
  }

  var CHECK_LABEL = { size: "Sized: the card is small or project", accept: "Accept: the card has an Accept line (1-3 items)",
    tests: "Tests: the evidence shows the tests passed", checks: "Checks: one evidence check per Accept item", release: "Release: the scratchpad has release notes" };
  function checklist(key, id, chosen) {
    var box = $(id); box.textContent = "";
    (S.defaults[key] || []).forEach(function (n) {
      var label = el("label", "choice"), b = el("input"); b.type = "checkbox"; b.value = n; b.checked = (chosen || S.defaults[key]).indexOf(n) >= 0;
      label.append(b, el("span", null, CHECK_LABEL[n] || n)); box.appendChild(label);
    });
  }

  var GATE_LABEL = { spec: "Spec: approve before the build starts", ship: "Ship: approve before merge and release",
    dependency: "Dependency: approve changes to package manifests and lockfiles", migration: "Migration: approve database migrations and .sql files" };

  function opts(sel, all, cur, label) {
    all.forEach(function (x) { var o = el("option", null, label(x)); o.value = x; o.selected = x === cur; sel.appendChild(o); });
    if (cur && all.indexOf(cur) < 0) { var o = el("option", null, cur + " (current)"); o.value = cur; o.selected = true; sel.appendChild(o); }
  }

  function buildRoles(models) {
    var box = $("roles"); box.textContent = "";
    Object.keys(S.defaults.models).forEach(function (role) {
      var v = models[role] || S.defaults.models[role], info = ROLES[role] || [role, ""];
      var row = el("div", "role"), left = el("div");
      left.append(el("span", "name", info[0]), el("span", "help", info[1]));
      var m = el("select"); m.id = "m-" + role; m.setAttribute("aria-label", info[0] + " model");
      opts(m, S.models, v.model, function (x) { return x; });
      row.append(left, m);
      box.appendChild(row);
    });
  }

  // ---- skill sets
  function lockedBy(s, framework, tools) {  // why this set stays on, or ""
    return s.plugin === "openkanban" ? "Always on: this is the board itself."
      : s.plugin && (s.plugin === framework || framework === "bmad" && s.plugin.indexOf("bmad") === 0) ? "Stays on: it is the framework you chose."
      : tools.indexOf(s.plugin) >= 0 ? "Stays on: you chose it under Tools." : "";
  }
  function offNow(framework, tools) {
    return (S.skill_sets || []).filter(function (s) { return skillsOff[s.id] && !lockedBy(s, framework, tools); });
  }
  function measure() {  // Claude Code's own count takes a few seconds; only the newest answer is shown
    if (BOARD || S.skill_error) return;
    var off = collect().skills_off, ask = ++contextAsk, same = JSON.stringify(off) === JSON.stringify(JSON.parse(baseline).skills_off);
    var say = function (msg) { if (ask === contextAsk) $("skills-context").textContent = msg; };
    if (same && contextNow) return say("Starting context: about " + contextNow + " tokens (Claude Code's own estimate).");
    say("Measuring the starting context…");
    Promise.all([contextNow || api("/api/context", {}).then(function (r) { return r.body.tokens; }),
      same ? "" : api("/api/context", { skills_off: off }).then(function (r) { return r.body.tokens; })]).then(function (t) {
      contextNow = t[0] || contextNow;
      say(!t[0] || (!same && !t[1]) ? "The starting context could not be measured. Type /context in a new session to see it."
        : same ? "Starting context: about " + t[0] + " tokens (Claude Code's own estimate)."
        : "Starting context: about " + t[0] + " tokens now, about " + t[1] + " with your choice, from the next session (Claude Code's own estimate).");
    }).catch(function () { say(""); });
  }

  // ---- read the form
  function lines(id) {
    return $(id).value.split("\n").map(function (s) { return s.trim(); }).filter(Boolean);
  }
  function collect() {
    var models = {};
    Object.keys(S.defaults.models).forEach(function (r) {
      models[r] = { model: $("m-" + r).value };
    });
    var f = document.querySelector("input[name=fw]:checked"), framework = f ? f.value : "none";
    var tools = Array.prototype.map.call(document.querySelectorAll("#tools input:checked"), function (b) { return b.value; });
    return {
      framework: framework, models: models, tools: tools,
      skills_off: BOARD || S.skill_error ? undefined : offNow(framework, tools).map(function (s) { return s.id; }),
      prompt_optimizer: $("opt").checked, parallel: Number($("parallel").value), tests: $("tests").value.trim(),
      release: lines("ship"), release_commands: lines("block"), release_per: $("per-run").checked ? "run" : "card",
      gates: Array.prototype.map.call(document.querySelectorAll("#gates input:checked"), function (b) { return b.value; }),
      ready: Array.prototype.map.call(document.querySelectorAll("#ready-list input:checked"), function (b) { return b.value; }),
      done: Array.prototype.map.call(document.querySelectorAll("#done-list input:checked"), function (b) { return b.value; }),
      notify: { bell: $("n-bell").checked, desktop: $("n-desktop").checked, command: $("n-command").value.trim() }
    };
  }
  function dirty() { return JSON.stringify(collect()) !== baseline; }

  // ---- live parts
  function modelsSummary(cfg) {
    return "Current: " + Object.keys(cfg.models).map(function (r) {
      var m = cfg.models[r];
      return (ROLES[r] ? ROLES[r][0].toLowerCase() : r) + " " + m.model;
    }).join(", ") + ".";
  }
  function refresh() {
    var cfg = collect();
    $("models-summary").textContent = modelsSummary(cfg);
    (S.skill_sets || []).forEach(function (s, i) {
      var why = lockedBy(s, cfg.framework, cfg.tools), b = $("skills").children[i].firstChild;
      b.disabled = !!why; b.checked = !!why || !skillsOff[s.id];
      $("sd-" + i).lastChild.textContent = why || "Unticking removes: " + s.removes + ".";
    });
    var picked = JSON.stringify(cfg.skills_off);
    if (baseline && picked !== refresh.picked) { clearTimeout(contextTimer); contextTimer = setTimeout(measure, 800); }
    refresh.picked = picked;
    var after = $("after"); after.textContent = "";
    var installs = [];
    if (INSTALLS[cfg.framework]) installs.push(INSTALLS[cfg.framework]);
    cfg.tools.forEach(function (t) { installs.push(t === "graphify" ? "Install or update graphify (code-only map, no model)." : "Install or update " + t + "."); });
    after.appendChild(el("p", null, "Claude continues in the terminal and shows every command it runs."));
    after.appendChild(el("h3", null, "Installs"));
    list(after, installs.length ? installs : ["Nothing to install."]);
    after.appendChild(el("h3", null, "Files it writes"));
    var files = [".claude/kanban.json (these choices)"];
    if (cfg.tools.indexOf("graphify") >= 0) files.push("CLAUDE.md (a short graphify note)");
    if (cfg.models.orchestrator.model !== "inherit") files.push(".claude/settings.json (the orchestrator model)");
    if (JSON.stringify(cfg.skills_off) !== JSON.stringify((S.skill_sets || []).filter(function (s) { return !s.on; }).map(function (s) { return s.id; })) && !S.skill_error)
      files.push(".claude/settings.local.json (the skill sets; yours alone, not committed)");
    files.push(".gitignore (a few lines under an openKanban marker)");
    list(after, files);
    after.appendChild(el("h3", null, "Commit"));
    var fwf = { speckit: ", .specify/ and specs/", bmad: ", the _bmad* folders" }[cfg.framework] || "";
    list(after, ["One commit, \"kanban: setup (" + cfg.framework + ")\", with only these paths: .claude/kanban.json, .claude/settings.json (if changed), .gitignore, backlog.md" + fwf + (cfg.tools.indexOf("graphify") >= 0 ? ", CLAUDE.md" : "") + "."]);
    var then = [];
    if (cfg.framework === "speckit") then.push("Spec Kit: Claude checks for uncommitted changes first and may ask you to commit, because specify init --force can replace files it manages.");
    if (cfg.framework === "superpowers" || cfg.tools.indexOf("ponytail") >= 0) then.push("Run /reload-plugins afterwards so the new plugin loads.");
    if (then.length) { after.appendChild(el("h3", null, "You may need to")); list(after, then); }
  }
  function list(parent, items) {
    var ul = el("ul"); items.forEach(function (t) { ul.appendChild(el("li", null, t)); }); parent.appendChild(ul);
  }

  var BUILTIN = /\bgh\s+pr\s+merge\b|\bgit(\s+-[Cc]\s+\S+|\s+-\S+)*\s+(push|merge)\b/;
  function note(id, msg) { $(id).textContent = msg; }
  function suggest() {
    var have = lines("block"), added = 0;
    var skipped = 0, ship = lines("ship");
    ship.forEach(function (line) {
      if (BUILTIN.test(line)) { skipped++; return; }
      var words = line.split(/\s+/).slice(0, 2).map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); });
      var p = words.join("\\s+");
      if (/^\w/.test(p)) p = "\\b" + p;
      if (/\w$/.test(words[words.length - 1].replace(/\\(.)/g, "$1"))) p += "\\b";
      if (have.indexOf(p) < 0) { have.push(p); added++; }
    });
    $("block").value = have.join("\n");
    note("suggest-note", added ? "Added " + added + " suggested pattern" + (added > 1 ? "s" : "") + ". Check them before saving."
      : !ship.length ? "Add ship steps first, then suggestions can be built from them."
      : skipped === ship.length ? "These are already blocked while paused." : "Every ship step already has a pattern.");
    refresh();
  }

  // ---- errors
  var ERR_FIELDS = ["fw", "tools", "skills", "tests", "ship", "block", "models", "opt", "gates", "ready", "done", "notify", "parallel"];
  function clearErrors() { ERR_FIELDS.forEach(function (k) { $("err-" + k).textContent = ""; }); }
  function fieldFor(msg) {
    if (/^framework/.test(msg)) return "fw";
    if (/^tools/.test(msg)) return "tools";
    if (/^skills|settings\.local\.json/.test(msg)) return "skills";
    if (/^Not a valid pattern|^release_commands/.test(msg)) return "block";
    if (/^tests|^release/.test(msg)) return "tests";
    if (/^gates/.test(msg)) return "gates";
    if (/^ready/.test(msg)) return "ready";
    if (/^done/.test(msg)) return "done";
    if (/^notify/.test(msg)) return "notify";
    if (/^prompt_optimizer/.test(msg)) return "opt";
    if (/^parallel/.test(msg)) return "parallel";
    if (/^models|^\w+: (model|mode)/.test(msg)) return "models";
    return null;
  }
  function showError(msg) {
    var k = fieldFor(msg);
    if (k) {
      $("err-" + k).textContent = msg;
      if (k === "models") $("models-details").open = true;
      setStatus("");
      var t = { fw: "fw", tools: "tools", skills: "skills", tests: "tests", ship: "ship", block: "block", models: "models-details", opt: "opt", parallel: "parallel" }[k];
      var target = $(t); if (target) { if (target.scrollIntoView) target.scrollIntoView({ block: "center" }); if (/^(tests|block|ship|opt|parallel)$/.test(t)) target.focus(); }
    } else formErr(msg);
  }
  function formErr(msg) { $("save-err").textContent = msg; }

  // ---- save / cancel
  function busy(on) { $("save").disabled = on; $("cancel").disabled = on; $("save").textContent = on ? "Saving…" : BOARD ? "Save" : "Save setup"; }
  function save() {
    if (saving || finished) return;
    saving = true; busy(true); clearErrors(); setStatus(""); formErr("");
    var cfg = collect();
    api(BOARD ? "/api/config" : "/api/save", cfg).then(function (r) {
      if (r.status === 200 && !r.body.error) return BOARD ? savedOnBoard(cfg) : saved(cfg);
      saving = false; busy(false);
      if (r.status === 403) return showError(BOARD ? "Open the board again with /kanban web." : "Open the link Claude printed when it started setup.");
      showError(r.body.error || "Could not save (status " + r.status + "). Try again.");
    }).catch(function () { ended(); });
  }
  function result(title, msg) {
    finished = true; clearInterval(pingTimer);
    document.title = title; $("heading").textContent = title;
    $("form").hidden = true; $("loaderr").hidden = true; setStatus("");
    $("result-h").textContent = title; $("result-msg").textContent = msg;
    $("result").hidden = false; $("result").focus();
  }
  function saved(cfg) {
    result("Setup saved", "Saved. Claude continues in the terminal; you can close this tab.");
    var sum = $("result-sum"); sum.textContent = "";
    var items = ["Framework: " + (FRAMEWORKS[cfg.framework] || [cfg.framework])[0],
      "Tools: " + (cfg.tools.length ? cfg.tools.join(", ") : "none"),
      S.skill_error ? "Skill sets: not changed" : "Skill sets switched off, from the next session: " + (offNow(cfg.framework, cfg.tools).map(function (s) { return s.name; }).join(", ") || "none"),
      "Test command: " + (cfg.tests || "from CLAUDE.md"),
      "Ship steps: " + (cfg.release.length ? cfg.release.join("; ") : "merge fast-forward to main and push"),
      "Release: " + (cfg.release_per === "run" ? "once per run" : "with every card"),
      "Blocked while paused: " + (cfg.release_commands.length ? cfg.release_commands.length + " pattern" + (cfg.release_commands.length > 1 ? "s" : "") : "git push, git merge and gh pr merge only"),
      "Approval gates: " + ((cfg.gates || []).length ? cfg.gates.join(", ") : "none"),
      "Ready checks: " + ((cfg.ready || []).length ? cfg.ready.join(", ") : "off"),
      "Done checks: " + ((cfg.done || []).length ? cfg.done.join(", ") : "off"),
      "Notifications: " + (function (n) { n = n || {}; var on = [n.bell && "bell", n.desktop && "desktop", n.command && "command"].filter(Boolean); return on.length ? on.join(", ") : "off"; })(cfg.notify),
      "Prompt optimizer: " + (cfg.prompt_optimizer ? "on" : "off"),
      "Parallel cards: " + (cfg.parallel || 1),
      modelsSummary(cfg).replace(/^Current: /, "Models: ")];
    list(sum, items);
  }
  function savedOnBoard(cfg) {
    saving = false; busy(false); baseline = JSON.stringify(collect());
    setStatus("Saved. The next step uses it. The orchestrator model applies from the next session (or /model now); card agents use it from the next card. Saved to .claude/kanban.json (not committed).");
  }
  function ended() { result("Setup ended", "Setup session ended. Run /kanban setup again."); }
  function cancelNow() {
    if (saving || finished) return;
    saving = true; busy(true);
    api("/api/cancel", {}).then(function () { result("Setup cancelled", "Setup cancelled. Run /kanban setup again to restart."); })
      .catch(function () { result("Setup cancelled", "Setup cancelled. Run /kanban setup again to restart."); });
  }

  // ---- lifetime
  function ping() {
    if (BOARD || finished || saving || !S) return;
    api("/api/ping", {}).then(function (r) { if (r.status === 403) return; }).catch(function () { if (!finished && !saving) ended(); });
  }
  function startPing() {
    clearInterval(pingTimer); pingTimer = setInterval(ping, 10000); ping();
  }

  // ---- wiring
  $("form").addEventListener("submit", function (e) { e.preventDefault(); save(); });
  $("form").addEventListener("input", function () { refresh(); });
  $("form").addEventListener("change", function () { refresh(); });
  $("suggest").addEventListener("click", suggest);
  $("reset-models").addEventListener("click", function () { buildRoles(S.defaults.models); refresh(); note("reset-note", "Models reset to defaults. Nothing else changed."); });
  $("cancel").addEventListener("click", function () {
    if (!dirty()) return cancelNow();
    $("cancel-confirm").hidden = false; $("cancel-yes").focus();
  });
  $("cancel-yes").addEventListener("click", cancelNow);
  $("cancel-no").addEventListener("click", function () { $("cancel-confirm").hidden = true; $("cancel").focus(); });
  $("retry").addEventListener("click", load);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) ping(); });
  load();
})();
