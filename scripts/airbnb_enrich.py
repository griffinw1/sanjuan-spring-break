"""Fetch listing pages (read-only) for candidates: pool type, capacity, beach access."""
import re, json, sys, time, urllib.request, concurrent.futures as cf
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US"}), timeout=40).read().decode("utf-8","ignore")
def enrich(lid):
    try:
        h = get(f"https://www.airbnb.com/rooms/{lid}")
    except Exception as e:
        return lid, {"err": str(e)}
    titles = set(re.findall(r'"title":"([^"]{2,60})"', h))
    am = sorted(t for t in titles if re.search(r'pool|hot tub|beach|waterfront|ocean view|sea view', t, re.I))
    cap = re.search(r'"personCapacity":(\d+)', h)
    guests = re.search(r'(\d+)\+? guests', h)
    pool = "private" if any(re.search(r'private.*pool|pool.*private', a, re.I) for a in am) else \
           "shared" if any(re.search(r'shared.*pool|pool.*shared|community pool', a, re.I) for a in am) else \
           "yes" if any(re.fullmatch(r'Pool|Outdoor pool|Infinity pool|Heated pool|Rooftop pool|Pool - .*|.*infinity pool.*', a, re.I) or a=="Pool" for a in am) else "none"
    return lid, {"amen": am[:12], "pool": pool, "cap": int(cap.group(1)) if cap else (int(guests.group(1)) if guests else None)}
ids = json.load(open(sys.argv[1]))
out = {}
with cf.ThreadPoolExecutor(6) as ex:
    for lid, info in ex.map(enrich, ids):
        out[lid] = info
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(len(out), sum(1 for v in out.values() if 'err' in v), "errors")
