"""Helpers for all sources."""

import os, re, shutil, subprocess, time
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


def retry(url, download):
    for attempt in range(3):
        try:
            return download()
        except (OSError, subprocess.SubprocessError) as error:
            if attempt == 2:
                raise SystemExit('%s: %s' % (url, error))
            time.sleep(5 * (attempt + 1))


def fetch(url):
    def download():
        with urlopen(Request(url, headers={'User-Agent': 'dash-activitypub'}), timeout=60) as response:
            return response.read()
    return retry(url, download)


def clone(url, *path):
    target = os.path.join(CACHE, *path)

    def download():
        shutil.rmtree(target, ignore_errors=True)  # left over from a failed attempt
        subprocess.run(command, check=True, timeout=120)

    print('clone', url, flush=True)
    # without symlinks, because they could point to files outside of the repository
    command = ['git', 'clone', '--quiet', '--depth', '1', '--config', 'core.symlinks=false', url, target]
    retry(url, download)


def save(content, *path):
    target = os.path.join(CACHE, *path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'wb') as fp:
        fp.write(content)


def cached(*path):
    """The path of a downloaded file. The documents must not reference files outside of the cache."""
    source = os.path.normpath(os.path.join(CACHE, *path))
    if not source.startswith(CACHE + os.sep) or not os.path.isfile(source):
        raise ValueError('file not found: %s' % os.path.join(*path))
    return source


def read(*path):
    with open(cached(*path), encoding='utf-8') as fp:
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
        self.soup = soup      # replaced by the html after the conversion
        self.html = None
        self.assets = assets  # folder of the relative images
        self.group = group
        self.files = {}       # images to copy: target => source
        self.entries = []
