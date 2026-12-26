#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Data-driven regression audit for QuestRadar event rules + main.lua gates."""
import collections
import json
import pathlib
import re

import build_event_rules as B

BASE = pathlib.Path(__file__).resolve().parent
FAILS = []
CHECKS = [0]


def check(cond, msg):
    CHECKS[0] += 1
    if not cond:
        FAILS.append(msg)
        print("FAIL:", msg)
    return cond


def _block(text, start):
    depth, i = 0, start
    while i < len(text):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i
        i += 1
    return "", len(text)


def _conds(s):
    return [(t, int(i), float(n)) for t, i, n in
            re.findall(r'\{t="(\w+)", id=(\d+), num=([0-9.]+)\}', s)]


def parse_lua(path):
    text = path.read_text(encoding="utf-8")
    rules = {}
    for m in re.finditer(r"^  \[(\d+)\] = \{", text, re.M):
        rid = int(m.group(1))
        body, _ = _block(text, m.end() - 1)
        head = re.search(r'name = "([^"]*)", map = "([^"]*)", source = "([^"]*)", child = (\d+)', body)
        check(bool(head), "%d: cannot parse rule header" % rid)
        if not head:
            continue
        groups = []
        req_m = re.search(r"requires = \{", body)
        alt_m = re.search(r"alternates = \{", body)
        if req_m:
            sub, _ = _block(body, body.index("{", req_m.start()))
            groups = [_conds(sub)]
        elif alt_m:
            sub, _ = _block(body, body.index("{", alt_m.start()))
            # split top-level alternating groups by treating each {{...}} as one group
            for g in re.findall(r"\{\{(.*?)\}\}", sub, re.S):
                groups.append(_conds("{" + g + "}"))
        rules[rid] = {"name": head.group(1), "map": head.group(2), "source": head.group(3),
                      "child": int(head.group(4)), "groups": [g for g in groups if g]}
    return rules


def main():
    report = B.build(write=False)
    check(not report["errors"], "build reported errors: %s" % report["errors"][:3])
    rules = parse_lua(BASE / "event_rules.lua")
    rmap = {r["id"]: r for r in report["rules"]}
    check(len(rules) == len(rmap), "lua rule count %d != build report %d" % (len(rules), len(rmap)))

    qfull = json.loads((BASE / "quest_full.json").read_text(encoding="utf-8"))
    qd = {str(int(k)): v for k, v in qfull.items()}
    mapnames = B.load_map_names()
    known_maps = set(v.strip() for v in mapnames.values() if v and v.strip())
    md = (BASE / "mapdata.lua").read_text(encoding="utf-8")
    md_maps = md[md.find("maps = {"):md.find("questMaps")]
    known_maps |= {v.strip() for k, v in
                   re.findall(r'\["?([A-Za-z0-9_]+)"?\]\s*=\s*"([^"]+)"', md_maps) if v.strip()}

    # 1) structural / data validity
    auto_ids = [rid for rid, r in rmap.items() if r["kind"].startswith("auto")]
    manual_ids = [rid for rid, r in rmap.items() if r["kind"] == "manual"]
    for rid, lr in rules.items():
        rr = rmap.get(rid)
        check(rr is not None, "%d: in lua but not report" % rid)
        if not rr:
            continue
        if rr["kind"] == "manual":
            check(bool(lr["map"]) and lr["map"] in known_maps,
                  "%d %s: manual map %r unknown" % (rid, lr["name"], lr["map"]))
        else:
            if lr["map"]:
                check(lr["map"] in known_maps or lr["map"] == "世界地图",
                      "%d %s: auto map %r unknown" % (rid, lr["name"], lr["map"]))
        flat = [c for g in lr["groups"] for c in g]
        check(bool(flat), "%d %s: no conditions" % (rid, lr["name"]))
        for t, i, n in flat:
            check(t in B.SUPPORTED, "%d %s: unsupported type %s" % (rid, lr["name"], t))
            if t in ("PreQuest", "NoQuest"):
                check(str(i) in qd, "%d %s: %s %d not in quest_full" % (rid, lr["name"], t, i))

    # 2) auto rules backed by game data evidence
    ev_trigger = {x[0] for x in report["trigger_accepted"]}
    ev_friend = {x[0] for x in report["friend_accepted"]}
    for rid in auto_ids:
        rr = rmap[rid]
        if rr["kind"] == "auto-trigger":
            check(rid in ev_trigger, "%d %s: auto-trigger has no accepted game trigger evidence" % (rid, rr["name"]))
        elif rr["kind"] == "auto-friend":
            check(rid in ev_friend, "%d %s: auto-friend has no NPC friendliness evidence" % (rid, rr["name"]))
        elif rr["kind"] == "auto-chain":
            check(any(x[0] == rid for x in report.get("chain_accepted", [])),
                  "%d %s: auto-chain has no Quests-table FinishedActions start evidence" % (rid, rr["name"]))

    # 3) EXCLUDED guard + hard regressions from game parameter facts
    for rid in B.EXCLUDED:
        check(rid not in rules, "EXCLUDED %d leaked into event_rules.lua" % rid)

    def has(rid, need, kind=None):
        rr = rmap.get(rid)
        if not rr:
            return False
        if kind and rr["kind"] != kind:
            return False
        groups = rr.get("requires") and [rr["requires"]] or rr.get("alternates", [])
        return any(sorted((c["t"], int(c["id"]), float(c.get("num", 4))) for c in g) == sorted(need)
                   for g in groups)

    def ghas(groups, t, i, n=None):
        return all(any(c[0] == t and c[1] == i and (n is None or c[2] == n) for c in g) for g in groups)

    def rhas(rid, t, i, n=None):
        rr = rmap.get(rid) or {}
        groups = [rr["requires"]] if rr.get("requires") else rr.get("alternates", [])
        return bool(groups) and all(any(c["t"] == t and c["id"] == i and (n is None or c.get("num", 4) == n)
                                        for c in g) for g in groups)

    check(11875 in rules and ghas(rules[11875]["groups"], "PreQuest", 11867, 4.0),
          "11875 砥砺精进 must keep manual PreQuest 11867#4")
    check(16055 in ev_trigger, "16055 人面鬼蛛 missing auto-trigger evidence")
    check(16075 in ev_trigger, "16075 飞蝎使 missing auto-trigger evidence")
    check(29000 in ev_trigger, "29000 蜃楼幻境 missing auto-trigger evidence")
    check(rmap[16055]["kind"] == "auto-trigger" and rhas(16055, "PreQuest", 16053, 4.0),
          "16055 must require PreQuest 16053#4")
    check(rmap[16075]["kind"] == "auto-trigger" and rhas(16075, "PreQuest", 16069, 4.0),
          "16075 must require PreQuest 16069#4")
    check(rmap[29000]["kind"] == "auto-trigger" and rhas(29000, "PreQuest", 5001, 4.0),
          "29000 must require PreQuest 5001#4")
    # 莲心湖 regression: trigger box only has NoQuest 5508#0 (guard); manual must stay authoritative
    check(12570 in rules and rmap[12570]["kind"] == "manual" and rules[12570]["map"] == "莲心湖",
          "12570 娄赴召的归宿 must be manual @莲心湖")
    check(ghas(rules[12570]["groups"], "PreQuest", 12540, 4.0) and ghas(rules[12570]["groups"], "NoQuest", 5508, 0.0),
          "12570 must require PreQuest 12540#4 + NoQuest 5508#0 (莲心湖 bug regression)")
    check(12625 in rules and rmap[12625]["kind"] == "auto-trigger" and rules[12625]["map"] == "丐帮总舵"
          and rmap[12625]["source"] == "trigger"
          and ghas(rules[12625]["groups"], "NoQuest", 12626, 0.0)
          and ghas(rules[12625]["groups"], "PreQuest", 12375, 1.0)
          and ghas(rules[12625]["groups"], "NoQuest", 12375, 4.0)
          and not ghas(rules[12625]["groups"], "PreQuest", 12605, 4.0),
          "12625 玉容皓皓 must be auto-derived from Ganbang trigger box: 丐帮总舵 + PreQuest 12375#1 + NoQuest 12626#0 (not 谭城/PreQuest 12605#4)")
    check(14300 in rules and rmap[14300]["kind"] == "manual" and ghas(rules[14300]["groups"], "Friendliness", 10047, 61.0),
          "14300 卫霍的承诺 must keep Friendliness 10047>=61")
    check(11910 in rules and rmap[11910]["kind"] == "manual"
          and ghas(rules[11910]["groups"], "InTeam", 11708) and ghas(rules[11910]["groups"], "InTeam", 10268),
          "11910 津鲤锦鲤 must keep companion InTeam guards")
    check(12020 in rules and rules[12020]["map"] == "断天崖", "12020 map must be 断天崖")
    check(12395 in rules and any(g == [("NoQuest", 5424, 0.0)] for g in rules[12395]["groups"]),
          "12395 昏鸦 must require NoQuest 5424#0 @青萝山")
    check(11370 in rules and rmap[11370]["kind"] == "manual", "11370 破庙老猿 must stay manual fallback")
    # 碧海仙踪 regression: 暮霞双锦 is a missable sea event; visiting 暮霞岛/完成灵龟岛后不能再报可接
    check(28775 in rules and rmap[28775]["kind"] == "manual"
          and ghas(rules[28775]["groups"], "NoQuest", 28790, 4.0)
          and ghas(rules[28775]["groups"], "NoQuest", 28400, 4.0),
          "28775 暮霞双锦 must be closed by NoQuest 28790#4 and NoQuest 28400#4 (missable sea event)")
    check(28900 in rules and ghas(rules[28900]["groups"], "PreQuest", 28200, 4.0)
          and not ghas(rules[28900]["groups"], "PreQuest", 28775, 4.0),
          "28900 百年传承 must depend on 28200#4, not optional 28775")
    check(28400 in rules and ghas(rules[28400]["groups"], "PreQuest", 28200, 1.0),
          "28400 灵龟岛 must open with 28200, parallel to 28220")
    check(all(rmap[rid]["kind"].startswith("auto") for rid in rmap if rid not in B.MANUAL),
          "auto rule should only exist for roots without manual rule")
    upgraded = {u[0]: u for u in report.get("auto_upgraded", [])}
    game_chain_overridden = {u[0] for u in report.get("game_chain_overrides", [])}
    check(all((not rmap[rid]["kind"].startswith("auto")) or rid in upgraded or rid in game_chain_overridden
              for rid in rmap if rid in B.MANUAL),
          "manual root must not be silently overridden by auto rule")
    for rid in game_chain_overridden:
        check(rmap[rid]["kind"] == "auto-chain" and rmap[rid]["source"] == "chain"
              and any(x[0] == rid for x in report.get("chain_accepted", [])),
              "%d game-chain override must be backed by FinishedActions start evidence" % rid)
    for rid, item in upgraded.items():
        old = sorted((c["t"], int(c["id"]), float(c.get("num", 0))) for c in item[2])
        ngroups = sorted(sorted(g) for g in rules[rid]["groups"])
        ngroups_sets = [set(g) for g in ngroups]
        # 正常升级条件必须原样保留；23200 真武这类「手工 alternates 多入口」接管时，
        # 自动触发器只是其中一个 OR 入口（22050#4），允许它作为子集出现在任一 OR 组里。
        check(any(sorted(g) == old for g in ngroups)
              or (len(ngroups) > 1 and any(set(old).issubset(gs) for gs in ngroups_sets)),
              "%d upgraded auto rule must keep identical condition" % rid)

    # 4) main.lua data-driven gates / map sanitization / removed unverified gates
    main = (BASE / "main.lua").read_text(encoding="utf-8")
    for needle, desc in (
        ("reqs_state", "RequestRequirements full evaluator"),
        ("TeamMember", "TeamMember requirement support"),
        ("req_type_name", "ERequirementType enum name parsing"),
        ("map_display_name", "shared internal map code filter"),
        ("if data_state == false then return false end", "data gate veto in can_request"),
    ):
        check(needle in main, "main.lua missing %s (%s)" % (needle, desc))
    talk_block = main[main.find("local TALK_EXTRA_RULES"):main.find("local function talk_extra_ok")]
    check("[13400]" not in talk_block, "13400 manual extra gate should be removed (Quests data already has 11065#4)")

    lines = [
        "# QuestRadar data-driven audit",
        "result: %s | checks=%d | failed=%d" % ("PASS" if not FAILS else "FAIL", CHECKS[0], len(FAILS)),
        "rules=%d (auto=%d, manual=%d)" % (len(rules), len(auto_ids), len(manual_ids)),
        "trigger_accepted=%d friend_accepted=%d manual_superseded=%d" % (
            len(report["trigger_accepted"]), len(report["friend_accepted"]), len(report["superseded"])),
        "EXCLUDED=%s" % list(B.EXCLUDED),
    ]
    (BASE / "event_rules_validation.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if FAILS:
        raise SystemExit(1)


if __name__ == "__main__":
    main()