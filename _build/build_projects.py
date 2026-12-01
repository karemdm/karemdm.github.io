"""Build the per-project detail pages (EN at /projects/<slug>/, PT at /pt/projects/<slug>/).

Content lives in _build/projects/<slug>.py (a PAGE dict with "en" and "pt" texts); diagrams and charts are
inline SVG so they follow the light/dark theme. Run from the repository root:

    python _build/build_projects.py
"""
import csv
import html
import importlib.util
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(__file__).resolve().parent / "projects"

UI = {
    "en": dict(projects="Projects", back="← All projects", code="View code on GitHub", how="How it works",
               results="Results", run="Run it", decisions="Design decisions", demo="Demo", next="Next project",
               copy="Copy", copied="Copied", theme=("Light theme", "Dark theme"), stack="Stack", lang_label="Color theme",
               home="Home", skip="Skip to content", crumbs="Breadcrumb", more="More projects", tabs="Operating system"),
    "pt": dict(projects="Projetos", back="← Todos os projetos", code="Ver código no GitHub", how="Como funciona",
               results="Resultados", run="Como rodar", decisions="Decisões de projeto", demo="Demonstração",
               next="Próximo projeto", copy="Copiar", copied="Copiado", theme=("Tema claro", "Tema escuro"), stack="Stack",
               lang_label="Tema de cores", home="Início", skip="Ir para o conteúdo", crumbs="Trilha de navegação",
               more="Mais projetos", tabs="Sistema operacional"),
}


def esc(s):
    return html.escape(s, quote=False)


def attr(s):
    """Escape a value for use inside a double-quoted HTML attribute."""
    return html.escape(s, quote=True)


def image_size(path):
    """(width, height) of a JPEG or PNG file, read from its header; None if unknown."""
    data = Path(path).read_bytes()
    if data.startswith(bytes.fromhex("89504e470d0a1a0a")):
        return struct.unpack(">II", data[16:24])
    if data.startswith(bytes.fromhex("ffd8")):
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None


# Approximate glyph advances (px) used to size the SVG boxes: IBM Plex Mono is 0.6 em wide, so 12 px text is 7.2 px per
# character; the 15 px semibold title face averages about 8.8 px.
MONO = 7.3
TITLE = 9.0


# ---------- inline SVG helpers ----------

def svg_pipeline(steps, caption):
    """steps: list of (title, detail lines). Horizontal boxes joined by arrows; the box width fits the longest text."""
    n = len(steps)
    need = max([len(t) * TITLE for t, _ in steps] + [len(l) * MONO for _, ls in steps for l in ls])
    bw, gap, h = max(176, int(need + 34)), 34, 150
    width = n * bw + (n - 1) * gap
    out = ['<svg class="diagram" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (width, h + 10, attr(caption))]
    out.append('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
               '<path d="M0,0 L10,5 L0,10 z" fill="var(--accent)"/></marker></defs>')
    for i, (title, lines) in enumerate(steps):
        x = i * (bw + gap)
        last = i == n - 1
        out.append('<rect x="%d" y="5" width="%d" height="%d" rx="4" fill="var(--surface)" stroke="%s" stroke-width="%s"/>'
                   % (x + 1, bw - 2, h - 10, "var(--accent)" if last else "var(--line)", "1.5" if last else "1"))
        out.append('<text x="%d" y="30" class="d-num">%02d</text>' % (x + 14, i + 1))
        out.append('<text x="%d" y="54" class="d-title">%s</text>' % (x + 14, esc(title)))
        for j, line in enumerate(lines):
            out.append('<text x="%d" y="%d" class="d-text">%s</text>' % (x + 14, 78 + j * 18, esc(line)))
        if not last:
            out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="var(--accent)" stroke-width="1.5" marker-end="url(#ah)"/>'
                       % (x + bw + 2, h // 2, x + bw + gap - 3, h // 2))
    out.append("</svg>")
    return "\n".join(out)


def svg_states(states, edges, caption):
    """states: list of (name, color var, note). edges: list of (from, to, label lines, kind), kind in fwd/back.

    ``fwd`` edges join neighbouring states with a straight arrow; ``back`` edges are dashed arcs above the row. Arcs are
    stacked by span (longest on top) and each one gets its own slot on the box, so no two arrows share a point.
    """
    n = len(states)
    names = [s[0] for s in states]
    idx = {name: i for i, name in enumerate(names)}
    bw = max(150, int(52 + 10.4 * max(len(s[0]) for s in states)))
    fwd = [e for e in edges if e[3] == "fwd"]
    back = [e for e in edges if e[3] != "fwd"]
    gap = max(92, int(MONO * max([len(l) for e in fwd for l in e[2]] or [0]) + 16))
    notes = max([len(s[2]) for s in states] or [0])
    gap = max(gap, int(MONO * notes + 12 - bw))
    pad = max(0, int(MONO * notes / 2 - bw / 2) + 4)  # a long note under the first or last box must not be clipped
    width = n * bw + (n - 1) * gap + 2 * pad
    spans = sorted({abs(idx[a] - idx[b]) for a, b, _, _ in back})
    levels = len(spans)
    y = 66 + 26 * max(levels - 1, 0)
    hgt = y + 108
    pos = {name: i * (bw + gap) for i, name in enumerate(names)}
    out = ['<svg class="diagram" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (width, hgt, attr(caption))]
    out.append('<defs><marker id="sh" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
               '<path d="M0,0 L10,5 L0,10 z" fill="var(--muted)"/></marker></defs>')
    out.append('<g transform="translate(%d 0)">' % pad)
    for name, color, note in states:
        x = pos[name]
        out.append('<rect x="%d" y="%d" width="%d" height="56" rx="28" fill="var(--surface)" stroke="%s" stroke-width="2"/>' % (x + 1, y, bw - 2, color))
        out.append('<circle cx="%d" cy="%d" r="6" fill="%s"/>' % (x + 24, y + 28, color))
        out.append('<text x="%d" y="%d" class="d-title">%s</text>' % (x + 38, y + 33, esc(name)))
        if note:
            out.append('<text x="%d" y="%d" class="d-text" text-anchor="middle">%s</text>' % (x + bw // 2, y + 80, esc(note)))
    for a, b, label, kind in fwd:
        x1, x2 = pos[a] + bw, pos[b]
        out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="var(--muted)" stroke-width="1.4" marker-end="url(#sh)"/>' % (x1 + 2, y + 28, x2 - 3, y + 28))
        out.append('<text x="%d" y="%d" class="d-edge" text-anchor="middle">%s</text>' % ((x1 + x2) // 2, y - 10, esc(label[0])))
        if len(label) > 1:
            out.append('<text x="%d" y="%d" class="d-edge" text-anchor="middle">%s</text>' % ((x1 + x2) // 2, y - 24, esc(label[1])))
    used = {}  # (state, side) -> arrows already attached on that side of the box

    def slot(name, side):
        k = used.get((name, side), 0)
        used[(name, side)] = k + 1
        return pos[name] + bw // 2 + side * (25 + 20 * k)

    for a, b, label, _ in sorted(back, key=lambda e: -abs(idx[e[0]] - idx[e[1]])):
        direction = 1 if idx[b] > idx[a] else -1
        x1, x2 = slot(a, direction), slot(b, -direction)
        top = y - 48 - 26 * spans.index(abs(idx[a] - idx[b]))
        out.append('<path d="M%d %d V%d H%d V%d" fill="none" stroke="var(--muted)" stroke-dasharray="4 4" stroke-width="1.2" marker-end="url(#sh)"/>'
                   % (x1, y - 2, top, x2, y - 3))
        out.append('<text x="%d" y="%d" class="d-edge" text-anchor="middle">%s</text>' % ((x1 + x2) // 2, top - 6, esc(label[0])))
    out.append("</g></svg>")
    return "\n".join(out)


def svg_bars(items, caption, unit="", decimal="."):
    """Horizontal bar chart. items: list of (label, value) or (label, value, color css var)."""
    W, L, R, bh, gap = 900, 220, 70, 30, 14
    vmax = max(v for _, v, *_ in items) or 1
    H = len(items) * (bh + gap) + 10
    out = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, attr(caption))]
    for i, (label, v, *rest) in enumerate(items):
        y = 5 + i * (bh + gap)
        w = (W - L - R) * v / vmax
        color = rest[0] if rest else "var(--accent)"
        out.append('<text x="%d" y="%d" class="c-label" text-anchor="end">%s</text>' % (L - 12, y + bh / 2 + 5, esc(label)))
        out.append('<rect x="%d" y="%d" width="%.1f" height="%d" rx="3" fill="%s"/>' % (L, y, max(w, 2), bh, color))
        out.append('<text x="%.1f" y="%d" class="c-label">%s%s</text>' % (L + w + 8, y + bh / 2 + 5, (str(v) if isinstance(v, int) else "%.3f" % v).replace(".", decimal), unit))
    out.append("</svg>")
    return "\n".join(out)


def svg_trace(csv_path, cfg, caption, legend):
    """Torso angle (top) and hip velocity (bottom) of track 1 with state bands and thresholds."""
    rows = [r for r in csv.DictReader(open(csv_path, encoding="utf-8")) if r["track_id"] == "1"]
    t = [float(r["time"]) for r in rows]
    T = max(t)
    W, H1, H2, L, R, TOP, GAP = 900, 170, 110, 46, 12, 14, 34
    x = lambda v: L + (W - L - R) * v / T
    colors = {"UPRIGHT": "var(--ok)", "FALLING": "var(--warn)", "FALLEN": "var(--accent)", "ALERT": "var(--accent)"}
    out = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, TOP + H1 + GAP + H2 + 30, attr(caption))]
    # state bands
    start = 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or rows[i]["state"] != rows[start]["state"]:
            st = rows[start]["state"]
            x0, x1 = x(t[start]), x(t[i] if i < len(rows) else T)
            op = ".22" if st == "ALERT" else ".12"
            for (y0, hh) in ((TOP, H1), (TOP + H1 + GAP, H2)):
                out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" opacity="%s"/>' % (x0, y0, max(x1 - x0, 1), hh, colors[st], op))
            out.append('<text x="%.1f" y="%d" class="c-band">%s</text>' % (x0 + 4, TOP + 13, st))
            start = i

    def panel(y0, hh, key, vmax, thresholds, label, scale=1.0, vmin=0.0):
        out.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="var(--line)"/>' % (L, y0, W - L - R, hh))
        yv = lambda v: y0 + hh - hh * (max(min(v, vmax), vmin) - vmin) / (vmax - vmin)
        if vmin < 0:
            out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--line)"/>' % (L, W - R, yv(0), yv(0)))
        for k in range(0, 5):
            v = vmin + (vmax - vmin) * k / 4
            out.append('<text x="%d" y="%.1f" class="c-axis" text-anchor="end">%g</text>' % (L - 6, yv(v) + 4, round(v, 2)))
        for v, name in thresholds:
            out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--muted)" stroke-dasharray="5 4"/>' % (L, W - R, yv(v), yv(v)))
            out.append('<text x="%d" y="%.1f" class="c-axis" text-anchor="end">%s</text>' % (W - R - 4, yv(v) - 5, esc(name)))
        pts = []
        for r, tv in zip(rows, t):
            if r[key] in ("", None):
                if pts:
                    out.append('<polyline points="%s" fill="none" stroke="var(--text)" stroke-width="1.8"/>' % " ".join(pts))
                    pts = []
                continue
            pts.append("%.1f,%.1f" % (x(tv), yv(float(r[key]) * scale)))
        if pts:
            out.append('<polyline points="%s" fill="none" stroke="var(--text)" stroke-width="1.8"/>' % " ".join(pts))
        out.append('<text x="%d" y="%d" class="c-label">%s</text>' % (L + 6, y0 + hh - 8, esc(label)))

    panel(TOP, H1, "torso_angle", 100, cfg["angle_lines"], legend["angle"])
    panel(TOP + H1 + GAP, H2, "velocity", cfg["vmax"], cfg["vel_lines"], legend["velocity"], vmin=cfg.get("vmin", 0.0))
    y = TOP + H1 + GAP + H2
    for k in range(0, int(T) + 1):
        out.append('<text x="%.1f" y="%d" class="c-axis" text-anchor="middle">%d s</text>' % (x(k), y + 18, k))
    out.append("</svg>")
    return "\n".join(out)


# ---------- page ----------

def page(slug, P, lang, nxt):
    u = UI[lang]
    d = P[lang]
    depth = "../../" if lang == "en" else "../../../"
    home = depth if lang == "en" else depth + "pt/"
    other = ("../../pt/projects/%s/" % slug) if lang == "en" else ("../../../projects/%s/" % slug)
    media = depth + "assets/projects/%s/" % slug
    canon = "https://karemdm.github.io/%sprojects/%s/" % ("" if lang == "en" else "pt/", slug)
    blocks = []

    stats = "".join('<div><dt>%s</dt><dd>%s</dd></div>' % (k, v) for v, k in d["stats"])
    chips = "".join("<li>%s</li>" % c for c in P["stack"])
    links = '<a class="button button-primary" href="%s" rel="noopener">%s</a><a class="button" href="%s#projects">%s</a>' % (P["repo"], u["code"], home, u["back"])
    for extra in d.get("extra_links", []):
        links += '<a class="button" href="%s" rel="noopener">%s</a>' % extra

    def video_size(poster):
        size = image_size(ROOT / "assets" / "projects" / slug / poster)
        return ' width="%d" height="%d"' % size if size else ""

    video = ('<figure class="demo"><div class="demo-frame"><video src="%s%s" poster="%s%s"%s controls muted loop playsinline preload="metadata" '
             'aria-label="%s"></video></div><figcaption>%s</figcaption></figure>'
             % (media, P["video"], media, P["poster"], video_size(P["poster"]), attr(d["video_alt"]), d["video_caption"]))

    sections = []
    n = 0
    fig_n = 0

    def fig(inner, caption):
        nonlocal fig_n
        fig_n += 1
        return '<figure class="fig">%s<figcaption>Fig. %02d · %s</figcaption></figure>\n' % (inner, fig_n, caption)

    def scroll(svg, caption):
        return '<div class="scroll-x" tabindex="0" role="region" aria-label="%s">%s</div>' % (attr(caption), svg)

    def section(label, title, body):
        nonlocal n
        n += 1
        sections.append('<section class="section" id="s%d"><div class="section-label">%s</div><div>\n<h2><span class="sec-n">%02d</span>%s</h2>\n%s\n</div></section>'
                        % (n, label, n, title, body))

    # how it works
    body = "<p>%s</p>\n" % d["how_intro"]
    body += fig('<div class="scroll-x" tabindex="0" role="region" aria-label="%s">%s</div>' % (
        attr(d["pipeline_caption"]), svg_pipeline(d["pipeline"], d["pipeline_caption"])), d["pipeline_caption"])
    if "states" in d:
        body += "<p>%s</p>\n" % d["states_intro"]
        body += fig('<div class="scroll-x" tabindex="0" role="region" aria-label="%s">%s</div>' % (
            attr(d["states_caption"]), svg_states(d["states"], d["edges"], d["states_caption"])), d["states_caption"])
    if "features" in d:
        body += '<dl class="defs">%s</dl>\n' % "".join("<div><dt>%s</dt><dd>%s</dd></div>" % f for f in d["features"])
    section(u["how"], d["how_title"], body)

    # evidence: trace chart or bar chart + frames
    body = ""
    if "bars" in d:
        body += "<p>%s</p>\n" % d["bars"]["intro"]
        body += fig(scroll(svg_bars(d["bars"]["items"], d["bars"]["caption"], decimal=d["bars"].get("decimal", ".")), d["bars"]["caption"]), d["bars"]["caption"])
    if "trace" in P:
        body += "<p>%s</p>\n" % d["trace_intro"]
        body += fig(scroll(svg_trace(ROOT / P["trace"]["csv"], P["trace"], d["trace_caption"], d["trace_legend"]), d["trace_caption"]), d["trace_caption"])
    if "frames" in P:
        figs = "".join('<figure><img src="%s%s" alt="%s" loading="lazy" decoding="async"%s><figcaption>%s</figcaption></figure>'
                       % (media, f, attr(c), video_size(f), c) for f, c in zip(P["frames"], d["frames"]))
        body += '<div class="frames">%s</div>\n' % figs
    if "results_table" in d:
        head, rows = d["results_table"]
        body += '<div class="scroll-x"><table class="data-table"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>\n' % (
            "".join("<th>%s</th>" % h for h in head),
            "".join("<tr>%s</tr>" % "".join('<td data-label="%s">%s</td>' % (attr(h), c) for h, c in zip(head, r)) for r in rows))
    if "results_note" in d:
        body += '<p class="note">%s</p>\n' % d["results_note"]
    for extra, text in zip(P.get("more_demos", []), d.get("more_demos", [])):
        body += '<h3 class="sub">%s</h3>\n<p>%s</p>\n' % (text["title"], text["intro"])
        body += ('<figure class="demo"><div class="demo-frame"><video src="%s%s" poster="%s%s"%s controls muted loop playsinline preload="none" '
                 'aria-label="%s"></video></div><figcaption>%s</figcaption></figure>\n'
                 % (media, extra["video"], media, extra["poster"], video_size(extra["poster"]), attr(text["alt"]), text["caption"]))
        if "table" in text:
            head, rows = text["table"]
            body += '<div class="scroll-x"><table class="data-table"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>\n' % (
                "".join("<th>%s</th>" % h for h in head),
                "".join("<tr>%s</tr>" % "".join('<td data-label="%s">%s</td>' % (attr(h), c) for h, c in zip(head, r)) for r in rows))
        if "note" in text:
            body += '<p class="note">%s</p>\n' % text["note"]
    section(u["results"], d["results_title"], body)

    # run
    def terminal(title, cmd, tabs=None):
        """One command block; ``tabs`` maps an OS label to its own command and adds a tab switcher."""
        if not tabs:
            return ('<div class="terminal"><div class="terminal-bar"><span>%s</span><button type="button" class="copy" data-copy>%s</button></div>'
                    '<pre><code>%s</code></pre></div>' % (esc(title), u["copy"], esc(cmd)))
        btns = "".join('<button type="button" role="tab" id="tab-%d" aria-controls="pane-%d" aria-selected="%s" data-tab="%d">%s</button>'
                       % (i, i, "true" if i == 0 else "false", i, esc(k)) for i, k in enumerate(tabs))
        panes = "".join('<pre role="tabpanel" id="pane-%d" aria-labelledby="tab-%d" data-pane="%d"%s><code>%s</code></pre>'
                        % (i, i, i, "" if i == 0 else " hidden", esc(v)) for i, v in enumerate(tabs.values()))
        return ('<div class="terminal" data-tabs><div class="terminal-bar"><span>%s</span><span class="os-tabs" role="tablist" aria-label="%s">%s</span>'
                '<button type="button" class="copy" data-copy>%s</button></div>%s</div>' % (esc(title), attr(u["tabs"]), btns, u["copy"], panes))

    cmds = "".join(terminal(*item) if len(item) == 3 else terminal(item[0], item[1]) for item in d["run"])
    section(u["run"], d["run_title"], cmds)

    # decisions
    dec = "".join('<article class="card"><h3>%s</h3><p>%s</p></article>' % x for x in d["decisions"])
    section(u["decisions"], d["decisions_title"], '<div class="grid">%s</div>' % dec)

    if nxt:
        nav_next = '<a href="../%s/">%s: %s →</a>' % (nxt[0], u["next"], esc(nxt[1]))
    else:
        nav_next = ""
    return f"""<!doctype html>
<html lang="{'en' if lang == 'en' else 'pt-BR'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f5f3ec">
<title>{esc(P['title'])} | Karem Marcomini</title>
<meta name="description" content="{attr(d['summary'])}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="article">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'pt_BR'}">
<meta property="og:title" content="{attr(P['title'])} | Karem Marcomini">
<meta property="og:description" content="{attr(d['summary'])}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="https://karemdm.github.io/assets/projects/{slug}/{P['poster']}">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" hreflang="en" href="https://karemdm.github.io/projects/{slug}/">
<link rel="alternate" hreflang="pt-BR" href="https://karemdm.github.io/pt/projects/{slug}/">
<link rel="icon" href="https://avatars.githubusercontent.com/u/72208245?v=4">
<link rel="preload" href="{depth}assets/fonts/ibm-plex-sans-var-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{depth}assets/fonts/ibm-plex-mono-400-latin.woff2" as="font" type="font/woff2" crossorigin>
<script>
(function(){{var c='light';try{{c=localStorage.getItem('kdm.theme')==='dark'?'dark':'light'}}catch(e){{}}
document.documentElement.dataset.theme=c;}})();
</script>
<link rel="stylesheet" href="{depth}assets/site.css">
<link rel="stylesheet" href="{depth}assets/project.css">
</head>
<body>
<a class="skip-link" href="#main">{u['skip']}</a>
<header class="site-header">
  <div class="container">
    <a class="brand" href="{home}">Karem Marcomini</a>
    <nav class="primary" aria-label="Primary">
      <a href="{home}#projects">{u['projects']}</a>
      <a href="{P['repo']}" rel="noopener">GitHub</a>
    </nav>
    <div class="lang-switch">{'<a href="./" aria-current="page" lang="en">EN</a><a href="%s" lang="pt-BR" hreflang="pt-BR">PT</a>' % other if lang == 'en' else '<a href="%s" lang="en" hreflang="en">EN</a><a href="./" aria-current="page" lang="pt-BR">PT</a>' % other}</div>
    <div class="theme-switch" role="group" aria-label="{u['lang_label']}">
      <button type="button" data-choice="light" aria-label="{u['theme'][0]}" title="{u['theme'][0]}"><svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>
      <button type="button" data-choice="dark" aria-label="{u['theme'][1]}" title="{u['theme'][1]}"><svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg></button>
    </div>
  </div>
</header>
<main id="main" class="container project">
  <nav class="crumbs" aria-label="{u['crumbs']}"><a href="{home}">{u['home']}</a> / <a href="{home}#projects">{u['projects']}</a> / <span aria-current="page">{esc(P['title'])}</span></nav>
  <div class="p-hero">
    <p class="meta">{''.join('<span>%s</span>' % m for m in d['meta'])}</p>
    <h1>{esc(P['title'])}</h1>
    <p class="lede">{d['lede']}</p>
    <div class="btns">{links}</div>
  </div>
  {video}
  <dl class="stats">{stats}</dl>
  <ul class="chips p-stack" aria-label="{u['stack']}">{chips}</ul>
  {''.join(sections)}
  <nav class="next-project" aria-label="{u['more']}"><a href="{home}#projects">{u['back']}</a>{nav_next}</nav>
</main>
<footer>
  <div class="container">
    <span>&copy; Karem Daiane Marcomini</span>
  </div>
</footer>
<script>
(function(){{
  var root=document.documentElement,btns=document.querySelectorAll('.theme-switch button');
  function apply(c){{root.dataset.theme=c;btns.forEach(function(b){{b.setAttribute('aria-pressed',String(b.dataset.choice===c))}})}}
  btns.forEach(function(b){{b.addEventListener('click',function(){{try{{localStorage.setItem('kdm.theme',b.dataset.choice)}}catch(e){{}}apply(b.dataset.choice);
    btns.forEach(function(x){{if(x!==b)x.focus()}})}})}});  /* the pressed button is hidden by CSS: keep keyboard focus on the visible one */
  apply(root.dataset.theme||'light');
  document.querySelectorAll('[data-copy]').forEach(function(b){{b.addEventListener('click',function(){{
    var code=b.closest('.terminal').querySelector('pre:not([hidden]) code').innerText;
    (navigator.clipboard?navigator.clipboard.writeText(code):Promise.reject()).then(function(){{var t=b.textContent;b.textContent='{u['copied']}';setTimeout(function(){{b.textContent=t}},1400)}}).catch(function(){{}});
  }})}});
  document.querySelectorAll('[data-tabs]').forEach(function(box){{
    var tabs=[].slice.call(box.querySelectorAll('[data-tab]'));
    function select(t,focus){{
      tabs.forEach(function(x){{x.setAttribute('aria-selected',String(x===t));x.tabIndex=x===t?0:-1}});
      box.querySelectorAll('[data-pane]').forEach(function(p){{p.hidden=p.dataset.pane!==t.dataset.tab}});
      if(focus)t.focus();
    }}
    tabs.forEach(function(t,i){{
      t.tabIndex=i===0?0:-1;
      t.addEventListener('click',function(){{select(t)}});
      t.addEventListener('keydown',function(e){{
        var j={{ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:tabs.length-1}}[e.key];
        if(j===undefined)return;
        e.preventDefault();select(tabs[(j+tabs.length)%tabs.length],true);
      }});
    }});
  }});
  var still=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  var pt=document.documentElement.lang.indexOf('pt')===0?['Pausar vídeo','Reproduzir vídeo','Pausar','Reproduzir']:['Pause video','Play video','Pause','Play'];
  document.querySelectorAll('video').forEach(function(v){{
    v.removeAttribute('autoplay');
    if(!still)v.controls=false;  /* reduced motion keeps the native controls and never autoplays */
    var b=document.createElement('button');b.type='button';b.className='vid-toggle';
    function sync(){{var p=v.paused;b.textContent=p?pt[3]:pt[2];b.setAttribute('aria-label',p?pt[1]:pt[0])}}
    b.addEventListener('click',function(){{if(v.paused){{v.dataset.manual='';v.play().catch(function(){{}})}}else{{v.dataset.manual='paused';v.pause()}}}});
    v.addEventListener('play',sync);v.addEventListener('pause',sync);sync();
    v.parentNode.appendChild(b);
  }});
  var io='IntersectionObserver' in window?new IntersectionObserver(function(es){{es.forEach(function(e){{
    var v=e.target;
    if(v.tagName==='VIDEO'){{if(!still){{if(e.isIntersecting){{if(v.dataset.manual!=='paused')v.play().catch(function(){{}})}}else v.pause()}}}}
    else if(e.isIntersecting){{v.classList.add('is-seen');io.unobserve(v)}}
  }})}},{{threshold:.2}}):null;
  document.querySelectorAll('video,.fig,.frames figure,.stats div').forEach(function(el){{if(io){{if(el.tagName!=='VIDEO')el.classList.add('reveal');io.observe(el)}}}});
}})();
</script>
</body>
</html>
"""


def main():
    order = [p.stem for p in sorted(SRC.glob("*.py"))]
    pages = {}
    for slug in order:
        spec = importlib.util.spec_from_file_location(slug, SRC / (slug + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        pages[mod.PAGE["slug"]] = mod.PAGE
    slugs = list(pages)
    for i, slug in enumerate(slugs):
        P = pages[slug]
        nxt = pages[slugs[(i + 1) % len(slugs)]] if len(slugs) > 1 else None
        for lang in ("en", "pt"):
            out = ROOT / ("projects" if lang == "en" else "pt/projects") / slug / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(slug, P, lang, (nxt["slug"], nxt["title"]) if nxt else None), encoding="utf-8", newline="\n")
            print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    sys.exit(main())
