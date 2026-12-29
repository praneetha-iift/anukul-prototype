"""Lighting waste on CU-BEMS floors (Bangkok, 2019).
After-hours lighting = lighting energy outside 08:00-19:00 on weekdays, plus all weekend energy.
Unoccupied lighting = lighting on while the zone's plug load sits at its own night-time standby (no sign of people).
Base load per zone (e.g. emergency lights) = its 5th-percentile night value, excluded from 'waste'."""
import pandas as pd, numpy as np, json, re
out = {}
for fl in ['2019Floor2.csv', '2019Floor7.csv']:
    df = pd.read_csv(f'/home/claude/anukul/data/cubems/{fl}', parse_dates=['Date']).set_index('Date').resample('15min').mean()
    zones = sorted(set(re.match(r'(z\d+)_', c).group(1) for c in df.columns))
    tot = dict(light_kwh=0.0, after_hours_kwh=0.0, unocc_kwh=0.0)
    for z in zones:
        lc = [c for c in df.columns if c.startswith(z + '_Light')]
        pc = [c for c in df.columns if c.startswith(z + '_Plug')]
        if not lc: continue
        L = df[lc].sum(axis=1).fillna(0); Pl = df[pc].sum(axis=1).fillna(0) if pc else pd.Series(0, index=df.index)
        night = (df.index.hour >= 1) & (df.index.hour < 5)
        base = L[night].quantile(0.05)
        Lx = (L - base).clip(lower=0)
        work = (df.index.dayofweek < 5) & (df.index.hour >= 8) & (df.index.hour < 19)
        standby = Pl[night].quantile(0.9)
        empty = Pl <= standby * 1.2 + 0.02
        e = lambda s: float(s.sum() * 0.25)
        tot['light_kwh'] += e(L)
        tot['after_hours_kwh'] += e(Lx[~work])
        tot['unocc_kwh'] += e(Lx[empty & (L > base + 0.05)])
    tot['after_hours_share'] = tot['after_hours_kwh'] / tot['light_kwh']
    tot['unocc_share'] = tot['unocc_kwh'] / tot['light_kwh']
    out[fl] = tot
    print(fl, {k: round(v, 3) for k, v in tot.items()})
json.dump(out, open('/home/claude/anukul/analysis/cubems_lighting.json', 'w'), indent=1)
