"""Per-room bed breakdown for Airbnb listings in data/listings.json -> data/beds.json"""
import json, re, time, urllib.request, os, sys
D = os.path.join(os.path.dirname(__file__), '..', 'data')
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
TYPES = [('king', r'king'), ('queen', r'queen'), ('double', r'double|full'), ('single', r'single|twin'),
         ('bunk', r'bunk'), ('sofa bed', r'sofa|couch'), ('air mattress', r'air mattress'), ('floor mattress', r'floor mattress'),
         ('crib', r'crib'), ('toddler bed', r'toddler'), ('hammock', r'hammock'), ('water bed', r'water')]
def btype(txt):
    for k, p in TYPES:
        if re.search(p, txt, re.I): return k
    return 'other'
def parse_beds(text):
    out = {}
    for m in re.finditer(r'(\d+)\s+([a-z \-]+?beds?|[a-z \-]*mattress(?:es)?|cribs?|hammocks?)(?=,|$| and)', text, re.I):
        n, t = int(m.group(1)), m.group(2)
        out[btype(t)] = out.get(btype(t), 0) + n
    return out
def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US"}), timeout=40).read().decode('utf-8', 'ignore')
def rooms_for(lid):
    s = fetch(f'https://www.airbnb.com/rooms/{lid}')
    rooms = []
    for m in re.finditer(r'"__typename":"MediaTourStop","id":"[^"]*","name":"([^"]*)"', s):
        name = m.group(1)
        nxt = s.find('"__typename":"MediaTourStop"', m.end())
        chunk = s[m.end(): nxt if nxt > 0 else m.end() + 200000]
        d = re.search(r'"MediaTourStopDescription","descriptions":\[(.*?)\]', chunk)
        texts = re.findall(r'"text":"([^"]*)"', d.group(1)) if d else []
        bed_txt = [t for t in texts if re.search(r'\bbeds?\b|mattress|crib|hammock', t, re.I)]
        if bed_txt: rooms.append({'room': name, 'beds': ', '.join(bed_txt)})
    if not rooms:  # older sleeping-arrangement format
        for m in re.finditer(r'"title":"([^"]{1,40})","subtitle":"((?:\d+ [^"]*?(?:bed|mattress|crib)[^"]*))"', s):
            rooms.append({'room': m.group(1), 'beds': m.group(2)})
    dedup, seen = [], set()
    for r in rooms:
        k = (r['room'], r['beds'])
        if k not in seen: seen.add(k); dedup.append(r)
    return dedup
if __name__ == '__main__':
    path = f'{D}/beds.json'
    beds = json.load(open(path)) if os.path.exists(path) else {}
    L = json.load(open(f'{D}/listings.json'))
    ids = []
    for l in L:
        for u in (l.get('units') or [l]):
            if u['source'] == 'airbnb': ids.append(u['url'].rstrip('/').split('/')[-1])
    for lid in ids:
        if lid in beds and beds[lid].get('rooms'): continue
        try:
            rooms = rooms_for(lid)
            tot = {}
            for r in rooms:
                for k, v in parse_beds(r['beds']).items(): tot[k] = tot.get(k, 0) + v
            beds[lid] = {'rooms': rooms, 'counts': tot, 'source': 'airbnb'}
            print(lid, len(rooms), tot, flush=True)
        except Exception as e:
            print(lid, 'ERR', e, flush=True)
        json.dump(beds, open(path, 'w'), indent=1)
        time.sleep(1.5)
