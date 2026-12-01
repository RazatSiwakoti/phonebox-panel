"""Starts PhoneBox and the GIF helper if either is not running.

Run by the "PhoneBox keep running" scheduled task: at sign-in, after the PC wakes from sleep, and every
5 minutes. It checks whether each one answers on its local port, so it never starts a second copy.
"""
import os, socket, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.join(os.environ["LOCALAPPDATA"], "PhoneBox", "app", "PhoneBoxAgent.exe")
PYTHONW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
DETACHED = 0x00000008 | 0x00000200 | 0x08000000  # detached, new process group, no window


def listening(port):
    with socket.socket() as s:
        s.settimeout(2)
        return s.connect_ex(("127.0.0.1", port)) == 0


if not listening(8765) and os.path.exists(AGENT):
    subprocess.Popen([AGENT], cwd=os.path.dirname(AGENT), creationflags=DETACHED, close_fds=True)
if not listening(8790):
    subprocess.Popen([PYTHONW, os.path.join(HERE, "gif_server.py")], cwd=HERE, creationflags=DETACHED, close_fds=True)
