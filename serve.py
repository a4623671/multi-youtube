#!/usr/bin/env python3
"""在自己的電腦開監看牆，只用 Python 內建功能，不用另外安裝東西。

Linux：python3 serve.py      Windows：py serve.py
可加連接埠：python3 serve.py 9000

只開給這台電腦（127.0.0.1）。比直接放網站多兩件事：
查 YouTube @帳號 的頻道 ID，以及先查某個網站准不准被嵌入。
"""
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path(__file__).resolve().with_name("index.html")
EXTRA = {"manifest.webmanifest": "application/manifest+json", "icon-192.png": "image/png", "icon-512.png": "image/png", "icon-mask.png": "image/png"}
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
YOUTUBE = "https://www.youtube.com/"
CHANNEL = re.compile(r"(@|c/|user/)[^\s/?#]{1,100}")


def fetch(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-TW,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.headers, r.read(limit).decode("utf-8", "replace")


def channel_from_page(text):
    for pat in (r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"',
                r'"externalId":"(UC[\w-]{22})"', r"channel_id=(UC[\w-]{22})"):
        m = re.search(pat, text)
        if m:
            t = re.search(r'<meta property="og:title" content="([^"]*)"', text)
            return {"id": m[1], "title": html.unescape(t[1]) if t else ""}
    return {"error": "YouTube 有回應，但找不到頻道 ID，請改貼一次頻道 ID。"}


def resolve(name):
    if not CHANNEL.fullmatch(name):
        return {"error": "這不像頻道帳號。"}
    try:
        return channel_from_page(fetch(YOUTUBE + urllib.parse.quote(name, safe="@/"), 3_000_000)[1])
    except urllib.error.HTTPError as e:
        return {"error": f"YouTube 上找不到 {name}，請確認帳號有沒有打錯。" if e.code == 404 else f"YouTube 沒有回應頻道資料（{e.code}）。"}
    except OSError:
        return {"error": "連不上 YouTube，請檢查網路。"}


def framing_allowed(headers, own_origin):
    """看對方的 X-Frame-Options 和 CSP frame-ancestors。有 frame-ancestors 時瀏覽器只看它。"""
    rules = [d.split()[1:] for h in headers.get_all("Content-Security-Policy") or [] for p in h.split(",")
             for d in p.split(";") if d.strip().lower().startswith("frame-ancestors")]
    if rules:
        ok = {"*", own_origin.split(":")[0] + ":", own_origin}
        return all(any(s.lower() in ok for s in r) for r in rules)
    return not any(x.strip().lower() in ("deny", "sameorigin")
                   for h in headers.get_all("X-Frame-Options") or [] for x in h.split(","))


def framecheck(url, own_origin):
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        return {}
    try:
        return {"ok": framing_allowed(fetch(url, 1)[0], own_origin)}
    except urllib.error.HTTPError as e:
        return {"ok": False} if not framing_allowed(e.headers, own_origin) else {}
    except (OSError, ValueError):
        return {}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        host = self.headers.get("Host", "")
        port = self.server.server_port
        if host not in (f"localhost:{port}", f"127.0.0.1:{port}"):
            return self.reply(403, "text/plain", b"")
        url = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        if url.path in ("/", "/index.html"):
            return self.reply(200, "text/html; charset=utf-8", PAGE.read_bytes())
        if url.path[1:] in EXTRA:
            return self.reply(200, EXTRA[url.path[1:]], PAGE.with_name(url.path[1:]).read_bytes())
        # 只回應這一頁自己發的請求，別的網站不能借用
        if url.path.startswith("/api/") and self.headers.get("Sec-Fetch-Site") == "same-origin":
            data = {"/api/resolve": lambda: resolve(q.get("channel", "")),
                    "/api/framecheck": lambda: framecheck(q.get("url", ""), "http://" + host)}.get(url.path)
            if data:
                return self.reply(200, "application/json", json.dumps(data()).encode())
        self.reply(404, "text/plain", b"")

    def reply(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        sys.exit(f"連接埠 {port} 已經有程式在用，換一個試試：serve.py {port + 1}")
    print(f"監看牆：http://localhost:{port}/（按 Ctrl+C 結束）")
    webbrowser.open(f"http://localhost:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
