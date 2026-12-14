import json
import sys

m = json.load(open("manifest.json", encoding="utf-8"))
want = sys.argv[1].split(",")
miss = [w for w in want if w not in m]
print("MISSING:", miss)
for w in want:
    if w in m:
        print(w + " = " + repr(m[w]["value"]))
