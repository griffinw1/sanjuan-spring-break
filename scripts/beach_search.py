"""Search Airbnb along the coast within ~1h of San Juan for 13-guest homes; keep ones that look beachfront.
Writes data/beach_raw.json (search hits, both date windows) for enrichment."""
import json, sys, os
src = open(os.path.join(os.path.dirname(__file__), 'airbnb_search.py')).read().split('BBOX =')[0]
ns = {}; exec(src, ns); search = ns['search']
seen = {x['id'] for x in json.load(open('data/airbnb_raw.json'))}
# coastal boxes: Dorado/Vega Baja, Toa Baja/Cataño, Loíza/Piñones, Río Grande, Luquillo/Fajardo, Ceiba/Naguabo/Humacao/Palmas
BOXES = {
 'Dorado/Vega Baja': (18.44, -66.42, 18.50, -66.22),
 'Loíza/Piñones': (18.40, -65.98, 18.47, -65.84),
 'Río Grande': (18.37, -65.84, 18.43, -65.74),
 'Luquillo/Fajardo': (18.30, -65.74, 18.42, -65.60),
 'Ceiba/Naguabo': (18.15, -65.72, 18.30, -65.60),
 'Humacao/Palmas': (18.05, -65.86, 18.17, -65.72),
}
out = []
for dl, (ci, co) in {"Mar 6-12": ("2027-03-06", "2027-03-12"), "Mar 5-11": ("2027-03-05", "2027-03-11")}.items():
    for name, (s, w, n, e) in BOXES.items():
        p = {"checkin": ci, "checkout": co, "room_types[]": "Entire home/apt", "adults": 13, "min_bedrooms": 4,
             "search_by_map": "true", "sw_lat": s, "sw_lng": w, "ne_lat": n, "ne_lng": e, "zoom_level": 13}
        try: items = search(p, pages=15)
        except Exception as ex: print(dl, name, 'FAIL', ex, flush=True); continue
        for i in items: i.update(dates=dl, kind='single_wide', region=name)
        out += items
        print(dl, name, len(items), flush=True)
json.dump(out, open('data/beach_raw.json', 'w'), indent=1)
print('DONE', len(out), 'hits', len({x['id'] for x in out}), 'unique', len({x['id'] for x in out} - seen), 'not seen before')
