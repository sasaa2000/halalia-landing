import re, json, io
s = io.open('products.html', encoding='utf-8').read()
m = re.search(r'const PRODUCTS\s*=\s*\[(.*?)\]\s*;', s, re.S)
if not m:
    print('ERROR: PRODUCTS array not found')
else:
    try:
        data = json.loads('[' + m.group(1) + ']')
        print('JSON OK - products count:', len(data))
    except Exception as e:
        print('JSON ERROR:', e)
