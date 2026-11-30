"""Serves the gifs/ folder to the phone over the USB cable, for PhoneBox's Image widgets.

  http://127.0.0.1:8790/genshin/1  -> the 1st image in gifs/genshin (sorted by name), /2 the 2nd, ...
  http://127.0.0.1:8790/work/1     -> the 1st image in gifs/work

Listens on this PC only (127.0.0.1) and keeps an "adb reverse tcp:8790" rule on the USB phone, so the
phone reaches it through the cable. Nothing is exposed to the network. Started at login by the
"PhoneBox GIFs" shortcut in the Startup folder.
"""
import os, subprocess, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = 8790
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gifs")
TYPES = {".gif": "image/gif", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
ADB = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk", "platform-tools", "adb.exe")
NOWIN = 0x08000000  # CREATE_NO_WINDOW


def images(folder):
    d = os.path.join(ROOT, folder)
    if not os.path.isdir(d):
        return []
    return sorted(f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in TYPES)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if len(parts) != 2 or parts[0] not in ("genshin", "work") or not parts[1].isdigit():
            return self.send_error(404)
        files = images(parts[0])
        n = int(parts[1])
        if not files:
            return self.send_error(404, "folder is empty")
        name = files[(n - 1) % len(files)]  # fewer files than spots: reuse them
        path = os.path.join(ROOT, parts[0], name)
        with open(path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", TYPES[os.path.splitext(name)[1].lower()])
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def keep_reverse():
    while True:
        try:
            have = subprocess.run([ADB, "reverse", "--list"], capture_output=True, text=True, timeout=10,
                                  creationflags=NOWIN).stdout
            if "tcp:%d" % PORT not in have:
                subprocess.run([ADB, "reverse", "tcp:%d" % PORT, "tcp:%d" % PORT], capture_output=True, timeout=10,
                               creationflags=NOWIN)
        except Exception:
            pass
        time.sleep(20)


if __name__ == "__main__":
    threading.Thread(target=keep_reverse, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
