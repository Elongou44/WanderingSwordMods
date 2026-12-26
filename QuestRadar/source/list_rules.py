import re, sys, collections
BASE = os.path.dirname(os.path.abspath(__file__)) if False else "."
s = open("event_rules.lua", encoding="utf-8").read()
blocks = re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", s, re.S)
cnt = collections.Counter()
for rid, b in blocks:
    src = re.search(r'source = "([^"]+)"', b)
    cnt[src.group(1) if src else "?"] += 1
print("sources:", dict(cnt))
want = sys.argv[1] if len(sys.argv) > 1 else None
for rid, b in blocks:
    src = re.search(r'source = "([^"]+)"', b)
    sv = src.group(1) if src else "?"
    if want and sv != want:
        continue
    nm = re.search(r'name = "([^"]*)"', b)
    mp = re.search(r'map = "([^"]*)"', b)
    print(rid, nm.group(1) if nm else "", "|", mp.group(1) if mp else "", "|", sv)