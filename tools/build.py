"""Write the page: content/site.json (text, contact) + content/numbers.json (figures) -> public/index.html.

    python3 tools/build.py

Standard library only. Text in site.json may quote any figure of numbers.json as {name}; the list is printed.
Edit the words and the contact details in content/site.json, the look in public/styles.css, the structure here.
"""
from __future__ import annotations

import datetime
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
ARROW = ('<svg class="arrow" viewBox="0 0 28 14" aria-hidden="true"><path d="M1 7h23M18.5 1.5 25 7l-6.5 5.5" fill="none" '
         'stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
UP = dict(core=19.0, generator=-17.0, converter=16.0)     # call-outs of the cutaway: label above (+) or below (-) its point, % of height


def main():
    S = json.loads((ROOT / "content/site.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "content/numbers.json").read_text(encoding="utf-8"))
    N, pins = data["numbers"], data.get("pins", {})
    print("numbers:", ", ".join(f"{k}={v}" for k, v in sorted(N.items())))

    def t(s: str) -> str:
        """Text with its figures, escaped; a narrow no-break space before units and ' -> ' as a drawn arrow."""
        try:
            s = s.format(**N)
        except KeyError as e:
            sys.exit(f"build: the text quotes {e}, which content/numbers.json does not hold.")
        s = html.escape(s, quote=False)
        s = re.sub(r"(\d) (MW|t|%|m|rpm|°C)\b", "\\1\u00a0\\2", s).replace(" %", "\u00a0%")
        return s.replace(" -&gt; ", f" {ARROW} ")

    def img(name, widths, alt, sizes, cls="", lazy=True, ratio=(16, 9)):
        big = max(widths)
        srcset = ", ".join(f"/assets/img/{name}-{w}.webp {w}w" for w in sorted(widths))
        extra = 'loading="lazy" decoding="async"' if lazy else 'fetchpriority="high" decoding="async"'
        return (f'<img{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} src="/assets/img/{name}-{big}.webp" srcset="{srcset}" '
                f'sizes="{sizes}" width="{big}" height="{round(big * ratio[1] / ratio[0])}" alt="{html.escape(alt)}" {extra}>')

    C = S["contact"]
    company, legal = html.escape(S["company"]), html.escape(S.get("legal_name") or S["company"])
    url = (S.get("url") or "").rstrip("/")
    desc = html.escape(S["description"].format(**N))
    title = f"{company}: {html.escape(S['tagline'])}"

    # ---- contact: only what is set is shown
    actions = []
    if C.get("booking_url"):
        actions.append(f'<a class="btn" href="{html.escape(C["booking_url"])}" target="_blank" rel="noopener">{html.escape(C.get("booking_label") or "Book a call")}</a>')
    if C.get("email"):
        cls = "btn ghost" if actions else "btn"
        actions.append(f'<a class="{cls}" href="mailto:{html.escape(C["email"])}">{html.escape(C["email"])}</a>')
    if not actions:
        print("build: WARNING: no contact is set (contact.email or contact.booking_url in content/site.json): "
              "the contact section has no button.")
    cta = html.escape(C.get("cta_label") or "Talk to us")

    nav = "".join(f'<a href="{h}">{html.escape(label)}</a>' for h, label in S["nav"])
    H, HOW, M, F, A, W, X, K = (S[k] for k in ("hero", "how", "module", "film", "applications", "why", "next", "contact_section"))

    figures = "".join(f"<div><dt>{t(a)}</dt><dd>{t(b)}</dd></div>" for a, b in H["figures"])
    steps = "".join(f"<li><h3>{t(a)}</h3><p>{t(b)}</p></li>" for a, b in HOW["steps"])
    specs = "".join(f'<tr><th scope="row">{t(a)}</th><td>{t(b)}</td></tr>' for a, b in M["specs"])
    callouts = ""
    for key, label in M["labels"].items():
        if key not in pins:
            continue
        x, y = pins[key]
        up = UP.get(key, 16.0)
        callouts += (f'<span class="stem" style="left:{x}%;top:{min(y, y - up):.2f}%;height:{abs(up):.2f}%"></span>'
                     f'<span class="pin" style="left:{x}%;top:{y}%"></span>'
                     f'<span class="tag{" below" if up < 0 else ""}" style="left:{x}%;top:{y - up:.2f}%">{html.escape(label)}</span>')
    cards = "".join(
        f'<article class="card" data-reveal><div class="shot">{img(c["image"], (800, 1600), c["alt"], "(min-width: 900px) 46vw, 92vw")}</div>'
        f'<h3>{t(c["title"])}</h3><p class="figure">{t(c["figure"])}</p><ul>' + "".join(f"<li>{t(p)}</li>" for p in c["points"])
        + "</ul></article>" for c in A["cards"])
    why = "".join(f"<div data-reveal><h3>{t(a)}</h3><p>{t(b)}</p></div>" for a, b in W["items"])
    nxt = "".join(f"<div data-reveal><h3>{t(a)}</h3><p>{t(b)}</p></div>" for a, b in X["items"])

    head_url = ""
    if url:
        org = json.dumps({"@context": "https://schema.org", "@type": "Organization", "name": S.get("legal_name") or S["company"],
                          "url": url, "logo": f"{url}/icon-512.png", "slogan": S["tagline"]})
        head_url = (f'<link rel="canonical" href="{url}/">\n<meta property="og:url" content="{url}/">\n'
                    f'<script type="application/ld+json">{org}</script>')
    else:
        print("build: note: `url` is empty in content/site.json: the sharing picture is linked by a relative path. "
              "Set it to the site's address once it has one.")
    og = f"{url}/assets/img/og.jpg"
    year = datetime.date.today().year

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#0b1014">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{head_url}
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/figtree-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/styles.css">
<script>document.documentElement.classList.add('js')</script>
<script src="/main.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>

<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="#top" aria-label="{company}, to the top of the page"><img src="/assets/img/logo-white.png" width="900" height="119" alt="{company}"></a>
    <button class="menu" type="button" aria-expanded="false" aria-controls="nav" aria-label="Menu"><span></span><span></span></button>
    <nav id="nav" aria-label="Sections">{nav}<a class="btn small" href="#contact">{cta}</a></nav>
  </div>
</header>

<main id="main">
<section class="hero" id="top">
  <div class="hero-media">{img("hero", (1280, 2560), "A Nerion power module: a navy 40-foot enclosure with the Nerion name and the rating 6.5 MW on its side.", "100vw", lazy=False)}</div>
  <div class="wrap hero-text">
    <h1>{t(H["headline"])}</h1>
    <p class="lead">{t(H["lead"])}</p>
    <div class="actions"><a class="btn" href="#contact">{cta}</a><a class="btn ghost" href="#film">{t(H["film_label"])}</a></div>
    <dl class="figures">{figures}</dl>
  </div>
</section>

<section class="band light" id="how">
  <div class="wrap split">
    <div class="shot" data-reveal>{img("lift", (960, 1920), HOW["image_alt"], "(min-width: 900px) 54vw, 92vw")}</div>
    <div data-reveal>
      <h2>{t(HOW["title"])}</h2>
      <ol class="steps">{steps}</ol>
    </div>
  </div>
</section>

<section class="band mist" id="module">
  <div class="wrap">
    <h2 data-reveal>{t(M["title"])}</h2>
    <div class="inside">
      <div data-reveal>
        <div class="shot cutaway">{img("inside", (960, 1920), M["image_alt"], "(min-width: 900px) 58vw, 92vw")}{callouts}</div>
        <p class="note">{t(M["text"])}</p>
      </div>
      <table class="specs" data-reveal><tbody>{specs}</tbody></table>
    </div>
  </div>
</section>

<section class="band navy" id="film">
  <div class="wrap">
    <div class="head" data-reveal><h2>{t(F["title"])}</h2><p>{t(F["text"])}</p></div>
    <div class="shot player" data-reveal>
      <video controls playsinline preload="none" poster="/assets/img/film-poster.webp" width="1920" height="1080" aria-label="{html.escape(F["label"])}">
        <source src="/assets/video/film.mp4" type="video/mp4">
      </video>
    </div>
  </div>
</section>

<section class="band light" id="applications">
  <div class="wrap">
    <h2 data-reveal>{t(A["title"])}</h2>
    <div class="cards">{cards}</div>
  </div>
</section>

<section class="band mist" id="why">
  <div class="wrap">
    <h2 data-reveal>{t(W["title"])}</h2>
    <div class="reasons">{why}</div>
  </div>
</section>

<section class="band navy" id="next">
  <div class="wrap">
    <h2 data-reveal>{t(X["title"])}</h2>
    <div class="reasons two">{nxt}</div>
  </div>
</section>

<section class="closing" id="contact">
  <div class="closing-media">{img("fleet", (960, 1920), "", "100vw")}</div>
  <div class="wrap" data-reveal>
    <h2>{t(K["title"])}</h2>
    <p>{t(K["text"])}</p>
    <div class="actions">{"".join(actions)}</div>
  </div>
</section>
</main>

<footer class="site-footer">
  <div class="wrap">
    <a class="brand" href="#top" aria-label="{company}, to the top of the page"><img src="/assets/img/logo-white.png" width="900" height="119" alt="{company}" loading="lazy"></a>
    <nav aria-label="Sections, again">{nav}<a href="#contact">{cta}</a></nav>
    <p>© {year} {legal}. {html.escape(S["tagline"])}.</p>
  </div>
</footer>
</body>
</html>
"""
    (PUBLIC / "index.html").write_text(page, encoding="utf-8")
    print(f"public/index.html  {len(page.encode()) / 1024:.1f} kB")


if __name__ == "__main__":
    main()
