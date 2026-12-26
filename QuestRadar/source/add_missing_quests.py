import re, json, sys, io, os, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
base = r"C:\D\software\Agent\workspace\workbuddy ai\mods\_quest"
inst = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\Scripts"
# ---- extract helpers (quest table rows + reqs_of) ----
src = open(base + r"\extract_requirements.py", encoding="utf-8").read()
head = src.split("lua = open('questdata.lua'")[0]
os.chdir(base)
g = {}
exec(head, g)
reqs_of = g["reqs_of"]

q = json.load(open(base + r"\questdb.json", encoding="utf-8"))
npcnames = {}
for m in re.finditer(r'\[(\d+)\]="([^"]*)"', open(r"C:\D\software\Agent\workspace\workbuddy ai\mods\_npc\npcnames.lua", encoding="utf-8").read()):
    npcnames[int(m.group(1))] = m.group(2)

qd_path = os.path.join(base, "questdata.lua")
qd = open(qd_path, encoding="utf-8").read()
covered = set(int(x) for x in re.findall(r'root=(\d+)', qd))
from collections import defaultdict
children = defaultdict(list)
for k, v in q.items():
    if v.get("owner"): children[str(v["owner"])].append(k)
roots = {k: v for k, v in q.items() if v.get("name", "").startswith("【支线】")}

def clean(s):
    s = re.sub(r'<[^>]+>', '', s or '').replace('"', '').replace('\n', ' ').strip()
    return s

new_entries = []
skipped = []
for r in sorted(roots, key=int):
    if int(r) in covered: continue
    name = roots[r]["name"].replace("【支线】", "").strip()
    desc = clean(roots[r]["desc"])
    for c in children.get(r, []):
        reqids = q[c]["req"]
        if not reqids: continue
        npc = reqids[0]
        npcname = npcnames.get(npc, "")
        rs = reqs_of(int(c))
        # only add when every requirement type is evaluable at runtime (PreQuest / NoQuest)
        if any(t not in ("PreQuest", "NoQuest") for t, i, n in rs): skipped.append((r, c, name, "unsupported req: " + ",".join(t for t, _, _ in rs))); continue
        if not desc or not npcname or "$@$" in npcname or len(npcname) > 10: skipped.append((r, c, name, "unusable desc/npc")); continue
        reqs_lua = "{" + ",".join('{t="%s",id=%s,n=%s}' % (t, i, n) for t, i, n in rs) + "}"
        line = '  {qid=%d, root=%d, npc=%d, name="%s（%s）", desc="%s", reqs=%s},' % (int(c), int(r), npc, name, npcname, desc, reqs_lua)
        new_entries.append((name, int(c), line))
print("new entries:", len(new_entries))
for n, c, l in new_entries: print("  ", l.strip()[:140])
print("skipped:", len(skipped))
for s in skipped: print("  ", s)

if new_entries:
    lines = [l for l in qd.splitlines() if l.strip().startswith('{qid=')]
    header = "-- QuestRadar static data (auto-generated, do not edit)\n-- entries: qid, root, npc, name, desc. Maps are resolved generically at runtime via mapdata.lua.\nreturn {\n"
    all_lines = lines + [l for _, _, l in new_entries]
    def key(l):
        m = re.search(r'name="([^"]*)"', l)
        qid = int(re.search(r'qid=(\d+)', l).group(1))
        return (m.group(1) if m else "", qid)
    all_lines.sort(key=key)
    out = header + "\n".join(all_lines) + "\n}\n"
    open(qd_path, "w", encoding="utf-8").write(out)
    print("project questdata entries:", len(all_lines))
    shutil.copyfile(qd_path, os.path.join(inst, "questdata.lua"))
    print("copied questdata.lua to installed Scripts")
