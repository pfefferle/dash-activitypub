"""Helpers for all sources."""

import os, re, subprocess, time
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup
from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.tasklists import tasklists_plugin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'cache')

markdown = (MarkdownIt('commonmark', {'html': True, 'linkify': True})
            .enable(['table', 'strikethrough', 'linkify'])
            .use(footnote_plugin).use(tasklists_plugin))


def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'dash-activitypub'}), timeout=60) as response:
                return response.read()
        except OSError as error:
            if attempt == 2:
                raise SystemExit('%s: %s' % (url, error))
            time.sleep(5 * (attempt + 1))


def clone(url, *path):
    print('clone', url, flush=True)
    subprocess.run(['git', 'clone', '--quiet', '--depth', '1', url, os.path.join(CACHE, *path)], check=True)


def save(content, *path):
    target = os.path.join(CACHE, *path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'wb') as fp:
        fp.write(content)


def read(*path):
    with open(os.path.join(CACHE, *path), encoding='utf-8') as fp:
        return fp.read()


def parse(html):
    return BeautifulSoup(html, 'html5lib')


def fragment(html):
    """Parse a HTML snippet and return its nodes."""
    return [node.extract() for node in list(parse(html).body.contents)]


def text(tag):
    return ' '.join(tag.get_text().split())


def slugify(value):
    return re.sub(r'[^\w]+', '-', value.lower()).strip('-') or 'section'


class Page:
    def __init__(self, path, name, url, soup, assets, group):
        self.path = path      # relative to the Documents folder
        self.name = name
        self.url = url        # online version
        self.soup = soup
        self.assets = assets  # folder of the relative images
        self.group = group
        self.files = {}       # images to copy: target => source
        self.entries = []
