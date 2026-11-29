"""Rank Airbnb (+VRBO if present) options for the group. Writes data/ranked_all.json."""
import json, math, re, os, itertools
D = os.path.join(os.path.dirname(__file__), '..', 'data')
N = 12
CENTER = (18.452, -66.066)  # Condado / Santurce nightlife
def km(a, b, c, d): return 111 * math.hypot(a - c, (b - d) * math.cos(math.radians(18.4)))
def area(lat, lng, fallback):
    if -66.13 < lng < -66.095 and lat > 18.455: return "Old San Juan"
    if -66.095 <= lng < -66.06 and lat >= 18.452: return "Condado"
    if -66.085 <= lng < -66.06 and 18.44 <= lat < 18.452: return "Miramar/Santurce"
    if -66.06 <= lng < -66.035 and lat >= 18.447: return "Ocean Park"
    if -66.06 <= lng < -66.035 and lat < 18.447 and lat > 18.43: return "Santurce/Loíza St"
    if -66.035 <= lng < -65.98 and lat >= 18.43: return "Isla Verde/Carolina beach"
    return fallback
def num(pat, s, cast=float):
    m = re.search(pat, s or ''); return cast(m.group(1)) if m else None

raw = json.load(open(f'{D}/airbnb_raw.json'))
det = json.load(open(f'{D}/airbnb_details.json'))
rows = {}
for r in raw:
    key = (r['id'], r['dates'])
    if key in rows: continue
    d = det.get(r['id'], {})
    am = ' | '.join(d.get('amen', []))
    pool = d.get('pool', 'none')
    if pool == 'none' and re.search(r'with a pool|Pool/hot tub', am) and not re.search(r'\bHot tub\b', am) or (pool=='none' and re.search(r'with a pool', am)):
        pool = 'yes'
    if pool == 'none' and re.search(r'\bpool\b', (r.get('name') or '') + ' ' + (r.get('subtitle') or ''), re.I):
        pool = 'yes'
    beach = 'beachfront' if re.search(r'Beachfront|Private beach', am) or re.search(r'beach ?front|ocean ?front|on the beach|frente al mar', (r.get('name') or '') + ' ' + (r.get('subtitle') or ''), re.I) else \
            'beach access' if re.search(r'Beach access', am) else ''
    k = km(r['lat'], r['lng'], *CENTER)
    rows[key] = dict(source='airbnb', id=r['id'], url=r['url'], name=r.get('name') or r['title'],
        subtitle=r.get('subtitle'), area=area(r['lat'], r['lng'], r.get('title', '').replace('Home in ', '').split(' in ')[-1]),
        dates=r['dates'], total=round(r['total']), bedrooms=num(r'(\d+) bedroom', r['info'], int),
        beds=num(r'(\d+) beds?(?!\w)', r['info'], int), baths=num(r'([\d.]+) (?:private |shared )?bath', r['info']),
        sleeps=d.get('cap'), pool=pool, beach=beach, rating=r['rating'], reviews=r['reviews'],
        is_new=r['is_new'], km=round(k, 1), lat=r['lat'], lng=r['lng'], photo=r.get('photo'), amen=d.get('amen', []))
if os.path.exists(f'{D}/vrbo_raw.json'):
    for v in json.load(open(f'{D}/vrbo_raw.json')):
        k = km(v['lat'], v['lng'], *CENTER) if v.get('lat') else None
        alt = None
        for dl, t in (v.get('alt_total') or {}).items():
            if dl != v['dates'] and t: alt = {'dates': dl, 'total': round(t)}
        b = (v.get('beach') or '').lower()
        rows[('vrbo' + str(v['id']), v['dates'])] = dict(v, id='vrbo' + str(v['id']), source='vrbo',
            km=round(k, 1) if k is not None else None,
            area=area(v['lat'], v['lng'], v.get('area') or '') if v.get('lat') else (v.get('area') or ''),
            rating=round(v['rating'] / 2, 2) if v.get('rating') else None, reviews=v.get('reviews') or 0,
            beach='beachfront' if 'front' in b else ('walk to beach' if ('walk' in b or 'step' in b) else ''),
            pool=v.get('pool') or 'unknown', is_new=not v.get('reviews'), vrbo_alt=alt, amen=[])

POOLPTS = {'private': 30, 'yes': 26, 'shared': 12, 'unknown': 8, 'none': 0}
def score(x, total, km_, rating, reviews, pool, beach, beds):
    pp = total / N
    s = POOLPTS.get(pool, 0)
    s += max(0, 25 - 3 * km_) if km_ is not None else 5
    s += 8 if beach == 'beachfront' else 5 if beach else 0
    s += (min(rating, 5) - 4.6) * 25 if rating else 0
    s += min(reviews or 0, 100) / 25
    s -= max(0, pp - 350) / 20
    s += 4 if (beds or 0) >= 7 else -2 * (7 - (beds or 7))
    return round(s, 1)

def why(x):
    bits = []
    bits.append({'private': 'private pool', 'yes': 'pool', 'shared': 'shared pool', 'none': 'no pool'}.get(x['pool'], 'pool unknown'))
    if x.get('beach'): bits.append(x['beach'])
    if x.get('km') is not None: bits.append(f"{x['km']} km to Condado/Santurce nightlife")
    if x.get('rating'): bits.append(f"{x['rating']}★ ({x['reviews']})")
    elif x.get('is_new'): bits.append('new listing, no reviews')
    return '; '.join(bits)

singles = []
for x in rows.values():
    cap = x.get('sleeps') or 0
    if (x.get('bedrooms') or 0) < 4: continue
    if cap >= N or (cap == 0 and (x.get('beds') or 0) >= 7):
        if x.get('km') is not None and x['km'] > (70 if x.get('beach') == 'beachfront' else 25): continue
        x = dict(x, kind='single', per_person=round(x['total'] / N, 2))
        x['score'] = score(x, x['total'], x['km'], x['rating'], x['reviews'], x['pool'], x['beach'], x['beds'])
        x['why'] = why(x)
        # group wants its own place with its own pool: whole houses with a pool get a big boost
        txt = (x.get('name') or '') + ' ' + (x.get('subtitle') or '')
        unitlike = re.search(r'condo|apartment|apt\b|penthouse|suite|unit|studio|hotel|guesthouse|hostel|\d\s*&\s*\d', txt, re.I)
        x['own_house'] = not unitlike
        if x['own_house'] and x['pool'] in ('private', 'yes'):
            x['score'] += 18 if x['pool'] == 'private' or re.search(r'private pool', txt, re.I) else 12
            x['why'] = 'own house + own pool; ' + x['why']
        elif unitlike:
            x['score'] -= 8
        singles.append(x)

halves = [x for x in rows.values() if 5 <= (x.get('sleeps') or 0) < N and x.get('km') is not None and x['km'] <= 8 and (x.get('bedrooms') or 0) >= 3]
pairs = []
for a, b in itertools.combinations(halves, 2):
    if a['dates'] != b['dates'] or a['id'] == b['id'] or a['source'] != b['source']: continue
    if (a['sleeps'] + b['sleeps']) < N: continue
    dist = km(a['lat'], a['lng'], b['lat'], b['lng'])
    if dist > 0.35: continue
    tot = a['total'] + b['total']
    pool = a['pool'] if a['pool'] == b['pool'] else ('shared' if 'none' not in (a['pool'], b['pool']) else 'none')
    rating = ((a['rating'] or 4.7) + (b['rating'] or 4.7)) / 2
    p = dict(kind='pair', source=a['source'], dates=a['dates'], total=tot, per_person=round(tot / N, 2),
             name=f"{a['name']}  +  {b['name']}", area=a['area'], km=round((a['km'] + b['km']) / 2, 1),
             bedrooms=a['bedrooms'] + b['bedrooms'], beds=(a['beds'] or 0) + (b['beds'] or 0),
             baths=(a['baths'] or 0) + (b['baths'] or 0), sleeps=a['sleeps'] + b['sleeps'], pool=pool,
             beach=a['beach'] or b['beach'], rating=round(rating, 2), reviews=(a['reviews'] or 0) + (b['reviews'] or 0),
             photo=a['photo'], url=a['url'], apart_m=round(dist * 1000), units=[a, b], is_new=False)
    p['score'] = score(p, tot, p['km'], rating, p['reviews'] / 2, pool, p['beach'], p['beds']) - (0 if dist < 0.05 else 3) - 20  # two apartments, shared building pool: group prefers own house
    p['why'] = why(p) + (f"; same building" if dist < 0.05 else f"; {p['apart_m']} m apart")
    pairs.append(p)
pairs.sort(key=lambda p: -p['score'])
# keep each unit in at most one pair
used, good_pairs = set(), []
for p in pairs:
    ids = {u['id'] for u in p['units']}
    if ids & used: continue
    used |= ids; good_pairs.append(p)

allopts = singles + good_pairs
def okey(o): return tuple(sorted(u['id'] for u in o['units'])) if o['kind']=='pair' else (o['id'],)
merged = {}
for o in sorted(allopts, key=lambda o: o['dates'] != 'Mar 6-12'):
    k = okey(o)
    if k in merged:
        merged[k]['alt'] = {'dates': o['dates'], 'total': o['total']}
    else:
        merged[k] = o
allopts = list(merged.values())
for o in allopts:
    if o.get('vrbo_alt') and not o.get('alt'): o['alt'] = o['vrbo_alt']
# same property on both sites: keep cheaper, note other
singles_only = [o for o in allopts if o['kind'] == 'single' and o.get('lat')]
drop = set()
for a, b in itertools.combinations(singles_only, 2):
    if a['source'] != b['source'] and km(a['lat'], a['lng'], b['lat'], b['lng']) < 0.06 and abs((a.get('bedrooms') or 0) - (b.get('bedrooms') or 0)) <= 1:
        keep, other = (a, b) if a['total'] <= b['total'] else (b, a)
        keep['also_on'] = {'source': other['source'], 'url': other['url'], 'total': other['total']}
        drop.add(id(other))
# same house on both sites where the map pins are too far apart to auto-match (checked by name/photos/beds)
SAME = [('1687061334385933502', 'vrbo5276150'), ('1727140272010917689', 'vrbo20305023ha')]
for a_id, b_id in SAME:
    a = next((o for o in singles_only if o.get('id') == a_id and id(o) not in drop), None)
    b = next((o for o in singles_only if o.get('id') == b_id and id(o) not in drop), None)
    if a and b:
        keep, other = (a, b) if a['total'] <= b['total'] else (b, a)
        keep['also_on'] = {'source': other['source'], 'url': other['url'], 'total': other['total']}
        drop.add(id(other))
allopts = [o for o in allopts if id(o) not in drop]
for o in allopts:
    if o['dates'] != 'Mar 6-12': o['score'] -= 3; o['why'] += '; only open Mar 5-11'
for o in allopts: o.pop('amen', None)
allopts.sort(key=lambda o: -o['score'])
json.dump(allopts, open(f'{D}/ranked_all.json', 'w'), indent=1)
print(len(singles), 'singles', len(good_pairs), 'pairs')
for o in allopts[:30]:
    print(f"{o['score']:6} {o['kind']:6} {o['dates']} ${o['total']:>6} pp${o['per_person']:>7} {o['pool']:8} {o['km']}km {o['area'][:22]:22} {o.get('bedrooms')}br/{o.get('beds')}b sl{o.get('sleeps')} {o.get('rating')}({o.get('reviews')}) {o['name'][:50]}")

# ---- site export ----
SHARED = {'1792163119318678660', '1412491136019581895'}  # listings Maddie posted in the chat (matched by specs)
for o in allopts:
    if not o.get('reviews') and o['kind'] == 'single': o['score'] -= 3; o['why'] += '; new/unreviewed, check carefully'
allopts.sort(key=lambda o: -o['score'])
keep = ['page','pinned','lat','lng','also_on','kind','source','name','url','area','dates','total','per_person','bedrooms','beds','baths','sleeps','pool','beach','rating','reviews','km','why','photo','alt','apart_m','score']
BEDS = json.load(open(f'{D}/beds_clean.json')) if os.path.exists(f'{D}/beds_clean.json') else {}
site = []
# Group's current favorites, pinned to the top in this order (Griffin's call, Nov 29)
PINNED = ['802338516522279234', '1672154538594538157', '1630555715070866653']
lid_of = lambda o: (o.get('url') or '').rstrip('/').split('/')[-1]
pinned = [next(o for o in allopts if lid_of(o) == p) for p in PINNED if any(lid_of(o) == p for o in allopts)]
rest = [o for o in allopts if o not in pinned]
for o in pinned: o['pinned'] = True
# Main page: pinned + best options within 5 km of downtown nightlife that aren't beachfront.
# Second page ("beach.html"): every beachfront house + the best options farther than 5 km.
MAIN_N, FAR_N = 25, 15
is_near = lambda o: o.get('km') is not None and o['km'] <= 5 and o.get('beach') != 'beachfront'
main = pinned + [o for o in rest if is_near(o)][:MAIN_N - len(pinned)]
far_beach = [o for o in rest if o['kind'] == 'single' and o.get('beach') == 'beachfront']
far_other = [o for o in rest if not is_near(o) and o.get('beach') != 'beachfront'][:FAR_N]
far = sorted(far_beach + far_other, key=lambda o: -o['score'])
for o in main: o['page'] = 'main'
for o in far: o['page'] = 'far'
top = main + far
for i, o in enumerate(top, 1):
    s = {k: o.get(k) for k in keep}
    s['rank'] = i
    s['shared_in_chat'] = (o.get('id') in SHARED) or any(u['id'] in SHARED for u in o.get('units', []))
    lid = (o.get('url') or '').rstrip('/').split('/')[-1]
    if lid in BEDS: s['bed_rooms'], s['bed_counts'], s['bed_people'] = BEDS[lid]['rooms'], BEDS[lid]['counts'], BEDS[lid]['people']
    if o['kind'] == 'pair':
        s['units'] = [{k: u.get(k) for k in keep if k not in ('alt','score','apart_m')} for u in o['units']]
    site.append(s)
json.dump(site, open(f'{D}/listings.json', 'w'), indent=1)
print('wrote', len(site), 'to listings.json;', sum(1 for x in site if x.get('beach')=='beachfront'), 'beachfront')
