"""The W3C specifications."""

import os, re
from urllib.parse import urljoin
from .common import CACHE, Page, fetch, parse, read, save


def download(specs):
    # one after the other, because the specs share the folder of the images
    for spec in specs:
        print('fetch', spec['url'], flush=True)
        content = fetch(spec['url'])
        save(content, 'w3c', spec['file'] + '.html')
        for src in set(re.findall(r'<img[^>]*\ssrc="([^"]+)"', content.decode('utf-8'))):
            if '://' not in src:
                save(fetch(urljoin(spec['url'], src)), 'w3c', src)


def load(spec):
    soup = parse(read('w3c', spec['file'] + '.html'))
    return Page('w3c/%s.html' % spec['file'], spec['name'], spec['url'], soup, os.path.join(CACHE, 'w3c'), 'w3c')
