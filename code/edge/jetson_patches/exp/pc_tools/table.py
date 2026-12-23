import json, sys
rows = {}
for l in open(sys.argv[1], encoding="utf8"):
    if l.startswith("{"): r = json.loads(l); rows[r["name"]] = r
print(f"{'run':<20}{'3D.5':>6}{'BEV.5':>7}{'3D.25':>7}{'BEV.25':>7}{'CD':>7} |nocut 3D  BEV |caronly 3D  BEV |nocut BEV|s03 3D  BEV   CD |s04 3D  BEV   CD |rec1fp all |s04 1fp  all| rad  lat  yaw  pred")
for r in rows.values():
    a, s, n, k = r["all"], r["s03"], r["s04"], r["nocut"]
    if "rec_1fp" not in a: continue
    c, cn = r["caronly"], r["caronly_nocut"]
    print(f"{r['name'][:20]:<20}{a['3D@0.5']:6.2f}{a['BEV@0.5']:7.2f}{a['3D@0.25']:7.2f}{a['BEV@0.25']:7.2f}{a['CD']:7.2f} |{k['3D@0.5']:8.2f}{k['BEV@0.5']:6.2f} |{c['3D@0.5']:10.2f}{c['BEV@0.5']:6.2f} |{cn['BEV@0.5']:8.2f} |{s['3D@0.5']:6.2f}{s['BEV@0.5']:6.2f}{s['CD']:6.2f} |{n['3D@0.5']:6.2f}{n['BEV@0.5']:6.2f}{n['CD']:6.2f} |{a['rec_1fp']:6.1f}{a['rec_all']:5.1f} |{n['rec_1fp']:6.1f}{n['rec_all']:6.1f}|{a['radial_med_mad'][0]:5.2f}{a['lateral_med_mad'][0]:5.2f}{a['yaw_med_deg']:5.1f}{a['pred']:6d}")
