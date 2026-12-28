import io, re, json
p = r'index.html'
s = io.open(p, encoding='utf-8-sig', newline='').read()
m = re.search(r'const PRODUCTS\s*=\s*(\[.*?\n\]);', s, re.S)
assert m, 'PRODUCTS not found'
products = json.loads(m.group(1))
items = []
for i, pr in enumerate(products, 1):
    asin = pr.get('amazon_asin', '')
    items.append({"@type": "ListItem", "position": i,
                  "name": pr.get('product_name', ''),
                  "url": "https://www.amazon.eg/dp/%s?tag=halaliaeg-21&ascsubtag=web-%s" % (asin, asin)})
ld = {"@context": "https://schema.org", "@type": "ItemList",
      "name": "Halalia catalog", "numberOfItems": len(products),
      "itemListElement": items}
block = '<script type="application/ld+json" id="hl-catalog">\n' + json.dumps(ld, ensure_ascii=False) + '\n</script>\n'
le = '\r\n' if '\r\n' in s else '\n'
block = block.replace('\n', le)
pat = re.compile(r'<script type="application/ld\+json" id="hl-catalog">.*?</script>\s*', re.S)
mm = pat.search(s)
if mm:
    s = s[:mm.start()] + block + s[mm.end():]
else:
    assert s.count('</head>') == 1, 'head anchor'
    s = s.replace('</head>', block + '</head>', 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('CATALOG ITEMLIST WRITTEN:', len(products))
