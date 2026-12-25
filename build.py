import html, json, re, urllib.request

# Paste each brand's main web address between the quotes. Second value is your size.
BRANDS = {
    "Sovere": ("https://www.soverestudio.com", "8"),
    "Bayse":  ("https://www.baysebrand.com", "8"),
    "Lovaan": ("https://lovaanstudios.com", "10"),
}

def fetch(site):
    items = []
    for page in range(1, 21):
        req = urllib.request.Request(f"{site}/products.json?limit=250&page={page}",
                                     headers={"User-Agent": "Mozilla/5.0"})
        batch = json.load(urllib.request.urlopen(req, timeout=30))["products"]
        if not batch:
            break
        items += batch
    return items

def fits(variant, size):
    pattern = rf"(AU\s*)?{size}(\s*AU)?"
    return any(re.fullmatch(pattern, str(variant.get(k) or "").strip(), re.I)
               for k in ("option1", "option2", "option3"))

cards, notes = [], []
for brand, (site, size) in BRANDS.items():
    site = site.strip().rstrip("/")
    if not site:
        notes.append(f"{brand}: no web address added")
        continue
    if not site.startswith("http"):
        site = "https://" + site
    try:
        products = fetch(site)
    except Exception as e:
        notes.append(f"{brand}: could not load ({e})")
        continue
    count = 0
    for p in products:
        if not re.search(r"\bdress(es)?\b", f"{p.get('product_type','')} {p['title']}", re.I):
            continue
        v = next((v for v in p["variants"] if v.get("available") and fits(v, size)), None)
        if not v or not p["images"]:
            continue
        price = float(v["price"])
        was = float(v.get("compare_at_price") or 0)
        sale = was > price
        img = p["images"][0]["src"]
        img += ("&" if "?" in img else "?") + "width=500"
        old = f" <s>${was:,.0f}</s>" if sale else ""
        cards.append(f'<a data-b="{brand}" data-s="{int(sale)}" data-p="{price}" href="{site}/products/{p["handle"]}">'
                     f'<img loading="lazy" src="{html.escape(img)}" alt="">'
                     f'<span>{html.escape(p["title"])}</span><small>{brand}, ${price:,.0f}{old}</small></a>')
        count += 1
    notes.append(f"{brand}: {count} dresses in size {size}")

options = "".join(f"<option>{b}</option>" for b in BRANDS)
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Dresses</title>
<style>:root{{color-scheme:light dark}}body{{font:15px system-ui;margin:12px}}
#g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}}
a{{color:inherit;text-decoration:none}}a[hidden]{{display:none}}img{{width:100%;aspect-ratio:2/3;object-fit:cover}}
span,small{{display:block}}select,label{{font:inherit;margin:0 8px 12px 0}}</style>
<select id="b"><option value="">All brands</option>{options}</select>
<select id="o"><option value="">Default order</option><option value="1">Cheapest first</option></select>
<label><input type="checkbox" id="s"> Sale only</label>
<div id="g">{''.join(cards)}</div><p>{'<br>'.join(html.escape(n) for n in notes)}</p>
<script>const all=[...g.children];function f(){{
(o.value?[...all].sort((x,y)=>x.dataset.p-y.dataset.p):all).forEach(a=>{{g.append(a);
a.hidden=!!(b.value&&a.dataset.b!==b.value||s.checked&&a.dataset.s!=="1")}})}}
b.onchange=o.onchange=s.onchange=f</script>"""

import os
os.makedirs("site", exist_ok=True)
open("site/index.html", "w", encoding="utf-8").write(page)
print("\n".join(notes))
