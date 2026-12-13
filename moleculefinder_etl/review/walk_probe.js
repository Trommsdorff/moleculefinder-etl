// The reader walk's look at one page in the browser (trust review 6, moleculefinder_etl/review/walk.py).
// Run by Playwright as `page.evaluate(PROBE)`: it only READS the page (nothing is clicked or changed) and returns plain
// data the review's Python checks: what overflows sideways, the drawings and their panels, the text a reader sees
// (grouped by the block it sits in, with names, quotes and product names marked so the copy checks can leave them
// out), headings, images, links, tables, cut-off text and words broken across two lines.
() => {
  const vw = window.innerWidth;
  const de = document.documentElement;
  const body = document.body || de;
  const SKIP = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "svg", "SVG"]);
  const vis = (el) => {
    if (!el || !el.isConnected) return false;
    if (el.checkVisibility && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  // A stroked SVG path paints its stroke even when its outline box is flat: a straight horizontal or vertical linkage
  // (PMMA's carbon-carbon bond, release A 2026-12-13) measures 0 px tall from getBoundingClientRect, which leaves the
  // stroke out, so the walk read a painted layer as not shown.
  const stroked = (el) => {
    if (vis(el)) return true;
    if (!el || !el.isConnected) return false;
    if (el.checkVisibility && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return false;
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    return (parseFloat(cs.strokeWidth) || 0) > 0 && cs.stroke !== "none" && (r.width > 0 || r.height > 0);
  };
  // A selector a person can find: up to five steps, an id ends it, two classes a step, nth-of-type among twins.
  const sel = (el) => {
    const parts = [];
    let e = el;
    while (e && e.nodeType === 1 && parts.length < 5) {
      let s = e.tagName.toLowerCase();
      if (e.id) { parts.unshift(`${s}#${e.id}`); break; }
      const cls = [...e.classList].filter((c) => !/^(on|is-)/.test(c)).slice(0, 2);
      if (cls.length) s += "." + cls.join(".");
      const p = e.parentElement;
      if (p) {
        const twins = [...p.children].filter((c) => c.tagName === e.tagName);
        if (twins.length > 1) s += `:nth-of-type(${twins.indexOf(e) + 1})`;
      }
      parts.unshift(s);
      if (e.tagName === "MAIN" || e.tagName === "BODY" || e.tagName === "HEADER" || e.tagName === "FOOTER") break;
      e = p;
    }
    return parts.join(" > ");
  };
  const Y = (el) => Math.round(el.getBoundingClientRect().top + window.scrollY);
  const out = { vw, vh: window.innerHeight, title: document.title };
  out.scrollWidth = Math.max(de.scrollWidth, body.scrollWidth);
  out.height = Math.max(de.scrollHeight, body.scrollHeight);

  // 1. sideways overflow: the elements that reach past the viewport, not inside a box that scrolls or clips them;
  //    only the innermost (the thing itself: a table, a long word, a drawing), at most 12.
  const clipsX = (a) => ["auto", "scroll", "hidden", "clip"].includes(getComputedStyle(a).overflowX);
  const over = [];
  for (const el of body.querySelectorAll("*")) {
    if (SKIP.has(el.tagName) || el.closest("svg")) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (r.right <= vw + 1 && r.left >= -1) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.display === "none") continue;
    if (cs.position === "fixed" && (r.right <= 0 || r.left >= vw)) continue;
    let a = el.parentElement, clipped = false;
    while (a && a !== body && a !== de) {
      if (clipsX(a)) {
        const ar = a.getBoundingClientRect();
        if (ar.right <= vw + 1 && ar.left >= -1) { clipped = true; break; }
      }
      a = a.parentElement;
    }
    if (!clipped) over.push(el);
  }
  const overSet = new Set(over);
  out.overflow = over.filter((el) => ![...el.querySelectorAll("*")].some((d) => overSet.has(d))).slice(0, 12).map((el) => {
    const r = el.getBoundingClientRect();
    return { sel: sel(el), y: Y(el), left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width),
             text: (el.innerText || el.getAttribute("aria-label") || "").trim().replace(/\s+/g, " ").slice(0, 90) };
  });
  out.overflowCount = over.length;

  // 2. drawings: every inline structure drawing, its size, its panel, whether it is clipped by it.
  const kindOf = (s) => s.closest(".v3__2d") ? "drawing" : s.closest(".meet__unit") ? "repeat unit"
    : s.closest(".parts__stage") ? "parts" : s.closest(".vfig__side, .vfig") ? "pair"
    : s.closest(".cmp__pair, .cmp") ? "compare card" : s.closest(".kx") ? "card" : null;
  out.drawings = [];
  for (const s of document.querySelectorAll("main svg")) {
    const kind = kindOf(s);
    if (!kind || s.parentElement.closest("svg")) continue;
    const r = s.getBoundingClientRect();
    const box = s.closest(".stage") || s.parentElement;
    const br = box.getBoundingClientRect();
    out.drawings.push({
      kind, sel: sel(s), y: Y(s), w: Math.round(r.width), h: Math.round(r.height), visible: vis(s),
      inside: r.left >= br.left - 2 && r.right <= br.right + 2 && r.top >= br.top - 2 && r.bottom <= br.bottom + 2,
      marks: s.querySelectorAll("path,line,polyline,polygon,ellipse,circle,text").length,
      linkage: s.querySelectorAll(".mf-linkage").length,
      linkageShown: [...s.querySelectorAll(".mf-linkage")].some((x) => stroked(x)),
    });
  }
  const macro = document.querySelector(".macro");
  out.panel = macro ? { shown: vis(macro), text: macro.innerText.trim().replace(/\s+/g, " ").slice(0, 160) } : null;
  const v3 = document.querySelector(".v3");
  out.model = v3 ? { is3d: v3.classList.contains("is-3d"), control: !!document.querySelector(".ctrls button.ctrl"),
                     canvas: !!document.querySelector(".v3__gl canvas"),
                     msg: (document.querySelector(".v3__msg")?.innerText || "").trim() } : null;
  out.partButtons = [...document.querySelectorAll(".parts__btns button.part")].map((b) => b.innerText.trim());

  // 6, 7, 8: the text a reader sees, block by block. Inside a name (a link to a molecule or a label page, a
  // formula), a quotation (q, cite, blockquote, "..."), code or a heading's product name, the words are not the
  // site's own claim: `free` replaces them with "∎" so the copy checks leave them out.
  const blockOf = (n) => {
    let e = n.parentElement;
    while (e && e !== body) {
      const d = getComputedStyle(e).display;
      if (!d.startsWith("inline") && d !== "contents") return e;
      e = e.parentElement;
    }
    return body;
  };
  // [data-quote='label']: a label's own words, printed as the label's (claims_allowed.yaml `classes: label_quote`).
  const EXCLUDE = "q, cite, blockquote, code, kbd, samp, .mono, a[href^='/m/'], a[href^='/whats-in/'], a[href*='moleculefinder.com/m/'], [translate='no'], .formula, .meet__formula, [data-quote='label']";
  const blocks = new Map();
  const words = [];
  const softBreaks = [];
  const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
  let tn, nWords = 0;
  while ((tn = walker.nextNode())) {
    const p = tn.parentElement;
    if (!p || p.closest("script,style,noscript,template,svg,[aria-hidden='true']")) continue;
    if (!tn.nodeValue.trim()) continue;
    if (!vis(p)) continue;
    const b = blockOf(tn);
    if (!blocks.has(b)) {
      blocks.set(b, { sel: sel(b), y: Y(b), tag: b.tagName.toLowerCase(), text: "", free: "",
                      chrome: !!b.closest("header, footer, nav"), inMain: !!b.closest("main"),
                      heading: /^H[1-6]$/.test(b.tagName) || !!b.closest("h1,h2,h3,h4,h5,h6"),
                      name: !!(b.closest("a[href^='/m/'], a[href^='/whats-in/']")) });
    }
    const rec = blocks.get(b);
    const t = tn.nodeValue;
    rec.text += t;
    rec.free += p.closest(EXCLUDE) ? " ∎ " : t;
    // 7: each word (split at spaces and after a hyphen or slash) must sit on one line. A soft hyphen (U+00AD) stays
    //    inside its word: a break there is reported with where it fell (softBreaks), and the review accepts it only at a
    //    point name_breaks.json declares (trust 6B). A word whose pieces fall on two lines anywhere else was broken in
    //    the middle by the layout (a zero-width space is no excuse since 6B).
    if (nWords < 30000 && (b.closest("main") || b.closest("header")) && !p.closest("code, pre, kbd, samp")) {
      const re = /[^\s\-\u2010\u2011/]+[\-\u2010\u2011/]?/g;
      let m;
      while ((m = re.exec(t))) {
        nWords++;
        if (m[0].replace(/\u00ad/g, "").length < 4) continue;
        const tops = (a, z, last) => {
          const range = document.createRange();
          range.setStart(tn, m.index + a);
          range.setEnd(tn, m.index + z);
          const ys = [];
          const rects = [...range.getClientRects()].filter((rc) => rc.width >= 1);
          for (const rc of last ? rects.slice(-1) : rects) if (!ys.some((y) => Math.abs(y - rc.top) < 4)) ys.push(rc.top);
          return ys;
        };
        if (tops(0, m[0].length, false).length < 2) continue;
        // on two lines: find where, letter by letter (a drawn soft hyphen's rect sits with the next letter, so each
        // letter's own rect is its last one)
        const w = m[0], text = () => (b.innerText || "").trim().replace(/\s+/g, " ").slice(0, 120);
        let prevY = null, letters = 0, afterShy = false, mid = false;
        const at = [];
        for (let k = 0; k < w.length; k++) {
          if (w[k] === "\u00ad") { afterShy = true; continue; }
          const y = tops(k, k + 1, true)[0];
          if (y !== undefined && prevY !== null && Math.abs(y - prevY) >= 4) { if (afterShy) at.push(letters); else mid = true; }
          if (y !== undefined) prevY = y;
          letters++;
          afterShy = false;
        }
        if (mid) words.push({ word: w.replace(/\u00ad/g, ""), sel: sel(b), y: Y(b), text: text() });
        else if (at.length) softBreaks.push({ word: w.replace(/\u00ad/g, ""), at, sel: sel(b), y: Y(b), text: text() });
      }
    }
  }
  out.blocks = [...blocks.values()].map((r) => ({ ...r, text: r.text.replace(/\s+/g, " ").trim(),
                                                 free: r.free.replace(/\s+/g, " ").trim() }));
  out.brokenWords = words.slice(0, 40);
  out.softBreaks = softBreaks.slice(0, 40);

  // 7: an ellipsis the layout added over text the reader cannot reach (text-overflow or a line clamp that cuts).
  out.ellipsis = [];
  for (const el of body.querySelectorAll("*")) {
    if (SKIP.has(el.tagName) || el.closest("svg")) continue;
    const cs = getComputedStyle(el);
    const cut = (cs.textOverflow === "ellipsis" && el.scrollWidth > el.clientWidth + 1)
      || (cs.webkitLineClamp && cs.webkitLineClamp !== "none" && el.scrollHeight > el.clientHeight + 1);
    if (cut && vis(el)) out.ellipsis.push({ sel: sel(el), y: Y(el), text: el.textContent.trim().replace(/\s+/g, " ").slice(0, 140) });
  }

  // 9: a reader's basics. An empty heading or link has no size: "shown" asks only whether CSS hides it.
  const shown = (el) => !el.checkVisibility || el.checkVisibility({ checkVisibilityCSS: true });
  const hs = [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")];
  out.h1 = hs.filter((h) => h.tagName === "H1" && vis(h)).map((h) => h.innerText.trim().replace(/\s+/g, " "));
  out.h1Hidden = hs.filter((h) => h.tagName === "H1" && !vis(h)).length;
  out.emptyHeadings = hs.filter((h) => shown(h) && !h.textContent.trim() && ![...h.querySelectorAll("img")].some((i) => (i.alt || "").trim()))
    .map((h) => ({ sel: sel(h), y: Y(h), level: h.tagName }));
  out.headings = hs.filter(vis).map((h) => ({ level: +h.tagName[1], text: h.innerText.trim().replace(/\s+/g, " ") }));
  out.imgsNoAlt = [...document.querySelectorAll("img")].filter((i) => !i.hasAttribute("alt"))
    .map((i) => ({ sel: sel(i), y: Y(i), src: (i.getAttribute("src") || "").slice(0, 120) }));
  out.svgNoName = [...document.querySelectorAll("svg[role='img']")].filter((s) =>
    !(s.getAttribute("aria-label") || s.getAttribute("aria-labelledby") || s.querySelector("title"))).map((s) => ({ sel: sel(s) }));
  const named = (a) => (a.textContent || "").trim() || a.getAttribute("aria-label") || a.getAttribute("title")
    || [...a.querySelectorAll("img")].some((i) => (i.alt || "").trim())
    || a.querySelector("svg title, [aria-label]");
  // a decorative twin of a named link (aria-hidden, out of the tab order) is hidden from a reader's tools on purpose
  out.emptyLinks = [...document.querySelectorAll("a[href]")].filter((a) => shown(a) && !named(a) && !a.closest("[aria-hidden='true']"))
    .map((a) => ({ sel: sel(a), y: Y(a), href: a.getAttribute("href") }));
  out.links = [...new Set([...document.querySelectorAll("a[href]")].map((a) => a.href))];

  // 6: an empty table cell where its column promises a value.
  out.emptyCells = [];
  for (const t of document.querySelectorAll("table")) {
    if (!vis(t)) continue;
    const head = [...(t.tHead ? t.tHead.rows[0]?.cells || [] : t.rows[0]?.cells || [])].map((c) => c.innerText.trim());
    const rows = t.tBodies.length ? [...t.tBodies].flatMap((b) => [...b.rows]) : [...t.rows].slice(1);
    for (const tr of rows) {
      [...tr.cells].forEach((c, i) => {
        if (!c.innerText.trim() && !c.querySelector("img,svg,input,button,select")) {
          out.emptyCells.push({ table: sel(t), y: Y(tr), column: head[i] || `column ${i + 1}`,
                                row: (tr.cells[0]?.innerText || "").trim().slice(0, 60) });
        }
      });
    }
  }
  // 6: a heading or a "N more" that states a count, against the list right after it.
  out.listCounts = [];
  const items = (l) => l.tagName === "TABLE" ? (l.tBodies.length ? [...l.tBodies].reduce((n, b) => n + b.rows.length, 0) : l.rows.length - 1)
    : l.children.length;
  for (const s of document.querySelectorAll("details > summary")) {
    const m = s.innerText.trim().match(/^(\d[\d,]*) more$/i);
    if (!m) continue;
    const lists = [...s.parentElement.children].filter((c) => c !== s);
    const l = lists.sort((a, b) => b.children.length - a.children.length)[0];
    if (l) out.listCounts.push({ sel: sel(s), y: Y(s), says: +m[1].replace(/,/g, ""), shows: items(l), what: s.innerText.trim() });
  }
  const NOUN = /\b(\d[\d,]*)\s+(molecules|labels|products|medicines|ingredients|comparisons|worlds|boards|groups|pages|items)\b/i;
  for (const h of document.querySelectorAll("h2,h3,caption")) {
    const m = h.innerText.trim().match(NOUN);
    if (!m || !vis(h)) continue;
    let n = h.nextElementSibling, list = null;
    while (n && !/^H[1-6]$/.test(n.tagName)) {
      if (/^(UL|OL|TABLE)$/.test(n.tagName)) { list = n; break; }
      const inner = n.querySelector(":scope > ul, :scope > ol, :scope > table");
      if (inner) { list = inner; break; }
      n = n.nextElementSibling;
    }
    if (list) out.listCounts.push({ sel: sel(h), y: Y(h), says: +m[1].replace(/,/g, ""), shows: items(list), what: h.innerText.trim().slice(0, 90) });
  }

  // 8: inputs, for the personal dose calculator check.
  out.inputs = [...document.querySelectorAll("input, select, textarea")].filter(vis).map((i) => {
    const lab = (i.labels && i.labels[0] ? i.labels[0].innerText : "") + " " + (i.getAttribute("aria-label") || "")
      + " " + (i.getAttribute("placeholder") || "") + " " + (i.getAttribute("name") || "");
    return { sel: sel(i), type: i.type || i.tagName.toLowerCase(), label: lab.trim().replace(/\s+/g, " ").slice(0, 120) };
  });
  out.mainText = (document.querySelector("main")?.innerText || "").trim().length;
  return out;
}
