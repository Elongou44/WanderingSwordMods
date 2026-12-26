#!/usr/bin/env python3
"""Audit player-facing condition gates across event rules and scene events.

Catches regressions like:
- 睹物思乡 (11688): auto-accepted from a quest reward item, but rule only checked
  the previous quest completion -> item gate missing.
- 犀牛 (7158): trigger inside a named main quest with only a self NoQuest guard.
- 商葶苧离队 (17511): only negative TeamMember guard -> available from game start.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def load_json(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def lua_rules():
    s = open(os.path.join(HERE, "event_rules.lua"), encoding="utf-8").read()
    out = {}
    for rid, block in re.findall(r"\[(\d+)\] = \{(.*?)\n  \},", s, re.S):
        name = re.search(r'name = "([^"]+)"', block)
        src = re.search(r'source = "([^"]+)"', block)
        reqs = []
        for cond in re.findall(r"(\{[^{}]*\})", block):
            m = re.search(r't="(\w+)",\s*id=(\d+),\s*num=([\d.]+)', cond)
            if m:
                reqs.append((m.group(1), int(m.group(2)), float(m.group(3))))
        if not reqs:
            # alternates share the same nested brace style
            for t, i, n in re.findall(r'\{\{t="(\w+)",\s*id=(\d+),\s*num=([\d.]+)\}\}', block):
                reqs.append((t, int(i), float(n)))
        out[int(rid)] = {
            "name": name.group(1) if name else "",
            "source": src.group(1) if src else "",
            "reqs": reqs,
        }
    return out


def to_int(x, default=0):
    try:
        return int(x)
    except Exception:
        return default


def positive_gate(reqs):
    for r in reqs or []:
        t = r.get("t")
        n = r.get("num", 0) or 0
        if t in ("PreQuest", "HasQuest", "Friendliness", "Item") and n > 0:
            return True
        # "Must trigger before quest X starts" is a real story window.
        if t == "NoQuest" and n == 0:
            return True
        if t in ("TeamMember", "InTeam") and n != 0:
            return True
    return False


def root_of(q, rid):
    seen, cur = set(), str(rid)
    while cur in q and cur not in seen:
        seen.add(cur)
        ow = to_int(q[cur].get("owner") or 0)
        if ow == 0:
            return cur
        nxt = str(ow)
        if nxt not in q:
            return cur
        cur = nxt
    return cur


def main():
    q = load_json("quest_full.json")
    loc = load_json("loc_quests.json")
    meta = load_json("scene_events_meta.json")
    lua_file = open(os.path.join(HERE, "main.lua"), encoding="utf-8").read()
    item_names = set(int(x) for x in re.findall(r"\[(\d+)\]\s*=\s*\"[^\"]+\"", lua_file))
    errs, warns = [], []

    # --- event rules ---
    rules = lua_rules()
    for rid, r in sorted(rules.items()):
        is_alt = r["reqs"]
        if not is_alt:
            errs.append("rule %d %s: no conditions at all" % (rid, r["name"]))
        for t, i, n in r["reqs"]:
            if t in ("PreQuest", "NoQuest", "HasQuest") and str(i) not in q:
                errs.append("rule %d %s: unknown quest %s %d" % (rid, r["name"], t, i))
            if t == "Item" and i not in item_names:
                errs.append("rule %d %s: Item %d has no display name in main.lua" % (rid, r["name"], i))
        # PreQuest#1 without any close guard is usually a permanent可接 window.
        for t, i, n in r["reqs"]:
            if t == "PreQuest" and n == 1:
                has_close = any(t2 == "NoQuest" and i2 == i for t2, i2, _ in r["reqs"])
                if not has_close:
                    warns.append("rule %d %s: PreQuest %d#1 has no NoQuest close" % (rid, r["name"], i))
        # Auto-accepted from an item received in a prior quest / reward.
        v = q.get(str(rid)) or {}
        desc = (loc.get(str(rid) + "_Descript") or v.get("desc") or "")
        if re.search(r"(你从|你自).*(得到|取得|获得)", desc):
            items, deliver = set(), False
            for cid, cv in q.items():
                if str(cv.get("owner")) != str(rid):
                    continue
                cdesc = (loc.get(str(cid) + "_Descript") or cv.get("desc") or "")
                cname = (loc.get(str(cid) + "_Name") or cv.get("name") or "")
                for fr in cv.get("fin_req") or []:
                    if str(fr.get("type", "")).split("::")[-1] == "Item":
                        items.add(int(fr.get("id") or 0))
                if re.search(r"(交给|带给|带回)", cname + cdesc):
                    deliver = True
            # Only a single turn-in item with a "带回/交给" objective is the auto-accept item.
            if deliver and len(items) == 1:
                it = next(iter(items))
                if not any(t == "Item" and i == it for t, i, _ in r["reqs"]):
                    errs.append("rule %d %s: auto-accept item %d missing from rule gate" % (rid, r["name"], it))

    # --- scene events ---
    for eid, ev in sorted(meta.items()):
        reqs = ev.get("reqs") or []
        pr = ev.get("prov") or {}
        rule_name = pr.get("rule") or ""
        row = to_int(ev.get("row") or 0)
        root = root_of(q, row)
        root_name = (q.get(root) or {}).get("name") or ""
        if rule_name == "trigger_optional_cutscene":
            if root_name.strip() and not positive_gate(reqs):
                errs.append("scene %s %s: named root %s has no stage gate" % (eid, ev.get("name"), root))
        # A negative TeamMember-only gate means "show whenever the NPC is absent"
        # (even before joining) unless there is a real positive story gate too.
        neg_team = any(r.get("t") in ("TeamMember", "InTeam") and (r.get("num") or 0) == 0 for r in reqs)
        if neg_team and not positive_gate(reqs):
            errs.append("scene %s %s: negative team gate without positive story gate" % (eid, ev.get("name")))

    for w in warns:
        print("WARN:", w)
    if errs:
        for e in errs:
            print("FAIL:", e)
        return 1
    print("condition gates OK: rules=%d scene_events=%d" % (len(rules), len(meta)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())