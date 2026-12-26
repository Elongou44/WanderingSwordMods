"""One-stop diagnostics for QuestRadar.

Usage:
    python diagnose.py health            # all fast audits + deployment sync check
    python diagnose.py gap               # hidden cutscene steps not covered
    python diagnose.py ledger            # full coverage ledger summary/gaps
    python diagnose.py ledger 辽城        # search ledger rows/triggers by keyword
    python diagnose.py event 28083      # explain generated scene event(s)
    python diagnose.py live 冷无情       # inspect live quest_radar.txt lines
    python diagnose.py why 提举司        # one-shot: live + scene_index + event_rules + quest_full
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
DEPLOY = (r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword"
          r"\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\Scripts")
LIVE = (r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword"
        r"\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\quest_radar.txt")
SYNC_FILES = ["main.lua", "scene_events.lua", "event_rules.lua",
              "questdata.lua", "mapdata.lua", "auto_reward_roots.lua"]
AUDITS = ["audit_scene_events.py", "audit_scene_gaps.py", "audit_event_rules.py",
          "audit_condition_gates.py",
          "audit_all_coverage.py", "audit_coverage_ledger.py",
          "audit_quest_data.py", "audit_blueprint_auto_rewards.py"]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(args):
    p = subprocess.run([PY] + args, cwd=HERE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out.strip().splitlines()


def cmd_health():
    t0 = time.time()
    ok = True
    print("== QuestRadar health ==")
    for script in AUDITS:
        t = time.time()
        rc, lines = run_cmd([script])
        status = "PASS" if rc == 0 else "FAIL"
        if rc != 0:
            ok = False
        tail = lines[-1] if lines else "(no output)"
        if script == "audit_coverage_ledger.py" and rc == 0:
            m = re.search(r"uncovered=(\d+)", tail)
            if m and int(m.group(1)):
                status = "WARN"   # classified gaps, listed in coverage_ledger.txt
        print("[%s] %-30s %.1fs  %s" % (status, script, time.time() - t, tail[:160]))
        if rc != 0:
            for ln in lines[:8]:
                print("       " + ln[:180])
        elif status == "WARN":
            print("       see coverage_ledger.txt (python diagnose.py ledger --gaps)")

    # deployment sync
    mism = []
    for fn in SYNC_FILES:
        src = os.path.join(HERE, fn)
        dst = os.path.join(DEPLOY, fn)
        if os.path.exists(src) and os.path.exists(dst):
            if md5(src) != md5(dst):
                mism.append(fn)
        elif os.path.exists(src) and not os.path.exists(dst):
            mism.append(fn + "(missing)")
    if mism:
        ok = False
        print("[FAIL] deploy sync mismatch: " + ", ".join(mism))
    else:
        print("[PASS] deploy sync: all tracked lua files match")

    # scene index freshness
    idx_p = os.path.join(HERE, "scene_index.json")
    lua_p = os.path.join(HERE, "scene_events.lua")
    if os.path.exists(idx_p) and os.path.exists(lua_p):
        stale = os.path.getmtime(idx_p) < os.path.getmtime(lua_p)
        print("[%s] scene_index %s" % ("FAIL" if stale else "PASS",
              "stale (run build_scene_index.py)" if stale else "fresh"))
        if stale:
            ok = False
    print("== result: %s | %.1fs ==" % ("PASS" if ok else "FAIL", time.time() - t0))
    return 0 if ok else 1


def cmd_gap():
    rc, lines = run_cmd(["audit_scene_gaps.py"])
    print("\n".join(lines))
    return rc


def cmd_ledger(args):
    if not args or args[0] in ("--gaps", "--strict"):
        rc, lines = run_cmd(["audit_coverage_ledger.py"] + args)
        print("\n".join(lines))
        return rc
    kw = " ".join(args).strip()
    lp = os.path.join(HERE, "coverage_ledger.json")
    if not os.path.exists(lp):
        run_cmd(["audit_coverage_ledger.py"])
    ledger = json.load(open(lp, encoding="utf-8"))
    rows, trigs, gaps = [], [], []
    for r in (ledger.get("rows") or {}).values():
        blob = " ".join(str(r.get(k) or "") for k in ("row", "name", "root", "root_name", "reason", "dialogue", "ref"))
        if kw in blob:
            rows.append(r)
    for t in ledger.get("triggers") or []:
        blob = " ".join(str(t.get(k) or "") for k in ("actor", "map", "map_path", "reason")) + " " + \
               " ".join(str(x) for x in (t.get("bound_rows") or []))
        if kw in blob:
            trigs.append(t)
    for g in ledger.get("uncovered_groups") or []:
        blob = " ".join(str(g.get(k) or "") for k in ("root", "class", "maps", "clues", "rows"))
        if kw in blob:
            gaps.append(g)
    print("== coverage ledger search: %s ==" % kw)
    print("rows: %d matched" % len(rows))
    for r in rows[:30]:
        print("  row=%s cat=%s root=%s name=%s | %s" % (
            r.get("row"), r.get("category"), r.get("root"), r.get("name") or "-", r.get("reason")))
        if r.get("dialogue"):
            print("     clue: " + str(r.get("dialogue"))[:120])
    if len(rows) > 30:
        print("  ... (%d more rows)" % (len(rows) - 30))
    print("triggers: %d matched" % len(trigs))
    for t in trigs[:20]:
        print("  %s @ %s (%s) cat=%s bound=%s | %s" % (
            t.get("actor"), t.get("map"), t.get("map_path"), t.get("category"),
            ",".join(str(x) for x in (t.get("bound_rows") or [])), t.get("reason")))
    if gaps:
        print("uncovered groups matched: %d" % len(gaps))
        for g in gaps[:15]:
            print("  root %s rows=%s maps=%s clues=%s" % (
                g.get("root"), g.get("rows"), g.get("maps"), (g.get("clues") or [""])[0][:100]))
    return 0


def cmd_event(args):
    rc, lines = run_cmd(["explain_scene.py"] + args)
    print("\n".join(lines))
    return rc


def cmd_live(args):
    if not os.path.exists(LIVE):
        print("live radar file missing:", LIVE)
        return 1
    with open(LIVE, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    kw = " ".join(args).strip()
    print("live: %s | lines=%d" % (time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(LIVE))), len(lines)))
    if not kw:
        print("\n".join(lines[:6]))
        return 0
    hits = [ln for ln in lines if kw in ln]
    print("\n".join(hits[-80:]) if hits else "no live line matches %r" % kw)
    return 0


def cmd_why(args):
    kw = " ".join(args).strip()
    if not kw:
        print("usage: diagnose.py why <任务名/关键词>")
        return 2
    print("== live radar (quest_radar.txt) ==")
    if os.path.exists(LIVE):
        with open(LIVE, encoding="utf-8", errors="ignore") as f:
            hits = [ln for ln in f.read().splitlines() if kw in ln]
        print("\n".join(hits[:20]) if hits else "(no live line)")
    else:
        print("(live file missing)")
    print("\n== scene_index ==")
    ip = os.path.join(HERE, "scene_index.json")
    if os.path.exists(ip):
        idx = json.load(open(ip, encoding="utf-8"))
        evs = idx.get("events") or []
        hits = []
        for e in evs:
            blob = json.dumps(e, ensure_ascii=False)
            if kw in blob:
                hits.append(e)
        for e in hits[:12]:
            pv = e.get("prov") or {}
            print("  %s | row=%s | name=%s | map=%s | giver=%s | rule=%s | trigger=%s@%s" % (
                e.get("id"), e.get("row"), e.get("name"), e.get("map"), e.get("giver"),
                pv.get("rule"), pv.get("trigger_actor"), pv.get("trigger_map")))
            print("     reqs=%s" % json.dumps(e.get("reqs"), ensure_ascii=False))
            print("     cond=%s" % e.get("cond"))
        print("(%d scene events matched)" % len(hits))
    else:
        print("(scene_index.json missing)")
    print("\n== event_rules.lua ==")
    ep = os.path.join(HERE, "event_rules.lua")
    if os.path.exists(ep):
        txt = open(ep, encoding="utf-8").read()
        blocks = []
        import re
        for m in re.finditer(r"\[(\d+)\]\s*=\s*\{", txt):
            i = m.end() - 1
            depth, j = 0, i
            while j < len(txt):
                if txt[j] == "{":
                    depth += 1
                elif txt[j] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            blk = txt[m.start():j + 1]
            if kw in blk:
                blocks.append(blk)
        for b in blocks[:8]:
            print("  " + " ".join(b.split())[:400])
        print("(%d rule blocks matched)" % len(blocks))
    else:
        print("(event_rules.lua missing)")
    print("\n== quest_full ==")
    qp = os.path.join(HERE, "quest_full.json")
    if os.path.exists(qp):
        q = json.load(open(qp, encoding="utf-8"))
        rows = []
        for k, v in q.items():
            if kw in (v.get("name") or "") or kw in (v.get("desc") or ""):
                rows.append((int(k), v))
        rows.sort()
        for rid, v in rows[:20]:
            print("  %d name=%r owner=%s req_npc=%s reqs=%s" % (
                rid, v.get("name"), v.get("owner"), v.get("req_npc"),
                json.dumps(v.get("requirements") or v.get("reqs"), ensure_ascii=False)[:220]))
        print("(%d quest rows matched)" % len(rows))
    else:
        print("(quest_full.json missing)")
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = sys.argv[1], sys.argv[2:]
    table = {"health": cmd_health, "gap": cmd_gap, "ledger": cmd_ledger,
             "event": cmd_event, "live": cmd_live, "why": cmd_why}
    fn = table.get(cmd)
    if not fn:
        print(__doc__)
        return 2
    return fn(args) if cmd in ("event", "live", "why", "ledger") else fn()


if __name__ == "__main__":
    raise SystemExit(main())