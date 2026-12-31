"""kanban.web: part of the split of board.py."""

import contextlib
import hmac
import io
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .base import BoardError, INFLIGHT, USAGE, card_slug, common_file, git, project_name
from .cards import add_card, add_event, add_start, approve_card, board_cards, digest, edit_card, find_editable, followup_card, hold_card, lead_working, listener_alive, move_card, remove_card
from .config import DEFAULTS, FRAMEWORKS, MODELS, TOOLS, check_setup, load_config, set_session_model, write_config
from .flow import card_stage, pad_blocked, pane_data, pause, resume, waits_on
from .hooks import drop_lead
from .lessons import lessons_accept, lessons_data, lessons_reject
from .metrics import flow_metrics
from .model import Board, shipping_title
from .review import card_diff
from .skillsets import planned, save_skill_sets, skill_sets, starting_context
from .story import card_story
from .tokens import card_tokens


POST_CAP = 64 * 1024
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
STATIC = {"/app.css": "text/css", "/board.js": "text/javascript", "/setup.js": "text/javascript", "/favicon.svg": "image/svg+xml"}

# graphify's own page loads vis-network from unpkg, so /graph (only) gets a looser policy
GRAPH_CSP = ("sandbox allow-scripts; default-src 'self'; script-src 'self' 'unsafe-inline' https://unpkg.com; style-src 'self' 'unsafe-inline'; "
             "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def graph_page(root):
    """Path of graphify's graph.html when graphify is installed and has built it, else ''."""
    page = os.path.join(root, "graphify-out", "graph.html")
    return page if shutil.which("graphify") and os.path.isfile(page) else ""


def title_slug(root, title):
    """The slug of the card with this title, from card_slug over the board in order (as the board API lists them); "" if none."""
    taken, slug = set(), ""
    for n in INFLIGHT + ("Blocked", "Backlog"):
        for c in board_cards(root, n):
            mine = card_slug(c, taken)
            slug = slug or (mine if title and c.title == title else "")
    return slug


def make_server(root, setup):
    """(server, token). After a setup page finishes, server.exit_code is 0 (saved) or 3 (cancelled)."""
    token = secrets.token_urlsafe(16)
    project = project_name(root)  # once: /api/board is polled every 2 s
    lock = threading.Lock()  # ponytail: one global lock is enough for a single-user local page

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *_):
            pass

        def send(self, code, body, kind="application/json", csp=None):
            data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", csp or "default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(data)

        def authed(self):
            return hmac.compare_digest((self.headers.get("X-Token") or "").encode(), token.encode())

        def handle_any(self, post):
            if self.headers.get("Host") not in ("127.0.0.1:%d" % self.server.server_address[1], "localhost:%d" % self.server.server_address[1]):
                return self.send(403, {"error": "bad host"})
            path = urlparse(self.path).path
            if not post and (path == "/" or path in STATIC):
                name, kind = ("setup.html" if setup else "board.html", "text/html") if path == "/" else (path[1:], STATIC[path])
                with open(os.path.join(WEB, name), "rb") as f:
                    return self.send(200, f.read(), kind)
            if not post and path == "/setup" and not setup:  # the Configuration button: same page, board mode (the page reads the token itself)
                with open(os.path.join(WEB, "setup.html"), "rb") as f:
                    return self.send(200, f.read(), "text/html")
            if not post and path == "/graph" and not setup:
                given = (parse_qs(urlparse(self.path).query).get("token") or [""])[0]
                if not hmac.compare_digest(given.encode(), token.encode()):
                    return self.send(403, {"error": "token required"})
                page = graph_page(root)
                if not page:
                    return self.send(404, {"error": "not found"})
                with open(page, "rb") as f:
                    return self.send(200, f.read(), "text/html", GRAPH_CSP)
            if not path.startswith("/api/"):
                return self.send(404, {"error": "not found"})
            if not self.authed():
                return self.send(403, {"error": "token required"})
            try:
                body = {}
                if post:
                    size = int(self.headers.get("Content-Length") or 0)
                    if size < 0 or size > POST_CAP:
                        return self.send(413, {"error": "body too large"})
                    body = json.loads(self.rfile.read(size) or b"{}")
                with contextlib.nullcontext() if urlparse(self.path).path in ("/api/diff", "/api/context") else lock:  # slow and only reading: they must not hold up the board or a ping
                    reply = self.route(urlparse(self.path).path, post, body)
                self.send(*reply)
            except BoardError as e:
                self.send(e.code, {"error": str(e)})
            except Exception as e:
                self.send(400, {"error": "bad request: %s" % e})

        def route(self, path, post, body):
            def setup_payload(fresh):
                config = load_config(root)
                return {"config": config, "tools": TOOLS,
                        "frameworks": [f for f in FRAMEWORKS if f != "bmad" or config["framework"] == "bmad"],  # not offered; a project on it keeps it
                        "models": MODELS, "defaults": DEFAULTS,
                        "project": project, "fresh": fresh,
                        "graphify_available": bool(shutil.which("graphify") or shutil.which("uv") or shutil.which("pipx"))}

            if setup:
                if not post and path == "/api/setup":
                    reply = dict(setup_payload(not os.path.exists(os.path.join(root, ".claude", "kanban.json"))), skill_sets=[], skill_error="")
                    try:
                        reply["skill_sets"] = skill_sets(root)
                    except BoardError as e:  # the rest of setup still works
                        reply["skill_error"] = str(e)
                    return 200, reply
                if post and path == "/api/context":
                    return 200, {"tokens": starting_context(root, planned(root, body["skills_off"], [])[1] if "skills_off" in body else None)}
                if post and path == "/api/ping":
                    server.last_ping = time.monotonic()
                    return 200, {"ok": True}
                if post and path == "/api/save":
                    chosen, tools = check_setup(body)
                    off = body.get("skills_off")
                    if off is not None:
                        save_skill_sets(root, off, [chosen["framework"]] + tools)  # first: a refusal fails the save with nothing written
                    print(json.dumps(dict(write_config(root, chosen), tools=tools, skills_off=off or [])), flush=True)
                    self.finish_with(0)
                    return 200, {"ok": True}
                if post and path == "/api/cancel":
                    self.finish_with(3)
                    return 200, {"ok": True}
            elif path == "/api/config":
                if not post:
                    return 200, dict(setup_payload(False), board=True)
                chosen, _ = check_setup(body)
                old = load_config(root)
                if chosen["framework"] != old.get("framework"):
                    raise BoardError("Change the framework with /kanban setup (it installs the framework's tools)", 409)
                new_model = chosen["models"].get("orchestrator", {}).get("model")
                if new_model and new_model != "inherit" and new_model != old["models"].get("orchestrator", {}).get("model"):
                    set_session_model(root, new_model)  # first: a malformed settings.json fails the save with nothing written
                saved = write_config(root, chosen)
                return 200, {"ok": True, "config": saved}
            elif not post and path == "/api/board":
                data = pane_data(Board(root))
                spent = card_tokens(root, [c["slug"] for c in data["cards"]])
                ship = shipping_title(common_file(root, "kanban-shipping"))
                for c in data["cards"]:
                    c.update(shipping=c["title"] == ship, tokens=spent.get(c["slug"], 0), agent=card_stage("qa" if c["column"] == "QA" else c["phase"])[0])
                return 200, dict(data, project=project, graph=bool(graph_page(root)),
                                  pickable=any(not c.hold for c in Board(root).cards("Backlog")), listener=listener_alive(root), working=lead_working(root))
            elif not post and path == "/api/digest":
                return 200, digest(root, (parse_qs(urlparse(self.path).query).get("since") or ["0"])[0])
            elif not post and path == "/api/metrics":
                if (parse_qs(urlparse(self.path).query).get("head") or [""])[0] == git(root, "log", "-1", "--format=%H", "--", "backlog.md").stdout.strip() != "":
                    return 200, {"same": True}
                return 200, flow_metrics(root)
            elif not post and path == "/api/diff":
                return 200, {"diff": card_diff(root, (parse_qs(urlparse(self.path).query).get("slug") or [""])[0])}
            elif not post and path == "/api/card":
                return 200, card_story(root, (parse_qs(urlparse(self.path).query).get("slug") or [""])[0])
            elif post and path == "/api/move":
                said = move_card(root, str(body.get("title", "")), str(body.get("to", "")),
                                 body.get("from") and str(body["from"]), body.get("reason") and str(body["reason"]),
                                 body.get("before") and str(body["before"]))
                return 200, {"ok": True, "message": said} if said else {"ok": True}
            elif post and path == "/api/approve":
                approve_card(root, str(body.get("slug", "")), str(body.get("gate", "")))
                return 200, {"ok": True}
            elif path == "/api/lessons":
                if not post:
                    return 200, lessons_data(root)
                action, id, text = body.get("action"), body.get("id"), body.get("text")
                if action not in ("accept", "reject") or not isinstance(id, str) or not (text is None or isinstance(text, str)):
                    raise BoardError("bad lesson request")
                if action == "accept":
                    lessons_accept(root, id, text)
                else:
                    lessons_reject(root, id)
                add_event(root, "%sed lesson %s" % (action, id) if action == "accept" else "rejected lesson " + id)
                return 200, {"ok": True}
            elif post and path == "/api/edit":
                said = edit_card(root, str(body.get("slug", "")), body["title"] if isinstance(body.get("title"), str) else None,
                                 body["prompt"] if isinstance(body.get("prompt"), str) else None,
                                 body["was"] if isinstance(body.get("was"), str) else None,
                                 body["accept"] if "accept" in body else None)
                slug = title_slug(root, str(body.get("title") or "").strip())
                reply = {"ok": True}
                if said:
                    reply["message"] = said
                if slug:
                    reply["slug"] = slug
                return 200, reply
            elif post and path == "/api/add":
                title = add_card(root, body.get("title") or "", str(body.get("words") or ""))
                return 200, {"ok": True, "title": title, "slug": title_slug(root, title)}
            elif post and path == "/api/followup":
                return 200, {"ok": True, "title": followup_card(root, str(body.get("slug", "")), body.get("kind"), str(body.get("words") or ""))}
            elif post and path == "/api/hold":
                hold_card(root, str(body.get("slug", "")), str(body.get("note") or ""), bool(body.get("release")),
                          body["title"] if isinstance(body.get("title"), str) else None)
                return 200, {"ok": True}
            elif post and path == "/api/remove":
                remove_card(root, str(body.get("slug", "")), str(body.get("from", "")),
                            body["title"] if isinstance(body.get("title"), str) else None)
                return 200, {"ok": True}
            elif post and path in ("/api/pause", "/api/resume"):
                board, now = Board(root), bool(body.get("now"))
                before = board.state
                with contextlib.redirect_stdout(io.StringIO()):
                    code = pause(board, now) if path == "/api/pause" else resume(board, False)
                after = Board(root).state
                if before != after:
                    add_event(root, path[5:] + (" now" if now else ""))
                if code:
                    message = "Can't resume from here: the board needs a repair. Ask Claude to run /kanban resume."
                elif before == after:
                    message = "Already %s." % after
                else:
                    message = {"pausing": "Pausing. Claude finishes the current card, then stops.",
                               "paused": "Paused. Claude stops at its next step.", "running": "Running."}[after]
                return 200, {"ok": not code, "state": after, "message": message}
            elif post and path == "/api/start":
                board = Board(root)
                code = 0
                held = board.inflight_all()
                if held and (len(held) >= board.limit or board.state != "running"):
                    # at the limit, or a paused/pausing board whose cards need Resume first
                    where = ", ".join(dict.fromkeys(sec for _, sec in held))
                    # a card's Start on a running board waits for a slot; Resume would do nothing there
                    then = "start this card when it ships" if body.get("slug") and board.state == "running" else "use Resume to continue it"
                    return 200, {"ok": False, "state": board.state, "message": "A card is in %s: %s." % (where, then)}
                only = str(body.get("slug") or "")
                if only:  # a card's Start: it goes first, and the board runs only it
                    try:
                        card = find_editable(root, only, "backlog")[4]
                    except BoardError as e:
                        return 200, {"ok": False, "state": board.state, "message": str(e)}
                    dep = waits_on(board, card)
                    why = ("On HOLD. Release it first." if card.hold else 'Waits on "%s" to ship.' % dep if dep
                           else "Its scratchpad says blocked." if pad_blocked(board, card) else "")
                    if why:  # pick would skip it and run another card
                        return 200, {"ok": False, "state": board.state, "message": why}
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = resume(Board(root), False, cards=len(held) + 1)
                    if not code and board.cards("Backlog")[0].title != card.title:  # moved only once the board runs
                        move_card(root, card.title, "backlog-top")
                elif board.state == "paused" or board.cards_left == 0:  # a spent budget reads running but needs a resume
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = resume(board, False)
                    if not code:
                        add_event(root, "resume")
                drop_lead(root)  # nothing is in flight: a lock left by a shipped card owns nothing
                after = Board(root).state
                if code:
                    return 200, {"ok": False, "state": after,
                                 "message": "Can't resume from here: the board needs a repair. Ask Claude to run /kanban resume."}
                add_event(root, 'start (the user pressed Start on "%s": run only that card; run /kanban start)' % card.title if only
                          else "start (the user asked to start the board: run /kanban start)")
                sid, live = add_start(root), listener_alive(root)
                return 200, {"ok": True, "state": after, "start": sid, "listener": live,
                             "message": "Starting: an open Claude Code session in this project is picking up the next card." if live else
                             "No Claude Code session with the board mod is open in this project. Open one (run claude in this folder) and it starts, or run /kanban start there."}
            return 404, {"error": "not found"}

        def finish_with(self, code):
            self.server.exit_code = code
            threading.Thread(target=self.server.shutdown, daemon=True).start()

        def do_GET(self):
            self.handle_any(False)

        def do_POST(self):
            self.handle_any(True)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.exit_code = None  # set by save (0) or cancel (3)
    server.last_ping = time.monotonic()
    return server, token


def pid_file(root):
    return os.path.join(root, ".claude", "kanban-web.pid")


def live_pid(root):
    """The pid of this repo's running board server; ValueError or OSError when there is none."""
    with open(pid_file(root)) as f:
        pid = int(f.read())
    try:
        with open("/proc/%d/cmdline" % pid) as f:  # Linux: a small container has no ps
            command = f.read()
    except OSError:
        command = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout
    if "board.py" not in command:
        raise ValueError("stale pid")
    return pid


def url_file(root):
    return os.path.join(root, ".claude", "kanban-web.url")


def web_url(root, open_browser=False):
    """Prints the running board server's URL and returns 0; returns 1 with no output when none runs.
    open_browser also opens it, unless KANBAN_NO_BROWSER is set."""
    try:
        live_pid(root)
        with open(url_file(root)) as f:
            url = f.read().strip()
    except (OSError, ValueError):
        return 1
    if not url:
        return 1
    print(url, flush=True)
    if open_browser and not os.environ.get("KANBAN_NO_BROWSER"):
        webbrowser.open(url)
    return 0


SETUP_IDLE = 300  # seconds without a ping from the open page


def wait_setup(srv):
    """Block until the setup page saves or cancels (0 or 3), or no ping came for SETUP_IDLE seconds (shut down, 3)."""
    while srv.exit_code is None and time.monotonic() - srv.last_ping <= SETUP_IDLE:
        time.sleep(0.1)
    if srv.exit_code is None:
        srv.exit_code = 3
    srv.shutdown()
    return srv.exit_code


def serve(root, args):
    if args == ["stop"]:
        try:
            pid = live_pid(root)
            os.kill(pid, signal.SIGTERM)
            print("Stopped the web board.")
        except (OSError, ValueError):
            print("No web board is running.")
        for f in (pid_file(root), url_file(root)):
            with contextlib.suppress(OSError):
                os.remove(f)
        return 0
    if args not in ([], ["--setup"]):
        print(USAGE)
        return 64
    setup = bool(args)
    if not setup:
        Board(root)  # no board, no page
        with contextlib.suppress(OSError, ValueError):
            print("A board server is already running (pid %d). Run /kanban web stop first." % live_pid(root), file=sys.stderr)
            return 1
    server, token = make_server(root, setup)
    url = "http://127.0.0.1:%d/?token=%s" % (server.server_address[1], token)
    if not setup:
        os.makedirs(os.path.dirname(pid_file(root)), exist_ok=True)
        with open(pid_file(root), "w") as f:
            f.write(str(os.getpid()))
        fd = os.open(url_file(root), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(url)
        os.chmod(url_file(root), 0o600)
    print(url, flush=True)
    if os.environ.get("KANBAN_NO_BROWSER") != "1":
        webbrowser.open(url)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        if setup:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            return wait_setup(server)
        server.serve_forever()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        server.server_close()
        if not setup:
            for f in (pid_file(root), url_file(root)):
                with contextlib.suppress(OSError):
                    os.remove(f)
    return 3 if setup else 0
