# Site build

Netlify runs `python3 build/generate.py` on every deploy and publishes `_site/`.

What it does:
1. Copies every hand-made page and asset from the repo (homepage, core pages,
   city hub pages at `oh/{city}/index.html`, images, `_redirects`, sitemap).
2. Generates every city topic page `oh/{city}/{topic}/index.html`
   (37 cities x 51 topics = 1,887 pages).

Where to change things:
- `data/cities.json` — the 37 priority cities and their local details
  (housing era, streets, styles, local roofing concerns).
- `data/topics.json` — the 51 topics: page title, meta description, hero text,
  checklist, FAQs, related services. Use `{name}`, `{full_name}`, `{slug}` for
  the city.
- `templates/topic_layout.html` — shared head, CSS, nav, footer, mobile bar.
- `generate.py` — page structure and the Local Context wording.

Never edit generated topic pages directly; they are rebuilt on every deploy.

Built Nov 2026 by reverse-engineering the live pages. Verified: output matched
all 1,887 live topic pages and every other site file byte-for-byte.

Workflow: each change goes on a branch, Netlify builds a deploy preview from the
pull request, and the branch is merged to `main` only after the preview is checked.
