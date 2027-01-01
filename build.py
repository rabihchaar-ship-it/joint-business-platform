#!/usr/bin/env python3
"""Build the Wisal site from src/.

  python3 build.py           write index.html (English) and ar/index.html (Arabic)
  python3 build.py --check   exit 1 if the built files differ from what src/ produces

  python3 build.py --prototype PATH   also write a one-file copy for the claude.ai prototype,
                                      which switches language in place and so carries both fonts

src/page.html is the page template. {{head}} takes src/head/en.html or src/head/ar.html,
{{css/...}} and {{js/...}} take the files of that name under src/, and {{config}} says whether
each language is its own page. In the CSS, a font given as url(fonts/<name>.woff2) is embedded
from src/fonts/ as a data URI, so each page stays one self-contained file with no outside
requests. The English page leaves out the Arabic typeface, which only the Arabic page uses.
"""
import base64, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')

def read(path, mode='r'):
    with open(os.path.join(SRC, path), mode, **({} if 'b' in mode else {'encoding': 'utf-8'})) as f:
        return f.read()

def embed_fonts(css):
    def one(m):
        data = base64.b64encode(read('fonts/' + m.group(1), 'rb')).decode()
        return 'url(data:font/woff2;base64,' + data + ')'
    return re.sub(r'url\(fonts/([a-z0-9-]+\.woff2)\)', one, css)

def page(lang, split=True):
    tpl = read('page.html')
    out = tpl.replace('{{head}}', read(f'head/{lang}.html'))
    out = out.replace('{{config}}', f'const SPLIT={"true" if split else "false"};')
    def part(m):
        text = read(m.group(1))
        if m.group(1).endswith('.css'):
            if split and lang == 'en':
                text = re.sub(r"@font-face\{font-family:'Plex Arabic';[^}]*\}\n?", '', text)
            return embed_fonts(text)
        return text
    return re.sub(r'\{\{((?:css|js)/[A-Za-z0-9._-]+)\}\}', part, out)

TARGETS = {'en': 'index.html', 'ar': 'ar/index.html'}

def main():
    check = '--check' in sys.argv
    bad = []
    for lang, target in TARGETS.items():
        html = page(lang)
        path = os.path.join(ROOT, target)
        if check:
            with open(path, encoding='utf-8') as f:
                if f.read() != html:
                    bad.append(target)
        else:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(html)
            print(f'built {target} ({len(html.encode()):,} bytes)')
    if '--prototype' in sys.argv:
        path = sys.argv[sys.argv.index('--prototype') + 1]
        html = page('en', split=False)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f'built {path} ({len(html.encode()):,} bytes)')
    if check:
        if bad:
            print('out of date with src/:', ', '.join(bad), '- run python3 build.py'); sys.exit(1)
        print('built files match src/')

if __name__ == '__main__':
    main()
