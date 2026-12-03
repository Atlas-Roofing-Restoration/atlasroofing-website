#!/usr/bin/env python3
"""
Atlas Roofing & Restoration — site builder.

Builds the publishable site into _site/:
  1. Copies every hand-made file from the repo (homepage, core pages, city hub
     pages, images, _redirects, etc.).
  2. Generates every /oh/{city}/{topic}/ page from:
       build/data/cities.json   (priority cities + their local details)
       build/data/topics.json   (51 topics: titles, copy, FAQs, related links)
       build/templates/topic_layout.html (shared head, nav, footer, mobile bar)

Run locally:   python3 build/generate.py
Netlify runs the same command on every deploy (see netlify.toml).
Standard library only — no installs needed.
"""
import hashlib
import html
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
OUT = os.path.join(ROOT, "_site")
SITE_URL = "https://atlasroofingrestoration.com"

# Files and folders in the repo that are NOT part of the public website.
EXCLUDE = {
    ".git", ".github", ".gitignore", ".netlify", "build", "_site", "node_modules",
    "netlify.toml", "README.md", "PAGE_TRACKER.md",
}
EXCLUDE_EXT = {".py", ".bat", ".pyc"}


# ── helpers ──────────────────────────────────────────────────────────────────
def load(name):
    with open(os.path.join(BUILD, "data", name), encoding="utf-8") as f:
        return json.load(f)


def fill(text, city):
    """Swap {name}, {full_name}, {slug}, {price_range} placeholders for a city's values."""
    return (text.replace("{full_name}", city["full_name"])
                .replace("{name}", city["name"])
                .replace("{slug}", city["slug"])
                .replace("{price_range}", city["price_range"]))


def schema_tag(obj):
    return ('<script type="application/ld+json">\n'
            + json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
            + "\n</script>\n")


P_STYLE = 'font-size:15px;color:#374151;line-height:1.85;margin-bottom:16px'


def join_list(items):
    """'a', 'a and b', 'a, b, and c' -- for readable lists in generated sentences."""
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


# ── Local Context section (city + topic category specific) ──────────────────
def local_context(city, topic):
    name = city["name"]
    era = city.get("home_era") or ""
    streets = city.get("streets") or []
    styles = city.get("architectural_styles") or []
    cat = topic["category"]
    tname = topic["name"]
    paras = []

    if cat == "core":
        if era and streets:
            paras.append(
                f"On {tname.lower()} jobs in {name}, the housing context drives our approach. "
                f"Most homes here date from {era}, and the streets we work most often "
                f"&mdash; {', '.join(streets[:3])} &mdash; share patterns we've seen repeatedly.")
        elif era:
            paras.append(f"{name}'s housing dates largely from {era}, which shapes what we find "
                         f"on every {tname.lower()} job.")
    elif cat == "material":
        if styles:
            paras.append(
                f"Material selection in {name} is informed by the local architecture &mdash; "
                f"primarily {join_list(styles[:3])}. The right shingle profile and color makes a real "
                f"difference on these homes.")
    elif cat == "damage":
        if era:
            paras.append(
                f"When storms hit {name}, what we find depends partly on housing age. "
                f"Most homes here date from {era}, and older roofs respond to wind, "
                f"hail, and ice differently than newer ones.")
    elif cat == "commercial":
        if city.get("commercial_profile") == "residential":
            paras.append(
                f"{name} is mostly residential, so commercial roofing work here is occasional: "
                f"small offices, municipal and institutional buildings, and the flat or low-slope "
                f"sections found on larger homes and additions. The same membrane systems apply "
                f"on all of them.")
        elif city.get("commercial_anchor"):
            paras.append(
                f"In {name}, our commercial roofing work centers on the {city['commercial_anchor']} area and "
                f"similar properties &mdash; flat-roof systems (TPO, EPDM) and modified bitumen "
                f"on retail, office, and small industrial buildings.")
        elif streets:
            paras.append(
                f"Commercial roofing in {name} follows the {streets[0]} corridor and similar "
                f"arterial roads, where retail and small commercial properties typically run "
                f"TPO or EPDM flat-roof systems.")
    elif cat == "gutter":
        if city.get("wooded"):
            paras.append(
                f"Gutter performance in {name} is shaped by tree canopy &mdash; heavier "
                f"debris loads through fall and a real need for properly sized gutters and "
                f"guards on most properties.")
        elif era:
            paras.append(
                f"In {name}, where most homes date from {era}, gutters have typically been "
                f"replaced once and are often overdue for the next cycle. Sizing and material "
                f"matter as much as installation quality.")
    elif cat == "siding":
        if styles:
            paras.append(
                f"Siding work in {name} is informed by the local architecture &mdash; "
                f"primarily {join_list(styles[:2])}. Material and color selection should fit what's "
                f"already common on the street.")
        elif era:
            paras.append(
                f"In {name}, where housing is mostly from {era}, siding replacement typically "
                f"means vinyl over original wood or fiber-cement upgrades on the older homes.")
    elif cat == "insurance":
        if era:
            paras.append(
                f"For insurance claim work in {name}, the age of the housing &mdash; mostly "
                f"{era} &mdash; affects both how claims get processed and what documentation "
                f"matters most. Older roofs have specific failure patterns carriers look for.")
    elif cat == "specialty":
        if city.get("specialty_style"):
            paras.append(
                f"In {name}, where {city['specialty_style']} are common, specialty roofing work &mdash; "
                f"slate, cedar shake, copper flashing &mdash; is regularly part of the job. "
                f"These homes need a contractor who knows specialty materials, not just "
                f"architectural shingles.")
        elif era:
            paras.append(
                f"In {name}, the older housing ({era}) means specialty materials &mdash; "
                f"original slate, wood shake, copper &mdash; still show up on tear-offs more than "
                f"on newer-construction suburbs.")
    elif cat == "inspection":
        if era:
            paras.append(
                f"Roof inspections in {name} reflect the housing &mdash; mostly from {era} &mdash; "
                f"so what we look for varies by property. Older homes get extra attention to "
                f"flashing, decking, and accumulated layer depth; newer homes focus on storm "
                f"damage and ventilation.")

    # Residential concerns only on residential topics, and only one per page (rotated by
    # city + topic) so the same paragraph does not repeat on all 51 pages of a city.
    concerns = [c.strip() for c in (city.get("roofing_concerns") or []) if c and c.strip()]
    if concerns and cat != "commercial":
        h = int(hashlib.md5(f'{city["slug"]}/{topic["slug"]}'.encode()).hexdigest(), 16)
        paras.append(concerns[h % len(concerns)])

    if not paras:
        return ""
    inner = "\n".join(f'<p style="{P_STYLE}">{p}</p>' for p in paras)
    return ('<section class="section"><div class="wrap"><div class="section-header">'
            '<span class="section-label">Local Context</span>'
            f'<h2 class="section-h">{tname} in {name}: What We See Locally</h2></div>'
            f'<div style="max-width:780px">{inner}</div></div></section>')


# ── topic page ───────────────────────────────────────────────────────────────
GOOGLE_PROFILE_URL = "https://maps.app.goo.gl/kZofAKXi7w72bpZaA"

# Which review tags suit which topic category (first match wins, then "general").
CATEGORY_TAGS = {
    "material": ["replacement"],
    "commercial": ["multi-family", "general"],
    "damage": ["storm", "leak", "ice dam", "repair"],
    "gutter": ["gutters", "ice dam"],
    "core": ["replacement", "repair", "inspection"],
    "inspection": ["inspection"],
    "specialty": ["multi-family", "general"],
    "insurance": ["insurance"],
    "siding": ["general", "insurance"],
}
TOPIC_TAGS = {  # more specific than category
    "ice-dam-prevention": ["ice dam"], "ice-dam-removal": ["ice dam"],
    "leaking-roof-repair": ["leak"],
    "hail-damage-insurance-claim": ["insurance"], "insurance-claim-roof-replacement": ["insurance"],
    "roof-repair": ["repair"], "emergency-roof-repair": ["storm", "repair"],
    "free-roof-inspection": ["inspection"], "roof-inspection": ["inspection"],
    "roof-replacement": ["replacement"],
}


def pick_review(city, topic):
    """Deterministic: the same city+topic always gets the same review, tag-matched when possible."""
    reviews = load("reviews.json")["reviews"]
    want = TOPIC_TAGS.get(topic["slug"]) or CATEGORY_TAGS.get(topic["category"], [])
    pool = [r for r in reviews if set(r["tags"]) & set(want)] or \
           [r for r in reviews if "general" in r["tags"]] or reviews
    h = int(hashlib.md5(f'{city["slug"]}/{topic["slug"]}'.encode()).hexdigest(), 16)
    return pool[h % len(pool)]


def render_topic(layout, city, topic, topic_names):
    slug, name, full = city["slug"], city["name"], city["full_name"]
    tname = topic["name"]
    city_url = f"{SITE_URL}/oh/{slug}/"
    url = f"{city_url}{topic['slug']}/"
    faqs = [{"q": fill(f["q"], city), "a": fill(f["a"], city)} for f in topic["faqs"]]

    schema = schema_tag({
        "@context": "https://schema.org", "@type": "RoofingContractor",
        "name": "Atlas Roofing & Restoration", "image": f"{SITE_URL}/logo.png", "url": url,
        "telephone": "+1-216-888-3208", "priceRange": "$$",
        "address": {"@type": "PostalAddress", "streetAddress": "23945 Mercantile Rd, Suite D",
                    "addressLocality": "Beachwood", "addressRegion": "OH",
                    "postalCode": "44122", "addressCountry": "US"},
        "areaServed": {"@type": "City", "name": full},
    })
    schema += schema_tag({
        "@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Service Areas", "item": f"{SITE_URL}/service-areas/"},
            {"@type": "ListItem", "position": 3, "name": full, "item": city_url},
            {"@type": "ListItem", "position": 4, "name": tname, "item": url},
        ]})
    if faqs:
        schema += schema_tag({
            "@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": html.unescape(f["q"]),
                 "acceptedAnswer": {"@type": "Answer", "text": html.unescape(f["a"])}}
                for f in faqs]})

    breadcrumb_hero = (
        '<div class="breadcrumb"><div class="wrap"><a href="/">Home</a> <span>&rsaquo;</span> '
        '<a href="/service-areas/">Service Areas</a> <span>&rsaquo;</span> '
        f'<a href="/oh/{slug}/">{full}</a> <span>&rsaquo;</span> {tname}</div></div>\n'
        '<section class="hero"><div class="wrap"><div class="hero-inner"><div class="hero-badge">'
        f'<span class="hero-badge-dot"></span> {tname} &mdash; {full}</div>'
        f'<h1 class="hero-h1">{tname} in {full}</h1><p class="hero-p">{fill(topic["hero_p"], city)}</p>'
        f'<div class="hero-btns"><a href="/contact/" class="btn btn-green">{topic["hero_button"]}</a>'
        '<a href="tel:2168883208" class="btn btn-outline-white">Call (216) 888-3208</a></div></div></div></section>\n')

    lst = topic.get("list_section")
    list_html = ""
    if lst:
        items = "".join(f"<li>{fill(i, city)}</li>" for i in lst["items"])
        list_html = ('<section class="section section-alt"><div class="wrap"><div class="section-header">'
                     f'<span class="section-label">{lst["label"]}</span><h2 class="section-h">{fill(lst["heading"], city)}</h2></div>'
                     f'<div style="max-width:780px"><ul class="checklist">{items}</ul></div></div></section>')

    sections_html = ""
    for i, sec in enumerate(topic.get("sections") or []):
        body = "".join(f'<p style="{P_STYLE}">{fill(p, city)}</p>' for p in sec["paragraphs"])
        alt = " section-alt" if i % 2 == 0 else ""
        sections_html += (f'<section class="section{alt}"><div class="wrap"><div class="section-header">'
                          f'<h2 class="section-h">{fill(sec["heading"], city)}</h2></div>'
                          f'<div style="max-width:780px">{body}</div></div></section>\n')

    faq_items = "\n".join(
        '<div style="background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:24px;margin-bottom:14px">'
        f'<h3 style="font-size:17px;font-weight:700;color:#111827;margin-bottom:10px">{f["q"]}</h3>'
        f'<p style="font-size:14px;color:#374151;line-height:1.7">{f["a"]}</p></div>' for f in faqs)
    faq_html = ('<section class="section"><div class="wrap"><div class="section-header center">'
                f'<span class="section-label">FAQ</span><h2 class="section-h">{tname} in {name}: Frequently Asked Questions</h2></div>'
                f'<div style="max-width:780px;margin:24px auto 0">{faq_items}</div></div></section>')

    related = "".join(
        f'<a href="/oh/{slug}/{r}/" style="display:inline-block;background:#fff;border:2px solid var(--border);'
        f'border-radius:100px;padding:8px 18px;font-size:13px;font-weight:600;color:var(--dark);margin:4px">{topic_names[r]}</a>'
        for r in topic["related"])
    review = pick_review(city, topic)
    review_html = (
        '<section class="section section-alt"><div class="wrap"><div style="display:grid;grid-template-columns:1.2fr 1fr;gap:32px;align-items:start">'
        '<div class="review-box"><div class="review-stars">&#9733;&#9733;&#9733;&#9733;&#9733;</div>'
        f'<p class="review-text">&ldquo;{html.escape(review["text"], quote=False)}&rdquo;</p>'
        f'<div class="review-author">{html.escape(review["name"])}</div>'
        f'<div class="review-source">{html.escape(review["location"])} &middot; Google Review</div>'
        f'<p style="margin-top:12px"><a href="{GOOGLE_PROFILE_URL}" target="_blank" rel="noopener" '
        'style="font-size:13px;font-weight:700;color:var(--blue)">Read our reviews on Google &rarr;</a></p></div>'
        f'<div><p class="section-label">Related Services in {name}</p><div style="margin-top:8px">{related}</div>'
        f'<p style="margin-top:16px"><a href="/oh/{slug}/" style="font-size:14px;font-weight:700;color:var(--blue)">'
        f'&larr; View all services in {name}</a></p></div></div></div></section>')

    final_html = (
        f'<section class="final-cta"><div class="wrap"><h2>Ready for {tname} in {name}?</h2>'
        f'<p>Free, no-pressure inspection. Honest assessment. Atlas Roofing serves {full} every week.</p>'
        '<div class="final-btns"><a href="/contact/" class="btn btn-white">Get Free Inspection</a>'
        '<a href="tel:2168883208" class="btn btn-outline-white">Call (216) 888-3208</a></div></div></section>')

    main = (local_context(city, topic) + "\n" + sections_html + list_html + "\n" + faq_html + "\n"
            + review_html + "\n" + final_html + "\n")

    return (layout.replace("{{TITLE}}", fill(topic["title"], city))
                  .replace("{{META}}", fill(topic["meta_description"], city))
                  .replace("{{URL}}", url)
                  .replace("{{SCHEMA}}", schema)
                  .replace("{{BREADCRUMB_HERO}}", breadcrumb_hero)
                  .replace("{{MAIN}}", main))


# ── build ────────────────────────────────────────────────────────────────────
def copy_static():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    count = 0
    for entry in os.listdir(ROOT):
        if entry in EXCLUDE or entry.startswith("."):
            continue
        src = os.path.join(ROOT, entry)
        if os.path.isfile(src):
            if os.path.splitext(entry)[1] in EXCLUDE_EXT:
                continue
            shutil.copy2(src, os.path.join(OUT, entry))
            count += 1
        elif entry == "oh":
            # Only the hand-made city hub pages (oh/{city}/index.html) are copied.
            # Topic pages are always regenerated, so old copies in the repo are ignored.
            for city in os.listdir(src):
                cdir = os.path.join(src, city)
                if not os.path.isdir(cdir):
                    continue
                os.makedirs(os.path.join(OUT, "oh", city), exist_ok=True)
                for f in os.listdir(cdir):
                    if os.path.isfile(os.path.join(cdir, f)):
                        shutil.copy2(os.path.join(cdir, f), os.path.join(OUT, "oh", city, f))
                        count += 1
        else:
            shutil.copytree(src, os.path.join(OUT, entry),
                            ignore=shutil.ignore_patterns("*.py", "*.bat"))
            count += sum(len(files) for _, _, files in os.walk(src))
    return count


def generate_topics():
    cities = load("cities.json")["cities"]
    topics = load("topics.json")["topics"]
    topic_names = {t["slug"]: t["name"] for t in topics}
    with open(os.path.join(BUILD, "templates", "topic_layout.html"), encoding="utf-8") as f:
        layout = f.read()

    problems = []
    for t in topics:
        for r in t["related"]:
            if r not in topic_names:
                problems.append(f"topic '{t['slug']}' links to unknown topic '{r}'")
    if problems:
        sys.exit("Build stopped:\n  " + "\n  ".join(problems))

    n = 0
    for city in cities:
        for topic in topics:
            path = os.path.join(OUT, "oh", city["slug"], topic["slug"])
            os.makedirs(path, exist_ok=True)
            with open(os.path.join(path, "index.html"), "w", encoding="utf-8", newline="") as f:
                f.write(render_topic(layout, city, topic, topic_names))
            n += 1
    return n, len(cities), len(topics)


if __name__ == "__main__":
    copied = copy_static()
    n, nc, nt = generate_topics()
    print(f"Copied {copied} static files. Generated {n} topic pages ({nc} cities x {nt} topics) into _site/")
