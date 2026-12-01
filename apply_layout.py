"""Applies the custom PhoneBox layout to %APPDATA%\\PhoneBox\\config.json.

Stop PhoneBox first (it rewrites config.json while running), then run:
    python apply_layout.py
and start PhoneBox again. A backup of the previous config is kept next to it.
"""
import json, os, shutil

CFG = os.path.join(os.environ["APPDATA"], "PhoneBox", "config.json")
APPS = "shell:AppsFolder\\"

SHORTCUTS = [
    ("terminal", "Terminal", "⌨️", "#4b5563", "wt.exe"),
    ("explorer", "Files", "\U0001F4C1", "#e5b84b", "explorer.exe"),
    ("vscode", "VS Code", "\U0001F4DD", "#2f80ed", APPS + "Microsoft.VisualStudioCode"),
    ("antigravity", "Antigravity", "\U0001F680", "#4285f4", APPS + "Google.Antigravity"),
    ("chatgpt", "ChatGPT", "\U0001F4AC", "#10a37f", APPS + "OpenAI.ChatGPT-Desktop_2p2nqsd0c76g0!ChatGPT"),
    ("claude", "Claude", "✳️", "#d97757", APPS + "Claude_pzs8sxrjxfjjc!Claude"),
    ("whatsapp", "WhatsApp", "\U0001F4F1", "#25d366", APPS + "5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App"),
    ("browser", "Browser", "\U0001F310", "#0ea5e9", "https://www.google.com"),
    ("discord", "Discord", "\U0001F3AE", "#5865f2", APPS + "com.squirrel.Discord.Discord"),
    ("genshin", "Genshin", "✨", "#c9a86a", APPS + "{6D809377-6AF0-444B-8957-A3773F02200E}\\HoYoPlay\\launcher.exe"),
    ("snip", "Snip", "✂️", "#14b8a6", "ms-screenclip:"),
    ("taskmgr", "Task Manager", "\U0001F4CA", "#22c55e", "taskmgr.exe"),
    ("mute", "Mute", "\U0001F507", "#f59e0b", "builtin:mute"),
    ("monitoroff", "Screen Off", "\U0001F319", "#6366f1", "builtin:monitor-off"),
]
GRID = [s[0] for s in SHORTCUTS[:12]]

# Uni page: the status script and the "tutorial submitted" keys (long press = undo)
UNI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uni", "uni.ps1")
RUN_UNI = "& ([scriptblock]::Create((Get-Content -Raw -Encoding utf8 '%s'))) " % UNI
PS = "powershell.exe"
PS_ARGS = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%s" ' % UNI
UNI_KEYS = []
for code in ("ICT743", "ICT724"):
    k = code.lower()
    UNI_KEYS += [
        {"id": "tut-" + k, "label": code + " tutorial in", "icon": "✅", "color": "#16a34a",
         "cmd": PS, "args": PS_ARGS + "-Mark " + code, "toggle": False, "longPress": "tut-undo-" + k},
        {"id": "tut-undo-" + k, "label": "Undo " + code, "icon": "↩️", "color": "#64748b",
         "cmd": PS, "args": PS_ARGS + "-Mark " + code + " -Undo", "toggle": False},
    ]


def w(id, type, x, y, ww, h, **options):
    d = {"id": id, "type": type, "x": x, "y": y, "w": ww, "h": h}
    if options:
        d["options"] = options
    return d


def view(id, name, prev="", nxt=""):
    """A Custom HTML widget showing one of gif_server.py's views; prev / next name the page across the panel's
    edge, so a swipe there wraps around."""
    q = "&".join(p for p in ("prev=" + prev if prev else "", "next=" + nxt if nxt else "") if p)
    return w(id, "html", 0, 0, 12, 6, url="http://127.0.0.1:8790/page/%s%s" % (name, "?" + q if q else ""),
             transparent=True)


def page(id, title, icon, widgets):
    return {"id": id, "title": title, "icon": icon, "enabled": True, "widgets": widgets}


PAGES = [
    page("photos", "Photos", "🖼️", [view("photogrid", "photos", prev="genshin")]),
    page("home", "Home", "\U0001F3E0", [
        w("clock", "clock", 0, 0, 8, 3, status=False, weather=True, date=True, align="center"),
        w("ktm", "worldclock", 8, 0, 4, 3, zones=["Kathmandu=Asia/Kathmandu"]),
        w("cpu", "stat", 0, 3, 3, 3, metric="cpu"),
        w("gpu", "stat", 3, 3, 3, 3, metric="gpu"),
        w("ram", "stat", 6, 3, 3, 3, metric="ram"),
        w("net", "stat", 9, 3, 3, 3, metric="net")]),
    page("ai", "AI", "✳️", [
        w("quotas", "quotas", 0, 0, 6, 6, rotate=True, pageSize=1, rotateInterval=8),
        w("sessions", "sessions", 6, 0, 6, 6)]),
    page("procs", "Processes", "⚙️", [
        w("processes", "processes", 0, 0, 7, 3), w("meters", "meters", 7, 0, 5, 6),
        w("pcpu", "stat", 0, 3, 3, 3, metric="cpu"), w("pram", "stat", 3, 3, 4, 3, metric="ram")]),
    page("deck", "Shortcuts", "\U0001F39B️", [
        w("shortcuts", "shortcuts", 0, 0, 12, 6, columns=4, ids=GRID)]),
    page("music", "Music", "\U0001F3B5", [
        w("media", "media", 0, 0, 12, 5),
        w("musickeys", "shortcuts", 0, 5, 12, 1, columns=2, ids=["mute", "monitoroff"])]),
    page("uni", "Uni", "🎓", [
        w("uniweek", "command", 0, 0, 12, 1, title="Trimester", command=RUN_UNI + "-Part week", interval=60),
        w("uni743", "command", 0, 1, 6, 4, title="ICT743", command=RUN_UNI + "-Part unit -Unit ICT743", interval=10),
        w("uni724", "command", 6, 1, 6, 4, title="ICT724", command=RUN_UNI + "-Part unit -Unit ICT724", interval=10),
        w("unikey743", "shortcuts", 0, 5, 6, 1, columns=1, ids=["tut-ict743"]),
        w("unikey724", "shortcuts", 6, 5, 6, 1, columns=1, ids=["tut-ict724"])]),
    page("cozy", "Focus", "☕", [view("focusview", "focus")]),
    page("genshin", "Genshin", "✨", [view("genshinview", "genshin", nxt="photos")]),
]


def night_rule(id, name, days, window):
    return {"id": id, "name": name, "enabled": True, "when": "time", "match": window,
            "then": "night", "days": days, "whileActive": True, "priority": 5}


RULES = [
    night_rule("night-weekday-eve", "Night: weekday evenings", "sun,mon,tue,wed,thu", "22:00-24:00"),
    night_rule("night-weekday-morn", "Night: weekday mornings", "mon,tue,wed,thu,fri", "00:00-08:00"),
    night_rule("night-weekend-eve", "Night: weekend evenings", "fri,sat", "21:00-24:00"),
    night_rule("night-weekend-morn", "Night: weekend mornings", "sat,sun", "00:00-14:00"),
    {"id": "genshin-open", "name": "Genshin page while playing", "enabled": True, "when": "process-running",
     "match": "GenshinImpact", "then": "goto", "page": "genshin", "whileActive": True, "priority": 6},
]

cfg = json.load(open(CFG, encoding="utf-8"))
shutil.copy(CFG, CFG + ".before-custom")

cfg["pages"] = PAGES
cfg["shortcuts"] = [{"id": i, "label": l, "icon": ic, "color": c, "cmd": cmd, "toggle": False}
                    for i, l, ic, c, cmd in SHORTCUTS] + UNI_KEYS
cfg["rules"] = [r for r in cfg.get("rules", []) if not r["id"].startswith(("night-", "genshin-"))] + RULES
cfg["night"]["enabled"] = False  # replaced by the night rules above
cfg["weather"].update(city="Sydney", lat=-33.869, lon=151.209)
cfg["photos"].update(source="folder", folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "photos"))
d = cfg["display"]
d["appearance"] = {**d.get("appearance", {}), "fontScale": 125}
d["keepAwake"] = True
d["standby"] = "off"  # phone stays awake and unlocked; a pattern lock would block waking it after the laptop sleeps
d["standbyGraceSec"] = 30
d["idleReturnSec"] = 1200  # back to the first page after 20 minutes without touches
d["touchGraceSec"] = 0  # page requests (the wrap-around swipe) go at once, not after 20 s without touches
d["minDwellSec"] = 0    # and not 15 s after the last automatic switch
cfg["deviceSerial"] = "ZY22LD6Q6P"  # the moto g55: standby only acts on a chosen phone

json.dump(cfg, open(CFG, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("Applied:", len(PAGES), "pages,", len(SHORTCUTS), "shortcuts,", len(RULES), "rules")



