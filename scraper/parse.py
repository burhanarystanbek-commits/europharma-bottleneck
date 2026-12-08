"""Parse a europharma.kz product page (HTML as served, no JS)."""
import json
import re

WS = re.compile(r"\s+")


def _clean(s):
    return WS.sub(" ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def product_info(h):
    info = {}
    t = re.search(r'<h1 class="product__title">(.*?)</h1>', h, re.S)
    info["name"] = _clean(t.group(1)) if t else None
    p = re.search(r'<span class="product__price-value">(.*?)</span>', h, re.S)
    info["price_page_raw"] = _clean(p.group(1)) if p else None
    pid = re.search(r'<div class="product sl-item" data-id="(\d+)"', h)
    info["product_id"] = pid.group(1) if pid else None
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try:
            d = json.loads(block)
        except json.JSONDecodeError:
            continue
        types = d.get("@type") if isinstance(d, dict) else None
        types = types if isinstance(types, list) else [types]
        if "Product" in types:
            offers = d.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            info["availability_page"] = (offers.get("availability") or "").rsplit("/", 1)[-1]
            info["prescription_status"] = d.get("prescriptionStatus")
    # characteristics list: <dt><span>Key</span></dt><dd>Value</dd>
    for k, v in re.findall(
        r'<dt class="characteristic__item">\s*<span>(.*?)</span>\s*</dt>\s*<dd class="characteristic__value[^"]*">(.*?)</dd>',
        h, re.S):
        info["char:" + _clean(k)] = _clean(v)
    crumbs = re.findall(r'<li class="breadcrumb__item[^"]*"[^>]*>.*?<span itemprop="name">(.*?)</span>', h, re.S)
    info["breadcrumbs"] = " > ".join(_clean(c) for c in crumbs)
    return info


def pharmacy_stock(h):
    """Rows for the 'Наличие в аптеках' tab: pharmacies of the page's city that hold the item."""
    i = h.find("<h2>Наличие в аптеках</h2>")
    if i < 0:
        return []
    j = h.find("Наличие в городах</h2>", i)
    seg = h[i:j] if j > i else h[i:]
    rows = []
    for item in re.findall(r'<div class="product__pharmacy-item">(.*?)</div>\s*</div>\s*</div>', seg, re.S):
        title = re.search(r'product__pharmacy-title">(.*?)</span>', item, re.S)
        addr = re.search(r'product__pharmacy-address">(.*?)</div>', item, re.S)
        badge = re.search(r'product__pharmacy-(full|small)-badge"\s*title="([^"]*)"', item)
        hours = re.search(r'product__pharmacy-hours">(.*?)</div>', item, re.S)
        rows.append({
            "pharmacy_title": _clean(title.group(1)) if title else None,
            "pharmacy_address": _clean(addr.group(1)) if addr else None,
            "stock_badge": badge.group(1) if badge else None,
            "stock_units_raw": badge.group(2) if badge else None,
            "hours_raw": _clean(hours.group(1)) if hours else None,
        })
    return rows


def city_stock(h):
    """Rows for the 'Наличие в городах' tab: price and units per city."""
    i = h.find("Наличие в городах</h2>")
    if i < 0:
        return []
    seg = h[i:i + 60000]
    rows = []
    for name, price, qty in re.findall(
        r'product__pharmacy-title">\s*(.*?)\s*</span>\s*<div class="product__pharmacy-address">\s*Цена:\s*<strong>(.*?)</strong>.*?Наличие:\s*<strong>(.*?)</strong>',
        seg, re.S):
        rows.append({"city_name": _clean(name), "price_raw": _clean(price), "city_units_raw": _clean(qty)})
    return rows
