# Wisal Business Platform · وصال (concept prototype)

The business platform of the Joint UAE–Lebanon Business Council.

A clickable, bilingual (Arabic and English) concept prototype, prepared for review. Companies, people and opportunities are sample data. The home page opens with the film Introducing Wisal, in English (3 min 24 s) and in Arabic (3 min 38 s), narrated by the same voice, each with a transcript (files in `media/`).

- English: https://rabihchaar-ship-it.github.io/joint-business-platform/
- Arabic: https://rabihchaar-ship-it.github.io/joint-business-platform/ar/

Version 1.12 · 2 January 2027

## Editing

The pages are built from `src/`; never edit `index.html` or `ar/index.html` by hand.

- `src/page.html`: the page template
- `src/head/en.html`, `src/head/ar.html`: each language's title, description and share tags
- `src/css/`: styles; `src/fonts/`: the typefaces, embedded at build time
- `src/js/app.js`: all screens, sample data and both languages' text; `src/js/film.js`: the film player

After a change, run `python3 build.py`, then check every screen:

```
python3 -m http.server 8000 &
python3 tools/qa.py --base http://127.0.0.1:8000/ --base http://127.0.0.1:8000/ar/ --routes "$(cat tools/routes.txt)" --layers "$(cat tools/layers.txt)"
```

The same checks run automatically on GitHub on every change (`.github/workflows/checks.yml`).
