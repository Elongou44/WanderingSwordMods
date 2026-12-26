"""Fast gap audit for QuestRadar hidden cutscene events.

Lists unnamed hidden quest steps that have an LS_CG-<row> cutscene asset but
are not present in scene_events.lua, including the trigger binding found in
the asset (JHTriggerBox / BP_*Trigger*_Event) and the resolved display map.

Use this first when a touch/cutscene does not show up in the radar.
"""
import json
import os
import re

import build_scene_events as B

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    q = json.load(open(os.path.join(HERE, "quest_full.json"), encoding="utf-8"))
    meta = json.load(open(os.path.join(HERE, "scene_events_meta.json"), encoding="utf-8"))
    covered = {int(v.get("row") or 0) for v in meta.values()}
    pak = [x.strip() for x in open(B.PAKLIST, encoding="utf-8", errors="ignore")]
    ls_map = {}
    for p in pak:
        if p.endswith(".uasset") and "/LS_CG-" in p:
            m = re.search(r"LS_CG-([0-9A-Za-z_]+)\.uasset$", p)
            if m:
                ls_map.setdefault(m.group(1), []).append(p)

    kids = {}
    for k, v in q.items():
        ow = str(int(v.get("owner") or 0))
        kids.setdefault(ow, []).append(str(int(k)))

    def root_of(rid):
        cur, seen = str(rid), set()
        while cur in q and cur not in seen:
            seen.add(cur)
            ow = str(int(q[cur].get("owner") or 0))
            if ow == "0":
                return cur
            cur = ow
        return cur

    def chain(root):
        out, st = {root}, [root]
        while st:
            x = st.pop()
            for c in kids.get(x, []):
                if c not in out:
                    out.add(c)
                    st.append(c)
        return out

    cached = 0
    missing_cache = []
    gaps = []
    for k, v in sorted(q.items(), key=lambda kv: int(kv[0])):
        rid = int(k)
        if rid in covered or str(rid) not in ls_map:
            continue
        if v.get("name") or v.get("desc") or v.get("req_npc"):
            continue
        asset = os.path.join(B.SCENE, "LS_CG-%d.uasset" % rid)
        if not os.path.exists(asset):
            missing_cache.append(rid)
            continue
        cached += 1
        raw = open(asset, "rb").read()
        m_actor = re.search(rb"(BP_[A-Za-z0-9_]*Trigger[A-Za-z0-9_]*|JHTriggerBox[0-9A-Za-z_]*)_Event", raw)
        if not m_actor:
            continue
        actor = m_actor.group(1).decode("latin1")
        m_lv = re.search(rb"/Game/(JH/Maps/[^\x00\"]*?/(LV_[A-Za-z0-9_]+))", raw)
        tr_map = m_lv.group(1).decode("latin1") if m_lv else ""
        # only report steps belonging to a hidden (unnamed) root chain
        root = root_of(rid)
        rv = q.get(root) or {}
        if int(rv.get("owner") or 0) != 0 or rv.get("name") or rv.get("desc") or rv.get("req_npc"):
            continue
        ch = chain(root)
        if len(ch) < 2:
            continue
        # A cutscene step advanced automatically by the previous step's
        # finished_actions (JumpStep rid#4) is an inline story cutscene, not an
        # independent player-triggerable event; scene_events intentionally omits it.
        auto_cont = any(
            c != str(rid)
            for c in ch
            for fa in (q.get(str(c)) or {}).get("finished_actions") or []
            if (fa.get("type") == "JumpStep" and int(fa.get("id") or 0) == rid
                and float(fa.get("num") or 0) == 4)
        )
        if auto_cont:
            continue
        gaps.append((rid, root, actor, tr_map, len(ch)))

    # Trigger-box coverage: JumpStep targets in hidden unnamed chains with no event.
    triggers = json.load(open(os.path.join(HERE, "map_triggers.json"), encoding="utf-8"))
    bp_path = os.path.join(HERE, "quest_blueprint_logic.json")
    bp_logic = json.load(open(bp_path, encoding="utf-8")) if os.path.exists(bp_path) else {}

    def owner_root(x):
        cur = str(int(x))
        seen = set()
        while cur in q and cur not in seen:
            seen.add(cur)
            ow = int((q.get(cur) or {}).get("owner") or 0)
            if ow == 0:
                return cur
            cur = str(ow)
        return cur

    trig_gaps = []
    seen_tr = set()
    for tr in triggers:
        props = tr.get("props") or {}
        for field in ("RequirementActionSettings", "出来条件和执行"):
            vals = props.get(field)
            vals = [vals] if isinstance(vals, dict) else (vals or [])
            for ras in vals:
                if not isinstance(ras, dict):
                    continue
                for a in ras.get("Actions") or []:
                    if not (isinstance(a, dict) and str(a.get("Type", "")).endswith("JumpStep")):
                        continue
                    tid = int(a.get("Id") or 0)
                    if not tid or tid in covered or tid in seen_tr or str(tid) not in q:
                        continue
                    root = root_of(tid)
                    rv = q.get(root) or {}
                    if int(rv.get("owner") or 0) != 0 or rv.get("name") or rv.get("desc") or rv.get("req_npc"):
                        continue
                    ch = chain(root)
                    if len(ch) < 2:
                        continue
                    if any(int(c) in covered for c in ch):
                        continue
                    # Hidden chain that finishes an external named quest step is
                    # that quest's own stage-advance interaction (e.g. 17221 船夫).
                    ext_fin = False
                    for c in ch:
                        for j in (bp_logic.get(str(c)) or {}).get("jumps") or []:
                            a = j.get("args") or []
                            if (len(a) >= 2 and isinstance(a[0], (int, float)) and a[0]
                                    and int(a[1] or 0) == 4 and int(a[0]) not in ch):
                                rn = str((q.get(owner_root(a[0])) or {}).get("name") or "").strip()
                                if rn:
                                    ext_fin = True
                                    break
                        if ext_fin:
                            break
                    if ext_fin:
                        continue
                    completes = any(
                        (fa.get("type") in ("CQuestStep", "FinishQuest")
                         and int(fa.get("id") or 0) == root
                         and float(fa.get("num") or 0) == 4)
                        for c in ch for fa in (q.get(str(c)) or {}).get("finished_actions") or [])
                    if not completes:
                        continue
                    seen_tr.add(tid)
                    trig_gaps.append((tid, root, tr.get("actor") or "-", tr.get("map") or "-"))

    # NPC-dialogue hidden follow-up coverage: unnamed root whose talk step is
    # gated by an external completed quest and whose chain owns an LS_CG asset.
    # Example: 17001 商葶苧 after 白帝剑器, 18601 程钰 after 百善未及一恶.
    npc_gaps = []
    roots = [k for k, v in q.items()
             if int(v.get("owner") or 0) == 0 and not str(v.get("name") or "").strip()]
    for root in sorted(roots, key=lambda x: int(x)):
        ch = chain(root)
        if len(ch) < 2 or any(int(c) in covered for c in ch):
            continue
        for step in sorted(ch, key=lambda x: int(x)):
            sv = q.get(step) or {}
            if not sv.get("req_npc"):
                continue
            # Repeatable transport/service dialogue (RQuest action, e.g. 船夫
            # 11501/11502 坐船) is a service interaction, not a story scene.
            acts = list(sv.get("finished_actions") or [])
            for lst in (sv.get("opt_actions") or []):
                acts.extend(lst or [])
            if any(str(a.get("type", "")).split("::")[-1] == "RQuest" for a in acts):
                continue
            has_stage = False
            for r in sv.get("req") or []:
                t = str(r.get("type") or "").split("::")[-1]
                rid = int(r.get("id") or 0)
                if t == "PreQuest" and float(r.get("num") or 0) >= 4 and str(rid) not in ch:
                    has_stage = True
            if not has_stage:
                continue
            ls_step = next((c for c in [step] + sorted(ch - {step}) if c in ls_map), None)
            if ls_step:
                npc_gaps.append((step, root, sv.get("req_npc"), ls_step))

    print("covered events:", len(meta), "| cached unnamed LS_CG steps not covered:", cached)
    if missing_cache:
        print("asset cache missing for %d rows: %s" % (
            len(missing_cache), ", ".join(str(x) for x in missing_cache[:20])))
    if gaps:
        print("uncovered hidden cutscene steps (LS_CG trigger):")
        for rid, root, actor, tr_map, n in gaps:
            print("  row=%d root=%s chain=%d actor=%s map=%s" % (rid, root, n, actor or "-", tr_map or "-"))
    if trig_gaps:
        print("uncovered hidden steps (JHTriggerBox JumpStep):")
        for tid, root, actor, tr_map in trig_gaps:
            print("  row=%d root=%s actor=%s map=%s" % (tid, root, actor, tr_map))
    if npc_gaps:
        print("uncovered hidden steps (NPC dialogue + LS_CG):")
        for step, root, npcs, ls_step in npc_gaps:
            print("  step=%s root=%s npc=%s ls_cg=%s" % (step, root, npcs, ls_step))
    if gaps or trig_gaps or npc_gaps or missing_cache:
        return 1
    print("no uncovered hidden cutscene step found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())