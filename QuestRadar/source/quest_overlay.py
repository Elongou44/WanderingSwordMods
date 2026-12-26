# -*- coding: utf-8 -*-
"""Desktop overlay for QuestRadar. Resizable, scrollable, collapsible per-map list.
Two tabs: available side quests and in-progress side quests, both grouped by map.
Quest source is shown by color. Current/nearest map is pinned above the list."""
import os
import sys
import ctypes
import subprocess
import tkinter as tk
from tkinter import font

if getattr(sys, "frozen", False):
    RADAR = os.path.join(os.path.dirname(sys.executable), "quest_radar.txt")
else:
    RADAR = r"D:/Game/SteamLibrary/steamapps/common/Wandering Sword/Wandering_Sword/Binaries/Win64/ue4ss/Mods/QuestRadar/quest_radar.txt"
LAYOUT = os.path.join(os.path.dirname(RADAR), "overlay_layout.txt")

_MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "QuestRadarOverlay_SingleInstance")
if ctypes.windll.kernel32.GetLastError() == 183:
    sys.exit(0)

GAME_EXE = "JH-Win64-Shipping.exe"
F_NPC = "#e6e6e6"
F_DESC = "#ffd21f"
F_ASSET = "#8fd3ff"
F_BLOCK = "#a9a9a9"
SRC_COLOR = {"npc": F_NPC, "desc": F_DESC, "asset": F_ASSET, "repeat": "#c792ea"}

def game_running():
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq " + GAME_EXE, "/NH"],
            creationflags=0x08000000,
            stderr=subprocess.DEVNULL,
        )
        return GAME_EXE.encode() in out
    except Exception:
        return True

def load_layout():
    try:
        with open(LAYOUT, "r", encoding="utf-8", errors="replace") as f:
            p = f.read().strip().split()
        w, h, x, y = [int(v) for v in p[:4]]
        if 220 <= w <= 1200 and 160 <= h <= 900:
            return w, h, x, y
    except Exception:
        pass
    return 320, 300, 600, 200

def save_layout():
    try:
        with open(LAYOUT, "w", encoding="utf-8") as f:
            f.write(f"{root.winfo_width()} {root.winfo_height()} {root.winfo_x()} {root.winfo_y()}\n")
    except Exception:
        pass

WIN_W, WIN_H, WIN_X, WIN_Y = load_layout()
BG = "#1a1a1a"
FG = "#ffd21f"
FG2 = "#e6e6e6"
FG3 = "#a9a9a9"
PINBG = "#242424"

root = tk.Tk()
root.title("QuestRadar")
root.attributes("-topmost", True)
root.overrideredirect(True)
root.attributes("-alpha", 0.75)
root.geometry(f"{WIN_W}x{WIN_H}+{WIN_X}+{WIN_Y}")

f_title = font.Font(family="Microsoft YaHei", size=11, weight="bold")
f_row = font.Font(family="Microsoft YaHei", size=10, weight="bold")
f_body = font.Font(family="Microsoft YaHei", size=9)
f_tiny = font.Font(family="Microsoft YaHei", size=8)

# header: checkable category filters, drag handle on empty area
header = tk.Frame(root, bg=BG, padx=9, pady=5)
header.pack(fill="x", side="top")
tab_avail = tk.Label(header, text="☑ 可接 0", font=f_title, fg=FG, bg="#333333", padx=6, pady=1, cursor="hand2")
tab_avail.pack(side="left")
tab_wip = tk.Label(header, text="☐ 进行中 0", font=f_title, fg=FG3, bg=BG, padx=6, pady=1, cursor="hand2")
tab_wip.pack(side="left", padx=(4, 0))
tab_blocked = tk.Label(header, text="☐ 未达 0", font=f_title, fg=FG3, bg=BG, padx=6, pady=1, cursor="hand2")
tab_blocked.pack(side="left", padx=(4, 0))
toggle_all = tk.Label(header, text="全部展开", font=f_tiny, fg="#8fd3ff", bg=BG, cursor="hand2")
toggle_all.pack(side="right")

# filter bar: only mouse-through; unmet tasks live in a separate tab so 可接 stays clean.
filter_bar = tk.Frame(root, bg=BG, padx=9, pady=0)
filter_bar.pack(fill="x", side="top")
passthrough_btn = tk.Label(filter_bar, text="☐ 鼠标穿透", font=f_tiny, fg=FG3, bg=BG, cursor="hand2")
passthrough_btn.pack(side="left")
pin_blocked = tk.Label(filter_bar, text="☐ 置顶显示本图未达", font=f_tiny, fg=FG3, bg=BG, cursor="hand2")
pin_blocked.pack(side="left", padx=(10, 0))
repeat_btn = tk.Label(filter_bar, text="☐ 显示可重复", font=f_tiny, fg=FG3, bg=BG, cursor="hand2")
repeat_btn.pack(side="left", padx=(10, 0))

# pinned current-map box
pinned = tk.Frame(root, bg=PINBG, padx=9, pady=4)
pinned.pack(fill="x", side="top")
pinned_title = tk.Label(pinned, text="当前地图：-", font=f_row, fg=FG, bg=PINBG, anchor="w")
pinned_title.pack(fill="x")
pinned_scroll = tk.Frame(pinned, bg=PINBG)
pinned_scroll.pack(fill="x")
pinned_vsb = tk.Scrollbar(pinned_scroll, orient="vertical", width=8)
pinned_canvas = tk.Canvas(pinned_scroll, bg=PINBG, highlightthickness=0, bd=0, height=1, yscrollcommand=pinned_vsb.set)
pinned_vsb.pack(side="right", fill="y")
pinned_canvas.pack(side="left", fill="both", expand=True)
pinned_body = tk.Frame(pinned_canvas, bg=PINBG)
_pin_win = pinned_canvas.create_window((0, 0), window=pinned_body, anchor="nw")
PIN_VISIBLE_ROWS = 3                   # pinned box shows 3 text rows; overflow scrolls
PIN_ROW_H = 24
PIN_MAX_H = PIN_VISIBLE_ROWS * PIN_ROW_H

def _on_pinned_body_cfg(e=None):
    pinned_canvas.configure(scrollregion=pinned_canvas.bbox("all"))
    h = min(PIN_MAX_H, max(1, pinned_body.winfo_reqheight()))
    pinned_canvas.configure(height=h)

def _on_pinned_canvas_cfg(e):
    pinned_canvas.itemconfigure(_pin_win, width=e.width)
    wl = max(120, e.width - 20)
    for lb in _pinned_labels:
        try:
            lb.config(wraplength=wl)
        except Exception:
            pass
pinned_body.bind("<Configure>", _on_pinned_body_cfg)
pinned_canvas.bind("<Configure>", _on_pinned_canvas_cfg)

# footer (packed before scroll area so it is never squeezed out)
footer = tk.Frame(root, bg=BG, padx=9, pady=3)
footer.pack(fill="x", side="bottom", before=pinned)
grip = tk.Label(footer, text="↘ 缩放", font=f_tiny, fg="#ffffff", bg="#333333", relief="raised", padx=6, cursor="sizing")
grip.pack(side="right")
legend = tk.Frame(footer, bg=BG)
legend.pack(side="right", padx=(0, 5))
for txt, col in (("●", F_NPC), ("●", F_DESC), ("●", F_ASSET)):
    tk.Label(legend, text=txt, font=f_tiny, fg=col, bg=BG).pack(side="left")
sub = tk.Label(footer, text="", font=f_tiny, fg=FG3, bg=BG, anchor="w")
sub.pack(side="left")

# scroll area
body_wrap = tk.Frame(root, bg=BG)
body_wrap.pack(fill="both", expand=True, padx=(9, 0), pady=(0, 2))
canvas = tk.Canvas(body_wrap, bg=BG, highlightthickness=0, bd=0)
vsb = tk.Scrollbar(body_wrap, orient="vertical", command=canvas.yview, width=10)
canvas.configure(yscrollcommand=vsb.set)
vsb.pack(side="right", fill="y")
canvas.pack(side="left", fill="both", expand=True)
inner = tk.Frame(canvas, bg=BG)
_win = canvas.create_window((0, 0), window=inner, anchor="nw")
_quest_labels = []
_pinned_labels = []

def _on_inner_configure(e):
    canvas.configure(scrollregion=canvas.bbox("all"))
inner.bind("<Configure>", _on_inner_configure)

def _on_canvas_configure(e):
    canvas.itemconfigure(_win, width=e.width)
    wl = max(120, root.winfo_width() - 48)
    for lb in _quest_labels:
        try:
            lb.config(wraplength=wl)
        except Exception:
            pass
canvas.bind("<Configure>", _on_canvas_configure)

def _is_descendant(w, ancestor):
    while w is not None:
        if w == ancestor:
            return True
        try:
            w = w.master
        except Exception:
            return False
    return False

def _on_wheel(e):
    try:
        w = root.winfo_containing(e.x_root, e.y_root)
        step = int(-e.delta / 120)
        if w is not None and _is_descendant(w, pinned_scroll):
            pinned_canvas.yview_scroll(step, "units")
        else:
            canvas.yview_scroll(step, "units")
    except Exception:
        pass
canvas.bind_all("<MouseWheel>", _on_wheel)

# drag / close / resize
def start_drag(e):
    root._dx = e.x_root - root.winfo_x()
    root._dy = e.y_root - root.winfo_y()
def drag(e):
    root.geometry(f"+{e.x_root-root._dx}+{e.y_root-root._dy}")
def end_drag(e=None):
    save_layout()
def close(e=None):
    save_layout()
    root.destroy()
for w in (header, filter_bar, footer, sub, pinned_title):
    w.bind("<ButtonPress-1>", start_drag)
    w.bind("<B1-Motion>", drag)
    w.bind("<ButtonRelease-1>", end_drag)
    w.bind("<Double-Button-1>", close)
pinned_title.config(cursor="hand2")
def toggle_pinned_section(e=None):
    pinned_collapsed[0] = not pinned_collapsed[0]
    if pinned_collapsed[0]:
        pinned_scroll.pack_forget()
    else:
        pinned_scroll.pack(fill="x")
    _pinned_sig[0] = None
    _show_active(False)
    return "break"
pinned_title.bind("<Button-1>", toggle_pinned_section)
def start_resize(e):
    root._rw, root._rh = root.winfo_width(), root.winfo_height()
    root._rx, root._ry = e.x_root, e.y_root
def do_resize(e):
    w = max(260, min(1200, root._rw + e.x_root - root._rx))
    h = max(200, min(900, root._rh + e.y_root - root._ry))
    root.geometry(f"{int(w)}x{int(h)}+{root.winfo_x()}+{root.winfo_y()}")
grip.bind("<ButtonPress-1>", start_resize)
grip.bind("<B1-Motion>", do_resize)
grip.bind("<ButtonRelease-1>", end_drag)
root.protocol("WM_DELETE_WINDOW", close)

# state
CATS = ("avail", "wip", "blocked")
CAT_LABEL = {"avail": "可接", "wip": "进行中", "blocked": "未达"}
selected_cats = {"avail"}               # any combination of avail / wip / blocked
_tab_counts = {"avail": "0", "wip": "0", "blocked": "0"}
expanded = {}                          # key: "tab\x00mapname" -> bool
_blocked_total = [0]
pin_blocked_on = [False]               # show this map's blocked items in pinned box even without 未达
pinned_collapsed = [False]             # click title to collapse whole pinned box
click_through = [False]                # checkbox: let mouse events pass through to the game
show_repeat = [False]                  # checkbox: include repeatable tasks in available list/pinned
_hotkey_down = [False]
_last_sig = [None]
_pinned_sig = [None]
_views = [None]                        # {"avail": view, "wip": view, "blocked": view}
_current_sections = []
_force = [False]
_seen_game = [False]
_tick = [0]

def _force_refresh():
    _force[0] = True

def _clear_inner():
    for ch in inner.winfo_children():
        ch.destroy()
    _quest_labels.clear()

def _copy_quest_name(name):
    try:
        root.clipboard_clear()
        root.clipboard_append(name)
        root.update_idletasks()
        sub.config(text=f"已复制任务名：{name}")
    except Exception:
        pass
    return "break"

def _quest_label(parent, name, src, padx=16, bg=None, cond=None, detail=None, track=None, tag=None):
    col = F_BLOCK if cond else SRC_COLOR.get(src, F_NPC)
    shown = f"【{tag}】{name}" if tag else name
    text = f"{shown}  [{cond}]" if cond else shown
    bg = bg or BG
    wrap = max(120, root.winfo_width() - 48)
    if not detail:
        lb = tk.Label(parent, text=text, font=f_body, fg=col, bg=bg, anchor="w", justify="left",
                      wraplength=wrap, cursor="hand2")
        lb.pack(fill="x", padx=(padx, 6), pady=(0, 2))
        lb.bind("<Button-1>", lambda e, n=name: _copy_quest_name(n))
        return lb
    box = tk.Frame(parent, bg=bg)
    box.pack(fill="x", padx=(padx, 6), pady=(0, 3))
    lb = tk.Label(box, text=text, font=f_body, fg=col, bg=bg, anchor="w", justify="left",
                  wraplength=wrap, cursor="hand2")
    lb.pack(fill="x")
    lb.bind("<Button-1>", lambda e, n=name: _copy_quest_name(n))
    dlb = tk.Label(box, text=detail, font=f_tiny, fg=FG3, bg=bg, anchor="w", justify="left",
                   wraplength=wrap)
    dlb.pack(fill="x", padx=(10, 0), pady=(1, 0))
    (track if track is not None else _quest_labels).append(dlb)
    return lb

def _empty_text(tab):
    if tab == "wip":
        return "当前没有进行中支线"
    if tab == "blocked":
        return "当前没有未达前置任务"
    return "当前没有可接支线"

def _display_rows(view, tab):
    """Each tab has its own dataset; 可接 never mixes in blocked tasks."""
    if tab == "blocked":
        blocked = view.get("blocked", {})
        return [(m, [(name, src, cond) for name, cond, src in blocked[m]])
                for m in sorted(blocked.keys()) if blocked[m]]
    out = []
    for m, items in view["rows"]:
        kept = [(n, s, None) for n, s in items if show_repeat[0] or s != "repeat"]
        if kept:
            out.append((m, kept))
    return out

def _blocked_counts(view, tab):
    return {}

def _selected_cats():
    return [c for c in CATS if c in selected_cats]

def _sections_for_views(views):
    multi = len(_selected_cats()) > 1
    sections = []
    for cat in _selected_cats():
        v = views[cat]
        sections.append({
            "cat": cat, "rows": _display_rows(v, cat),
            "details": v.get("details", {}), "multi": multi,
        })
    return sections

def _map_groups(sections, multi=False):
    """Return [(expand_key, map_name, [(name, src, cond, cat, detail)])].
    Multi-select merges all selected categories into one map-grouped list."""
    groups = {}
    order = []
    for sec in sections:
        cat = sec["cat"]
        details = sec.get("details") or {}
        for mname, items in sec["rows"]:
            if mname not in groups:
                groups[mname] = []
                order.append(mname)
            bucket = groups[mname]
            for it in items:
                name, src = it[0], it[1]
                cond = it[2] if len(it) > 2 else None
                detail = details.get((mname, name)) if not cond else None
                bucket.append((name, src, cond, cat, detail))
    out = []
    for mname in order:
        if multi:
            ekey = "multi\x00" + mname
        else:
            ekey = sections[0]["cat"] + "\x00" + mname
        out.append((ekey, mname, groups[mname]))
    return out

def rebuild(sections, multi=False):
    try:
        top = canvas.yview()[0]
    except Exception:
        top = 0.0
    _clear_inner()
    if not sections:
        tk.Label(inner, text="请勾选上方 可接 / 进行中 / 未达", font=f_body, fg=FG3, bg=BG,
                 anchor="w").pack(fill="x", pady=6)
        canvas.yview_moveto(0)
        return
    total = sum(len(items) for sec in sections for _, items in sec["rows"])
    if total == 0:
        text = _empty_text(sections[0]["cat"]) if len(sections) == 1 else "所选分类暂无任务"
        tk.Label(inner, text=text, font=f_body, fg=FG3, bg=BG, anchor="w").pack(fill="x", pady=6)
        canvas.yview_moveto(0)
        return
    for ekey, mname, items in _map_groups(sections, multi):
        is_open = bool(expanded.get(ekey, False))
        arrow = "▾" if is_open else "▸"
        head = tk.Frame(inner, bg=BG)
        head.pack(fill="x", pady=(2, 0))
        title = f"{arrow} {mname}  ({len(items)})"
        hl = tk.Label(head, text=title, font=f_row,
                      fg=FG if is_open else FG2, bg=BG, anchor="w", cursor="hand2")
        hl.pack(side="left")
        def make_toggle(k=ekey):
            def _t(e=None):
                expanded[k] = not expanded.get(k, False)
                _force_refresh()
                return "break"
            return _t
        hl.bind("<Button-1>", make_toggle())
        if is_open:
            for name, src, cond, cat, detail in items:
                _quest_labels.append(_quest_label(inner, name, src, cond=cond, detail=detail,
                                                  track=_quest_labels,
                                                  tag=CAT_LABEL[cat] if multi else None))
    inner.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))
    try:
        canvas.yview_moveto(top)
    except Exception:
        pass

def _map_items(rows, mapname):
    for mname, items in rows or []:
        if mname == mapname:
            return items
    return []

def update_pinned(views, cats, show_locked=False):
    if not cats:
        cur, curkind = views["avail"]["cur"], views["avail"]["curkind"]
    elif "avail" in cats:
        cur, curkind = views["avail"]["cur"], views["avail"]["curkind"]
    else:
        v = views[cats[0]]
        cur, curkind = v["cur"], v["curkind"]
    entries = []
    if "avail" in cats:
        det = views["avail"].get("details", {})
        for n, s in _map_items(views["avail"]["rows"], cur):
            if not show_repeat[0] and s == "repeat":
                continue
            entries.append((n, s, None, "avail", det.get((cur, n))))
    if "wip" in cats:
        det = views["wip"].get("details", {})
        for n, s in _map_items(views["wip"]["rows"], cur):
            entries.append((n, s, None, "wip", det.get((cur, n))))
    blocked_show = ("blocked" in cats) or ("avail" in cats and show_locked)
    if blocked_show:
        for n, s, cond in views["blocked"].get("blocked", {}).get(cur, []):
            entries.append((n, s, cond, "blocked", None))
    sig = ('|'.join(cats) + '|' + ('P1' if show_locked else 'P0') + '|' +
           ('C1' if pinned_collapsed[0] else 'C0') + '|' + curkind + '|' + cur + '|' +
           '||'.join(f"{cat}:{n}:{s}:{cond}:{detail}" for n, s, cond, cat, detail in entries))
    if sig == _pinned_sig[0]:
        return
    _pinned_sig[0] = sig
    for ch in pinned_body.winfo_children():
        ch.destroy()
    _pinned_labels.clear()
    pinned_canvas.yview_moveto(0)
    pinned_canvas.configure(scrollregion=(0, 0, 0, 0))
    pinned_canvas.configure(height=1)
    fold = "▸" if pinned_collapsed[0] else "▾"
    if curkind == 'near':
        pinned_title.config(text=f"{fold} 最近地图：{cur if cur != '-' else '未知'}（世界地图）")
    else:
        pinned_title.config(text=f"{fold} 当前地图：{cur if cur != '-' else '未知'}")
    multi = len(cats) > 1 or len({e[3] for e in entries}) > 1
    for name, src, cond, cat, detail in entries:
        _pinned_labels.append(_quest_label(pinned_body, name, src, padx=12, bg=PINBG, cond=cond,
                                           detail=detail, track=_pinned_labels,
                                           tag=CAT_LABEL[cat] if multi else None))
    if not entries:
        if not cats:
            msg = "请勾选上方分类"
        elif len(cats) == 1:
            msg = ("当前地图暂无进行中支线" if cats[0] == "wip" else
                   "当前地图暂无未达前置任务" if cats[0] == "blocked" else
                   "当前地图暂无可接支线")
        else:
            msg = "当前地图暂无选中分类任务"
        tk.Label(pinned_body, text=msg, font=f_body, fg=FG3, bg=PINBG, anchor="w").pack(fill="x", padx=(12, 6))
    pinned_body.update_idletasks()
    _on_pinned_body_cfg()

def _style_tabs():
    labels = {"avail": tab_avail, "wip": tab_wip, "blocked": tab_blocked}
    for cat, lbl in labels.items():
        on = cat in selected_cats
        cnt = _tab_counts.get(cat, "")
        text = ("☑ " if on else "☐ ") + CAT_LABEL[cat] + ((" " + cnt) if cnt != "" else "")
        lbl.config(text=text, fg=FG if on else FG3, bg="#333333" if on else BG)

def _overlay_hwnds():
    hwnds = []
    try:
        h = int(root.winfo_id())
        if h:
            hwnds.append(h)
        p = int(ctypes.windll.user32.GetParent(h))
        if p and p not in hwnds:
            hwnds.append(p)
    except Exception:
        pass
    return hwnds

def _apply_click_through():
    """Toggle WS_EX_TRANSPARENT so mouse input passes through the borderless overlay."""
    WS_EX_TRANSPARENT = 0x20
    try:
        for h in _overlay_hwnds():
            ex = ctypes.windll.user32.GetWindowLongW(h, -20)
            if click_through[0]:
                ex |= WS_EX_TRANSPARENT
            else:
                ex &= ~WS_EX_TRANSPARENT
            ctypes.windll.user32.SetWindowLongW(h, -20, ex)
            ctypes.windll.user32.SetWindowPos(h, 0, 0, 0, 0, 0, 0x37)
    except Exception:
        pass

def _style_filter():
    if click_through[0]:
        passthrough_btn.config(text="☑ 鼠标穿透", fg="#8fd3ff", bg="#333333")
    else:
        passthrough_btn.config(text="☐ 鼠标穿透", fg=FG3, bg=BG)
    if pin_blocked_on[0]:
        pin_blocked.config(text="☑ 置顶显示本图未达", fg="#8fd3ff", bg="#333333")
    else:
        pin_blocked.config(text="☐ 置顶显示本图未达", fg=FG3, bg=BG)
    if show_repeat[0]:
        repeat_btn.config(text="☑ 显示可重复", fg="#c792ea", bg="#333333")
    else:
        repeat_btn.config(text="☐ 显示可重复", fg=FG3, bg=BG)

def _all_selected_expanded(sections, multi=False):
    groups = _map_groups(sections, multi)
    if not groups:
        return False
    return all(expanded.get(ekey, False) for ekey, _, _ in groups)

def _show_active(force_rebuild=False):
    _style_tabs()
    views = _views[0]
    if not views:
        return
    cats = _selected_cats()
    sections = _sections_for_views(views)
    if "avail" in cats:
        av_sec = next((x for x in sections if x["cat"] == "avail"), None)
        if av_sec is not None:
            _tab_counts["avail"] = str(sum(len(items) for _, items in av_sec["rows"]))
            views["avail"]["maps"] = str(len(av_sec["rows"]))
    _style_tabs()
    _current_sections[:] = sections
    if not cats:
        sub.config(text="请勾选上方分类" + (" · 穿透开 Ctrl+Alt+P 关" if click_through[0] else ""))
    elif len(cats) == 1:
        v = views[cats[0]]
        if click_through[0]:
            sub.config(text=f"共 {v['maps']} 图 · 穿透开 Ctrl+Alt+P 关")
        else:
            sub.config(text=f"共 {v['maps']} 图 · 右下角缩放")
    else:
        total = sum(len(items) for sec in sections for _, items in sec["rows"])
        maps = {m for sec in sections for m, _ in sec["rows"]}
        tail = " · 穿透开 Ctrl+Alt+P 关" if click_through[0] else " · 右下角缩放"
        sub.config(text=f"共 {total} 项/{len(maps)} 图{tail}")
    multi = len(cats) > 1
    toggle_all.config(text="全部折叠" if _all_selected_expanded(sections, multi) else "全部展开")
    if force_rebuild or _force[0]:
        _force[0] = False
        rebuild(sections, multi=multi)
    update_pinned(views, cats, pin_blocked_on[0])

def _toggle_cat(cat):
    def _h(e=None):
        if cat in selected_cats:
            selected_cats.remove(cat)
        else:
            selected_cats.add(cat)
        _pinned_sig[0] = None
        _show_active(True)
        return "break"
    return _h

tab_avail.bind("<Button-1>", _toggle_cat("avail"))
tab_wip.bind("<Button-1>", _toggle_cat("wip"))
tab_blocked.bind("<Button-1>", _toggle_cat("blocked"))

def on_toggle_pin_blocked(e=None):
    pin_blocked_on[0] = not pin_blocked_on[0]
    _style_filter()
    _pinned_sig[0] = None
    _show_active(False)
    return "break"
pin_blocked.bind("<Button-1>", on_toggle_pin_blocked)

def _set_click_through(on):
    click_through[0] = bool(on)
    _apply_click_through()
    _style_filter()
    _show_active(False)

def on_toggle_passthrough(e=None):
    _set_click_through(not click_through[0])
    return "break"
passthrough_btn.bind("<Button-1>", on_toggle_passthrough)

def on_toggle_repeat(e=None):
    show_repeat[0] = not show_repeat[0]
    _style_filter()
    _pinned_sig[0] = None
    _show_active(True)
    return "break"
repeat_btn.bind("<Button-1>", on_toggle_repeat)

def on_toggle_all(e=None):
    sections = _current_sections or []
    multi = len(_selected_cats()) > 1
    groups = _map_groups(sections, multi)
    open_all = not all(expanded.get(ekey, False) for ekey, _, _ in groups) if groups else False
    for ekey, _, _ in groups:
        expanded[ekey] = open_all
    toggle_all.config(text="全部折叠" if open_all else "全部展开")
    _force[0] = True
    _show_active(True)
    return "break"
toggle_all.bind("<Button-1>", on_toggle_all)

def _parse_map_line(body):
    seg = body.split("|")
    if len(seg) < 3:
        return None
    mname = seg[0].strip()
    names = [x.strip() for x in seg[2].split("、") if x.strip()]
    srcs = seg[3].split(",") if len(seg) > 3 else []
    items = []
    for i, n in enumerate(names):
        s = srcs[i].strip() if i < len(srcs) else "npc"
        items.append((n, s))
    return (mname, items)

def parse():
    with open(RADAR, "r", encoding="utf-8", errors="replace") as f:
        lines = [x.strip() for x in f if x.strip()]
    if not lines:
        return None, None
    head = lines[0]
    if head == "WAIT":
        return "WAIT", None
    if not head.startswith("TOTAL="):
        return ("OTHER", head), None
    meta = {"total": "0", "maps": "0", "cur": "-", "curkind": "unknown", "blocked": "0"}
    wmeta = {"total": "0", "maps": "0", "cur": "-", "curkind": "unknown"}
    for p in head.split():
        if p.startswith("TOTAL="):
            meta["total"] = p.split("=", 1)[1]
        elif p.startswith("MAPS="):
            meta["maps"] = p.split("=", 1)[1]
    rows = {"avail": [], "wip": [], "blocked": {}, "details": {"avail": {}, "wip": {}}}
    for ln in lines[1:]:
        if ln.startswith("CURMAP="):
            meta["cur"] = ln[7:]
        elif ln.startswith("CURKIND="):
            meta["curkind"] = ln[8:]
        elif ln.startswith("WCURMAP="):
            wmeta["cur"] = ln[8:]
        elif ln.startswith("WCURKIND="):
            wmeta["curkind"] = ln[9:]
        elif ln.startswith("WIP="):
            wmeta["total"] = ln[4:]
        elif ln.startswith("WMAPS="):
            wmeta["maps"] = ln[6:]
        elif ln.startswith("BLOCKED="):
            meta["blocked"] = ln[8:]
    for ln in lines[1:]:
        if ln.startswith("WINFO "):
            seg = [x.strip() for x in ln[6:].split("|", 2)]
            if len(seg) >= 3 and seg[0] and seg[1]:
                rows["details"]["wip"][(seg[0], seg[1])] = seg[2]
        elif ln.startswith("INFO "):
            seg = [x.strip() for x in ln[5:].split("|", 2)]
            if len(seg) >= 3 and seg[0] and seg[1]:
                rows["details"]["avail"][(seg[0], seg[1])] = seg[2]
        elif ln.startswith("WMAP "):
            it = _parse_map_line(ln[5:])
            if it:
                rows["wip"].append(it)
        elif ln.startswith("MAP "):
            it = _parse_map_line(ln[4:])
            if it:
                rows["avail"].append(it)
        elif ln.startswith("BLOCK "):
            seg = [x.strip() for x in ln[6:].split("|")]
            if len(seg) >= 3 and seg[0] and seg[1]:
                mname = seg[0]
                name = seg[1]
                cond = seg[2] if seg[2] else "条件未满足"
                src = seg[3] if len(seg) > 3 and seg[3] else "desc"
                rows["blocked"].setdefault(mname, []).append((name, cond, src))
    return ("OK", meta, wmeta, rows), None

def tick():
    _tick[0] += 1
    if _tick[0] % 2 == 0:
        try:
            running = game_running()
            if running:
                _seen_game[0] = True
            elif _seen_game[0]:
                save_layout()
                root.destroy()
                return
        except Exception:
            pass
    root.after(500, tick)
    try:
        meta, _ = parse()
        if meta is None:
            sub.config(text="")
            return
        if meta == "WAIT":
            if _last_sig[0] != "WAIT":
                _last_sig[0] = "WAIT"
                _views[0] = None
                _blocked_total[0] = 0
                _style_filter()
                _clear_inner()
                _current_sections.clear()
                canvas.configure(scrollregion=(0, 0, 0, 0))
                _tab_counts.update({"avail": "", "wip": "", "blocked": ""})
                _style_tabs()
                sub.config(text="")
                pinned_title.config(text="当前地图：-")
                for ch in pinned_body.winfo_children():
                    ch.destroy()
                _pinned_labels.clear()
                pinned_canvas.configure(scrollregion=(0, 0, 0, 0), height=1)
                pinned_canvas.yview_moveto(0)
            return
        if meta[0] == "OK":
            _, gm, wm, rows = meta
            try:
                _blocked_total[0] = int(gm.get("blocked", "0") or 0)
            except Exception:
                _blocked_total[0] = sum(len(v) for v in rows["blocked"].values())
            views = {
                "avail": {"total": gm["total"], "maps": gm["maps"], "cur": gm["cur"], "curkind": gm["curkind"],
                          "rows": rows["avail"], "blocked": rows["blocked"], "details": rows["details"]["avail"]},
                "wip": {"total": wm["total"], "maps": wm["maps"], "cur": wm["cur"], "curkind": wm["curkind"], "rows": rows["wip"],
                        "details": rows["details"]["wip"]},
                "blocked": {"total": str(_blocked_total[0]), "maps": str(len(rows["blocked"])),
                            "cur": gm["cur"], "curkind": gm["curkind"], "rows": [], "blocked": rows["blocked"], "details": {}},
            }
            _avail_shown = sum(len(items) for _m, items in _display_rows(views["avail"], "avail"))
            _tab_counts.update({"avail": str(_avail_shown), "wip": str(wm["total"]),
                               "blocked": str(_blocked_total[0])})
            _style_filter()
            _style_tabs()
            sig = "|".join(
                k + ":" + v["total"] + ":" + v["maps"] + ":" + v["cur"] + ":" + v["curkind"] + ":" +
                "、".join(m + ":" + "、".join(n for n, _ in items) for m, items in v["rows"]) + ":" +
                "、".join(m + ":" + "、".join(name + "=" + cond for name, cond, _ in lst)
                           for m, lst in sorted(v.get("blocked", {}).items())) + ":" +
                "、".join(f"{m}/{n}={d}" for (m, n), d in sorted(v.get("details", {}).items()))
                for k, v in views.items()
            )
            if sig != _last_sig[0] or _force[0]:
                _last_sig[0] = sig
                _views[0] = views
                _force[0] = False
                _show_active(True)
            else:
                _show_active(False)
        elif meta[0] == "OTHER":
            _last_sig[0] = "OTHER:" + meta[1]
            _tab_counts.update({"avail": "?", "wip": "?", "blocked": "?"})
            _style_tabs()
            sub.config(text=meta[1][:80])
    except Exception:
        sub.config(text="重连中...")

def _poll_passthrough_hotkey():
    try:
        u = ctypes.windll.user32
        down = bool((u.GetAsyncKeyState(0x11) & 0x8000) and
                    (u.GetAsyncKeyState(0x12) & 0x8000) and
                    (u.GetAsyncKeyState(0x50) & 0x8000))
        if down and not _hotkey_down[0]:
            _set_click_through(not click_through[0])
        _hotkey_down[0] = down
    except Exception:
        pass
    root.after(80, _poll_passthrough_hotkey)
root.after(80, _poll_passthrough_hotkey)
root.after(500, tick)
root.mainloop()