#!/usr/bin/env python3
"""Generate README.md from intel.json.

Usage: python3 generate.py [intel.json] [README.md]
"""
import json
import sys
from urllib.parse import urlparse

BASE = 'https://asm.arpsyndicate.io'
SITE = BASE + '/intelligence.html'
TAG_ORDER = ['clearweb', 'identity', 'threat', 'conflict', 'asset', 'darkweb',
             'artificial-intelligence', 'research', 'natural', 'aerial', 'marine', 'privacy']

# (substring of hostname, icon name)
ICONS = [('linkedin.', 'linkedin'), ('t.me', 'telegram'),
         ('x.com', 'twitter'), ('twitter.com', 'twitter'), ('github.com', 'github'),
         ('facebook.com', 'facebook'), ('instagram.com', 'instagram'),
         ('youtube.com', 'youtube'), ('youtu.be', 'youtube'), ('reddit.com', 'reddit'),
         ('mastodon', 'mastodon'), ('infosec.exchange', 'mastodon'),
         ('fosstodon.org', 'mastodon'), ('ioc.exchange', 'mastodon'),
         ('arpsyndicate.io', 'arpsyndicate')]

HEADER = (
    "<div align='center'><p><a href='https://asm.arpsyndicate.io'><picture>"
    "<source media='(prefers-color-scheme: dark)' srcset='https://asm.arpsyndicate.io/assets/img/gh-img/arpsyndicate.png'>"
    "<source media='(prefers-color-scheme: light)' srcset='https://asm.arpsyndicate.io/assets/img/gh-img/arpsyndicate.png'>"
    "<img width='250'></picture></a><div id='badges'>"
    "<a href='https://www.linkedin.com/company/arpsyndicate'><img src='https://img.shields.io/badge/LinkedIn-black?style=for-the-badge&logo=linkedin&logoColor=white' alt='A.R.P. Syndicate LinkedIn'/></a> "
    "<a href='https://t.me/arpsyndicate'><img src='https://img.shields.io/badge/Telegram-black?style=for-the-badge&logo=telegram&logoColor=white' alt='A.R.P. Syndicate Telegram'/></a><br></div>"
)
TABLE_HEAD = (
    "<table><img src=\"https://repobeats.axiom.co/api/embed/b8db1bc8659a764e47416a06cafdeaf7ce9e6fa0.svg\" "
    "alt=\"Repobeats analytics image\"><tr><th>TITLE</th><th>DESCRIPTION</th><th>REGION</th><th>TAGS</th></tr>"
)


def icon_for(url):
    host = (urlparse(url).hostname or '').lower()
    for key, icon in ICONS:
        if key in host:
            return icon
    return None


def social(url):
    icon = icon_for(url)
    if not icon:
        return ''
    height = 17 if icon == 'twitter' else 20
    g = f'{BASE}/assets/img/gh-img/{icon}'
    return (f"<a href='{url}'><picture>"
            f"<source media='(prefers-color-scheme: dark)' srcset='{g}-inverted.png'>"
            f"<source media='(prefers-color-scheme: light)' srcset='{g}.png'>"
            f"<img height='{height}'></picture>  </a>")


def main(src='intel.json', dst='README.md'):
    with open(src, encoding='utf-8') as f:
        data = json.load(f)

    counts = {}
    for e in data:
        for t in filter(None, e.get('tags', '').split(',')):
            counts[t] = counts.get(t, 0) + 1
    order = [t for t in TAG_ORDER if t in counts] + sorted(t for t in counts if t not in TAG_ORDER)
    tags = ', '.join(f"<code><a href='{SITE}?search={t}'>{t}</a></code>[{counts[t]}]" for t in order)

    out = [
        HEADER
        + f"<h1>Awesome Intelligence <a href='{SITE}'>🔗</a></h1>"
        + "<p>Feel free to add your contributions to <code><a href='https://github.com/ARPSyndicate/awesome-intelligence/blob/main/intel.json'>intel.json</a></code></p>"
        + f"<p>Supported Tags<br>{tags}</p>"
        + TABLE_HEAD
    ]
    for e in data:
        soc = ''.join(social(u) for u in e.get('social', []))
        out.append(
            f"<tr><td><a href='{e['link']}'>{e['title']}</a><br>{soc}</td>"
            f"<td>{e['description']}</td><td>{e['region']}</td><td>{e.get('tags', '')}</td></tr>"
        )
    out.append('</table></div>')

    with open(dst, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))


if __name__ == '__main__':
    main(*sys.argv[1:])
