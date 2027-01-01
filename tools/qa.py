#!/usr/bin/env python3
"""Quality check for a website built in the Rabih website style.

Opens every screen at 16 screen sizes (or the sizes given) in each language, and reports
sideways scrolling, elements off screen, clipped text, overlapping text, small text,
small tap targets and script errors. With --axe it also runs axe-core (WCAG 2.2 AA and
best practice) at a phone and a desktop width.

Usage:
  python3 qa.py --base http://127.0.0.1:8766/ --base http://127.0.0.1:8766/ar/ \
      --routes home,directory,register --axe node_modules/axe-core/axe.min.js

Routes are hash routes (the part after #). Use "home" or "" for the page as loaded.
Needs: pip install playwright (Chrome or Chromium); npm install axe-core for --axe.
Set CHROME_PATH to use an installed Chrome instead of Playwright's Chromium.
Exit code 1 when a hard defect is found (anything except small tap targets).
"""
import argparse, asyncio, collections, json, os, sys
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = open(os.path.join(HERE, 'layout_check.js')).read()
SIZES = '320x568,360x740,375x667,390x844,414x896,430x932,667x375,844x390,768x1024,820x1180,1024x768,1180x820,1280x800,1366x768,1440x900,1920x1080'
HARD = ('offscreen', 'clipped', 'overlaps', 'small')

async def view(b, base, size, routes, sem, res, layers, prep=None):
    w, h = map(int, size.split('x'))
    async with sem:
        ctx = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=w < 700, has_touch=w < 900)
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto(base); await pg.wait_for_timeout(700)
        if prep:
            await pg.evaluate(prep); await pg.reload(); await pg.wait_for_timeout(700)
        if layers: await pg.evaluate(f'window.__QA_LAYERS={json.dumps(layers)}')
        for r in routes:
            try:
                if r not in ('', 'home') or len(routes) > 1:
                    await pg.evaluate(f"location.hash={json.dumps(r)}"); await pg.wait_for_timeout(450)
                out = await pg.evaluate(CHECK)
                res.append({'base': base, 'size': size, 'route': r or 'home', **out, 'errors': errs[:]}); errs.clear()
            except Exception as e:
                res.append({'base': base, 'size': size, 'route': r, 'fail': str(e)[:200]})
        await ctx.close()

async def axe_scan(b, bases, routes, axe_path):
    src = open(axe_path).read(); tot = collections.Counter(); ex = {}
    for base in bases:
        for w, h in ((390, 844), (1440, 900)):
            ctx = await b.new_context(viewport={'width': w, 'height': h}, reduced_motion='reduce'); pg = await ctx.new_page()
            await pg.goto(base); await pg.wait_for_timeout(500); await pg.add_script_tag(content=src)
            for r in routes:
                if r not in ('', 'home') or len(routes) > 1:
                    await pg.evaluate(f"location.hash={json.dumps(r)}"); await pg.wait_for_timeout(450)
                vs = await pg.evaluate("async()=>(await axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']})).violations.map(v=>[v.id,v.impact,v.nodes.length,(v.nodes[0]||{target:[]}).target.join(' ')])")
                for vid, imp, n, tgt in vs:
                    k = f'{vid} ({imp})'; tot[k] += n; ex.setdefault(k, f'{base} {w}px #{r}: {tgt}')
            await ctx.close()
    return tot, ex

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', action='append', required=True, help='page address; repeat for each language')
    ap.add_argument('--routes', default='home', help='comma-separated hash routes')
    ap.add_argument('--sizes', default=SIZES)
    ap.add_argument('--axe', help='path to axe.min.js from the axe-core npm package')
    ap.add_argument('--layers', help='selectors of layers that cover content on purpose')
    ap.add_argument('--prep', help='JavaScript to run once after the first load (for example to set saved state); the page is then reloaded')
    ap.add_argument('--out', default='qa-results.json')
    a = ap.parse_args()
    routes = [r.strip() for r in a.routes.split(',')]
    res = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or None, args=['--no-sandbox'])
        sem = asyncio.Semaphore(4)
        await asyncio.gather(*[view(b, base, s, routes, sem, res, a.layers, a.prep) for base in a.base for s in a.sizes.split(',')])
        tot, ex = (await axe_scan(b, a.base, routes, a.axe)) if a.axe else (None, None)
        await b.close()
    json.dump(res, open(a.out, 'w'), ensure_ascii=False, indent=1)
    c = collections.Counter(); sample = {}
    for x in res:
        if 'fail' in x: c['fail'] += 1; sample.setdefault('fail', x); continue
        if x['overflow'] > 1: c['sideways scroll'] += 1; sample.setdefault('sideways scroll', f"{x['base']} {x['size']} #{x['route']}: {x['overflow']}px")
        if x['errors']: c['script errors'] += 1; sample.setdefault('script errors', f"{x['base']} #{x['route']}: {x['errors'][0]}")
        for k in HARD + ('tiny',):
            if x[k]: c[k] += len(x[k]); sample.setdefault(k, f"{x['base']} {x['size']} #{x['route']}: {x[k][0]}")
    print(f'{len(res)} views checked')
    for k in ('fail', 'sideways scroll', 'script errors') + HARD + ('tiny',):
        print(f'  {k:16s} {c[k]:5d}   {sample.get(k, "")}'[:220])
    if tot is not None:
        print('axe-core violations:', sum(tot.values()))
        for k, v in tot.items(): print(f'  {k}: {v}   e.g. {ex[k]}'[:220])
    print(f'Details: {a.out}. Look at each finding: line-clamped text and typing animations can be reported without being visible defects.')
    hard = c['fail'] + c['sideways scroll'] + c['script errors'] + sum(c[k] for k in HARD) + (sum(tot.values()) if tot else 0)
    sys.exit(1 if hard else 0)

asyncio.run(main())
