"""Scrape Airbnb search results (read-only) for San Juan spring break options.
Usage: python3 airbnb_search.py OUT.json"""
import re, json, sys, time, base64, urllib.request, urllib.parse
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US"})
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")

def parse(h):
    m = re.search(r'<script id="data-deferred-state-0"[^>]*>(.*?)</script>', h, re.S)
    d = json.loads(m.group(1))
    r = d['niobeClientData'][0][1]['data']['presentation']['staysSearch']['results']
    out = []
    for o in r['searchResults']:
        dsl = o.get('demandStayListing') or {}
        lid = base64.b64decode(dsl['id']).decode().split(':')[1]
        sdp = o['structuredDisplayPrice']
        total = None
        for g in (sdp.get('explanationData') or {}).get('priceDetails', []):
            for it in g.get('items') or []:
                lab = it.get('accessibilityLabel') or ''
                if 'total' in lab:
                    total = float(re.sub(r'[^\d.]', '', it['priceString']))
        if total is None:
            total = float(re.sub(r'[^\d.]', '', sdp['primaryLine'].get('discountedPrice') or sdp['primaryLine'].get('price') or '0') or 0)
        info = ' · '.join(x['body'] for x in (o.get('structuredContent') or {}).get('mapPrimaryLine') or [])
        rating = re.match(r'([\d.]+) \((\d+)\)', o.get('avgRatingLocalized') or '')
        c = dsl['location']['coordinate']
        out.append(dict(id=lid, url=f"https://www.airbnb.com/rooms/{lid}", title=o.get('title'),
            name=(o.get('nameLocalized') or {}).get('localizedStringWithTranslationPreference'),
            subtitle=o.get('subtitle'), info=info, total=total,
            rating=float(rating.group(1)) if rating else None, reviews=int(rating.group(2)) if rating else 0,
            is_new='New' in (o.get('avgRatingLocalized') or ''),
            lat=c['latitude'], lng=c['longitude'],
            photo=(o.get('contextualPictures') or [{}])[0].get('picture')))
    return out, r['paginationInfo']['pageCursors']

def search(params, pages=8):
    base = "https://www.airbnb.com/s/San-Juan--Puerto-Rico/homes?"
    res = {}
    p = dict(params, currency="USD")
    url = base + urllib.parse.urlencode(p, doseq=True)
    items, cursors = parse(get(url))
    for i in items: res[i['id']] = i
    for cur in cursors[1:pages]:
        time.sleep(1.5)
        try:
            items, _ = parse(get(url + "&cursor=" + urllib.parse.quote(cur)))
        except Exception as e:
            print("page fail", e, file=sys.stderr); continue
        for i in items: res[i['id']] = i
    return list(res.values())

BBOX = dict(search_by_map="true", ne_lat=18.475, ne_lng=-65.98, sw_lat=18.40, sw_lng=-66.13, zoom_level=12)
DATES = {"Mar 6-12": ("2027-03-06", "2027-03-12"), "Mar 5-11": ("2027-03-05", "2027-03-11")}
all_out = []
for dlabel, (ci, co) in DATES.items():
    base = {"checkin": ci, "checkout": co, "room_types[]": "Entire home/apt"}
    jobs = {
        "single_wide": dict(base, adults=13, min_bedrooms=5),
        "single_metro": dict(base, adults=13, min_bedrooms=5, **BBOX),
        "half_metro": dict(base, adults=7, min_bedrooms=3, **BBOX),
        "half_metro6": dict(base, adults=6, min_bedrooms=3, **BBOX),
    }
    for kind, params in jobs.items():
        try:
            items = search(params)
        except Exception as e:
            print(dlabel, kind, "FAIL", e, file=sys.stderr); continue
        for i in items:
            i.update(dates=dlabel, kind=kind)
        print(dlabel, kind, len(items), file=sys.stderr)
        all_out += items
json.dump(all_out, open(sys.argv[1], "w"), indent=1)
