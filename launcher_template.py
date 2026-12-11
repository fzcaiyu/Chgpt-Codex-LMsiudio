import http.server
import json
import os
import sys
import tkinter  # noqa: F401  (ensures tkinter is bundled)
import urllib.error
import urllib.request

import convert  # noqa: F401
import diagnose  # noqa: F401
import gui_app

ICON_B64 = "__ICON__"
TARGET = "http://127.0.0.1:1234"
SKIP = {"host", "content-length", "connection", "accept-encoding", "transfer-encoding"}


def run_proxy():
    class Handler(http.server.BaseHTTPRequestHandler):
        def _forward(self):
            length = int(self.headers.get("Content-Length", 0) or 0)
            body = self.rfile.read(length) if length else b""
            if body and self.command == "POST" and self.path.rstrip("/").endswith("/responses"):
                payload, _ = convert.convert(json.loads(body.decode("utf-8")))
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers = {k: v for k, v in self.headers.items() if k.lower() not in SKIP}
            req = urllib.request.Request(TARGET + self.path, data=body or None,
                                         headers=headers, method=self.command)
            try:
                with urllib.request.urlopen(req) as resp:
                    status, data = resp.status, resp.read()
                    ctype = resp.headers.get("Content-Type", "application/json")
            except urllib.error.HTTPError as e:
                status, data = e.code, e.read()
                ctype = e.headers.get("Content-Type", "application/json")
            except Exception as e:
                status = 502
                data = json.dumps({"error": {"message": f"LM Studio unreachable: {e}"}}).encode("utf-8")
                ctype = "application/json"
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = _forward
        do_POST = _forward

        def log_message(self, *args):
            pass

    http.server.ThreadingHTTPServer(("127.0.0.1", 4002), Handler).serve_forever()


def run_gui():
    gui_app.ICON_B64 = ICON_B64
    root = tkinter.Tk()
    gui_app.App(root)
    gui_app.first_run_check()
    root.mainloop()


if __name__ == "__main__":
    if "--proxy" in sys.argv:
        run_proxy()
    else:
        run_gui()
