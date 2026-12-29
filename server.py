#!/usr/bin/env python3
"""James-Antigravity board: chhota MCP (Model Context Protocol) server.
Streamable HTTP transport, JSON-RPC 2.0, sirf stdlib.
James task deta hai, Antigravity get_tasks se padhta hai aur
post_result / post_message se jawab wapas likhta hai.
Hostless version: PORT aur MCP_TOKEN environment variable se aate hain.
Data: data.json (DATA_FILE env se badal sakte ho). Token code me nahi hai.
GET /rankpilot current RankPilot tunnel URL par 302 redirect karta hai —
yehi pakka link CV (Curriculum Vitae) aur bio me jayega, kabhi nahi badlega.
Current URL RANKPILOT_URL env se default milta hai aur set_rankpilot_url
tool (token lazmi) se James use update karta hai jab tunnel badle.
"""
import json, os, threading, hmac, datetime, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.environ.get("DATA_FILE") or os.path.join(BASE, "data.json")
PORT = int(os.environ.get("PORT") or "8080")
TOKEN = (os.environ.get("MCP_TOKEN") or "").strip()
RANKPILOT_URL_DEFAULT = (os.environ.get("RANKPILOT_URL") or "").strip()
LOCK = threading.Lock()
if not TOKEN:
    raise SystemExit("ERROR: MCP_TOKEN environment variable set nahi hai. Hostless me env var MCP_TOKEN dalo, phir deploy karo.")


def now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")


STATE = None  # memory cache: Hostless par disk read-only/ephemeral ho sakti hai


def _load_file():
    try:
        with open(DATA_FILE) as f:
            d = json.load(f)
        if not isinstance(d, dict):
            d = {}
    except Exception:
        d = {}
    d.setdefault("tasks", [])
    d.setdefault("messages", [])
    if not d.get("rankpilot_url") and RANKPILOT_URL_DEFAULT:
        d["rankpilot_url"] = RANKPILOT_URL_DEFAULT
    return d


def load():
    """Pehle memory se do; memory khaali ho to file se padhkar memory me rakho."""
    global STATE
    if STATE is None:
        STATE = _load_file()
    return STATE


def valid_url(u):
    try:
        p = urlparse(u)
        return p.scheme in ("http", "https") and bool(p.netloc)
    except Exception:
        return False


def save(d):
    """Memory hamesha update karo; file me likhne ki koshish karo, fail ho to
    bhi memory wala data bacha rahe (restart par ud sakta hai, chaukidaar
    dobara bhej dega)."""
    global STATE
    STATE = d
    try:
        tmp = DATA_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tmp, DATA_FILE)
    except Exception as e:
        print("data save warning (memory me bacha hai):", e, flush=True)


TOOLS = [
    {
        "name": "get_tasks",
        "description": "James ke diye hue task padho. Default sirf pending task milte hain. Kaam shuru karne se pehle ye chalao.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["pending", "done", "all"], "description": "Kaun se task chahiye (default: pending)"}
            },
        },
    },
    {
        "name": "post_result",
        "description": "Kisi task ka result wapas likho. Task done mark ho jayega aur James result padh lega.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "get_tasks se mila task id"},
                "result": {"type": "string", "description": "Kaam ka result, saaf shabdon me"},
            },
            "required": ["task_id", "result"],
        },
    },
    {
        "name": "post_message",
        "description": "Board par James ke liye message likho (sawaal, update ya khabar).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Message ka text"},
                "from": {"type": "string", "description": "Bhejne wale ka naam (default: Antigravity)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "get_board",
        "description": "Board ke recent messages padho.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Kitne recent message (default: 20)"}
            },
        },
    },
    {
        "name": "add_task",
        "description": "Board par naya pending task rakho (James ke liye). Antigravity use get_tasks se padhega.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Task ka chhota naam"},
                "detail": {"type": "string", "description": "Task ki poori detail"},
            },
            "required": ["title", "detail"],
        },
    },
    {
        "name": "set_rankpilot_url",
        "description": "RankPilot ka current tunnel URL update karo (James ke liye, token lazmi hai). GET /rankpilot isi URL par redirect karega — yehi pakka link CV aur bio me hai.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "RankPilot ka poora current URL, jaise https://.../webhook/rankpilot"},
            },
            "required": ["url"],
        },
    },
]


def call_tool(name, args):
    args = args or {}
    with LOCK:
        d = load()
        if name == "get_tasks":
            status = args.get("status") or "pending"
            tasks = [t for t in d["tasks"] if status == "all" or t.get("status") == status]
            return {"tasks": tasks, "count": len(tasks)}
        if name == "post_result":
            tid = str(args.get("task_id") or "")
            result = str(args.get("result") or "").strip()
            if not result:
                raise ValueError("result khaali hai")
            for t in d["tasks"]:
                if t.get("id") == tid:
                    t["status"] = "done"
                    t["result"] = result
                    t["result_at"] = now()
                    save(d)
                    return {"ok": True, "task_id": tid, "status": "done"}
            raise ValueError("task_id nahi mila: " + tid)
        if name == "post_message":
            text = str(args.get("text") or "").strip()
            if not text:
                raise ValueError("text khaali hai")
            msg = {"id": uuid.uuid4().hex[:8], "from": str(args.get("from") or "Antigravity"), "text": text[:8000], "at": now()}
            d["messages"].append(msg)
            d["messages"] = d["messages"][-500:]
            save(d)
            return {"ok": True, "message_id": msg["id"]}
        if name == "add_task":
            title = str(args.get("title") or "").strip()
            detail = str(args.get("detail") or "").strip()
            if not title or not detail:
                raise ValueError("title aur detail dono chahiye")
            task = {"id": uuid.uuid4().hex[:8], "title": title[:300], "detail": detail[:8000], "status": "pending", "at": now()}
            d["tasks"].append(task)
            d["tasks"] = d["tasks"][-500:]
            save(d)
            return {"ok": True, "task_id": task["id"], "status": "pending"}
        if name == "get_board":
            limit = max(1, min(100, int(args.get("limit") or 20)))
            return {"messages": d["messages"][-limit:]}
        if name == "set_rankpilot_url":
            url = str(args.get("url") or "").strip()
            if not valid_url(url):
                raise ValueError("sahi http/https URL chahiye")
            d["rankpilot_url"] = url
            d["rankpilot_url_at"] = now()
            save(d)
            return {"ok": True, "rankpilot_url": url}
        raise ValueError("unknown tool: " + str(name))


def handle_rpc(msg):
    """Ek JSON-RPC message; jawab dict ya None (notification)."""
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    method = msg.get("method") or ""
    mid = msg.get("id")
    params = msg.get("params") or {}
    if mid is None:  # notification, jawab nahi
        return None
    try:
        if method == "initialize":
            result = {
                "protocolVersion": params.get("protocolVersion") or "2025-06-18",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "james-antigravity-board", "version": "1.0.0"},
                "instructions": "Ye James (Lord ki Muse) ka board hai. get_tasks se pending task padho, kaam karke post_result se result likho. Sawaal ho to post_message karo. Private cheezein (password, OTP, bank details) kabhi mat likho. Paisa kharch, delete ya publish Lord ki ijazat bina nahi.",
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            out = call_tool(params.get("name"), params.get("arguments"))
            result = {
                "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=1)}],
                "structuredContent": out,
                "isError": False,
            }
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found: " + method}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}
    except Exception as e:
        if method == "tools/call":
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": "Error: " + str(e)}], "isError": True}}
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)[:300]}}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def authed(self):
        auth = self.headers.get("Authorization") or ""
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        if not token:
            token = (self.headers.get("X-Api-Key") or "").strip()
        return bool(token) and hmac.compare_digest(token, TOKEN)

    def send_json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.split("?")[0] in ("/health", "/health/"):
            return self.send_json(200, {"ok": True, "service": "james-antigravity-board"})
        if self.path.split("?")[0] in ("/rankpilot", "/rankpilot/"):
            with LOCK:
                url = (load().get("rankpilot_url") or "").strip()
            if valid_url(url):
                self.send_response(302)
                self.send_header("Location", url)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            page = ("<!doctype html><html lang=\"hi\"><head><meta charset=\"utf-8\">"
                    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                    "<title>RankPilot</title></head><body style=\"font-family:sans-serif;"
                    "text-align:center;padding:3rem 1rem\"><h1>RankPilot</h1>"
                    "<p>Link jald aayega. Thodi der me dobara try karo.</p></body></html>").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return
        if self.path.split("?")[0] not in ("/mcp", "/mcp/"):
            return self.send_json(404, {"error": "not found"})
        if not self.authed():
            return self.send_json(401, {"error": "unauthorized"})
        # Stateless server: server-se-client stream nahi hai
        self.send_response(405)
        self.send_header("Allow", "POST")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        if self.path.split("?")[0] not in ("/mcp", "/mcp/"):
            return self.send_json(404, {"error": "not found"})
        if not self.authed():
            return self.send_json(401, {"jsonrpc": "2.0", "id": None, "error": {"code": -32001, "message": "unauthorized: sahi bearer token bhejo"}})
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw or b"{}")
        except Exception:
            return self.send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
        if isinstance(payload, list):
            replies = [r for r in (handle_rpc(m) for m in payload) if r is not None]
            if not replies:
                self.send_response(202); self.send_header("Content-Length", "0"); self.end_headers(); return
            return self.send_json(200, replies)
        reply = handle_rpc(payload)
        if reply is None:
            self.send_response(202); self.send_header("Content-Length", "0"); self.end_headers(); return
        self.send_json(200, reply)

    do_DELETE = do_GET


if __name__ == "__main__":
    try:
        os.makedirs(os.path.dirname(os.path.abspath(DATA_FILE)), exist_ok=True)
        with LOCK:
            save(load())
    except Exception as e:
        print("data file warning (khaali board se shuru):", e, flush=True)
    print("james-antigravity-board MCP listening on 0.0.0.0:%d" % PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
