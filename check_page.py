# -*- coding: utf-8 -*-
"""فحص سريع لسلامة صفحة الهبوط قبل النشر.

يعمل من مجلد halalia_landing:
    python -X utf8 check_page.py
"""
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
ALLOWED_IMG_PREFIXES = ("images/products/", "https://res.cloudinary.com/")
BANNED_PHRASES = (
    "المراجعات السلبية",
    "تحذيرات العيوب",
    "حلال موثّق",
    "هدية له",
    "src=\"\"",
)
REQUIRED_PAGES = ("about.html", "privacy.html", "terms.html")

errors = []
warnings = []


def fail(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def load(path):
    if not path.exists():
        fail(f"الملف غير موجود: {path.name}")
        return ""
    return io.open(path, encoding="utf-8").read()


def check_index(s):
    m = re.search(r"const PRODUCTS\s*=\s*\[(.*?)\]\s*;", s, re.S)
    if not m:
        fail("مصفوفة PRODUCTS غير موجودة في index.html")
        return []

    try:
        body = m.group(1).strip()
        products = [json.loads(line.strip().rstrip(",")) for line in body.splitlines() if line.strip()]
    except Exception as exc:  # noqa: BLE001
        fail(f"PRODUCTS ليست JSON صالحًا: {exc}")
        return []

    if not products:
        fail("PRODUCTS فارغة")
        return products

    seen = set()
    local_missing = []
    remote_images = []
    for p in products:
        asin = p.get("amazon_asin") or ""
        if not asin:
            fail("منتج بدون amazon_asin")
        elif asin in seen:
            fail(f"ASIN مكرر: {asin}")
        seen.add(asin)

        if int(p.get("reviews_count") or 0) < 200:
            fail(f"مراجعات أقل من 200: {asin} ({p.get('reviews_count')})")

        img = p.get("image_url") or ""
        if not img.startswith(ALLOWED_IMG_PREFIXES):
            remote_images.append((asin, img[:80]))
        if img.startswith("images/") and not (ROOT / img).exists():
            local_missing.append((asin, img))

    if local_missing:
        fail(f"صور محلية مفقودة: {local_missing}")
    if remote_images:
        warn(f"صور ليست محلية ولا Cloudinary: {remote_images}")

    for phrase in BANNED_PHRASES:
        if phrase in s:
            fail(f"عبارة محظورة ما زالت موجودة: {phrase}")

    for mm in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', s, re.S):
        try:
            data = json.loads(mm.group(1))
            kind = data.get("@type")
            if kind == "FAQPage" and not data.get("mainEntity"):
                fail("FAQPage JSON-LD فارغ")
            if kind == "ItemList" and data.get("numberOfItems") != len(products):
                fail(
                    "عدد عناصر ItemList JSON-LD "
                    f"({data.get('numberOfItems')}) لا يطابق الكتالوج ({len(products)})"
                )
        except Exception as exc:  # noqa: BLE001
            fail(f"JSON-LD غير صالح: {exc}")

    ids = re.findall(r'\bid="([^"]+)"', s)
    dups = sorted({x for x in ids if ids.count(x) > 1})
    if dups:
        fail(f"معرّفات HTML مكررة: {dups}")

    for page in REQUIRED_PAGES:
        if page not in s:
            fail(f"index.html لا يربط الصفحة: {page}")

    return products


def check_pages():
    for name in REQUIRED_PAGES:
        path = ROOT / name
        html = load(path)
        if not html:
            continue
        if 'lang="ar"' not in html or 'dir="rtl"' not in html:
            fail(f"{name}: لا يحتوي على lang=ar / dir=rtl")
        if "privacy.html" not in html and name != "privacy.html":
            warn(f"{name}: لا يوجد رابط لسياسة الخصوصية")
        if "terms.html" not in html and name != "terms.html":
            warn(f"{name}: لا يوجد رابط للشروط")
        for forbidden in ("privacy@halaliya.com", "legal@halaliya.com", "privacy_request"):
            if forbidden in html:
                fail(f"{name}: مرجع غير مفعّل: {forbidden}")
        if name == "privacy.html" and "/confirmdelete" not in html:
            fail("privacy.html: لا يذكر /confirmdelete")
        if name == "about.html" and 'id="contact"' not in html:
            fail("about.html: قسم #contact مفقود")


def check_assets():
    sitemap = load(ROOT / "sitemap.xml")
    for loc in (
        "https://sasaa2000.github.io/halalia-landing/",
        "about.html",
        "privacy.html",
        "terms.html",
    ):
        if loc not in sitemap:
            fail(f"sitemap.xml لا يحتوي: {loc}")
    robots = load(ROOT / "robots.txt")
    if "Sitemap:" not in robots or "Allow:" not in robots:
        fail("robots.txt غير مكتمل")


def main():
    s = load(INDEX)
    products = check_index(s) if s else []
    check_pages()
    check_assets()

    for w in warnings:
        print("WARN:", w)
    for e in errors:
        print("ERROR:", e)

    if errors:
        print(f"FAILED: {len(errors)} error(s)")
        return 1
    print(f"OK: {len(products)} products | pages: {', '.join(REQUIRED_PAGES)} | warnings: {len(warnings)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
