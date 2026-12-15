"""Turn the pages of all sources into pages of the docset."""

import os, posixpath, re
from urllib.parse import quote, unquote, urldefrag, urljoin
from bs4 import Comment
from . import fep
from .common import cached, slugify, text

# Replaced by the sidebar of Dash, or useless offline.
CHROME = 'script, style, link, iframe, object, embed, form, base, #toc, #back-to-top, #respec-ui, .remove, .head img, .secno:empty'


def normalize(url):
    url = re.sub(r'^https?://(www\.)?', '', urldefrag(url)[0])
    return re.sub(r'(/index)?(\.html)?/?$', '', url)


def local_paths(specs, feps):
    """The pages of the docset by their online versions."""
    local = {normalize(url): '%s/%s.html' % (spec['group'], spec['file'])
             for spec in specs for url in [spec['url']] + spec.get('aliases', [])}
    local.update({normalize(fep.URL % (meta['slug'], meta['slug'])): 'fep/fep-%s.html' % meta['slug'] for meta in feps})
    return local


def slugify_fep(value):
    """The FEPs link to the heading IDs of Codeberg."""
    return re.sub(r'[^\w\- ]', '', value.lower()).strip().replace(' ', '-') or 'section'


def add_anchor(soup, tag, type, name):
    """Add an entry to the table of contents of Dash."""
    tag.insert(0, soup.new_tag('a', attrs={'name': '//apple_ref/cpp/%s/%s' % (type, quote(name, '')), 'class': 'dashAnchor'}))


def rewrite_links(page, local):
    root = posixpath.dirname(page.path)
    for a in page.soup.find_all('a', href=True):
        href = a['href'].strip()
        if href.startswith('#') or not page.url:
            continue
        url = urljoin(page.url, href)
        target, anchor = urldefrag(url)
        match = fep.LINK.match(target)
        if match:
            # there are several URLs for the same FEP
            slug = match[1].lower()
            path = local.get(normalize(fep.URL % (slug, slug)))
        else:
            path = local.get(normalize(url))
        # the header links to the official versions
        if path and not a.find_parent(class_=['head', 'meta']):
            url = posixpath.relpath(path, root) + ('#' + anchor if anchor else '')
        a['href'] = url


def collect_images(page):
    root = posixpath.dirname(page.path)
    stem = posixpath.splitext(posixpath.basename(page.path))[0]
    for img in page.soup.find_all('img', src=True):
        if re.match(r'(https?:)?//|data:', img['src']):
            continue
        source = cached(page.assets, unquote(img['src']))
        target = posixpath.join('images', stem, os.path.basename(source))
        page.files[posixpath.join(root, target)] = source
        img['src'] = quote(target)


def convert(page, local):
    soup = page.soup
    for tag in soup.select(CHROME):
        tag.extract()
    # permalink symbols, but not the linked titles of the examples
    for tag in soup.select('.self-link'):
        if not re.search(r'\w', tag.get_text()):
            tag.extract()
    for tag in soup.find_all(True):
        for attribute in [name for name in tag.attrs if name.lower().startswith('on')]:
            del tag[attribute]
    for a in soup.find_all('a', href=re.compile(r'^\s*(javascript|vbscript|data):', re.I)):
        del a['href']

    page.entries.append((page.name, 'Extension' if page.group == 'fep' else 'Guide', page.path))
    rewrite_links(page, local)
    collect_images(page)

    # sections
    ids = {tag['id'] for tag in soup.find_all(id=True)}
    headings = [tag for tag in soup.body.find_all(['h2', 'h3', 'h4']) if text(tag)]
    for tag in headings:
        id = tag.get('id')
        if not id and tag.parent.name == 'section' and tag.parent.find(re.compile('^h[1-6]$')) is tag:
            id = tag.parent.get('id')
        if not id:
            slug = id = (slugify_fep if page.group == 'fep' else slugify)(text(tag))
            number = 0 if page.group == 'fep' else 1
            while id in ids:
                number += 1
                id = '%s-%d' % (slug, number)
            tag['id'] = id
            ids.add(id)
        name = re.sub(r'^([A-Z]\.|\d+\.)[\d.]*\s+', '', text(tag))
        add_anchor(soup, tag, 'Section', name)
        # the sections of the FEPs are mostly the same, so they are only part of the sidebar
        if page.group in ('w3c', 'socialcg'):
            page.entries.append((name, 'Section', '%s#%s' % (page.path, id)))
    if page.group in ('w3c', 'socialcg') and not headings:
        raise ValueError('no sections found')

    # types and properties of the Activity Vocabulary
    if page.path == 'w3c/activitystreams-vocabulary.html':
        for section, type in (('types', 'Type'), ('activity-types', 'Type'), ('actor-types', 'Type'), ('object-types', 'Type'), ('properties', 'Property')):
            terms = soup.select('#%s dfn[id]' % section)
            if not terms:
                raise ValueError('no terms found in #%s' % section)
            for dfn in terms:
                page.entries.append((text(dfn), type, '%s#%s' % (page.path, dfn['id'])))
                add_anchor(soup, dfn, type, text(dfn))

    for tag in soup.head.find_all(['title', 'meta', 'base']):
        tag.extract()
    root = posixpath.relpath('.', posixpath.dirname(page.path) or '.')
    soup.head.append(soup.new_tag('meta', charset='utf-8'))
    title = soup.new_tag('title')
    title.string = page.name
    soup.head.append(title)
    soup.head.append(soup.new_tag('link', rel='stylesheet', href=posixpath.normpath(posixpath.join(root, 'style.css'))))
    if page.url:
        # "Open Online Page" in Dash
        soup.html.insert(0, Comment(' Online page at %s ' % page.url))

    # the soup is slow to copy between processes
    page.html, page.soup = str(soup), None
    return page
