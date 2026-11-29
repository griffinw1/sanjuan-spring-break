"""Normalize bed data: data/beds.json (Airbnb scrape) + data/vrbo_beds.json (read from VRBO pages in Chrome)
-> data/beds_clean.json {listing_id: {rooms: [{room, beds}], counts: {type: n}, people: est}}"""
import json, re, os
D = os.path.join(os.path.dirname(__file__), '..', 'data')
ORDER = [('bunk', r'bunk'), ('sofa bed', r'sofa|futon|couch'), ('crib', r'crib'), ('air mattress', r'air mattress'),
         ('floor mattress', r'floor mattress'), ('king', r'king'), ('queen', r'queen'), ('double', r'double|full'),
         ('single', r'single|twin'), ('hammock', r'hammock')]
SLEEPS = {'king': 2, 'queen': 2, 'double': 2, 'single': 1, 'bunk': 2, 'sofa bed': 2, 'air mattress': 2, 'floor mattress': 1, 'hammock': 1, 'crib': 0}
def counts(text):
    out = {}
    for m in re.finditer(r'(\d+)\s+([^,\d]*?(?:beds?|futons?|mattress(?:es)?|cribs?|hammocks?))\b', text, re.I):
        t = next((k for k, p in ORDER if re.search(p, m.group(2), re.I)), 'other')
        out[t] = out.get(t, 0) + int(m.group(1))
    return out
out = {}
for lid, v in json.load(open(f'{D}/beds.json')).items():
    seen, rooms = set(), []
    for r in v.get('rooms', []):
        if not re.match(r'\d', r['beds']) or r['room'] in seen: continue  # skip photo-tour duplicates ("Queen bed, Bed linens")
        seen.add(r['room']); rooms.append({'room': r['room'], 'beds': r['beds']})
    out[lid] = {'rooms': rooms}
for lid, rs in json.load(open(f'{D}/vrbo_beds.json')).items():
    out[lid] = {'rooms': [{'room': a, 'beds': b} for a, b in rs]}
for lid, v in out.items():
    c = {}
    for r in v['rooms']:
        for k, n in counts(r['beds']).items(): c[k] = c.get(k, 0) + n
    v['counts'] = c
    v['people'] = sum(SLEEPS.get(k, 1) * n for k, n in c.items())
json.dump(out, open(f'{D}/beds_clean.json', 'w'), indent=1)
for lid, v in out.items(): print(lid, len(v['rooms']), v['counts'], v['people'])
