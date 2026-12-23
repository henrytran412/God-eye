import json, pathlib, sys
p=pathlib.Path(__file__).resolve().parents[5]/"results_jetson/teacher/exp/notes.json"
d=json.load(open(p,encoding="utf8")); d["runs"].update(json.load(sys.stdin)); json.dump(d,open(p,"w",encoding="utf8",newline="\n"),indent=1,ensure_ascii=False)
