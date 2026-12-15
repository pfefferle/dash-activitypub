"""The documents of the Social Web Incubator Community Group."""

import json, os, re, textwrap
from concurrent.futures import ThreadPoolExecutor
from html import escape
from urllib.parse import urlencode
from bs4 import Comment
from . import fep
from .common import CACHE, Page, clone, fetch, fragment, markdown, parse, read, save, slugify, text

REPO = 'https://github.com/swicg/%s.git'
SPECREF = 'https://api.specref.org/bibrefs?'

CONFORMANCE = '''<h2>Conformance</h2>
<p>As well as sections marked as non-normative, all authoring guidelines, diagrams, examples, and notes in this specification are non-normative. Everything else in this specification is normative.</p>
<p>The key words MAY, MUST, MUST NOT, OPTIONAL, RECOMMENDED, REQUIRED, SHALL, SHALL NOT, SHOULD and SHOULD NOT in this document are to be interpreted as described in [[RFC2119]] and [[RFC8174]] when, and only when, they appear in all capitals, as shown here.</p>'''


def download(specs):
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda repo: clone(REPO % repo, 'swicg', repo), sorted({spec['repo'] for spec in specs})))

    # titles and links of the [[references]]
    refs = set()
    for spec in specs:
        html = read('swicg', spec['repo'], spec['path'])
        refs.update(re.findall(r'\[\[+[!?]?([\w.-]+)\]\]', html))
        refs.update(re.findall(r'data-cite=["\'][!?]?([\w.-]+)', html))
    print('fetch', len(refs), 'references', flush=True)
    save(fetch(SPECREF + urlencode({'refs': ','.join(sorted(refs))})), 'biblio.json')


def load(spec):
    """Convert the ReSpec source of a draft, so that it is readable without ReSpec."""
    folder = os.path.join('swicg', spec['repo'], os.path.dirname(spec['path']))
    html = read('swicg', spec['repo'], spec['path'])
    config = html.partition('</head>')[0]

    if re.search(r'''\bformat["']?\s*:\s*["']markdown''', config):
        html = re.sub(r'(<body[^>]*>)(.*)(</body>)', lambda m: m[1] + render_sections(m[2]) + m[3], html, flags=re.S)
    soup = parse(html)
    for tag in soup.select('[data-include]'):
        content = read(folder, tag['data-include'])
        if tag.get('data-include-format') == 'markdown':
            content = markdown.render(content)
        tag.replace_with(*fragment(content))

    name = text(soup.title)
    for tag in soup.find_all('h1'):
        if text(tag) == name:
            tag.extract()
        else:
            tag.name = 'h2'
    soup.body.insert(0, *fragment('<h1>%s</h1><p class="meta">Draft of the W3C Social Web Incubator Community Group, see the <a href="%s">latest version</a>.</p>' % (escape(name), spec['url'])))

    for id, heading in (('abstract', 'Abstract'), ('sotd', 'Status of This Document')):
        section = soup.find(id=id)
        if section and not text(section):
            section.extract()
        elif section and not section.find(re.compile('^h[1-6]$')):
            section.insert(0, *fragment('<h2>%s</h2>' % heading))
    section = soup.find(id='conformance')
    if section and not section.find(re.compile('^h[1-6]$')):
        section.insert(0, *fragment(CONFORMANCE))

    for pre in soup.find_all('pre'):
        if not pre.find(True):
            pre.string = textwrap.dedent(pre.get_text().strip('\n')).rstrip()
    for tag in soup.select('.example[title], .note[title], .issue[title]'):
        title = fragment('<p class="title">%s</p>' % escape(tag['title']))
        del tag['title']
        tag.insert_before(*title) if tag.name == 'pre' else tag.insert(0, *title)
    for tag in soup.select('.issue[data-number]'):
        number = tag['data-number']
        tag.append(*fragment('<a href="https://github.com/swicg/%s/issues/%s">Issue %s</a>' % (spec['repo'], number, number)))

    resolve_references(soup, config, json.loads(read('biblio.json')))
    return Page('socialcg/%s.html' % spec['file'], name, spec['url'], soup, os.path.join(CACHE, folder), 'socialcg')


def render_sections(html):
    """Convert a document with Markdown inside of its (indented) sections."""
    parts = re.split(r'(</?section\b[^>]*>)', html)
    return ''.join(part if re.match(r'</?section\b', part) else markdown.render(textwrap.dedent(part.strip('\n'))) for part in parts)


def resolve_references(soup, config, biblio):
    """Replace the [[reference]] and <a>term</a> syntax of ReSpec with links."""
    names = {name.lower(): name for name in biblio}

    def lookup(key):
        if re.match(r'fep-[0-9a-f]{4}$', key, re.I):
            slug = key[4:].lower()
            return 'FEP-' + slug, fep.URL % (slug, slug)
        local = re.search(r'''["']?\b%s["']?\s*:\s*\{(.*?)\}''' % re.escape(key), config, re.S | re.I)
        if local:
            entry = {k: v for k, _, v in re.findall(r'''\b(title|href)["']?\s*:\s*(["'])(.*?)\2''', local[1], re.S)}
            if 'href' in entry:
                return entry.get('title', key), entry['href']
        entry = biblio.get(names.get(key.lower()), {})
        while 'aliasOf' in entry:
            entry = biblio.get(entry['aliasOf'], {})
        return entry.get('title', key), entry.get('href')

    def replace(match):
        opening, key = match[1], match[2]
        if key.startswith('#'):
            target = soup.find(id=key[1:])
            heading = target and (target if re.match('h[1-6]$', target.name) else target.find(re.compile('^h[1-6]$')))
            return '<a href="%s">%s</a>' % (key, escape(text(heading) if heading else key[1:]))
        title, href = lookup(key)
        label = escape(title if len(opening) > 2 else '[%s]' % key)
        return '<a href="%s">%s</a>' % (escape(href), label) if href else label

    for node in soup.body.find_all(string=re.compile(r'\[\[')):
        if isinstance(node, Comment) or node.find_parent(['pre', 'code', 'script']):
            continue
        html = re.sub(r'(\[\[+)[!?]?(#?[\w.-]+)\]\]+', replace, escape(str(node), quote=False))
        # the parser drops whitespace at the start of the body
        nodes = fragment('<body><i></i>' + html)[1:]
        if nodes:
            node.replace_with(*nodes)

    terms = {}
    for dfn in soup.find_all('dfn'):
        dfn['id'] = dfn.get('id') or 'dfn-' + slugify(text(dfn))
        for term in [text(dfn)] + dfn.get('data-lt', '').split('|'):
            terms.setdefault(term.lower(), dfn['id'])
    for a in soup.find_all('a', href=False):
        if a.get('id') or a.get('name'):
            continue
        key, _, anchor = a.get('data-cite', '').lstrip('!?').partition('#')
        href = lookup(key)[1] if key else None
        term = a.get('data-lt', text(a)).lower()
        if href:
            a['href'] = href + ('#' + anchor if anchor else '')
        elif term in terms or term.rstrip('s') in terms:
            a['href'] = '#' + terms.get(term, terms.get(term.rstrip('s')))
        else:
            a.unwrap()
