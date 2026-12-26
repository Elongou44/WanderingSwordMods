# -*- coding: utf-8 -*-
"""Desktop overlay for ChestRadar. Reads radar.txt and shows nearest chest distance/direction.
Always-on-top, semi-transparent, draggable. Does not touch the game."""
import os
import sys
import ctypes
import subprocess
import tkinter as tk
from tkinter import font

if getattr(sys, "frozen", False):
    # packaged exe: radar.txt sits next to the exe (mod folder)
    RADAR = os.path.join(os.path.dirname(sys.executable), "radar.txt")
else:
    RADAR = r"D:/Game/SteamLibrary/steamapps/common/Wandering Sword/Wandering_Sword/Binaries/Win64/ue4ss/Mods/ChestRadar/radar.txt"

# single instance: exit silently if an overlay is already running
_MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "ChestRadarOverlay_SingleInstance")
if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
    sys.exit(0)

GAME_EXE = "JH-Win64-Shipping.exe"

def game_running():
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq " + GAME_EXE, "/NH"],
            creationflags=0x08000000,  # CREATE_NO_WINDOW
            stderr=subprocess.DEVNULL,
        )
        return GAME_EXE.encode() in out
    except Exception:
        return True  # detection failure: keep the overlay alive

root = tk.Tk()
root.title("ChestRadar")
# always on top, no border, transparent
root.attributes("-topmost", True)
root.overrideredirect(True)
root.attributes("-alpha", 0.82)
# place top-center-ish
root.geometry("+600+120")

big = font.Font(family="Microsoft YaHei", size=26, weight="bold")
small = font.Font(family="Microsoft YaHei", size=12)

frame = tk.Frame(root, bg="#1a1a1a", padx=14, pady=8)
frame.pack()
lbl = tk.Label(frame, text="宝箱雷达 待机...", font=big, fg="#ffd21f", bg="#1a1a1a")
lbl.pack()
sub = tk.Label(frame, text="", font=small, fg="#bbbbbb", bg="#1a1a1a")
sub.pack()

# drag support
def start_drag(e):
    root._dx = e.x; root._dy = e.y
def drag(e):
    root.geometry(f"+{e.x_root-root._dx}+{e.y_root-root._dy}")
root.bind("<ButtonPress-1>", start_drag)
root.bind("<B1-Motion>", drag)
root.bind("<Double-Button-1>", lambda e: root.destroy())  # double-click to close

_seen_game = [False]
_tick = [0]

def read():
    # Auto-close once the game has exited (only after it was seen running once,
    # so launching the overlay before the game is still fine).
    _tick[0] += 1
    if _tick[0] % 2 == 0:
        try:
            running = game_running()
            if running:
                _seen_game[0] = True
            elif _seen_game[0]:
                root.destroy()
                return
        except Exception:
            pass
    # Always reschedule first, so ANY exception can never stop the refresh loop.
    root.after(500, read)
    try:
        with open(RADAR, "r", encoding="utf-8", errors="replace") as f:
            lines = [x.strip() for x in f if x.strip()]
        if not lines:
            lbl.config(text="宝箱雷达 待机...")
            sub.config(text="")
            return
        head = lines[0]
        if head.startswith("NEAR="):
            parts = head.split()
            raw = parts[0].split("=", 1)[1]
            cnt = ""
            for p in parts:
                if p.startswith("COUNT="):
                    cnt = p.split("=", 1)[1]
            if raw == "-":
                lbl.config(text="本区域无宝箱")
            else:
                dist_cm = int(raw)
                dist = f"{dist_cm/100:.1f}"  # UE units are centimeters -> meters
                arrow = parts[1] if len(parts) > 1 else ""
                lbl.config(text=f"宝箱 {dist}m {arrow}")
            sub.config(text=f"附近 {cnt} 个  |  双击关闭")
        else:
            lbl.config(text=head[:40])
            sub.config(text="\n".join(lines[1:3]))
    except Exception:
        lbl.config(text="宝箱雷达 重连中...")
        sub.config(text="")

root.after(500, read)
root.mainloop()
