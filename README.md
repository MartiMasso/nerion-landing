# Nerion landing page

One static page: the module, how it comes aboard, what is inside, the film, four vessels, and how to reach Nerion.
No framework and no build step on the server: Vercel serves the `public/` folder as it is.

```
public/            what is deployed: index.html, styles.css, main.js, assets/ (pictures, film, fonts)
content/site.json  the words, the navigation and the contact details
content/numbers.json   every figure the text quotes (comes from the design study; do not edit by hand)
tools/build.py     content/ -> public/index.html
tools/sync.py      copies and web-sizes pictures, logos, film and figures from the study repository
vercel.json        output folder, clean URLs, cache and security headers
```

## Before the first deployment

Two things in `content/site.json` are empty and should be filled in:

- `contact.email` and/or `contact.booking_url` (a scheduling link). Until one is set the contact section has no
  button, and `tools/build.py` says so.
- `url`, the address of the site (for example `https://www.example.com`). It makes the picture shown when the link
  is shared an absolute address, and adds the canonical link.

Then write the page again:

```bash
python3 tools/build.py
```

## See it locally

```bash
python3 -m http.server 4173 --directory public
# http://localhost:4173
```

## Deploy on Vercel

1. Push this repository to GitHub.
2. In Vercel: Add New, Project, import the repository. Leave every build setting as it is (`vercel.json` selects
   the preset "Other" and the output folder `public`). Deploy.

Or from this folder with the command line: `npx vercel` for a preview, `npx vercel --prod` for production.

Every push to the main branch then publishes the new `public/`. Remember that `public/index.html` is a generated
file: commit it after running `tools/build.py`.

## Change the text

Edit `content/site.json` and run `python3 tools/build.py`. Text may quote any figure of `content/numbers.json` as
`{name}` (the build prints the list); `" -> "` in a figure is drawn as an arrow. The structure of the page is in
`tools/build.py`, the look in `public/styles.css`.

## Bring new pictures, film or figures from the study

The renders, the film and the figures come from the design study repository (`gas-turbines`). After they change
there:

```bash
python tools/sync.py --study /path/to/gas-turbines     # needs Pillow and ffmpeg
python3 tools/build.py
```

`tools/sync.py` lists at its top which file of the study each picture comes from.

## Type

The page asks for Avenir Next, which Apple devices have, and falls back to Figtree, served from
`public/assets/fonts/` (SIL Open Font License, `OFL.txt` beside it).
