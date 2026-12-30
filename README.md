# Anukul: retrofit the intelligence, not the building

Anukul is a decision layer that sits on top of a building's existing HVAC controls (BMS).
Every 15 minutes it **senses** (zone temperature, CO₂, occupancy, weather forecast, DISCOM peak window),
**decides** with five transparent rules, **acts** by writing set points through the building's own
control points (BACnet) with the facility manager in control, and **verifies** the result against the
building's normal behaviour. Every action comes with a plain-English reason that the facility manager can approve, schedule or dismiss.

Prototype for the Schneider Electric Yuva Yodha Energy Tech Hackathon, Challenge 02: Smart Buildings.

- **Live demo (facility-manager console):** https://praneetha-iift.github.io/anukul-prototype/anukul_control_room.html
- **Appendix and data room (sources, all results, cost model, interviews):** https://docs.google.com/spreadsheets/d/1V_IfXrp4U1-iiHlKvTsFgONE54Wh6Z7uvL5COeRf9NM

![Anukul architecture](architecture.png)

## Results at a glance

These were tested on **BOPTEST**, IBPSA's open building-control test bench. BOPTEST's own KPI calculator scored each run against the building's built-in controls over the same days.

| Test | Result |
|---|---|
| 5 official periods, Chicago, 14 days each | **Comfort mode:** 4.5% less HVAC energy, **45% less thermal discomfort**, CO₂ limit exceedance 100 → 7 ppm·h. **Eco mode:** 7.0% less energy (40–45% less in spring/autumn) |
| **Grid mode**, DISCOM peak window 14:00–17:00, hot days only | AC power in the peak window: **−16%** (Chicago peak summer), **−27%** (Chicago typical summer), **−9%** (New Delhi peak summer; −22% vs Comfort mode) |
| New Delhi weather (ISHRAE 2014) | Spring: 7–9% saving, CO₂ exceedance 376 → 0 ppm·h. Peak summer: 6–8% more energy, for fewer CO₂ breaches (81 → 27 ppm·h) and cooler rooms (discomfort −23%); against a baseline that also meets the CO₂ limit, the gap is 3–5% |
| **Fair test, Indian heat** (New Delhi May, Hyderabad late April; baseline = normal controls with enough fresh air to meet the CO₂ limit) | Anukul uses 3–5% more energy, and in return rooms are 24% more comfortable; Grid mode cuts the 2–5 pm peak 11–15%. Mumbai and Bengaluru did not run to completion in the test model (humid weeks) |
| Real office data (CU-BEMS, Bangkok, 2019) | The same rules flag **10–30% of AC energy** as avoidable (AC in empty rooms, rooms cooled below 23 °C). **15–29% of lighting energy** is used after hours |

Full numbers are in `kpis.csv` and in the appendix sheet (tabs A4, A5, A6, A11, A12, A14).

## The facility-manager console (`anukul_control_room.html`)

The console is a single HTML file. It works offline and on a phone, in Hindi or English.

| Screen | What the facility manager does there |
|---|---|
| Today | Sees every room's status against its own limits, the alerts (including equipment checks) and one-tap **Apply / Schedule / Dismiss**. **Take control** pauses Anukul for the whole building or for one room |
| Live replay | Replays a 14-day BOPTEST run: floor plan, timeline and the reason for every decision |
| Grid mode | Sees the pre-cool and peak-shed day chart, the peak-window cut, and the bill impact at their own tariff (ToD peak +10–20%) |
| Savings report | Gets kWh, ₹, tCO₂, comfort and CO₂ against the baseline, scaled to the building, with copy and CSV export |
| Test results / Real building | Sees all BOPTEST results, the ECBC climate-zone table, and the CU-BEMS AC and lighting analysis |
| Settings | Sets per-room min/max °C, Eco/Comfort mode, on/off, CO₂ limit, office hours, approval level, peak window, tariff and area |
| Setup check | Answers "Will it work with my building?" and sees what Anukul controls, what is needed, the cost and the payback |
| About | Reads a static, script-free summary of the method and results |

## The five rules (`anukul_controller.py`)

| Rule | When it fires | What it changes | Safety limit |
|---|---|---|---|
| 1 · Night pre-cool | 02:00–06:00, when a hot day (> 24 °C) is forecast and outdoor air is ≥ 3 °C cooler than the warmest zone | AHU on 100% outdoor air, no mechanical cooling | Stops if any zone < 21 °C |
| 2 · Supply-air reset | Office hours | Supply air rises from 12 °C (max 16 °C) while no zone asks for cooling, and steps down when zones ask | Held while CO₂ is high |
| 3 · Fresh air on demand | Hot hours, or any time CO₂ passes 750 ppm | Outdoor-air damper follows forecast occupancy + measured CO₂ | Damper 12–60% |
| 4 · Comfort guard | Office hours (Comfort mode) | Zone set points 20.2 / 23.8 °C, inside the 20–24 °C band | Per-room limits |
| 5 · Grid mode | Hot day (05:00 forecast > 26 °C), DISCOM peak window | 12:00–14:00 pre-cool to 22.8 °C in solar hours; 14:00–17:00 hold 24 °C, supply air 14 °C, fresh air at the CO₂ limit | Never above 24 °C; the FM can cancel |

The modes are combinations of these rules:

- *Eco* = rules 1–3
- *Comfort* = rules 1–4
- *Grid* = rules 1–5

Every override that a step does not need is released, so the BMS logic takes over again.

## Files

| File | What it is |
|---|---|
| `anukul_controller.py` | **The decision engine**: the five rules, with a plain-English sentence for every action. Grid settings come from env vars `ANUKUL_PEAK` (default `14-17`), `ANUKUL_DR_COOL`, `ANUKUL_DR_PRE` and `ANUKUL_DR_SAT` |
| `runner.py`, `controllers.py`, `pyfmi.py` | Run a BOPTEST scenario locally, without Docker. `pyfmi.py` is a small stand-in for pyfmi, built on FMPy |
| `one.sh`, `peak.py` | Run one scenario/controller; summarise the KPIs plus the 14:00–17:00 peak-window kW |
| `make_city_fmu.py` | Same as `make_delhi_fmu.py` for any ISHRAE city: `python make_city_fmu.py <epw> hyderabad 17.45 78.47` |
| `make_delhi_fmu.py` | Builds a New Delhi version of the BOPTEST office by swapping in ISHRAE-2014 weather |
| `cubems_waste.py`, `cubems_lighting.py` (+ `.json`) | Anukul's Sense/Decide rules over a year of real office data: AC waste and after-hours lighting |
| `bacnet_demo.py`, `bacnet_demo_output.txt` | The Act step over real BACnet/IP: read, write at priority 13, the operator override (priority 8) wins, relinquish |
| `anukul_node.ino` | ESP32 room-node firmware (SCD41 CO₂ + LD2410C presence + OLED + fan relay) |
| `anukul_control_room.html` | The facility-manager console (the live demo) |
| `template_v3.html`, `build_v3.py`, `app_data_v3.json` | How the console is filled with the simulation results |
| `kpis.csv`, `results_chart.png` | Results table and chart |
| `architecture.png/.pdf/.html` | Architecture diagram |

## Running it

Requirements: Linux x86-64, Python 3.11+, and `pip install fmpy pandas==2.2.3 numpy scipy pytz matplotlib BAC0`.
For BOPTEST, run `git clone https://github.com/ibpsa/project1-boptest`. The FMU needs `libgfortran.so.4`
(Ubuntu package `libgfortran4`).

```bash
export BOPTEST_DIR=/path/to/project1-boptest
python runner.py typical_cool_day baseline out_base.json
python runner.py typical_cool_day "anukul:night,dcv,sat" out_eco.json              # Eco
python runner.py typical_cool_day anukul out_comfort.json                          # Comfort
python runner.py peak_cool_day "anukul:guard,sat,dcv,night,grid" out_grid.json     # Grid mode
python peak.py .                                                                   # peak-window summary
python bacnet_demo.py                                                              # BACnet demo on 127.0.0.1
```

**Delhi climate:**

1. Download `IND_DL_New.Delhi-Safdarjung.AP.421820_ISHRAE2014.zip` from climate.onebuilding.org.
2. Run `python make_delhi_fmu.py <path to .epw>`.
3. Set `BOPTEST_CASE=multizone_office_simple_air_delhi` and use the scenarios `delhi_peak_cool`, `delhi_monsoon` and `delhi_spring`, with `MAX_STEPS` 672, 576 and 1056.

The ISHRAE weather file is licensed, so it is not included here.

**Real data:** download `2019Floor2.csv` and `2019Floor7.csv` from CU-BEMS (doi:10.6084/m9.figshare.11726517),
then run `python cubems_waste.py` and `python cubems_lighting.py`.

## Limits of this prototype

- BOPTEST's office has the same occupancy every day, including weekends. Savings from empty weekends and holidays are therefore not counted.
- The Delhi runs keep the Chicago-sized HVAC plant; only the weather changes. Delhi tests are 6–11 days long because the solver stalls later in those windows.
- Grid mode uses a fixed DISCOM peak window from Settings. It lowers the average peak-window power, but not the single highest 15-minute reading. Automatic DISCOM demand-response events (OpenADR 2.0b) are designed but not built.
- The over-cooling savings in the real data use BEE's ~6% per °C figure (half of it as the low case), so they are estimates. Empty-room AC energy and after-hours lighting are measured.
- The ESP32 firmware has not yet been compiled on hardware. There is no live-building pilot yet.
- The code was developed with AI assistance.

## Data and tools credited

BOPTEST (IBPSA Project 1, BSD licence) · CU-BEMS dataset (Pipattanasomporn et al., *Scientific Data* 2020, CC BY 4.0) ·
ISHRAE 2014 weather via climate.onebuilding.org · Ministry of Power, Electricity (Rights of Consumers) Amendment Rules 2023 (ToD tariff) ·
FMPy · BAC0 / bacpypes3.
