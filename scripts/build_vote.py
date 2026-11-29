"""Embed listings + people into vote/template.html -> vote/index.html."""
import json, os
R = os.path.join(os.path.dirname(__file__), '..')
L = json.load(open(f'{R}/data/listings.json')); P = json.load(open(f'{R}/data/people.json'))
for o in L:
    o['key'] = '+'.join(sorted(u['url'] for u in o['units'])) if o.get('units') else o['url']
data = json.dumps({'listings': L, 'people': [{'slug': p['slug'], 'name': p['name']} for p in P]}).replace('<', '\\u003c')
t = open(f'{R}/vote/template.html').read().replace('__DATA__', data)
open(f'{R}/vote/index.html', 'w').write(t)
print('vote/index.html', len(t))
