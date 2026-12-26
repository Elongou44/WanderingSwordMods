import re

for fn in ("event_rules.lua", "build_event_rules.py"):
    s = open(fn, encoding="utf-8").read()
    if fn.endswith(".lua"):
        s = re.sub(
            r'(name = "【碧海仙踪】蓬莱遗珍-[^"]+", map = )"游仙村"',
            r'\1"雾岛"',
            s,
        )
    else:
        s = s.replace(
            'add_manual(_rid, "【碧海仙踪】蓬莱遗珍- " + _nm, "游仙村"',
            'add_manual(_rid, "【碧海仙踪】蓬莱遗珍- " + _nm, "雾岛"',
        )
    open(fn, "w", encoding="utf-8").write(s)
print("done")