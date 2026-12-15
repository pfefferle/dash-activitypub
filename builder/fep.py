"""The Fediverse Enhancement Proposals."""

import json, os, re
from html import escape
from .common import CACHE, Page, clone, fragment, markdown, parse, read

REPO = 'https://codeberg.org/fediverse/fep.git'
URL = 'https://codeberg.org/fediverse/fep/src/branch/main/fep/%s/fep-%s.md'
LINK = re.compile(
    r'^https?://(?:codeberg\.org/fediverse/fep/src/(?:branch/[^/]+|commit/[^/]+)/fep|w3id\.org/fep|fediverse\.codeberg\.page/fep/fep)'
    r'/([0-9a-f]{4})(?:/(?:fep-\1(?:\.md)?/?)?)?$', re.I)


def download():
    clone(REPO, 'fep')


def index():
    """The metadata of all FEPs."""
    feps = json.loads(read('fep', 'index.json'))
    missing = set(os.listdir(os.path.join(CACHE, 'fep', 'fep'))) - {fep['slug'] for fep in feps}
    if missing:
        raise SystemExit('FEPs missing in index.json: %s' % ', '.join(sorted(missing)))
    return feps


def load(meta):
    slug = meta['slug']
    source = re.sub(r'\A---\n.*?\n---\n', '', read('fep', 'fep', slug, 'fep-%s.md' % slug), flags=re.S)
    soup = parse(markdown.render(source))
    name = 'FEP-%s: %s' % (slug, meta['title'])

    h1 = soup.find('h1')
    if h1:
        h1.extract()
    for tag in soup.find_all('h1'):
        tag.name = 'h2'
    rows = [('Status', meta['status']),
            ('Authors', ', '.join(re.sub(r'\s*<.*?>', '', author) or author for author in meta['authors'])),
            ('Received', meta.get('dateReceived')), ('Finalized', meta.get('dateFinalized')), ('Withdrawn', meta.get('dateWithdrawn'))]
    table = ''.join('<tr><th>%s</th><td>%s</td></tr>' % (key, escape(value)) for key, value in rows if value)
    if meta.get('discussionsTo', '').startswith('http'):
        table += '<tr><th>Discussion</th><td><a href="%s">%s</a></td></tr>' % ((escape(meta['discussionsTo']),) * 2)
    soup.body.insert(0, *fragment('<h1>%s</h1><table class="meta">%s</table>' % (escape(name), table)))

    if meta['status'] == 'WITHDRAWN':
        name += ' (withdrawn)'
    return Page('fep/fep-%s.html' % slug, name, URL % (slug, slug), soup, os.path.join(CACHE, 'fep', 'fep', slug), 'fep')
