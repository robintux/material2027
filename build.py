#!/usr/bin/env python3
"""Genera el sitio estático en _site/ a partir de decks/*.pdf."""
import datetime, html, json, re, shutil, subprocess, unicodedata
from pathlib import Path
from urllib.parse import quote
import markdown
import yaml

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
CFG = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))
URL = CFG["url"].rstrip("/")
E = lambda s: html.escape(str(s), quote=True)

def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "deck"

def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True,
                          errors="replace").stdout

def md(text):
    """Markdown a HTML (tablas, bloques de código, listas, enlaces)."""
    # Permite listas sin línea en blanco previa (fuera de bloques de código).
    item = re.compile(r"\s{0,3}([-*+]|1\.)\s")
    lines, code = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            code = not code
        elif (not code and item.match(line) and lines and lines[-1].strip()
              and not lines[-1][0].isspace() and not item.match(lines[-1])):
            lines.append("")
        lines.append(line)
    return markdown.markdown("\n".join(lines),
                             extensions=["extra", "sane_lists", "nl2br"])

def plain(fragment):
    """Texto sin formato, para metadatos y búsqueda."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())

def analytics():
    code = CFG.get("goatcounter")
    if not code:
        return ""
    return (f'<script data-goatcounter="https://{E(code)}.goatcounter.com/count" '
            'async src="https://gc.zgo.at/count.js"></script>')

def comments():
    g = CFG.get("giscus") or {}
    if not g.get("repo_id"):
        return ""
    return ('<script src="https://giscus.app/client.js" '
            f'data-repo="{E(g["repo"])}" data-repo-id="{E(g["repo_id"])}" '
            f'data-category="{E(g["category"])}" data-category-id="{E(g["category_id"])}" '
            'data-mapping="pathname" data-reactions-enabled="1" data-lang="es" '
            'data-theme="preferred_color_scheme" crossorigin="anonymous" async></script>')

def page(title, body, root, head="", cls=""):
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><link rel="stylesheet" href="{root}style.css">{head}</head>
<body class="{cls}">{body}<script src="{root}app.js"></script>{analytics()}</body></html>"""

def player(prefix, n, title, full=""):
    slides = json.dumps([f"{prefix}{i}.jpg" for i in range(1, n + 1)])
    link = f'<a href="{full}" target="_blank" rel="noopener">Ver completa</a>' if full else ""
    return f"""<div class="player" tabindex="0" data-slides='{slides}'>
<img alt="{E(title)}" src="{prefix}1.jpg">
<div class="bar"><button data-a="prev" aria-label="Anterior">&#9664;</button>
<input type="range" min="1" max="{n}" value="1" aria-label="Diapositiva">
<button data-a="next" aria-label="Siguiente">&#9654;</button>
<span class="count">1 / {n}</span>{link}
<button data-a="full" aria-label="Pantalla completa">&#9974;</button></div></div>"""

def render(pdf, folder):
    """Convierte cada página del PDF en folder/1.jpg, 2.jpg, ..."""
    run("pdftoppm", "-jpeg", "-jpegopt", "quality=85", "-scale-to", "1600",
        str(pdf), str(folder / "raw"))
    images = sorted(folder.glob("raw-*.jpg"), key=lambda p: int(p.stem.split("-")[1]))
    for i, img in enumerate(images, 1):
        img.rename(folder / f"{i}.jpg")
    return len(images)

def build_deck(pdf, used):
    meta_file = pdf.with_suffix(".yml")
    meta = (yaml.safe_load(meta_file.read_text(encoding="utf-8")) or {}) if meta_file.exists() else {}
    base = slug = slugify(pdf.stem)
    k = 2
    while slug in used:
        slug, k = f"{base}-{k}", k + 1
    used.add(slug)

    folder = OUT / "d" / slug
    folder.mkdir(parents=True)
    if pdf.is_dir():
        # Presentación sin PDF en el repositorio (creada con preparar.py)
        images = sorted(pdf.glob("*.jpg"), key=lambda p: int(p.stem))
        for img in images:
            shutil.copy(img, folder / img.name)
        n = len(images)
        txt = pdf / "texto.txt"
        text = txt.read_text(encoding="utf-8").split("\f")[:n] if txt.exists() else []
    else:
        n = render(pdf, folder)
        text = run("pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-").split("\f")[:n]

    desc_html = md(str(meta.get("description") or ""))
    deck = {
        "slug": slug, "n": n,
        "title": str(meta.get("title") or pdf.stem.replace("-", " ").replace("_", " ")),
        "description": plain(desc_html),
        "category": str(meta.get("category") or "General"),
        "tags": [str(t) for t in meta.get("tags") or []],
        "date": str(meta.get("date") or datetime.date.today()),
        "download": pdf.is_file() and bool(meta.get("download", True)),
        "text": " ".join(" ".join(text).split()),
    }
    if deck["download"]:
        shutil.copy(pdf, folder / f"{slug}.pdf")

    url = f"{URL}/d/{slug}/"
    embed = (f'<iframe src="{url}embed.html" title="{E(deck["title"])}" loading="lazy" '
             'style="width:100%;aspect-ratio:16/10;border:0" allowfullscreen></iframe>')
    (folder / "embed.html").write_text(
        page(deck["title"], player("", n, deck["title"], url), "../../", cls="embed"),
        encoding="utf-8")
    (folder / "oembed.json").write_text(json.dumps({
        "version": "1.0", "type": "rich", "title": deck["title"],
        "author_name": CFG["autor"], "html": embed, "width": 800, "height": 500,
    }, ensure_ascii=False), encoding="utf-8")

    head = f"""<meta name="description" content="{E(deck['description'])}">
<meta property="og:title" content="{E(deck['title'])}">
<meta property="og:description" content="{E(deck['description'])}">
<meta property="og:image" content="{url}1.jpg"><meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/json+oembed" href="{url}oembed.json">"""

    transcript = "".join(
        f'<li><a href="#{i}" data-go="{i}">Diapositiva {i}</a><p>{E(" ".join(t.split()))}</p></li>'
        for i, t in enumerate(text, 1))
    transcript_block = (f"<details><summary>Transcripción</summary><ol>{transcript}</ol></details>"
                        if meta.get("transcript", True) else "")
    download = f'<a class="btn" href="{slug}.pdf" download>Descargar PDF</a>' if deck["download"] else ""
    tags = "".join(f'<a class="tag" href="../../?q={quote(t)}">{E(t)}</a>' for t in deck["tags"])
    share = quote(url, safe="")
    body = f"""<header><a href="../../">{E(CFG['titulo'])}</a></header><main>
{player("", n, deck['title'])}
<h1>{E(deck['title'])}</h1>
<p class="muted">{E(CFG['autor'])} · {E(deck['date'])} · {E(deck['category'])}</p>
<div class="desc">{desc_html}</div><p>{tags}</p>
<p class="actions">{download}
<button class="btn" data-copy="{E(embed)}">Copiar código embed</button>
<button class="btn" data-copy="{url}">Copiar enlace</button>
<a class="btn" href="https://www.linkedin.com/sharing/share-offsite/?url={share}">LinkedIn</a>
<a class="btn" href="https://twitter.com/intent/tweet?url={share}">X</a></p>
{transcript_block}
{comments()}</main>"""
    (folder / "index.html").write_text(page(deck["title"], body, "../../", head), encoding="utf-8")
    return deck

def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    for f in (ROOT / "src").iterdir():
        shutil.copy(f, OUT / f.name)
    used = set()
    sources = [p for p in (ROOT / "decks").iterdir() if p.is_dir() or p.suffix == ".pdf"]
    decks = [build_deck(p, used) for p in sorted(sources)]
    # Más recientes primero; a igual fecha, por título.
    decks.sort(key=lambda d: slugify(d["title"]))
    decks.sort(key=lambda d: d["date"], reverse=True)
    (OUT / "decks.json").write_text(json.dumps(decks, ensure_ascii=False), encoding="utf-8")

    cats = "".join(f"<option>{E(c)}</option>" for c in sorted({d["category"] for d in decks}))
    cards = "".join(
        f'<a class="card" data-slug="{d["slug"]}" data-date="{E(d["date"])}" href="d/{d["slug"]}/">'
        f'<img loading="lazy" alt="" src="d/{d["slug"]}/1.jpg"><strong>{E(d["title"])}</strong>'
        f'<span class="muted">{E(d["date"])} · {E(d["category"])} · {d["n"]} diapositivas</span></a>'
        for d in decks)
    body = f"""<header><h1>{E(CFG['titulo'])}</h1><p>{E(CFG['autor'])}. {E(CFG['bio'])}</p></header>
<main><div class="filters"><input id="q" type="search" placeholder="Buscar en títulos y contenido">
<select id="cat"><option value="">Todas las categorías</option>{cats}</select>
<select id="orden" aria-label="Ordenar por fecha"><option value="desc">Más recientes primero</option>
<option value="asc">Más antiguas primero</option></select></div>
<div class="grid">{cards}</div></main>"""
    (OUT / "index.html").write_text(page(CFG["titulo"], body, ""), encoding="utf-8")
    print(f"{len(decks)} presentaciones generadas en {OUT}")

if __name__ == "__main__":
    main()
