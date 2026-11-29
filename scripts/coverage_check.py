"""Coverage check: re-search Airbnb in small map tiles with deeper paging, report listings we never saw."""
import json, sys, os, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
import importlib.util
src = open(os.path.join(os.path.dirname(__file__), 'airbnb_search.py')).read().split('BBOX =')[0]
ns = {}; exec(src, ns)
search = ns['search']
seen = {x['id'] for x in json.load(open('data/airbnb_raw.json'))}
# 3x2 tiles over San Juan metro + a wider east/west strip
lat0, lat1, lng0, lng1 = 18.38, 18.48, -66.17, -65.93
tiles = []
for i in range(3):
    for j in range(2):
        a, b = lng0 + (lng1 - lng0) * i / 3, lng0 + (lng1 - lng0) * (i + 1) / 3
        c, d = lat0 + (lat1 - lat0) * j / 2, lat0 + (lat1 - lat0) * (j + 1) / 2
        tiles.append(dict(search_by_map="true", sw_lat=c, sw_lng=a, ne_lat=d, ne_lng=b, zoom_level=14))
new, total = {}, 0
for t in tiles:
    for adults, mb in ((13, 4), (12, 5)):
        p = {"checkin": "2027-03-06", "checkout": "2027-03-12", "room_types[]": "Entire home/apt", "adults": adults, "min_bedrooms": mb, **t}
        try: items = search(p, pages=15)
        except Exception as e: print('FAIL', e, flush=True); continue
        total += len(items)
        for i in items:
            if i['id'] not in seen: new[i['id']] = i
        print(round(t['sw_lat'], 3), round(t['sw_lng'], 3), adults, mb, len(items), 'new so far', len(new), flush=True)
json.dump(list(new.values()), open('data/coverage_new.json', 'w'), indent=1)
print('DONE total', total, 'new', len(new))
