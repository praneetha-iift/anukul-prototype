import json, sys, glob
for f in sorted(glob.glob(sys.argv[1] + '/*.json')):
    d = json.load(open(f)); tr = d['trace']; k = d['kpis']
    pk = [r['P'] for r in tr if 14*3600 < (r['t'] % 86400) <= 17*3600 and r['TOut'] > -50]
    days = {}
    for r in tr:
        dd = int(r['t'] // 86400); h = (r['t'] % 86400)/3600
        if 14 < h <= 17: days.setdefault(dd, []).append(r['P'])
    avg_peak = sum(sum(v)/len(v) for v in days.values())/len(days)/1000
    mx = max(max(v) for v in days.values())/1000
    print(f"{d['controller']:32s} ener {k['ener_tot']:.4f} tdis {k['tdis_tot']:6.2f} idis {k['idis_tot']:7.1f} | 14-17h avg {avg_peak:5.2f} kW  max {mx:5.2f} kW  days {len(days)}")
