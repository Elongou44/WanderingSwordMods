#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""全量覆盖审计：支线根 + 事件规则 + 场景隐藏剧情，一次跑完。

与构建脚本解耦（只读生成结果），用于每次改完 build_* 后回归：
  - 每个有名字的非日常支线根，至少被 questdata/event_rules/scene_events 覆盖；
  - event_rules 每条规则条件可解析、PreQuest 目标存在、限时窗口带关闭条件；
  - scene_events 无空条件、无内部自动过场、无门派日常内部场景、触发型无漏条件。
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)

# 已知「不单独作为可接/进行中展示」的根任务及原因（改这里必须有解包/主流程依据）
ALLOWED_UNLISTED_ROOTS = {
    11420: "【姑苏灯会】猜灯谜：主线 5401-5406 内部剧情行，main.lua IGNORE_SIDE_ROOTS",
    11942: "【支线】莲湖会晤：空根，无子步骤；同名隐藏剧情由 11943 场景事件覆盖",
    14127: "【支线】归元刀法：auto_reward_roots 奖励标记，由门派日常清剿饿虎坡蓝图自动完成",
    16500: "【支线】幽云泽遇伏：飞蝎使(16091#1)进行中由世界地图事件触发并直接完成，非可接",
    28000: "【碧海仙踪】东海明珠：DLC 章节根，子任务 28070 等以它为窗口展示，不单列根",
    28200: "【碧海仙踪】东海仙踪：DLC 章节根，子任务 28220/28400/28900 等以它为窗口展示，不单列根",
}


def load_json(name):
    with open(name, encoding="utf-8") as f:
        return json.load(f)


def read_text(name):
    with open(name, encoding="utf-8") as f:
        return f.read()


def parse_events_rules(text):
    blocks = {}
    for m in re.finditer(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \},", text, re.S):
        rid = int(m.group(1))
        b = m.group(2)
        conds = [
            (t, int(i), int(float(n)))
            for t, i, n in re.findall(r'\{t="(\w+)",\s*id=(\d+),\s*num=([\d.]+)', b)
        ]
        blocks[rid] = {
            "body": b,
            "name": (re.search(r'name\s*=\s*"([^"]*)"', b) or [None, ""])[1],
            "map": (re.search(r'map\s*=\s*"([^"]*)"', b) or [None, ""])[1],
            "source": (re.search(r'source\s*=\s*"([^"]*)"', b) or [None, ""])[1],
            "conds": conds,
            "has_alternates": "alternates" in b,
        }
    return blocks


def parse_scene_events(text):
    rows = {}
    for m in re.finditer(r"\n    \{\n(.*?)\n    \},", text, re.S):
        b = m.group(1)
        rm = re.search(r"row\s*=\s*(\d+)", b)
        if not rm:
            continue
        row = int(rm.group(1))
        conds = [
            (t, int(i), int(float(n)))
            for t, i, n in re.findall(r'\{t="(\w+)",\s*id=(\d+),\s*num=([\d.]+)', b)
        ]
        rows[row] = {
            "body": b,
            "name": (re.search(r'name\s*=\s*"([^"]*)"', b) or [None, ""])[1],
            "map": (re.search(r'map\s*=\s*"([^"]*)"', b) or [None, ""])[1],
            "conds": conds,
            "entry_open": bool(re.search(r"entry_open\s*=\s*true", b)),
            "hidden_root": int((re.search(r"hidden_root\s*=\s*(\d+)", b) or [None, "0"])[1]),
        }
    return rows


def main():
    q = load_json("quest_full.json")
    loc = load_json("loc_quests.json")
    meta_raw = load_json("scene_events_meta.json")
    meta = {int(v["row"]): v for v in meta_raw.values() if isinstance(v, dict) and "row" in v}
    qd = read_text("questdata.lua")
    er_text = read_text("event_rules.lua")
    se_text = read_text("scene_events.lua")

    def nm(i):
        v = q.get(str(int(i))) or {}
        return (loc.get(str(int(i)) + "_Name") or v.get("name") or "").strip()

    fails = []
    warns = []

    # ---------- A. 支线根覆盖 ----------
    qids = set(map(int, re.findall(r"qid=(\d+)", qd))) | set(map(int, re.findall(r"root=(\d+)", qd)))
    eroots = set(map(int, re.findall(r"\[(\d+)\]\s*=\s*\{", er_text)))
    srows = set(map(int, re.findall(r"row\s*=\s*(\d+)", se_text)))
    shidden = set(map(int, re.findall(r"hidden_root\s*=\s*(\d+)", se_text)))

    def root_of(i):
        seen = 0
        while i and str(i) in q and seen < 20:
            o = int(q[str(i)].get("owner") or 0)
            if o == 0:
                return i
            i = o
            seen += 1
        return i

    desc = collections.defaultdict(set)
    for k in q:
        if isinstance(q[k], dict):
            r = root_of(int(k))
            if r:
                desc[r].add(int(k))

    total_roots = 0
    uncovered = []
    for k, v in q.items():
        if not isinstance(v, dict) or int(v.get("owner") or 0) != 0 or "Secondary" not in str(v.get("class")):
            continue
        rid = int(k)
        name = nm(rid)
        if not name or "门派日常" in name:
            continue
        total_roots += 1
        fam = desc.get(rid, set()) | {rid}
        covered = bool((fam & qids) or (fam & eroots) or (fam & srows) or (rid in shidden) or (fam & shidden))
        if not covered and rid not in ALLOWED_UNLISTED_ROOTS:
            uncovered.append((rid, name))

    if uncovered:
        fails.append("未覆盖的命名支线根 %d 条：%s" % (len(uncovered), uncovered))
    unused_whitelist = [r for r in ALLOWED_UNLISTED_ROOTS if r not in {x[0] for x in uncovered} and r not in qids and r not in eroots and r not in srows and r not in shidden]
    print("A. 支线根覆盖：命名非日常支线根 %d，未覆盖(排除白名单) %d，白名单 %d" % (total_roots, len(uncovered), len(ALLOWED_UNLISTED_ROOTS)))

    # ---------- B. event_rules 规则自检 ----------
    rules = parse_events_rules(er_text)
    missing_rule_targets = []
    bad_windows = []
    bad_nums = []
    bad_types = []
    ALLOWED_TYPES = {"PreQuest", "NoQuest", "HasQuest", "Friendliness", "InTeam", "TeamMember", "Item", "Always", "Chance"}
    for rid, r in rules.items():
        if not r["map"]:
            fails.append("event_rules[%d] %s 缺 map" % (rid, r["name"]))
        if not r["conds"] and not r["has_alternates"]:
            fails.append("event_rules[%d] %s 无任何条件且无 alternates" % (rid, r["name"]))
        for t, i, n in r["conds"]:
            if t not in ALLOWED_TYPES:
                bad_types.append((rid, t))
            if t in ("PreQuest", "NoQuest", "HasQuest") and str(i) not in q:
                missing_rule_targets.append((rid, r["name"], t, i))
            if t == "PreQuest" and n not in (1, 4):
                bad_nums.append((rid, r["name"], t, i, n))
            if t == "NoQuest" and n not in (0, 4):
                bad_nums.append((rid, r["name"], t, i, n))
        if not r["has_alternates"]:
            # 与 build_event_rules.PREQ_OPEN_PERMANENT 一致：开启后无时限的场景/收集/Jade 根
            permanent_open = {5231, 5700, 28200}
            pre_active = [(i, n) for t, i, n in r["conds"] if t == "PreQuest" and n in (1, 2, 3)]
            for pid, pn in pre_active:
                if pid in permanent_open:
                    continue
                # 自身窗口关闭（NoQuest pid#4），或跨任务关闭（NoQuest other#0/#4），或说明中明确永久有效
                closed = any(
                    (t == "NoQuest" and ((i == pid and n == 4) or n in (0, 4)))
                    for t, i, n in r["conds"]
                )
                if not closed:
                    bad_windows.append((rid, r["name"], pid))
    if missing_rule_targets:
        fails.append("event_rules 引用了不存在的任务：%s" % missing_rule_targets[:10])
    if bad_windows:
        fails.append("event_rules PreQuest#1..3 未带关闭条件（可能永远可接）：%s" % bad_windows)
    if bad_nums:
        fails.append("event_rules 条件 num 异常：%s" % bad_nums[:10])
    if bad_types:
        fails.append("event_rules 未知条件类型：%s" % bad_types[:10])
    print("B. event_rules：%d 条，错误目标 %d，无关闭窗口 %d，异常 num %d，未知类型 %d" % (
        len(rules), len(missing_rule_targets), len(bad_windows), len(bad_nums), len(bad_types)))

    # ---------- C. scene_events 不变式 ----------
    scenes = parse_scene_events(se_text)
    if len(scenes) != len(meta):
        fails.append("scene_events.lua(%d) 与 scene_events_meta.json(%d) 条数不一致" % (len(scenes), len(meta)))
    if len(scenes) != len(srows):
        fails.append("scene_events.lua 中存在无法解析的条目")

    # 其它步骤的自动跳转目标（排除自跳）：item_cutscene 若属于这些目标，说明是内部过场不是独立地图事件
    auto_targets = set()
    for k, v in q.items():
        if not isinstance(v, dict):
            continue
        src = int(k)
        for f in ("finished_actions", "opt_actions"):
            acts = v.get(f) or []
            if f == "opt_actions":
                acts = [a for lst in acts for a in (lst if isinstance(lst, list) else [lst])]
            for a in acts:
                if not isinstance(a, dict):
                    continue
                if a.get("type") in ("JumpStep", "CQuestStep") and a.get("id") and int(a["id"]) != src:
                    auto_targets.add(int(a["id"]))
    bp = load_json("quest_blueprint_logic.json")
    for k, v in bp.items():
        for j in v.get("jumps") or []:
            args = j.get("args") or []
            if args and args[0] and int(args[0]) != int(k):
                auto_targets.add(int(args[0]))

    empty_reqs = []
    unknown_reqs = []
    internal_scenes = []
    daily_scenes = []
    missing_prov = []
    for row, r in sorted(scenes.items()):
        if not r["conds"]:
            # 允许 entry_open 的无条件触碰入口（由 main.lua 的 touch_entry 规则兜底）
            if not r["entry_open"]:
                empty_reqs.append((row, r["name"]))
        for t, i, n in r["conds"]:
            if t in ("PreQuest", "NoQuest", "HasQuest") and str(i) not in q:
                unknown_reqs.append((row, t, i))
        if row in auto_targets:
            prov0 = (meta.get(row) or {}).get("prov") or {}
            # 只有 item_cutscene 才是“被别的步骤自动跳过”的内部过场；带地图触发器的隐藏支线
            # （trigger_driven_hidden_root / blueprint_jump 等）本身是真实可触发事件，允许被父步骤激活。
            if prov0.get("rule") == "item_cutscene":
                internal_scenes.append((row, r["name"]))
        root = r["hidden_root"] or root_of(row)
        if root and "门派日常" in nm(root):
            daily_scenes.append((row, root, r["name"]))
        prov = (meta.get(row) or {}).get("prov") or {}
        if not prov:
            missing_prov.append(row)
        elif prov.get("rule") == "trigger_driven_hidden_root" and not prov.get("trigger_actor"):
            fails.append("scene[%d] %s 触发型事件缺 trigger_actor" % (row, r["name"]))
    if empty_reqs:
        fails.append("scene_events 空条件且非 entry_open：%s" % empty_reqs)
    if unknown_reqs:
        fails.append("scene_events 引用不存在任务：%s" % unknown_reqs[:10])
    if internal_scenes:
        fails.append("scene_events 仍含其它步骤自动跳转的内部过场：%s" % internal_scenes)
    if daily_scenes:
        fails.append("scene_events 仍含门派日常内部场景：%s" % daily_scenes)
    if missing_prov:
        fails.append("scene_events_meta 缺 prov：%s" % missing_prov[:10])
    print("C. scene_events：%d 条，空条件 %d，未知任务引用 %d，内部过场 %d，日常内部 %d" % (
        len(scenes), len(empty_reqs), len(unknown_reqs), len(internal_scenes), len(daily_scenes)))

    # ---------- 汇总 ----------
    if fails:
        print("\nRESULT: FAIL (%d)" % len(fails))
        for f in fails:
            print("  - " + f)
        if warns:
            for w in warns:
                print("  ! " + w)
        return 1
    print("\nRESULT: PASS")
    for w in warns:
        print("  ! " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())