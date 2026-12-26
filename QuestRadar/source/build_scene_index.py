"""Build a compact persistent diagnostic index for QuestRadar scene events.

The slow part of debugging is re-scanning the game pak / rebuilding every event.
This index caches the generated scene-event metadata, quest names/owners and
trigger targets so explain_scene.py can answer "why is this event shown here?"
in one fast lookup. Run this after build_scene_events.py, or let explain_scene.py
rebuild it automatically when scene_events_meta.json is newer.
"""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def build():
    meta = json.load(open(os.path.join(HERE, "scene_events_meta.json"), encoding="utf-8"))
    q = json.load(open(os.path.join(HERE, "quest_full.json"), encoding="utf-8"))
    triggers = json.load(open(os.path.join(HERE, "map_triggers.json"), encoding="utf-8"))

    quest_names = {}
    quest_owners = {}
    for k, v in q.items():
        quest_names[str(k)] = str(v.get("name") or "")
        quest_owners[str(k)] = int(v.get("owner") or 0)

    trigger_by_step = {}
    for tr in triggers:
        props = tr.get("props") or {}
        for field in ("RequirementActionSettings", "出来条件和执行"):
            ras_list = props.get(field)
            if isinstance(ras_list, dict):
                ras_list = [ras_list]
            if not isinstance(ras_list, list):
                continue
            for ras in ras_list:
                if not isinstance(ras, dict):
                    continue
                reqs = [{
                    "t": str(r.get("Type", "")).split("::")[-1],
                    "id": int(r.get("Id") or 0),
                    "num": float(r.get("Num") or 0),
                } for r in ras.get("Requirements") or []
                    if isinstance(r, dict) and r.get("Type") and r.get("Id")]
                for a in ras.get("Actions") or []:
                    if not isinstance(a, dict):
                        continue
                    if not str(a.get("Type", "")).endswith("JumpStep"):
                        continue
                    aid = int(a.get("Id") or 0)
                    trigger_by_step.setdefault(str(aid), []).append({
                        "actor": tr.get("actor"),
                        "map": tr.get("map"),
                        "reqs": reqs,
                        "num": float(a.get("Num") or 0),
                    })

    index = {
        "version": 1,
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "events": list(meta.values()),
        "quest_names": quest_names,
        "quest_owners": quest_owners,
        "trigger_by_step": trigger_by_step,
    }
    out = os.path.join(HERE, "scene_index.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False)
    return out


def ensure_index(force=False):
    meta_path = os.path.join(HERE, "scene_events_meta.json")
    idx_path = os.path.join(HERE, "scene_index.json")
    if (force or not os.path.exists(idx_path)
            or os.path.getmtime(idx_path) < os.path.getmtime(meta_path)):
        return build()
    return idx_path


if __name__ == "__main__":
    print("saved", build())