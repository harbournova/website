#!/usr/bin/env python3
"""Read-only checks for the static HarbourNova website; Python 3.10+, no packages.

Run from anywhere:
    python tools/check_site.py
    python tools/check_site.py --verify-manifest
The optional manifest check validates the original delivery byte-for-byte. It is
expected to fail after intentional edits until a new manifest is generated.
This checker makes no network requests and writes no files.
"""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NEWS = 'news/hn-central-v1.json'
NEWS_KINDS = {'announcement', 'design', 'release', 'guide', 'video', 'example', 'community'}
PAGES = ('index.html', 'privacy.html', '404.html')
EXTERNAL_LINKS = {
    'https://groups.google.com/g/harbournova-users',
    'https://groups.google.com/g/harbour-users/c/l5xDg-FEUDo',
    'https://groups.google.com/g/harbour-users/c/x07DD1650ro',
    'https://github.com/harbournova/harbournova',
    'https://github.com/harbournova/harbournova/tree/main/design',
    'https://github.com/harbournova/harbournova/blob/main/design/From_Harbour_Legacy_to_HarbourNova.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Agent_Skills_Developer_Overview.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Application_Coding_Standard.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Build_Toolset_Developer_Overview.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Central_and_the_Local_Sandbox.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Classes.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_DataObjects.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Error_Handling_and_Exceptions.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_HNB_Modules_and_Compilation_Options.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_HNTest_Developer_Overview.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Json_Data_Type.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Local_SQL_Developer_Overview.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Multiple_Returns_Developer_Overview.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Multithreading_Jobs_and_Tasks.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Native_Collections.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Number_Data_Type.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Post_Beta_Native_Performance_Developer_Overview.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Preprocessor.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Temporal_Data_Types_Developer_Overview.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Tensors_Developer_Article.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Text_Unicode_and_Binary_Data.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Type_System.md',
    'https://github.com/harbournova/harbournova/blob/main/design/HarbourNova_Web_Foundation.md',
}
ORIGINAL_LOGO_BLOBS = {
    'assets/images/HarbourNovaLogoBoat.svg': '7bd2ae1cd26b29c3483f3a322079c36435fd182a',
    'assets/images/HarbourNovaLogoBoatTitleHN.svg': 'a9b4e39dc33b3e9417587bf10242bc1e2eddec00',
    'assets/images/HarbourNovaLogoHN.svg': '60badac844bc336fd79bc8a59fa6eb673bc25c2e',
    'assets/favicon.svg': '60badac844bc336fd79bc8a59fa6eb673bc25c2e',
}

class Document(HTMLParser):
    def __init__(self, name: str) -> None:
        super().__init__(convert_charrefs=True)
        self.name = name
        self.ids: set[str] = set()
        self.links: list[tuple[str, str]] = []
        self.issues: list[str] = []
        self.counts: dict[str, int] = {}
        self.canonical: str | None = None
        self.robots: str | None = None
        self.language: str | None = None
        self.release_stage: str | None = None
        self.metadata: dict[str, str] = {}
        self.has_description = False
        self.has_viewport = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        self.counts[tag] = self.counts.get(tag, 0) + 1
        if 'id' in a:
            ident = a['id'] or ''
            if not ident or ident in self.ids:
                self.issues.append(f'Empty or duplicate id: {ident!r}')
            self.ids.add(ident)
        if tag == 'html':
            self.language = a.get('lang')
        if tag == 'body':
            self.release_stage = a.get('data-release-stage')
        if tag == 'a' and 'download' in a:
            self.issues.append('Unexpected software/download action on this pre-release site')
        if tag in ('script', 'iframe', 'form'):
            self.issues.append(f'Unexpected active/external feature: <{tag}>')
        if any(key.startswith('on') for key in a):
            self.issues.append('Unexpected inline event handler')
        if tag == 'img' and 'alt' not in a:
            self.issues.append('Image missing alt attribute')
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical = a.get('href')
        if tag == 'meta':
            key = a.get('property') or a.get('name')
            if key:
                if key in self.metadata:
                    self.issues.append(f'Duplicate metadata: {key}')
                self.metadata[key] = a.get('content') or ''
            if a.get('name') == 'robots':
                self.robots = a.get('content')
            if a.get('name') == 'description':
                self.has_description = bool(a.get('content'))
            if a.get('name') == 'viewport':
                self.has_viewport = True
        for key in ('href', 'src'):
            if key in a:
                value = a[key] or ''
                self.links.append((tag, value))
                if not value or value == '#':
                    self.issues.append(f'Empty placeholder {key}')
                if value.startswith(('javascript:', 'http:')):
                    self.issues.append(f'Insecure or active link: {value}')
                if key == 'src' and urlsplit(value).netloc:
                    self.issues.append(f'Unexpected external asset: {value}')


def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'Duplicate news property {key!r}')
        obj[key] = value
    return obj


def _news_link(link: str) -> bool:
    if not link.startswith('https://') or not link.isascii() or any(c in link for c in ' \\<>"'):
        return False
    url = urlsplit(link)
    path = unquote(url.path, errors='strict')
    if ('\\' in path or '%' in path or '..' in path.split('/') or '.' in path.split('/')
            or '//' in path or any(ord(c) < 32 or ord(c) == 127 for c in path)):
        return False
    if url.netloc == 'harbournova.org':
        return not url.query and not re.search(
            r'\.(?:zip|exe|msi|deb|rpm|pkg|dmg|gz|7z|tar|bz2|xz|rar|ps1|bat|sh|cmd)/?$', path, re.I)
    if url.netloc == 'github.com':
        return not url.query and bool(re.fullmatch(
            r'/harbournova/harbournova(?:/(?:tree/main/design|blob/main/design/[A-Za-z0-9_.-]+\.md|releases(?:/tag/[A-Za-z0-9._-]+)?))?/?', path))
    if url.netloc == 'groups.google.com':
        return not url.query and bool(re.fullmatch(r'/g/harbournova-users(?:/c/[A-Za-z0-9_-]+)?/?', path))
    if url.netloc in ('www.youtube.com', 'youtube.com'):
        return path == '/watch' and bool(re.fullmatch(r'v=[A-Za-z0-9_-]{11}(?:&t=[0-9]+s?)?', url.query))
    if url.netloc == 'youtu.be':
        return bool(re.fullmatch(r'/[A-Za-z0-9_-]{11}', path)) and not url.query
    return False


def validate_news(raw: bytes) -> int:
    """Validate the public HN Central v1 data and return its item count."""
    if len(raw) > 262144:
        raise ValueError('News exceeds 256 KiB')
    try:
        feed = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_keys)
    except RecursionError as exc:
        raise ValueError('News JSON is too deeply nested') from exc
    if not isinstance(feed, dict) or set(feed) != {'schema', 'items'} or feed['schema'] != 'hn.central.news.v1':
        raise ValueError('Expected hn.central.news.v1 with schema and items')
    items = feed['items']
    if not isinstance(items, list) or len(items) > 100:
        raise ValueError('Expected an array of up to 100 news items')
    ids: set[str] = set()
    for number, item in enumerate(items, start=1):
        required = {'id', 'date', 'kind', 'title', 'summary'}
        if not isinstance(item, dict) or not required <= set(item) <= required | {'url'}:
            raise ValueError(f'Item {number} needs id, date, kind, title and summary, with an optional url')
        for key, value in item.items():
            if (not isinstance(value, str) or not value or value != value.strip() or
                    re.search(r'[\x00-\x1f\x7f-\x9f\ud800-\udfff\u2028-\u202e\u2066-\u2069]', value)):
                raise ValueError(f'Item {number} has invalid text in {key}')
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', item['id']) or item['id'] in ids:
            raise ValueError(f'Item {number} needs a valid unique id')
        ids.add(item['id'])
        if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', item['date']):
            raise ValueError(f'Item {number} needs a YYYY-MM-DD date')
        date.fromisoformat(item['date'])
        if item['kind'] not in NEWS_KINDS:
            raise ValueError(f'Item {number} has an unknown kind')
        if len(item['title']) > 120 or len(item['summary']) > 500:
            raise ValueError(f'Item {number} exceeds the title or summary limit')
        if 'url' in item and (len(item['url']) > 2048 or not _news_link(item['url'])):
            raise ValueError(f'Item {number} needs an approved public HTTPS link')
    return len(items)


def check(verify_manifest: bool) -> list[str]:
    errors: list[str] = []
    validate_news((ROOT / NEWS).read_bytes())
    docs: dict[str, Document] = {}
    for name in PAGES:
        p = ROOT / name
        if not p.is_file():
            errors.append(f'Missing page: {name}')
            continue
        doc = Document(name)
        html = p.read_text(encoding='utf-8')
        if '\u00ae' in html or re.search(r'&(?:reg|#174|#x0*ae);', html, re.I):
            errors.append(f'{name}: registration symbol is not approved for this delivery')
        doc.feed(html)
        docs[name] = doc
        errors.extend(f'{name}: {issue}' for issue in doc.issues)
        for tag in ('html', 'head', 'body', 'title', 'h1', 'main'):
            if doc.counts.get(tag) != 1:
                errors.append(f'{name}: expected exactly one {tag}')
        if doc.language != 'en' or not doc.has_viewport:
            errors.append(f'{name}: language or viewport missing')
        if name != '404.html' and not doc.has_description:
            errors.append(f'{name}: missing description')
        if 'main' not in doc.ids:
            errors.append(f'{name}: skip link target is missing')

    external: set[str] = set()
    for name, doc in docs.items():
        for tag, link in doc.links:
            url = urlsplit(link)
            if tag == 'a' and re.search(r'\.(?:zip|exe|msi|7z|tar|gz|bz2|xz|dmg|pkg|deb|rpm)$', unquote(url.path), re.I):
                errors.append(f'{name}: downloadable-release link on this pre-release site: {link}')
            if url.netloc:
                if tag == 'a':
                    external.add(link)
                continue
            if url.scheme:
                continue
            raw = unquote(url.path)
            candidate = (ROOT/raw.lstrip('/')) if raw.startswith('/') else (ROOT/name).parent/raw
            if not raw:
                candidate = ROOT/name
            candidate = candidate.resolve()
            if not candidate.is_relative_to(ROOT):
                errors.append(f'{name}: local link escapes site: {link}')
                continue
            if candidate.is_dir():
                candidate /= 'index.html'
            if not candidate.is_file():
                errors.append(f'{name}: missing local link/asset: {link}')
                continue
            rel = candidate.relative_to(ROOT).as_posix()
            if url.fragment and rel in docs and unquote(url.fragment) not in docs[rel].ids:
                errors.append(f'{name}: missing fragment in {link}')
    if external != EXTERNAL_LINKS:
        errors.append(f'External anchor targets differ from approved community and public repository links: {external ^ EXTERNAL_LINKS}')

    for name, expected in ORIGINAL_LOGO_BLOBS.items():
        p = ROOT/name
        if not p.is_file():
            errors.append(f'Missing original brand asset: {name}')
            continue
        data = p.read_bytes()
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        if blob != expected:
            errors.append(f'Original brand asset changed: {name}')
        ET.fromstring(data)

    cname = ROOT/'CNAME'
    if not cname.is_file() or cname.read_text(encoding='utf-8').strip() != 'harbournova.org':
        errors.append('Custom domain differs from the reviewed harbournova.org configuration')
    if not (ROOT/'.nojekyll').is_file():
        errors.append('Missing .nojekyll')
    for name in ('index.html', 'privacy.html'):
        expected = 'https://harbournova.org/' + ('' if name == 'index.html' else name)
        if name in docs and docs[name].canonical != expected:
            errors.append(f'{name}: canonical URL mismatch')
    if 'index.html' in docs and docs['index.html'].robots != 'index, follow':
        errors.append('Homepage must permit indexing')
    if 'index.html' in docs:
        home = docs['index.html']
        if home.release_stage != 'pre-release':
            errors.append('Homepage must declare this delivery as pre-release')
        for key, expected in {
            'og:url': 'https://harbournova.org/',
            'og:image': 'https://harbournova.org/assets/social-preview.png',
            'twitter:image': 'https://harbournova.org/assets/social-preview.png',
        }.items():
            if home.metadata.get(key) != expected:
                errors.append(f'Homepage sharing metadata mismatch: {key}')
    ET.parse(ROOT/'sitemap.xml')
    css = (ROOT/'assets/site.css').read_text(encoding='utf-8')
    if '@import' in css or re.search(r'url\s*\(', css):
        errors.append('Unexpected CSS asset/network dependency')
    for path in ROOT.rglob('*'):
        if not path.is_file() or '.git' in path.parts or '__pycache__' in path.parts:
            continue
        if path.suffix in {'.html', '.css', '.md', '.txt', '.xml', '.py'}:
            data = path.read_bytes()
            if b'\r' in data:
                errors.append(f'{path.relative_to(ROOT)}: non-LF line ending')
            text = data.decode('utf-8')
            if any(line.rstrip() != line for line in text.splitlines()):
                errors.append(f'{path.relative_to(ROOT)}: trailing whitespace')
        if path.suffix in {'.html', '.css', '.svg'}:
            text = path.read_text(encoding='utf-8')
            if re.search(r'github\.com/harbournova/core|[?&]token=|ghp_[A-Za-z0-9]+', text):
                errors.append(f'{path.relative_to(ROOT)}: private-source reference or token')
    if verify_manifest:
        manifest = ROOT/'manifest.sha256'
        if not manifest.is_file():
            errors.append('Missing manifest.sha256')
        else:
            listed: set[str] = set()
            for line in manifest.read_text(encoding='utf-8').splitlines():
                digest, separator, name = line.partition('  ')
                if not separator or not re.fullmatch('[0-9a-f]{64}', digest):
                    errors.append(f'Malformed manifest line: {line}')
                    continue
                path = (ROOT/name).resolve()
                if not path.is_relative_to(ROOT) or name in listed:
                    errors.append(f'Unsafe or duplicate manifest path: {name}')
                    continue
                listed.add(name)
                if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    errors.append(f'Manifest mismatch: {name}')
            required = set(PAGES) | set(ORIGINAL_LOGO_BLOBS) | {
                'CNAME', '.nojekyll', 'assets/site.css', 'assets/social-preview.png',
                'assets/apple-touch-icon.png', 'favicon.ico', 'robots.txt',
                'sitemap.xml', 'README.md', 'tools/check_site.py', 'tools/prepare_news.py', NEWS,
            }
            if listed != required:
                errors.append(f'Manifest file inventory mismatch: {listed ^ required}')
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-manifest', action='store_true')
    args = parser.parse_args()
    try:
        errors = check(args.verify_manifest)
    except (OSError, UnicodeError, ValueError, ET.ParseError) as exc:
        print(f'HN_WEBSITE_CHECK_FAILED: {exc}', file=sys.stderr)
        return 1
    if errors:
        print('HN_WEBSITE_CHECK_FAILED', file=sys.stderr)
        for error in errors:
            print(f'  - {error}', file=sys.stderr)
        return 1
    print('HN_WEBSITE_CHECK_PASSED')
    print('3 pages, HN Central news, links, original logos and canonical domain. No active scripts.')
    if args.verify_manifest:
        print('Original delivery manifest: all listed files match SHA-256.')
    print('External URLs, DNS, HTTPS, Google membership and live deployment are not tested here.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
