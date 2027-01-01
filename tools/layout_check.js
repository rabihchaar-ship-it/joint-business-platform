// Runs inside the page and returns the layout issues of the current view.
// Optional: set window.__QA_LAYERS to a selector list for layers that cover content on purpose
// (sticky header, dialogs, menus, toasts); text under those layers is not reported as overlapping.
(() => {
  const LAYERS = window.__QA_LAYERS || 'header,[role=dialog],[aria-modal=true],.modal-bg,.menu,.toast,.ph,.dbar';
  // sections drawn only near the screen (content-visibility: auto) are measured as drawn
  const cv = [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).contentVisibility === 'auto');
  cv.forEach(e => e.style.setProperty('content-visibility', 'visible'));
  const W = innerWidth, out = {overflow: 0, offscreen: [], clipped: [], overlaps: [], tiny: [], small: []};
  out.overflow = document.documentElement.scrollWidth - W;
  const vis = el => { const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const inScroller = el => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (['auto', 'scroll', 'hidden', 'clip'].includes(o)) return p; } return null; };
  const hiddenAnc = el => { for (let p = el; p; p = p.parentElement) { const cs = getComputedStyle(p); if (cs.clipPath === 'inset(50%)' || cs.clip === 'rect(0px, 0px, 0px, 0px)') return true; if (p.classList && (p.classList.contains('vh') || p.classList.contains('sr-only') || p.classList.contains('visually-hidden'))) return true; if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return true; } return false; };
  const name = el => (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '') + '<' + el.tagName.toLowerCase() + '>' + ((el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 40));
  const all = [...document.querySelectorAll('body *')].filter(el => !['SCRIPT', 'STYLE', 'SOURCE', 'TEMPLATE'].includes(el.tagName) && !(el instanceof SVGElement));
  // elements past the edge of the screen that no scroller or clipper contains
  for (const el of all) { if (!vis(el) || hiddenAnc(el)) continue; const r = el.getBoundingClientRect(); if ((r.right > W + 1 || r.left < -1) && !inScroller(el)) out.offscreen.push(name(el) + ` [${Math.round(r.left)},${Math.round(r.right)}]`); }
  // elements that hold text directly
  const leaves = all.filter(el => vis(el) && !hiddenAnc(el) && [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
  for (const el of leaves) {
    const cs = getComputedStyle(el);
    if ((cs.overflow !== 'visible' || cs.overflowX !== 'visible') && cs.textOverflow !== 'ellipsis' && !(cs.webkitLineClamp && cs.webkitLineClamp !== 'none') && el.clientWidth > 30 && !/auto|scroll/.test(cs.overflowX + cs.overflowY)) {
      if (el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + 3) out.clipped.push(name(el) + ` sw${el.scrollWidth}/${el.clientWidth} sh${el.scrollHeight}/${el.clientHeight}`);
    }
    const fs = parseFloat(cs.fontSize); if (fs < 11) out.small.push(name(el) + ' ' + fs + 'px');
  }
  // text boxes drawn over other text boxes
  const rects = [];
  // text cut off by line-clamp or overflow:hidden is not drawn, so only its visible lines count
  const clipBox = el => { for (let p = el; p && p !== document.body; p = p.parentElement) { const cs = getComputedStyle(p); if ((cs.webkitLineClamp && cs.webkitLineClamp !== 'none') || cs.overflowY === 'hidden' || cs.overflowY === 'clip') return p.getBoundingClientRect(); } return null; };
  for (const el of leaves) { const rg = document.createRange(); const cb = clipBox(el); for (const n of el.childNodes) { if (n.nodeType !== 3 || !n.textContent.trim()) continue; rg.selectNodeContents(n); for (const r of rg.getClientRects()) { if (r.width <= 2 || r.height <= 2) continue; let q = r; if (cb) { q = {left: Math.max(r.left, cb.left), right: Math.min(r.right, cb.right), top: Math.max(r.top, cb.top), bottom: Math.min(r.bottom, cb.bottom)}; if (q.right - q.left <= 2 || q.bottom - q.top <= 2) continue; } rects.push([el, q]); } } }
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const [a, ra] = rects[i], [b, rb] = rects[j]; if (a === b || a.contains(b) || b.contains(a)) continue;
    const ix = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left), iy = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
    if (ix > 3 && iy > 4) {
      const za = a.closest(LAYERS), zb = b.closest(LAYERS);
      if ((za && !zb) || (zb && !za)) continue;
      out.overlaps.push(name(a) + '  ×  ' + name(b));
    }
  }
  // tap targets smaller than 24 x 24 px on touch widths (WCAG 2.2, 2.5.8); links inside a sentence and labelled checkboxes are exempt
  if (W < 900) for (const el of document.querySelectorAll('a[href],button,input,select,textarea,[role=button],[tabindex="0"]')) { if (!vis(el) || hiddenAnc(el)) continue; if (getComputedStyle(el).display === 'inline' && el.tagName === 'A') continue; if (/^(checkbox|radio)$/.test(el.type) && el.labels && el.labels.length) continue; const r = el.getBoundingClientRect(); if (r.width < 24 || r.height < 24) out.tiny.push(name(el) + ` ${Math.round(r.width)}x${Math.round(r.height)}`); }
  for (const k of ['offscreen', 'clipped', 'overlaps', 'tiny', 'small']) out[k] = [...new Set(out[k])];
  cv.forEach(e => e.style.removeProperty('content-visibility'));
  return out;
})()
