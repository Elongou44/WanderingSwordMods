"""Fast diagnostic CLI for QuestRadar scene events.

Examples:
    python explain_scene.py 莲湖会晤
    python explain_scene.py --row 11940
    python explain_scene.py --map 姑苏城
    python explain_scene.py --rule trigger_driven_hidden_root
    python explain_scene.py --rebuild 11940

It reads the persistent scene_index.json (built from generated metadata), shows
where the title/map/gates came from, prints the raw trigger boxes for the step,
and annotates the latest live quest_radar.txt lines when the module is running.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LIVE = (r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword"
                r"\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\quest_radar.txt")


def load_index(force=False):
    import build_scene_index
    path = build_scene_index.ensure_index(force=force)
    return json.load(open(path, encoding="utf-8"))


def make_root_fn(owners):
    def root_of(qid):
        qid = str(int(qid))
        seen = set()
        while qid in owners and qid not in seen:
            seen.add(qid)
            ow = int(owners.get(qid) or 0)
            if ow == 0:
                return qid
            qid = str(ow)
        return qid
    return root_of


def fmt_req(r, names, root_of):
    rid = int(r.get("id") or 0)
    num = r.get("num") or 0
    nm = names.get(str(rid), "")
    if not nm:
        root = root_of(rid)
        rn = names.get(root, "")
        nm = (rn + "#" + str(rid)) if rn else ("无名#" + str(rid))
    verb = {
        "PreQuest": "需完成",
        "NoQuest": "需未完成" if float(num) >= 4 or float(num) > 0 else "需未接",
        "HasQuest": "需进行中",
        "Friendliness": "好感",
        "TeamMember": "队内有",
        "InTeam": "队内有",
    }.get(r.get("t"), str(r.get("t")))
    suffix = ""
    if r.get("t") == "NoQuest":
        suffix = "#%g" % num if float(num) != 0 else "#0(未接)"
    elif r.get("t") in ("PreQuest", "HasQuest", "Friendliness"):
        suffix = "#%g" % num
    return "%s %s（%s）" % (verb, nm, str(r.get("t")) + suffix)


def match_event(ev, args, tokens):
    blob = " ".join([
        str(ev.get("id", "")), str(ev.get("name", "")), str(ev.get("map", "")),
        str(ev.get("row", "")), json.dumps(ev.get("prov") or {}, ensure_ascii=False),
    ]).lower()
    if args.row is not None and int(ev.get("row") or 0) != args.row:
        return False
    if args.map and args.map.lower() not in str(ev.get("map", "")).lower():
        return False
    if args.rule and args.rule.lower() not in str((ev.get("prov") or {}).get("rule", "")).lower():
        return False
    return all(t.lower() in blob for t in tokens)


def print_event(ev, idx, root_of, live_lines):
    prov = ev.get("prov") or {}
    names = idx.get("quest_names") or {}
    print("=" * 72)
    print("%s（%s）" % (ev.get("name"), ev.get("giver")))
    print("  event: %s | row: %s | map: %s" % (ev.get("id"), ev.get("row"), ev.get("map")))
    print("  rule: %s | title_source: %s" % (
        prov.get("rule"), prov.get("title_source") or "-"))
    if prov.get("hidden_root") is not None:
        chain = prov.get("chain") or []
        chain_txt = " -> ".join(
            "%d(%s)" % (int(x), names.get(str(x)) or "无名") for x in chain
        ) if chain else "-"
        print("  hidden_root: %s | trigger_step: %s | chain: %s" % (
            prov.get("hidden_root"), prov.get("trigger_step"), chain_txt))
    if prov.get("trigger_actor") or prov.get("trigger_map"):
        print("  trigger: %s @ %s" % (
            prov.get("trigger_actor") or "-", prov.get("trigger_map") or "-"))
    if prov.get("title_clue"):
        print("  title_clue: %s" % prov.get("title_clue"))
    if prov.get("gate_mode"):
        print("  gate_mode: %s | gates: %s" % (
            prov.get("gate_mode"), prov.get("gates") or "[]"))
    reqs = ev.get("reqs") or []
    if reqs:
        print("  requirements:")
        for r in reqs:
            print("    - " + fmt_req(r, names, root_of))
    else:
        print("  requirements: (none)")
    if ev.get("cond"):
        print("  displayed cond: %s" % ev.get("cond"))
    # Raw trigger boxes for this step (from persistent index).
    tlist = (idx.get("trigger_by_step") or {}).get(str(ev.get("row"))) or []
    if tlist:
        print("  raw triggers for row %s:" % ev.get("row"))
        for tr in tlist[:6]:
            req_txt = ", ".join("%s %s#%g" % (r.get("t"), r.get("id"), r.get("num") or 0)
                                for r in tr.get("reqs") or []) or "-"
            print("    - %s @ %s | req: %s | JumpStep#%g" % (
                tr.get("actor"), tr.get("map"), req_txt, tr.get("num") or 0))
    if live_lines is not None:
        short = str(ev.get("name", "")).replace("·隐藏剧情", "")
        hit = [ln.strip() for ln in live_lines
               if short and short in ln and str(ev.get("map")) + " |" in ln
               and (ev.get("giver") != "场景事件" or "（场景事件）" in ln)]
        if hit:
            print("  live log:")
            for ln in hit[-3:]:
                print("    " + ln)
        else:
            print("  live log: (no current MAP/BLOCK/INFO line for this event)")


def main():
    ap = argparse.ArgumentParser(description="Explain why a QuestRadar scene event appears")
    ap.add_argument("query", nargs="*", help="name / row / event-id / trigger-box keyword")
    ap.add_argument("--row", type=int, help="match exact quest row id")
    ap.add_argument("--map", help="filter by map display name")
    ap.add_argument("--rule", help="filter by provenance rule")
    ap.add_argument("--rebuild", action="store_true", help="force rebuild persistent index")
    ap.add_argument("--live-file", default=DEFAULT_LIVE, help="quest_radar.txt path")
    ap.add_argument("--limit", type=int, default=20, help="max events to print")
    args = ap.parse_args()

    idx = load_index(force=args.rebuild)
    events = idx.get("events") or []
    tokens = []
    if args.query:
        if len(args.query) == 1 and args.query[0].isdigit() and args.row is None:
            args.row = int(args.query[0])
        else:
            tokens = args.query
    matched = [ev for ev in events if match_event(ev, args, tokens)]
    print("index built: %s | events: %d | matched: %d" % (
        idx.get("built_at"), len(events), len(matched)))
    if not matched:
        print("no match. try: python explain_scene.py --map 姑苏城")
        return 1
    live_lines = None
    if os.path.exists(args.live_file):
        try:
            with open(args.live_file, encoding="utf-8", errors="ignore") as f:
                live_lines = f.read().splitlines()[-400:]
        except Exception:
            live_lines = None
    root_of = make_root_fn(idx.get("quest_owners") or {})
    for ev in matched[:args.limit]:
        print_event(ev, idx, root_of, live_lines)
    if len(matched) > args.limit:
        print("... %d more matched; narrow with --map/--row/--rule" % (len(matched) - args.limit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())