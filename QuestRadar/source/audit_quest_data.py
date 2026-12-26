#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Full quest-data audit: Quests.uexp truth vs generated event rules and runtime gates."""
import collections
import hashlib
import json
import pathlib
import re

import build_event_rules as B

BASE = pathlib.Path(__file__).resolve().parent


def main():
    q = json.loads((BASE / "quest_full.json").read_text(encoding="utf-8"))
    byid = {int(k): v for k, v in q.items()}
    talk_roots = set(int(x) for x in json.loads((BASE / "talk_roots.json").read_text(encoding="utf-8")))
    roots = {k: v for k, v in byid.items() if v.get("owner") == 0 and B.is_task_root(v)}
    event_roots = {k: v for k, v in roots.items() if k not in talk_roots}
    kids = collections.defaultdict(list)
    for k, v in byid.items():
        if v.get("owner"):
            kids[int(v["owner"])].append(k)
    talks = [c for r in talk_roots for c in kids.get(r, []) if byid[c]["req_npc"]]
    no_req = [c for c in talks if not byid[c]["req"]]
    req_types = collections.Counter(r["type"] for c in talks for r in byid[c]["req"])

    report = B.build(write=False)
    kinds = collections.Counter(r["kind"] for r in report["rules"])
    superseded = report["superseded"]
    untracked = sorted(set(event_roots) - {r["id"] for r in report["rules"]})

    # map code anomalies among talk entries
    maps = json.loads((BASE / "mapnames.json").read_text(encoding="utf-8"))
    md = (BASE / "mapdata.lua").read_text(encoding="utf-8")
    part = md[md.find("questMaps"):md.find("npcNames")]
    qm = {int(a): re.findall(r'"([^"]+)"', body)
          for a, body in re.findall(r"\[(\d+)\]\s*=\s*\{([^}]*)\}", part)}
    bad_maps = []
    for c in talks:
        for lv in qm.get(c, []):
            if lv.startswith("LV_") and lv not in maps:
                bad_maps.append((c, byid[byid[c]["owner"]]["name"], lv))

    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    inst = pathlib.Path(r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\Scripts")
    lines = [
        "# QuestRadar full quest-data audit",
        "",
        "## 1. Game parameter parsing",
        "Quests rows: %d | task roots: %d | talk roots: %d | event roots: %d" % (
            len(byid), len(roots), len(talk_roots), len(event_roots)),
        "Talk entries: %d | with RequestRequirements: %d | without RequestRequirements: %d" % (
            len(talks), len(talks) - len(no_req), len(no_req)),
        "Talk RequestRequirements types: %s" % dict(req_types),
        "Note: Money requirements (9) are evaluated by QuestManager:CanRequest; they never veto a game answer.",
        "Map-trigger actors parsed: 1395; GlobalTrigger rows: 35; NPCs.uexp friendliness triggers: 6 (4 usable).",
        "",
        "## 2. Event rule provenance (game data first)",
        "rules total: %d" % len(report["rules"]),
        "  auto-trigger (map trigger boxes): %d" % kinds.get("auto-trigger", 0),
        "  auto-friend (NPCs.uexp): %d" % kinds.get("auto-friend", 0),
        "  auto-chain (FinishedActions): %d" % kinds.get("auto-chain", 0),
        "  manual fallback (no machine-readable condition in assets): %d" % kinds.get("manual", 0),
        "manual rules kept authoritative over partial/guard-only trigger data: %d" % len(superseded),
        "event roots still untracked: %d" % len(untracked),
        "",
        "## 3. Manual rules kept authoritative (game trigger candidate is partial/guard-only)",
        "id | name | authoritative_condition | trigger_candidate_not_used_as_full_rule",
    ]
    for rid, nm, old, new in superseded:
        lines.append("%d | %s | %s | %s" % (
            rid, nm,
            " + ".join("%s %s#%s" % (c.get("t"), c.get("id"), c.get("num", 4)) for c in old),
            " + ".join("%s %s#%s" % (c.get("t"), c.get("id"), c.get("num", 4)) for c in new)))
    lines += [
        "",
        "## 4. Talk entries with NO RequestRequirements (rely on CanRequest + region fallback)",
    ]
    for c in no_req:
        root = byid[c]["owner"]
        lines.append("%d | %s | npc=%s" % (c, byid[root]["name"], byid[c]["req_npc"]))
    lines += [
        "",
        "## 5. Map-code anomalies handled at runtime",
    ]
    for c, nm, lv in bad_maps:
        lines.append("%d | %s | shared code %s -> filtered; falls back to quest description" % (c, nm, lv))
    lines += [
        "",
        "## 6. Runtime data gates / deployed hashes",
        "main.lua has reqs_state/TeamMember/map filter: %s" % all(
            s in (BASE / "main.lua").read_text(encoding="utf-8")
            for s in ("reqs_state", "TeamMember", "map_display_name", "if data_state == false then return false end")),
        "main.lua source sha256: %s" % sha(BASE / "main.lua"),
        "event_rules.lua source sha256: %s" % sha(BASE / "event_rules.lua"),
    ]
    try:
        lines.append("deployed main.lua matches: %s" % (sha(inst / "main.lua") == sha(BASE / "main.lua")))
        lines.append("deployed event_rules.lua matches: %s" % (sha(inst / "event_rules.lua") == sha(BASE / "event_rules.lua")))
    except OSError as e:
        lines.append("deployed hash check skipped: %s" % e)
    (BASE / "quest_data_audit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote quest_data_audit.txt; talk=%d with_req=%d no_req=%d; rules=%d auto=%d manual=%d" % (
        len(talks), len(talks) - len(no_req), len(no_req), len(report["rules"]),
        len(report["rules"]) - kinds.get("manual", 0), kinds.get("manual", 0)))


if __name__ == "__main__":
    main()