"""Assemble data for Control Room v3 and build the page (GitHub version) + static summary for scanners."""
import json, os, html
A = '/home/claude/anukul'
D = json.load(open(f'{A}/app/app_data_v2.json'))
D['lighting'] = json.load(open(f'{A}/analysis/cubems_lighting.json'))

def load(p):
    return json.load(open(p)) if os.path.exists(p) else None

def pk_stats(tr, days):
    out = []
    for d in days:
        v = [r['P'] for r in tr if int(r['t'] // 86400) == d and 14 < (r['t'] % 86400) / 3600 <= 17]
        if v: out.append((sum(v) / len(v), max(v)))
    return sum(a for a, _ in out) / len(out) / 1000, max(b for _, b in out) / 1000

def day_P(tr, d):
    return [round(r['P'] / 1000, 2) for r in tr if int((r['t'] - 900) // 86400) == d]

def pack_day(tr, d):
    rows = [r for r in tr if int((r['t'] - 900) // 86400) == d]
    return dict(T={z: [round(r['T'][z], 2) for r in rows] for z in rows[0]['T']}, CO2={z: [round(r['CO2'][z]) for r in rows] for z in rows[0]['CO2']},
                P=[round(r['P'] / 1000, 2) for r in rows], TOut=[round(r['TOut'], 1) for r in rows])

D['grid'] = {}
for label, folder, sc, city in [('Chicago · peak summer', 'grid', 'peak_cool_day', 'Chicago (BOPTEST standard)'),
                                ('Chicago · typical summer', 'grid', 'typical_cool_day', 'Chicago (BOPTEST standard)'),
                                ('New Delhi · peak summer (May)', 'delhi', 'delhi_peak_cool', 'New Delhi (ISHRAE weather)')]:
    b = load(f'{A}/runs/{folder}/{sc}__baseline.json'); c = load(f'{A}/runs/{folder}/{sc}__anukul.json')
    g = load(f'{A}/runs/{folder}/{sc}__anukul_guard_sat_dcv_night_grid.json')
    if not (b and c and g): print('missing', sc); continue
    ev_days = sorted({int(x['t'] // 86400) for x in g['decisions'] if x['lever'] == 'grid' and 'Hot day' in x['text']})
    if not ev_days: print('no events', sc); continue
    # day with the highest normal-controls peak-window power, for the chart
    best = max(ev_days, key=lambda d: pk_stats(b['trace'], [d])[0])
    ab, mb = pk_stats(b['trace'], ev_days); ac, mc = pk_stats(c['trace'], ev_days); ag, mg = pk_stats(g['trace'], ev_days)
    t0 = b['trace'][0]['t']
    D['grid'][sc] = dict(label=label, days=round(len(b['trace']) / 96), event_days=len(ev_days),
                         day_label=f"day {best - int(t0 // 86400) + 1} of the test",
                         peak=[14, 17], pre=[12, 14],
                         avg=dict(baseline=ab, comfort=ac, grid=ag), max=dict(baseline=mb, comfort=mc, grid=mg),
                         trace=dict(baseline=day_P(b['trace'], best), comfort=day_P(c['trace'], best), grid=day_P(g['trace'], best)),
                         kpi={k: dict(ener=v['kpis']['ener_tot'], tdis=v['kpis']['tdis_tot'], idis=v['kpis']['idis_tot']) for k, v in [('baseline', b), ('comfort', c), ('grid', g)]})
    if sc == 'peak_cool_day':
        dec = [dict(h=round(((x['t'] - 900) % 86400 + 900) / 3600, 2), lever=x['lever'], text=x['text']) for x in g['decisions'] if int((x['t'] - 900) // 86400) == best]
        D['replay'] = {'grid:peak_cool_day': dict(city=city, scenario=sc, day=best, grid=True, baseline=pack_day(b['trace'], best), anukul=pack_day(g['trace'], best), decisions=dec), **D['replay']}
    print(sc, 'events', len(ev_days), 'avg kW', round(ab, 1), round(ac, 1), round(ag, 1), 'max', round(mb, 1), round(mg, 1),
          'ener', round(b['kpis']['ener_tot'], 4), round(c['kpis']['ener_tot'], 4), round(g['kpis']['ener_tot'], 4),
          'tdis', round(b['kpis']['tdis_tot'], 2), round(c['kpis']['tdis_tot'], 2), round(g['kpis']['tdis_tot'], 2),
          'idis', round(b['kpis']['idis_tot'], 1), round(g['kpis']['idis_tot'], 1))

D['climate'] = [
 dict(zone='Composite', cities='Delhi, Lucknow, Kanpur', driver='Very hot dry summer, humid monsoon, cool winter', rules='Fresh air on demand, supply-air reset, Grid mode in summer',
      range='7–9% (spring)', kind='Measured', basis='BOPTEST with ISHRAE New Delhi weather; peak summer uses more energy to restore fresh air but Grid mode cuts peak load'),
 dict(zone='Warm-humid', cities='Mumbai, Chennai, Kolkata, Kochi', driver='Cooling all year; high humidity limits free cooling', rules='Empty-room AC off, set point to 24 °C, Grid mode',
      range='10–30% of AC', kind='Measured (real data)', basis='CU-BEMS Bangkok office, a similar climate: empty-room AC and over-cooling'),
 dict(zone='Hot-dry', cities='Ahmedabad, Jaipur, Jodhpur', driver='Hot days, cool nights (large day-night swing)', rules='Night pre-cool, Grid mode, supply-air reset',
      range='5–10%', kind='Estimate', basis='Night pre-cool and grid results from BOPTEST hot periods'),
 dict(zone='Temperate', cities='Bengaluru, Pune', driver='Mild most of the year; many hours good for free cooling', rules='Supply-air reset, fresh air on demand, night pre-cool',
      range='10–40%', kind='Estimate', basis='BOPTEST spring/autumn period: 40–45% less HVAC energy'),
 dict(zone='Cold', cities='Shimla, Srinagar, Darjeeling', driver='Heating dominates; reheat waste', rules='Supply-air reset (less reheat), comfort guard',
      range='2–14%', kind='Estimate', basis='BOPTEST winter periods: 2–14% less HVAC energy'),
]

def static_html(D):
    k = {(r['city'][:7], r['scenario'], r['mode']): r for r in D['kpis']}
    chi = [r for r in D['kpis'] if r['city'].startswith('Chicago')]
    s = lambda m, f: sum(r[f] for r in chi if r['mode'] == m)
    pc = lambda a, b: f"{100*(a-b)/b:+.1f}%"
    g = D['grid'].get('peak_cool_day')
    rows = ''
    for r in sorted(D['kpis'], key=lambda r: (r['city'], r['scenario'], ['baseline', 'eco', 'comfort'].index(r['mode']))):
        b = k[(r['city'][:7], r['scenario'], 'baseline')]
        rows += f"<tr><td>{html.escape(r['city'].split(' (')[0])}</td><td class='l'>{r['scenario'].replace('_',' ')}</td><td class='l'>{r['mode']}</td><td>{r['days']}</td><td>{r['ener']:.3f}</td><td>{'' if r['mode']=='baseline' else pc(r['ener'], b['ener'])}</td><td>{r['tdis']:.2f}</td><td>{r['idis']:.0f}</td></tr>"
    grid_txt = ''
    if g:
        grid_txt = f"<p><b>Grid mode (demand response):</b> on {g['event_days']} hot days in the 14-day Chicago peak-summer test, average AC power in the 14:00–17:00 DISCOM peak window fell from {g['avg']['baseline']:.1f} kW (normal controls) to {g['avg']['grid']:.1f} kW ({100*(g['avg']['grid']-g['avg']['baseline'])/g['avg']['baseline']:+.0f}%), and the highest peak-window demand from {g['max']['baseline']:.1f} kW to {g['max']['grid']:.1f} kW. Thermal discomfort was {g['kpi']['grid']['tdis']:.2f} K·h vs {g['kpi']['baseline']['tdis']:.2f} K·h normal; CO2 exceedance {g['kpi']['grid']['idis']:.0f} vs {g['kpi']['baseline']['idis']:.0f} ppm·h.</p>"
    L = D['lighting']
    return f"""<h1>About Anukul</h1>
<p class="lead"><b>Anukul</b> is an adaptive HVAC decision layer for existing buildings in India. It sits on top of the building's existing controls (BMS or split ACs) and every 15 minutes it senses zone temperature, CO2, occupancy and the weather forecast; decides with five explainable rules; acts by writing set points over BACnet at priority 13 so any operator command wins; shifts load away from DISCOM peak hours; and verifies savings against the building's own baseline. Tagline: retrofit the intelligence, not the building.</p>
<h2>Rules</h2><ol><li>Night pre-cool with outdoor air before a hot day.</li><li>Supply-air temperature reset (ASHRAE Guideline 36 style).</li><li>Fresh air on demand from occupancy and CO2.</li><li>Comfort guard inside each room's limits.</li><li>Grid mode: pre-cool in solar hours, shed AC load in the DISCOM peak window.</li></ol>
<h2>Results (BOPTEST, the IBPSA building-control test bench, scored by its own KPI calculator)</h2>
<p>Across the five official two-week Chicago periods, Comfort mode used {abs(100*(s('comfort','ener')-s('baseline','ener'))/s('baseline','ener')):.1f}% less HVAC energy and cut thermal discomfort by {abs(100*(s('comfort','tdis')-s('baseline','tdis'))/s('baseline','tdis')):.1f}%, with CO2 exceedance falling from {s('baseline','idis'):.0f} to {s('comfort','idis'):.0f} ppm·h. Eco mode used {abs(100*(s('eco','ener')-s('baseline','ener'))/s('baseline','ener')):.1f}% less HVAC energy.</p>
{grid_txt}
<div class="tablewrap"><table><thead><tr><th>Climate</th><th class="l">Period</th><th class="l">Mode</th><th>Days</th><th>Energy kWh/m²</th><th>vs normal</th><th>Discomfort K·h</th><th>CO2 ppm·h</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>Real building evidence (CU-BEMS, Bangkok office, 2019)</h2>
<p>Floor 2 ran AC in empty rooms for 17.7% of its AC energy; occupied rooms sat at 18.6–23.0 °C against BEE's 24 °C default. The same rules flag 10–30% of AC energy as avoidable. Lighting stayed on after hours for {100*L['2019Floor2.csv']['after_hours_share']:.0f}% (Floor 2) and {100*L['2019Floor7.csv']['after_hours_share']:.0f}% (Floor 7) of lighting energy.</p>
<h2>Customer validation</h2><p>Three discovery interviews (startup founder, Bengaluru; facility staff, IIFT Delhi; bank branch attendant, Vijayawada) asked for visibility, explained suggestions they can approve, a manual override, proof of savings, privacy and compatibility. This console answers each: Today screen with plain alerts, Take control button, per-room limits, savings report, room-level counts only, and a setup check.</p>
<h2>Cost and payback</h2><p>About ₹3.1 lakh one-time for a 10,000 m² office (gateway, optional room nodes, commissioning). A 5–7% HVAC saving at 100 kWh/m²·yr and ₹10/kWh is ₹5–7 lakh a year: payback under one year (estimate).</p>
<h2>Limits</h2><ul><li>BOPTEST occupancy is the same every day, so weekend savings are not counted.</li><li>Delhi runs keep the Chicago-sized plant; Delhi tests are 7–11 days.</li><li>No live-building pilot yet; room node designed, not built.</li></ul>
<p>Links: <a href="https://github.com/praneetha-iift/anukul-prototype">source code</a> · <a href="https://docs.google.com/spreadsheets/d/1r1cPZEMaqTKh4z1tcawjWL4WViwfuMOuGf040dcy2pA">appendix and data room</a>. Prototype code developed with AI assistance.</p>"""

json.dump(D, open(f'{A}/app/app_data_v3.json', 'w'))
t = open(f'{A}/app/template_v3.html').read()
t = t.replace('__STATIC__', static_html(D)).replace('__DATA__', json.dumps(D).replace('</', '<\\/'))
open(f'{A}/app/anukul_control_room_v3.html', 'w').write(t)
print('built', len(t))
