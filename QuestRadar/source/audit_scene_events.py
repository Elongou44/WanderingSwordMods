#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Structural audit for generated scene_events.lua."""
import json
import pathlib
import re

BASE = pathlib.Path(__file__).resolve().parent
text = (BASE / "scene_events.lua").read_text(encoding="utf-8")
quests = json.loads((BASE / "quest_full.json").read_text(encoding="utf-8"))
mapnames = json.loads((BASE / "mapnames.json").read_text(encoding="utf-8"))
known_maps = {v.strip() for v in mapnames.values() if v and v.strip()}
triggers = json.loads((BASE / "map_triggers.json").read_text(encoding="utf-8"))

trig_steps = set()
for tr in triggers:
    props = tr.get("props") or {}
    for field in ("RequirementActionSettings", "出来条件和执行"):
        vals = props.get(field)
        vals = [vals] if isinstance(vals, dict) else (vals or [])
        for ras in vals:
            if not isinstance(ras, dict):
                continue
            for a in ras.get("Actions") or []:
                if isinstance(a, dict) and str(a.get("Type", "")).endswith("JumpStep") and a.get("Id"):
                    trig_steps.add(int(a["Id"]))


def root_chain(rid):
    out, root, cur = set(), None, str(rid)
    seen = set()
    while cur in quests and cur not in seen:
        seen.add(cur)
        out.add(int(cur))
        ow = str(int(quests[cur].get("owner") or 0))
        if ow == "0":
            root = cur
            break
        cur = ow
    if root is None:
        return out
    stack = [root]
    while stack:
        x = stack.pop()
        out.add(int(x))
        for k, v in quests.items():
            if str(int(v.get("owner") or 0)) == x and int(k) not in out:
                out.add(int(k))
                stack.append(k)
    return out

entries = []
deps = {}
for part in text.split("    {\n")[1:]:
    d = {}
    m = re.search(r'id = "([^"]+)"', part)
    if not m:
        continue
    d["id"] = m.group(1)
    for key in ("row",):
        mm = re.search(r'\b%s = (\d+)' % key, part)
        if mm:
            d[key] = int(mm.group(1))
    for key in ("name", "map", "source", "giver"):
        mm = re.search(r'\b%s = "([^"]*)"' % key, part)
        if mm:
            d[key] = mm.group(1)
    deps[d["id"]] = d
    d["_has_quest"] = "HasQuest" in part
    entries.append(d)

fails = []


def chk(cond, msg):
    if not cond:
        fails.append(msg)


ids = [e["id"] for e in entries]
chk(len(ids) == len(set(ids)), "duplicate event ids")
# Condition-level invariants (from scene_events_meta.json).
meta = json.loads((BASE / "scene_events_meta.json").read_text(encoding="utf-8"))
groups = {}
for ev in meta.values():
    pv = ev.get("prov") or {}
    if pv.get("rule") != "trigger_driven_hidden_root":
        continue
    rid = int(ev["row"])
    reqs = ev.get("reqs") or []
    gates = pv.get("gates") or []
    if pv.get("gate_mode") == "touch_entry":
        if not reqs:
            pass
        elif any(r.get("t") == "NoQuest" and int(r.get("id") or 0) == rid for r in reqs) and len(reqs) > 1:
            pass
    # A trigger's own PreQuest#1 must not survive as an "active" requirement:
    # it is a self guard, and keeping it turns real triggers into 未达 forever.
    if pv.get("gate_mode") == "external_gate":
        for r in reqs:
            chk(not (r.get("t") == "PreQuest" and int(r.get("id") or 0) == rid),
                "%s(%s): external gate keeps bogus self PreQuest" % (ev.get("name"), rid))
    groups.setdefault(pv.get("hidden_root"), []).append(ev)
for root, evs in groups.items():
    evs.sort(key=lambda x: int(x["row"]))
    seen_gate = None
    for ev in evs:
        pv = ev.get("prov") or {}
        if pv.get("gate_mode") == "external_gate" and (pv.get("gates") or []):
            seen_gate = ev["row"]
        elif pv.get("gate_mode") == "touch_entry" and seen_gate is not None:
            fails.append("%s(%s): touch_entry after gated step %s in same hidden root must inherit gate"
                         % (ev.get("name"), ev["row"], seen_gate))
# Blueprint-jump cutscene steps (e.g. 31123 伙房师傅2) are jumped straight to
# step 4, so PreQuest self#1 is never active; they must carry the real blueprint
# conditions instead.
for ev in meta.values():
    pv = ev.get("prov") or {}
    if pv.get("rule") != "sequence_trigger_hidden_step":
        continue
    rid = int(ev["row"])
    reqs = ev.get("reqs") or []
    chk(not any(r.get("t") == "PreQuest" and int(r.get("id") or 0) == rid for r in reqs),
        "%s(%s): blueprint-jump scene keeps bogus self PreQuest#1" % (ev.get("name"), rid))
    chk(pv.get("gate_source") == "blueprint_jump",
        "%s(%s): sequence scene missing blueprint_jump gate source" % (ev.get("name"), rid))
    chk(any(r.get("t") in ("PreQuest", "Friendliness", "NoQuest") and int(r.get("id") or 0) != rid
            for r in reqs),
        "%s(%s): blueprint-jump scene has no real gate condition" % (ev.get("name"), rid))
for e in entries:
    chk("row" in e and str(e["row"]) in quests, "%s: row missing in quest_full" % e["id"])
    mp = e.get("map", "")
    chk(mp in known_maps or mp == "世界地图", "%s: unknown map %r" % (e["id"], mp))
    chk(bool(e.get("name")), "%s: empty name" % e["id"])
    if re.match(r"^scene_step_\d+_.+", e["id"]) and re.search(r"#\d+$", e.get("name", "")):
        chk(e.get("source") == "scene", "%s: bad source" % e["id"])
        chk(bool(root_chain(e.get("row", 0)) & trig_steps),
            "%s: no map trigger targets root chain" % e["id"])
        chk(e.get("_has_quest") or "PreQuest" in part,
            "%s: hidden story scene missing HasQuest/PreQuest gate" % e["id"])

lines = [
    "# Scene events structural audit",
    "result: %s | events=%d | unique_rows=%d | failed=%d" % (
        "PASS" if not fails else "FAIL", len(entries),
        len({e.get("row") for e in entries}), len(fails)),
]
lines += ["FAIL: " + x for x in fails[:50]]
(BASE / "scene_events_audit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(lines[0])
for x in fails[:20]:
    print("FAIL:", x)
raise SystemExit(1 if fails else 0)