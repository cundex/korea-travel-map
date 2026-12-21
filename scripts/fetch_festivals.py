#!/usr/bin/env python3
"""Fetch current and upcoming festivals from the Korea Tourism Organization
TourAPI (KorService2 / searchFestival2) and write festivals.json for the app.

Runs in GitHub Actions once a day. The API key comes from the TOUR_API_KEY
secret, so it never appears in the page or the repository.

usage: TOUR_API_KEY=... python3 scripts/fetch_festivals.py [out.json]
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "festivals.json")
API = "https://apis.data.go.kr/B551011/KorService2/searchFestival2"
KST = dt.timezone(dt.timedelta(hours=9))
AHEAD_DAYS = 120   # how far ahead to keep festivals
LOOKBACK_DAYS = 365  # long-running festivals that started earlier still count

# Same projection the app uses for regions.json
C, K = 0.8090169943749475, 100  # cos(36deg)


def proj(lat, lon):
    return ((lon - 124.5) * K * C, (38.7 - lat) * K)


def load_regions():
    d = json.load(open(os.path.join(ROOT, "regions.json")))
    regs = []
    for r in d["r"]:
        rings = []
        for sub in re.findall(r"M[^M]+", r["d"]):
            pts = [tuple(map(float, p)) for p in re.findall(r"(-?[\d.]+) (-?[\d.]+)", sub)]
            if len(pts) > 2:
                rings.append(pts)
        regs.append((r["c"], r["x"], r["y"], rings))
    return regs


def inside(x, y, ring):
    hit = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def region_of(regs, lat, lon):
    x, y = proj(lat, lon)
    for c, _, _, rings in regs:
        if sum(inside(x, y, rg) for rg in rings) % 2:
            return c
    # islands or points just off the simplified coastline: nearest outline
    best, bd = "", 10 ** 9
    for c, _, _, rings in regs:
        for rg in rings:
            for px, py in rg:
                d = (px - x) ** 2 + (py - y) ** 2
                if d < bd:
                    best, bd = c, d
    return best if bd < 10 ** 2 else ""  # within ~10 km


def fetch_page(key, start, page):
    q = urllib.parse.urlencode({
        "serviceKey": key, "MobileOS": "ETC", "MobileApp": "KoreaTravelMap",
        "_type": "json", "arrange": "A", "eventStartDate": start,
        "numOfRows": 200, "pageNo": page,
    })
    req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "korea-travel-map"})
    for attempt in range(4):
        try:
            raw = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
            break
        except Exception as e:  # network hiccup: retry with backoff
            if attempt == 3:
                raise
            print("retry", page, e)
            time.sleep(3 * (attempt + 1))
    try:
        j = json.loads(raw)
    except ValueError:
        # data.go.kr answers key problems in XML
        raise SystemExit("API did not return JSON (check the key is approved):\n" + raw[:400])
    body = j.get("response", {}).get("body", {})
    head = j.get("response", {}).get("header", {})
    if head.get("resultCode") not in (None, "0000", "00"):
        raise SystemExit(f"API error {head.get('resultCode')}: {head.get('resultMsg')}")
    items = body.get("items") or {}
    items = items.get("item", []) if isinstance(items, dict) else []
    if isinstance(items, dict):
        items = [items]
    return items, int(body.get("totalCount") or 0)


def ymd(s):
    s = re.sub(r"\D", "", str(s or ""))
    return s if len(s) == 8 else ""


def main():
    key = os.environ.get("TOUR_API_KEY", "").strip()
    if not key:
        raise SystemExit("TOUR_API_KEY is not set")
    if "%" in key:  # the "Encoding" key from data.go.kr; urlencode would double it
        key = urllib.parse.unquote(key)

    now = dt.datetime.now(KST)
    today = now.strftime("%Y%m%d")
    until = (now + dt.timedelta(days=AHEAD_DAYS)).strftime("%Y%m%d")
    start = (now - dt.timedelta(days=LOOKBACK_DAYS)).strftime("%Y%m%d")

    raw, page, total = [], 1, None
    while True:
        items, total = fetch_page(key, start, page)
        raw += items
        if not items or len(raw) >= total or page >= 30:
            break
        page += 1

    regs = load_regions()
    out, seen = [], set()
    for it in raw:
        s, e = ymd(it.get("eventstartdate")), ymd(it.get("eventenddate"))
        if not s:
            continue
        e = e or s
        if e < today or s > until:
            continue
        cid = str(it.get("contentid") or "")
        if cid in seen:
            continue
        seen.add(cid)
        try:
            lon, lat = float(it.get("mapx") or 0), float(it.get("mapy") or 0)
        except ValueError:
            lon = lat = 0.0
        ok = 33 < lat < 39 and 124 < lon < 132
        img = (it.get("firstimage") or it.get("firstimage2") or "").replace("http://", "https://")
        out.append({
            "id": cid,
            "t": (it.get("title") or "").strip(),
            "s": s, "e": e,
            "a": " ".join(x for x in [(it.get("addr1") or "").strip(), (it.get("addr2") or "").strip()] if x),
            "lat": round(lat, 5) if ok else None,
            "lon": round(lon, 5) if ok else None,
            "rc": region_of(regs, lat, lon) if ok else "",
            "img": img,
            "tel": (it.get("tel") or "").strip(),
        })
    out.sort(key=lambda f: (f["s"], f["t"]))
    data = {"updated": now.strftime("%Y-%m-%d"), "source": "한국관광공사 TourAPI", "items": out}

    old = None
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT))
        except ValueError:
            pass
    if old and old.get("items") == out:
        print("no change,", len(out), "festivals")
        return
    with open(OUT, "w") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", len(out), "festivals of", total, "from API")


if __name__ == "__main__":
    main()
