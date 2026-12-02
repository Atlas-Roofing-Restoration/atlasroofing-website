# Atlas Roofing & Restoration website

Source for https://atlasroofingrestoration.com, hosted on Netlify.

## How the site is built

Netlify runs `python3 build/generate.py` on every deploy and publishes the `_site/` folder it creates (see `netlify.toml`). The script uses only the Python standard library.

1. It copies every hand-made file in the repo into `_site/`: homepage, core pages, city hub pages (`oh/{city}/index.html`), images, `_redirects`, `sitemap.xml`, `robots.txt` and so on.
2. It generates every city topic page, `oh/{city}/{topic}/index.html`, from shared data and a template (37 cities x 51 topics = 1,887 pages).

Topic pages are not stored in the repo. Never edit them by hand; they are rebuilt on every deploy.

## Where to change things

- `build/data/cities.json`: the priority cities and their local details.
- `build/data/topics.json`: the topics, with titles, copy, FAQs and related links.
- `build/templates/topic_layout.html`: shared head, nav, footer and mobile bar for topic pages.
- `build/generate.py`: page structure and the Local Context wording.
- Everything else (homepage, core pages, city hubs, landing pages in `lp/`, images): edit the files directly.

See `build/README.md` for more detail.

## Workflow

Make changes on a branch and open a pull request. Netlify builds a deploy preview from the pull request. Check the preview, then merge to `main` to go live.

To build locally: `python3 build/generate.py`, then open files in `_site/`.
