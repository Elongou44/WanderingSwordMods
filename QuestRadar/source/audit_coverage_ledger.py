#!/usr/bin/env python
"""Full-game coverage ledger for QuestRadar.

Every quest row, map trigger and LS_CG cutscene asset is assigned a category.
The point is to stop relying on in-game discovery: any row that is bound to a
map trigger / cutscene hook but not covered by scene events, event rules or the
normal quest tables is listed as an uncovered map event.

Outputs:
    coverage_ledger.json   machine-readable full ledger
    coverage_ledger.txt    human-readable summary

Usage:
    python audit_coverage_ledger.py            # classify (exit 1 only on unclassified)
    python audit_coverage_ledger.py --strict   # also exit 1 when uncovered events exist
    python audit_coverage_ledger.py --gaps     # print uncovered gap summary only
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(HERE)
CHEST = os.path.join(ROOT_DIR, "_chest")
PAKLIST = os.path.join(CHEST, "paklist.txt")


def load_json(name, default=None):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def read_text(name):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8", errors="ignore") as f:
        return f.read()


def parse_event_rules(txt):
    """Return {rule_id: {'source': str, 'name': str, 'map': str, 'text': str}}."""
    out = {}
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
        sm = re.search(r'source\s*=\s*"([^"]*)"', blk)
        nm = re.search(r'name\s*=\s*"([^"]*)"', blk)
        mp = re.search(r'map\s*=\s*"([^"]*)"', blk)
        out[int(m.group(1))] = {
            "source": sm.group(1) if sm else "",
            "name": nm.group(1) if nm else "",
            "map": mp.group(1) if mp else "",
            "text": " ".join(blk.split())[:500],
        }
    return out


def parse_questdata(txt):
    qids = {int(x) for x in re.findall(r"qid=(\d+)", txt)}
    roots = {int(x) for x in re.findall(r"root=(\d+)", txt)}
    return qids, roots


# Explicit, reviewed non-radar rows. These are kept out of the uncovered/review
# buckets only with a documented reason: internal cinematics, repeatable
# services/training, ambient world-map notes/rumors, shop/transport hawkers,
# and orphan duplicate rows with no accessible entry point.
ROW_EXCLUSIONS = {
    # ---- transport / paid service / shop / repeatable training ----
    8601: ("excluded_service", "同游沼渡船（交通服务对话）"),
    8602: ("excluded_service", "同游沼渡船（交通服务对话）"),
    11446: ("excluded_service", "舞舫付费看舞服务"),
    11501: ("excluded_service", "船夫摆渡服务"),
    11502: ("excluded_service", "名剑山庄船夫摆渡服务"),
    11681: ("excluded_service", "幽云泽船夫（送南疆）"),
    11682: ("excluded_service", "幽云泽船夫（送江南）"),
    13208: ("excluded_service", "仙人渡胡商商店兜售"),
    18511: ("excluded_service", "胡商安东尼玉石兑换"),
    30202: ("excluded_service", "甘泉村二次铸剑（可重复兑换刀/剑/拳/枪）"),
    11333: ("excluded_service", "王钧可重复食谱发放（已有 event_rules 覆盖）"),
    11334: ("excluded_service", "王钧可重复食谱发放（已有 event_rules 覆盖）"),
    14051: ("excluded_service", "元风门派日常发放（收集药材）"),
    14071: ("excluded_service", "元风门派日常发放（代送信笺）"),
    14101: ("excluded_service", "元风门派日常发放（搜集药材）"),
    14151: ("excluded_service", "元风门派日常发放（比武交流）"),
    32582: ("excluded_service", "游仙村步婆婆看相"),
    32651: ("excluded_service", "游仙岛路达操练儿郎（可重复训练/领奖）"),
    32652: ("excluded_service", "游仙岛路达操练儿郎（可重复训练/领奖）"),
    32656: ("excluded_service", "游仙岛路达操练儿郎（可重复再次受领）"),
    # ---- ambient / world-map notes & rumors ----
    18571: ("excluded_ambient", "世界地图宇文逸独白（叶飞/莲心湖去向提示，无任务门禁）"),
    18576: ("excluded_ambient", "世界地图宇文逸独白（荀杳杳/南疆去向提示，无任务门禁）"),
    18700: ("excluded_ambient", "世界地图天佛窟环境过场"),
    18701: ("excluded_ambient", "世界地图天佛窟环境传闻"),
    18702: ("excluded_ambient", "平康城环境闲聊（天佛窟风声）"),
    18704: ("excluded_ambient", "世界地图天佛窟环境过场"),
    18706: ("excluded_ambient", "世界地图各路人物觊觎神功的环境传闻"),
    18707: ("excluded_ambient", "世界地图各路人物觊觎神功的环境传闻"),
    18708: ("excluded_ambient", "世界地图恶人谷弟子环境传闻"),
    18709: ("excluded_ambient", "世界地图恶哪吒环境传闻"),
    18710: ("excluded_ambient", "世界地图赶尸人环境传闻"),
    18711: ("excluded_ambient", "世界地图跛足老道环境传闻"),
    18712: ("excluded_ambient", "世界地图大渊勇士环境传闻"),
    18713: ("excluded_ambient", "世界地图柳生卫门环境传闻"),
    18714: ("excluded_ambient", "世界地图项虬龙环境传闻"),
    29538: ("excluded_ambient", "姑苏比武招亲前的DLC提示旁白（非任务）"),
    11387: ("excluded_ambient", "城隍庙机关木人触发点（仅省略号拟声，无剧情内容）"),
    # ---- internal story cinematics / branch flows ----
    11673: ("excluded_cinematic", "秦烈救援分支内部过场"),
    11674: ("excluded_cinematic", "秦烈救援分支内部过场"),
    11677: ("excluded_cinematic", "秦烈不救分支内部过场"),
    11678: ("excluded_cinematic", "秦烈不救分支内部过场"),
    12809: ("excluded_cinematic", "主线内部过场（蓝图自动推进）"),
    12810: ("excluded_cinematic", "主线内部过场（蓝图自动推进）"),
    13451: ("excluded_cinematic", "天龙帮剧情内部过场"),
    14195: ("excluded_cinematic", "武当主线内部过场"),
    17167: ("excluded_cinematic", "凤凰洞主线内部过场"),
    17354: ("excluded_cinematic", "长生殿剧情内部过场"),
    17508: ("excluded_cinematic", "商葶苧医治莫离流程内部过场（入口 17505 已覆盖）"),
    17512: ("excluded_cinematic", "商葶苧医治莫离流程内部过场（入口 17505 已覆盖）"),
    17513: ("excluded_cinematic", "商葶苧医治莫离流程内部过场（入口 17505 已覆盖）"),
    17514: ("excluded_cinematic", "商葶苧医治莫离流程内部过场（入口 17505 已覆盖）"),
    24093: ("excluded_cinematic", "峋谷关主线内部过场"),
    24114: ("excluded_cinematic", "峋谷关主线内部过场"),
    26051: ("excluded_cinematic", "辽城/峋谷关主线内部过场"),
    26052: ("excluded_cinematic", "主线内部过场"),
    26054: ("excluded_cinematic", "主线内部过场"),
    26055: ("excluded_cinematic", "天龙帮主线内部过场"),
    26056: ("excluded_cinematic", "天龙帮主线内部过场"),
    26061: ("excluded_cinematic", "主线内部过场"),
    26063: ("excluded_cinematic", "武当主线内部过场"),
    29160: ("excluded_cinematic", "主线内部过场"),
    28047: ("excluded_cinematic", "仙人渡主线内部过场"),
    28048: ("excluded_cinematic", "世界地图主线内部过场"),
    30106: ("excluded_cinematic", "一线天主线内部过场"),
    30107: ("excluded_cinematic", "一线天主线内部过场"),
    30108: ("excluded_cinematic", "一线天主线内部过场"),
    30821: ("excluded_cinematic", "主线内部过场（蓝图自动推进）"),
    32804: ("excluded_cinematic", "东海仙宗【九州绘卷】终章内部过场"),
    17666: ("excluded_cinematic", "姑苏城比武招亲擂台过场（王霸天/汪曲舞台CG，随主线演出非独立隐藏剧情）"),
    # ---- named-quest dialogue variants / orphans ----
    12621: ("excluded_named_dialogue", "【支线】伤魂调·序曲 与李元兴对话选项（命名任务已追踪）"),
    12656: ("excluded_named_dialogue", "【支线】玉容皓皓 回丐帮找李元兴对话选项（命名任务已追踪）"),
    16001: ("excluded_orphan", "柳麻衣孤立对话行（root 16013 无可用入口）"),
    16004: ("excluded_orphan", "柳麻衣重复对话行（与 16003 文案重复，无可用入口）"),
}

def get_ras(tr):
    out = []
    for field in ("RequirementActionSettings", "出来条件和执行"):
        val = (tr.get("props") or {}).get(field)
        if isinstance(val, dict):
            val = [val]
        if isinstance(val, list):
            for ras in val:
                if isinstance(ras, dict):
                    out.append(ras)
    return out


def parse_trigger(tr, mapnames):
    """Extract normalized action/requirement info and display map guess."""
    reqs, actions = [], []
    for ras in get_ras(tr):
        for r in ras.get("Requirements") or []:
            if isinstance(r, dict) and r.get("Type") and r.get("Id"):
                reqs.append({
                    "t": str(r["Type"]).split("::")[-1],
                    "id": int(r["Id"]),
                    "num": int(r.get("Num") or 0),
                })
        for a in ras.get("Actions") or []:
            if not isinstance(a, dict):
                continue
            t = str(a.get("Type", "")).split("::")[-1]
            ids = []
            if isinstance(a.get("Id"), (int, float)):
                ids = [int(a.get("Id"))]
            elif isinstance(a.get("Id"), list):
                ids = [int(x) for x in a.get("Id") if isinstance(x, (int, float))]
            for tid in ids:
                actions.append({"t": t, "id": tid, "num": int(a.get("Num") or 0)})
    path = str(tr.get("map") or "")
    seg = path.split("/")[-1] if path else ""
    disp = mapnames.get(seg)
    if not disp:
        if path.startswith("World/"):
            disp = "世界地图"
        else:
            disp = seg or "(unknown map)"
    return {
        "map_path": path,
        "map": disp,
        "actor": str(tr.get("actor") or ""),
        "reqs": reqs,
        "actions": actions,
    }


def root_of(q, rid):
    cur = str(int(rid))
    seen = set()
    while cur in q and cur not in seen:
        seen.add(cur)
        owner = int(q[cur].get("owner") or 0)
        if owner == 0:
            return cur
        cur = str(owner)
    return cur


def row_name(q, rid):
    v = q.get(str(int(rid))) or {}
    return str(v.get("name") or "").strip()


def row_desc(q, rid):
    v = q.get(str(int(rid))) or {}
    return str(v.get("desc") or "").strip()


LOC_INDEX = collections.defaultdict(list)


def build_loc_index(loc):
    idx = collections.defaultdict(list)
    for k in loc:
        m = re.match(r"(\d+)_", k)
        if m:
            idx[int(m.group(1))].append(k)
    for v in idx.values():
        v.sort()
    return idx


def dialogue_keys(rid):
    return [k for k in LOC_INDEX.get(int(rid), []) if ("Dlg" in k or "Option" in k)]


def dialogue_clue(rid, limit=90):
    for k in dialogue_keys(rid):
        s = str(LOC_INDEX_SRC.get(k) or "").strip()
        if not s:
            continue
        # Keep the line after the speaker marker, short for report readability.
        s = " ".join(s.split())
        return s[:limit]
    return ""


LOC_INDEX_SRC = {}


def main():
    global LOC_INDEX, LOC_INDEX_SRC
    q = load_json("quest_full.json", {}) or {}
    loc = load_json("loc_quests.json", {}) or {}
    LOC_INDEX_SRC = loc
    LOC_INDEX = build_loc_index(loc)
    meta = load_json("scene_events_meta.json", {}) or {}
    triggers_raw = load_json("map_triggers.json", []) or []
    bp = load_json("quest_blueprint_logic.json", {}) or {}
    manifest = load_json("quest_assets_manifest.json", {}) or {}
    mapnames = load_json("mapnames.json", {}) or {}
    rules = parse_event_rules(read_text("event_rules.lua"))
    qd_qids, qd_roots = parse_questdata(read_text("questdata.lua"))

    # ---- quest tree -----------------------------------------------------
    children = collections.defaultdict(list)
    for ks, v in q.items():
        try:
            children[int(v.get("owner") or 0)].append(int(ks))
        except Exception:
            pass
    root_cache = {}

    def get_root(rid):
        if rid not in root_cache:
            root_cache[rid] = int(root_of(q, rid))
        return root_cache[rid]

    chain_cache = {}

    def get_chain(root):
        root = int(root)
        if root in chain_cache:
            return chain_cache[root]
        # root 0 is the pseudo-owner bucket, not a real parent quest; never expand it.
        if root == 0:
            out = {root}
        else:
            out, stack = {root}, [root]
            while stack:
                x = stack.pop()
                for c in children.get(x, []):
                    if c not in out:
                        out.add(c)
                        stack.append(c)
        chain_cache[root] = out
        return out

    def is_named(rid):
        return bool(row_name(q, rid) or row_desc(q, rid))

    # ---- scene events coverage -----------------------------------------
    scene_rows = set()
    scene_roots = set()
    scene_trigger_keys = set()   # (actor, map_path) and (actor, None)
    scene_by_row = {}
    for ev_id, ev in meta.items():
        if not isinstance(ev, dict):
            continue
        rid = ev.get("row")
        if rid is not None:
            try:
                rid = int(rid)
                scene_rows.add(rid)
                scene_by_row.setdefault(rid, []).append(ev_id)
            except Exception:
                rid = None
        pv = ev.get("prov") or {}
        # An event emitted for a root / hidden_root / explicit chain covers the
        # whole declared chain. A single leaf event does not cover siblings.
        for k in ("hidden_root", "root"):
            val = ev.get(k) or pv.get(k)
            if val:
                try:
                    r = int(val)
                    if r:
                        scene_roots.add(r)
                except Exception:
                    pass
        for c in pv.get("chain") or []:
            try:
                c = int(c)
                if c:
                    scene_roots.add(c)
            except Exception:
                pass
        if rid is not None and rid != 0 and get_root(rid) == rid:
            scene_roots.add(rid)
        ta = pv.get("trigger_actor")
        tm = pv.get("trigger_map")
        if ta:
            scene_trigger_keys.add((str(ta), str(tm or "")))
    scene_covered_rows = set(scene_rows)
    for r in scene_roots:
        scene_covered_rows |= get_chain(r)

    # ---- event rules coverage ------------------------------------------
    rule_covered_rows = set()
    rule_covered_roots = set()
    for rule_id in rules:
        if rule_id in q:
            rule_covered_rows.add(rule_id)
            if get_root(rule_id) == rule_id or children.get(rule_id):
                rule_covered_roots.add(rule_id)
                rule_covered_rows |= get_chain(rule_id)
        r = get_root(rule_id)
        if r in q and (r == rule_id or children.get(rule_id)):
            rule_covered_roots.add(r)
            rule_covered_rows |= get_chain(r)

    # ---- questdata coverage --------------------------------------------
    questdata_covered_rows = set()
    for r in qd_roots:
        if r in q:
            questdata_covered_rows |= get_chain(r)
    questdata_covered_rows |= {x for x in qd_qids if x in q}

    # ---- triggers index -------------------------------------------------
    triggers = []
    tr_by_row = collections.defaultdict(list)     # actor JHTriggerBox<row>
    tr_by_target = collections.defaultdict(list)  # JumpStep/CQuestStep etc target
    for idx, tr in enumerate(triggers_raw):
        ti = parse_trigger(tr, mapnames)
        ti["idx"] = idx
        triggers.append(ti)
        am = re.match(r"JHTriggerBox(\d+)(?:-\d+)?$", ti["actor"])
        if am:
            tr_by_row[int(am.group(1))].append(idx)
        for a in ti["actions"]:
            tr_by_target[a["id"]].append(idx)

    # ---- LS_CG assets ---------------------------------------------------
    ls_assets = collections.defaultdict(list)
    if os.path.exists(PAKLIST):
        with open(PAKLIST, encoding="utf-8", errors="ignore") as f:
            for line in f:
                p = line.strip()
                m = re.search(r"LS_CG-([0-9A-Za-z_]+)\.uasset$", p)
                if m:
                    ls_assets[m.group(1)].append(p)

    # ---- auto targets (quest/blueprint bookkeeping) ---------------------
    auto_targets = collections.defaultdict(set)  # target -> set of sources
    for ks, v in q.items():
        rid = int(ks)
        for a in v.get("finished_actions") or []:
            if not isinstance(a, dict):
                continue
            t = str(a.get("type", "")).split("::")[-1]
            tid = int(a.get("id") or 0)
            if t in ("JumpStep", "CQuestStep") and tid and tid != rid:
                auto_targets[tid].add("row:%d" % rid)
        for lst in v.get("opt_actions") or []:
            for a in lst or []:
                if not isinstance(a, dict):
                    continue
                t = str(a.get("type", "")).split("::")[-1]
                tid = int(a.get("id") or 0)
                if t in ("JumpStep", "CQuestStep") and tid and tid != rid:
                    auto_targets[tid].add("opt:%d" % rid)
    for ks, v in bp.items():
        try:
            rid = int(ks)
        except Exception:
            continue
        for j in (v or {}).get("jumps") or []:
            args = (j or {}).get("args") or []
            if args and isinstance(args[0], (int, float)) and args[0]:
                tid = int(args[0])
                if tid != rid:
                    auto_targets[tid].add("bp:%d" % rid)

    # ---- classify every quest row --------------------------------------
    rows_out = {}
    category_counts = collections.Counter()
    uncovered_rows = {}
    review_dialogue_rows = {}

    # Precompute which rows are strongly bound to a map trigger/cutscene.
    for ks, v in q.items():
        rid = int(ks)
        root = get_root(rid)
        rnamed = bool(row_name(q, root) or row_desc(q, root))
        own_named = bool(row_name(q, rid) or row_desc(q, rid))
        has_trigger_actor = rid in tr_by_row
        has_trigger_target = rid in tr_by_target
        has_ls = (str(rid) != "0" and str(rid) in ls_assets)
        dkeys = dialogue_keys(rid)
        has_dialogue = bool(dkeys)
        req_npc = v.get("req_npc") or []
        has_manifest = bool(((manifest.get(ks) or {}).get("assets")))
        has_bp = bool(bp.get(ks))

        # 1) explicit coverage (order matters: row event first, then chain/rule/questdata)
        if rid in scene_rows:
            cat, reason, ref = "scene_event", "in scene_events.lua", ",".join(scene_by_row.get(rid, [])[:3])
        elif root in scene_roots or rid in scene_roots:
            cat, reason, ref = "scene_chain_covered", "covered by scene event of chain root", str(root)
        elif rid in rule_covered_rows:
            ref_rules = [str(k) for k in rules if k == rid or (k in rule_covered_roots and get_root(rid) == k)]
            cat, reason, ref = "event_rule", "covered by event_rules.lua", ",".join(ref_rules[:3])
        elif rid in questdata_covered_rows:
            cat, reason, ref = "questdata", "covered by normal NPC quest table", str(root if root in qd_roots else rid)
        elif rid in ROW_EXCLUSIONS:
            cat, reason = ROW_EXCLUSIONS[rid]
            ref = ""
        elif own_named or rnamed:
            cat = "named_quest"
            reason = "own name/desc" if own_named else "belongs to named quest root %s" % root
            ref = "" if own_named else str(root)
        else:
            # Unnamed chain: strong hooks mean this row needs to be either an
            # emitted scene event or explicitly covered by a rule. A trigger
            # bound to a row with zero dialogue/cutscene/NPC content is only a
            # chapter-flow JumpStep gate, not a player-facing scene.
            strong = has_trigger_actor or has_trigger_target or has_ls
            has_content = has_dialogue or has_ls or bool(req_npc)
            if strong and not has_content:
                cat = "flow_only_trigger"
                reason = "map trigger/JumpStep flow without dialogue or cutscene content"
                ref = ""
            elif strong:
                cat = "UNCOVERED_MAP_EVENT"
                bits = []
                if has_trigger_actor:
                    bits.append("trigger_actor=" + ",".join(
                        sorted({triggers[i]["actor"] + "@" + triggers[i]["map"] for i in tr_by_row[rid]})))
                if has_trigger_target:
                    bits.append("trigger_target=" + ",".join(
                        sorted({triggers[i]["actor"] + "@" + triggers[i]["map"] for i in tr_by_target[rid]})))
                if has_ls:
                    bits.append("LS_CG=" + ";".join(sorted(ls_assets[str(rid)])[:2]))
                reason = "; ".join(bits)
                ref = ""
                uncovered_rows[rid] = {
                    "row": rid, "root": root,
                    "trigger_actor": [{"actor": triggers[i]["actor"], "map": triggers[i]["map"],
                                       "map_path": triggers[i]["map_path"],
                                       "reqs": triggers[i]["reqs"], "actions": triggers[i]["actions"]}
                                      for i in tr_by_row.get(rid, [])],
                    "trigger_targets": [{"actor": triggers[i]["actor"], "map": triggers[i]["map"],
                                         "map_path": triggers[i]["map_path"], "actions": triggers[i]["actions"]}
                                        for i in tr_by_target.get(rid, [])],
                    "ls_cg": sorted(ls_assets.get(str(rid), []))[:5],
                    "dialogue": dialogue_clue(rid, 120),
                    "req_npc": req_npc,
                }
            elif has_dialogue or req_npc:
                # Could be a talk-only hidden scene; keep it visible for review
                # rather than silently treating it as dead data.
                if req_npc or (v.get("req") or v.get("fin_req")):
                    cat = "REVIEW_DIALOGUE_ONLY"
                    reason = "unnamed dialogue/NPC step without trigger box, LS_CG, rule or scene event"
                    ref = ""
                    review_dialogue_rows[rid] = {
                        "row": rid, "root": root, "req_npc": req_npc,
                        "dialogue": dialogue_clue(rid, 100),
                    }
                else:
                    cat = "internal_auto" if rid in auto_targets else "orphan_dialogue"
                    reason = (("auto-advanced via " + ",".join(sorted(auto_targets[rid])[:3]))
                              if rid in auto_targets else "unnamed dialogue row without map hook or external gate")
                    ref = ""
            elif rid in auto_targets:
                cat, reason, ref = "internal_auto", "auto-advanced via " + ",".join(sorted(auto_targets[rid])[:3]), ""
            elif has_manifest or has_bp:
                cat, reason, ref = "internal_asset", "has blueprint/manifest only, no map or dialogue hook", ""
            else:
                cat, reason, ref = "orphan_data", "no trigger, cutscene, NPC, dialogue or rule binding", ""

        category_counts[cat] += 1
        rows_out[str(rid)] = {
            "row": rid,
            "name": row_name(q, rid),
            "root": root,
            "root_name": row_name(q, root),
            "class": str(v.get("class") or ""),
            "category": cat,
            "reason": reason,
            "ref": ref,
            "has_trigger_actor": has_trigger_actor,
            "has_trigger_target": has_trigger_target,
            "has_ls_cg": has_ls,
            "has_dialogue": has_dialogue,
            "req_npc": req_npc,
            "auto": sorted(auto_targets.get(rid, []))[:6],
            "dialogue": dialogue_clue(rid, 100),
            "map_guess": sorted({triggers[i]["map"] for i in tr_by_row.get(rid, []) + tr_by_target.get(rid, [])}),
        }

    # ---- classify triggers ---------------------------------------------
    trigger_out = []
    trig_cat_counts = collections.Counter()
    for ti in triggers:
        actor, map_path = ti["actor"], ti["map_path"]
        am = re.match(r"JHTriggerBox(\d+)(?:-\d+)?$", actor)
        actor_row = int(am.group(1)) if am else None
        target_ids = [a["id"] for a in ti["actions"]]
        bound_ids = [x for x in ([actor_row] + target_ids) if x and str(x) in rows_out]
        # exact match via scene event prov first; common actor names like
        # JHTriggerBox repeat across maps, so never match actor alone.
        covered_scene = ((actor, map_path) in scene_trigger_keys
                         or any(x in scene_covered_rows for x in bound_ids))
        covered_rule = any(x in rule_covered_rows for x in bound_ids)
        covered_qd = any(x in questdata_covered_rows for x in bound_ids)
        any_named = any(is_named(x) or is_named(get_root(x)) for x in bound_ids)
        any_uncovered = any(rows_out[str(x)]["category"] == "UNCOVERED_MAP_EVENT" for x in bound_ids)
        if covered_scene:
            cat, reason = "scene_event", "matched scene_events trigger/row coverage"
        elif covered_rule:
            cat, reason = "event_rule", "bound target covered by event_rules.lua"
        elif covered_qd:
            cat, reason = "questdata", "bound target covered by questdata"
        elif any_uncovered:
            cat, reason = "UNCOVERED_TRIGGER", "bound target is an uncovered map event row"
        elif any_named:
            cat, reason = "named_quest_flow", "bound target belongs to a named quest"
        elif not ti["actions"] and ti["reqs"]:
            cat, reason = "map_requirement_flow", "requirement-only map gate (no quest action)"
        elif actor_row is None and not ti["actions"]:
            cat, reason = "map_requirement_flow", "map trigger without quest binding"
        elif bound_ids and all(rows_out[str(x)]["category"] in
                               ("internal_auto", "orphan_data", "orphan_dialogue", "internal_asset", "flow_only_trigger")
                               or str(rows_out[str(x)]["category"]).startswith("excluded_")
                               for x in bound_ids):
            cat, reason = "internal_flow", "bound target is an internal/orphan/excluded row"
        else:
            # No bound quest row in the quest table (old map gate / service
            # trigger / action target outside quest_full). Keep it visible but
            # do not call it unclassified: there is no quest event to display.
            cat, reason = "map_flow", "no covered quest row binding (map/service trigger)"
        trig_cat_counts[cat] += 1
        trigger_out.append({
            "idx": ti["idx"], "actor": actor, "map": ti["map"], "map_path": map_path,
            "reqs": ti["reqs"], "actions": ti["actions"],
            "actor_row": actor_row, "bound_rows": bound_ids,
            "category": cat, "reason": reason,
        })

    # ---- classify LS_CG assets -----------------------------------------
    cutscene_out = []
    cut_cat_counts = collections.Counter()
    for cid, paths in ls_assets.items():
        if cid == "0":
            cat = "placeholder_cutscene"
            cut_cat_counts[cat] += 1
            cutscene_out.append({"id": cid, "category": cat, "rows": [], "paths": paths[:2]})
            continue
        if not cid.isdigit():
            cat = "non_numeric_asset"
            cut_cat_counts[cat] += 1
            cutscene_out.append({"id": cid, "category": cat, "rows": [], "paths": paths[:3]})
            continue
        rid = int(cid)
        if str(rid) not in rows_out:
            cat = "unbound_cutscene"
        else:
            rc = rows_out[str(rid)]["category"]
            cat = "UNCOVERED_CUTSCENE" if rc == "UNCOVERED_MAP_EVENT" else "row_" + rc
        cut_cat_counts[cat] += 1
        cutscene_out.append({"id": rid, "category": cat, "rows": [rid], "paths": paths[:3]})

    # ---- gap groups by root --------------------------------------------
    gap_groups = collections.defaultdict(lambda: {
        "root": None, "class": "", "rows": [], "maps": set(),
        "trigger_actors": set(), "ls_cg": 0, "clues": [],
    })
    for rid, u in uncovered_rows.items():
        root = u["root"]
        g = gap_groups[root]
        g["root"] = root
        g["class"] = str((q.get(str(root)) or {}).get("class") or "")
        g["rows"].append(rid)
        for t in u["trigger_actor"] + u["trigger_targets"]:
            g["maps"].add(t["map"])
            g["trigger_actors"].add(t["actor"])
        if u["ls_cg"]:
            g["ls_cg"] += 1
            for p in u["ls_cg"]:
                mm = re.search(r"/Maps/(.+?)/Quest/", p)
                if mm:
                    g["maps"].add(mm.group(1))
        if u["dialogue"] and len(g["clues"]) < 3:
            g["clues"].append(u["dialogue"])
    gap_groups_out = []
    for root, g in sorted(gap_groups.items()):
        gap_groups_out.append({
            "root": root,
            "row_count": len(g["rows"]),
            "rows": sorted(g["rows"]),
            "class": g["class"],
            "maps": sorted(g["maps"]),
            "trigger_actors": sorted(g["trigger_actors"])[:12],
            "ls_cg_count": g["ls_cg"],
            "clues": g["clues"],
        })

    review_groups = collections.defaultdict(list)
    for rid, r in review_dialogue_rows.items():
        review_groups[r["root"]].append(rid)
    review_groups_out = [{"root": r, "row_count": len(v), "rows": sorted(v)[:30]}
                         for r, v in sorted(review_groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))]

    # ---- map summary ----------------------------------------------------
    map_summary = collections.defaultdict(lambda: {"triggers": 0, "uncovered_rows": 0, "events": 0})
    for t in trigger_out:
        map_summary[t["map"]]["triggers"] += 1
    for u in uncovered_rows.values():
        for t in u["trigger_actor"] + u["trigger_targets"]:
            map_summary[t["map"]]["uncovered_rows"] += 1
    for ev in meta.values():
        if isinstance(ev, dict) and ev.get("map"):
            map_summary[str(ev["map"])]["events"] += 1

    # ---- regression samples -------------------------------------------
    # Known tricky chains that must never silently regress to uncovered.
    regression_expect = {
        18901: "scene_event", 18902: "scene_event", 18903: "scene_event",
        18904: "scene_event", 18905: "scene_event", 18906: "scene_event",
        17505: "scene_event", 31306: "scene_event", 31301: "scene_event",
        32029: "scene_event", 32086: "scene_event", 32002: "scene_event",
        18961: "scene_event", 18962: "scene_event", 20008: "scene_event",
        18752: "scene_event", 18620: "scene_event", 18785: "scene_event",
        28061: "scene_event", 18605: "scene_event", 18646: "scene_event",
        15302: "scene_event", 17401: "scene_event", 17612: "scene_event",
        17666: "excluded_cinematic", 30383: "scene_event", 29171: "scene_event",
        28051: "scene_event", 5255: "scene_event", 5415: "scene_event",
        5854: "scene_event", 6230: "scene_event", 12647: "scene_event",
        13423: "scene_event", 16146: "scene_event", 16663: "scene_event",
        21107: "scene_event", 22461: "scene_event",
    }
    regression_failures = []
    for rid, want in regression_expect.items():
        got = (rows_out.get(str(rid)) or {}).get("category")
        if got != want:
            regression_failures.append({"row": rid, "expected": want, "got": got})

    # ---- summary / exit -------------------------------------------------
    unclassified_rows = category_counts.get("UNCLASSIFIED", 0)
    unclassified_triggers = trig_cat_counts.get("UNCLASSIFIED_TRIGGER", 0)
    uncovered_count = len(uncovered_rows)
    strict = "--strict" in sys.argv[1:]
    only_gaps = "--gaps" in sys.argv[1:]

    summary = {
        "quest_rows": len(rows_out),
        "triggers": len(trigger_out),
        "ls_cg_assets": sum(len(v) for v in ls_assets.values()),
        "ls_cg_ids": len(ls_assets),
        "scene_events": len(meta),
        "event_rules": len(rules),
        "categories": dict(category_counts),
        "trigger_categories": dict(trig_cat_counts),
        "cutscene_categories": dict(cut_cat_counts),
        "uncovered_map_event_rows": uncovered_count,
        "uncovered_map_event_groups": len(gap_groups_out),
        "review_dialogue_only_rows": len(review_dialogue_rows),
        "review_dialogue_only_groups": len(review_groups_out),
        "unclassified_rows": unclassified_rows,
        "unclassified_triggers": unclassified_triggers,
        "regression_failures": regression_failures,
    }

    ledger = {
        "summary": summary,
        "uncovered_groups": gap_groups_out,
        "review_dialogue_groups": review_groups_out,
        "rows": rows_out,
        "triggers": trigger_out,
        "cutscenes": cutscene_out,
        "maps": {k: v for k, v in sorted(map_summary.items(), key=lambda kv: -kv[1]["triggers"])},
    }
    with open(os.path.join(HERE, "coverage_ledger.json"), "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=1)

    lines = []
    lines.append("== QuestRadar coverage ledger ==")
    lines.append("quest_rows=%d triggers=%d ls_cg_ids=%d (assets=%d) scene_events=%d event_rules=%d" % (
        len(rows_out), len(trigger_out), len(ls_assets), summary["ls_cg_assets"], len(meta), len(rules)))
    lines.append("row_categories: " + ", ".join("%s=%d" % (k, v) for k, v in category_counts.most_common()))
    lines.append("trigger_categories: " + ", ".join("%s=%d" % (k, v) for k, v in trig_cat_counts.most_common()))
    lines.append("cutscene_categories: " + ", ".join("%s=%d" % (k, v) for k, v in cut_cat_counts.most_common()))
    lines.append("UNCOVERED_MAP_EVENTS rows=%d groups=%d | REVIEW_DIALOGUE_ONLY rows=%d groups=%d | UNCLASSIFIED rows=%d triggers=%d | REGRESSION_FAIL=%d" % (
        uncovered_count, len(gap_groups_out), len(review_dialogue_rows), len(review_groups_out),
        unclassified_rows, unclassified_triggers, len(regression_failures)))
    if not only_gaps:
        lines.append("")
        lines.append("Uncovered map-event groups (unnamed chain bound to trigger box / JumpStep / LS_CG):")
        for g in gap_groups_out:
            lines.append("  root %d | rows=%d | maps=%s | LS_CG=%d | actors=%s" % (
                g["root"], g["row_count"], ",".join(g["maps"]) or "?", g["ls_cg_count"],
                ",".join(g["trigger_actors"])))
            if g["clues"]:
                lines.append("      clue: " + g["clues"][0][:110])
        lines.append("")
        lines.append("Dialogue-only unnamed groups needing review (no map trigger / LS_CG):")
        for g in review_groups_out[:40]:
            lines.append("  root %d | rows=%d | sample=%s" % (g["root"], g["row_count"], g["rows"][:8]))
        if len(review_groups_out) > 40:
            lines.append("  ... (%d more groups, see coverage_ledger.json)" % (len(review_groups_out) - 40))
        lines.append("")
        lines.append("Top maps by trigger count (triggers / uncovered-bound rows / scene events):")
        for m, v in list(ledger["maps"].items())[:40]:
            if v["uncovered_rows"] or v["events"]:
                lines.append("  %-14s triggers=%-4d uncovered=%-3d events=%d" % (
                    m, v["triggers"], v["uncovered_rows"], v["events"]))
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "coverage_ledger.txt"), "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt, end="")
    print("COVERAGE rows=%d uncovered=%d groups=%d review=%d unclassified=%d regress_fail=%d" % (
        len(rows_out), uncovered_count, len(gap_groups_out), len(review_dialogue_rows),
        unclassified_rows, len(regression_failures)))
    if regression_failures:
        for x in regression_failures:
            print("REGRESSION_FAIL", json.dumps(x, ensure_ascii=False))

    if unclassified_rows or unclassified_triggers or regression_failures:
        return 1
    if strict and uncovered_count:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
