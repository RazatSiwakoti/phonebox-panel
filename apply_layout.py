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


def page(id, title, icon, widgets):
    return {"id": id, "title": title, "icon": icon, "enabled": True, "widgets": widgets}


PAGES = [
    page("photos", "Photos", "\U0001F5BC️", [
        w("photos", "photos", 0, 0, 12, 6, interval=20, fit="cover", shuffle=True)]),
    page("home", "Home", "\U0001F3E0", [
        w("clock", "clock", 0, 0, 8, 3, status=False, weather=True, date=True, align="center"),
        w("ktm", "worldclock", 8, 0, 4, 3, zones=["Kathmandu=Asia/Kathmandu"]),
        w("cpu", "stat", 0, 3, 3, 3, metric="cpu"),
        w("gpu", "stat", 3, 3, 3, 3, metric="gpu"),
        w("ram", "stat", 6, 3, 3, 3, metric="ram"),
        w("net", "stat", 9, 3, 3, 3, metric="net")]),
    page("ai", "AI quotas", "✳️", [
        w("quotas", "quotas", 0, 0, 12, 6, rotate=True, pageSize=2, rotateInterval=8)]),
    page("work", "Sessions", "\U0001F916", [
        w("sessions", "sessions", 0, 0, 7, 6), w("github", "github", 7, 0, 5, 6)]),
    page("procs", "Processes", "⚙️", [
        w("processes", "processes", 0, 0, 7, 6), w("meters", "meters", 7, 0, 5, 6)]),
    page("deck", "Shortcuts", "\U0001F39B️", [
        w("shortcuts", "shortcuts", 0, 0, 12, 6, columns=4, ids=GRID)]),
    page("music", "Music", "\U0001F3B5", [
        w("media", "media", 0, 0, 12, 5),
        w("musickeys", "shortcuts", 0, 5, 12, 1, columns=2, ids=["mute", "monitoroff"])]),
    page("uni", "Uni", "\U0001F393", [
        w("uniweek", "command", 0, 0, 5, 6, title="This week", command=RUN_UNI + "-Part week", interval=300),
        w("unitasks", "command", 5, 0, 7, 5, title="Tutorials & assessments", command=RUN_UNI + "-Part tasks", interval=60),
        w("unikeys", "shortcuts", 5, 5, 7, 1, columns=2, ids=["tut-ict743", "tut-ict724"])]),
    page("cozy", "Work mode", "☕", [
        w("pomodoro", "pomodoro", 0, 0, 5, 6),
        w("cozygif", "image", 5, 0, 7, 6, url="", fit="cover", caption="")]),
    page("genshin", "Genshin", "✨", [
        w("genshingif", "image", 0, 0, 7, 4, url="", fit="cover", caption=""),
        w("dailies", "checklist", 7, 0, 5, 6, title="Dailies", daily=True,
          items=["Daily commissions", "Spend resin", "Expeditions", "Teapot currency", "HoYoLAB check-in"]),
        w("genshinmedia", "media", 0, 4, 7, 2)]),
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
d["appearance"] = {**d.get("appearance", {}), "fontScale": 150}
d["keepAwake"] = True
d["standby"] = "power"  # phone sleeps when the laptop stops powering USB, wakes when it is back
d["standbyGraceSec"] = 30

json.dump(cfg, open(CFG, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("Applied:", len(PAGES), "pages,", len(SHORTCUTS), "shortcuts,", len(RULES), "rules")
