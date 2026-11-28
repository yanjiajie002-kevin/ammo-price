# -*- coding: utf-8 -*-
"""把 data/store.json 导出成页面直接读的 data.json"""
import json, os, time
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(BASE, "data", "store.json")
OUT = os.path.join(BASE, "data.json")
ZH = os.path.join(BASE, "子弹中文名.json")


def load_zh():
    try:
        with open(ZH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


WORDS = [
    ("12 Gauge", "12号霰弹"), (".357 Magnum", ".357马格南"), ("45-70 Govt", "45-70政府型"),
    ("Buckshot", "鹿弹"), ("Slug", "独头弹"), ("Flechette", "箭形弹"),
    ("Dragon's Breath", "龙息弹"), ("Snake Shot", "蛇弹"), ("Subsonic", "亚音速"),
    ("Bone-Piercer", "穿骨"), ("Armor-Piercing", "穿甲"), ("Willow", "柳叶"),
    ("Arrow", "箭"), ("Hybrid", "混合弹"), ("Ultra Nosler", "极限诺斯勒弹"),
    ("JHP", "空尖弹"), ("HP", "空尖弹"), ("FMJ", "全金属被甲弹"),
    ("AP", "穿甲弹"), ("RIP", "撕裂弹"), ("RN", "圆头弹"),
]


def ZH2CN(name):
    """映射表里没有时，按词库翻译；仍翻不动就补个「弹」字"""
    out = " " + name
    for en, cn in WORDS:
        out = out.replace(" " + en, " " + cn)
    out = out.strip()
    if out == name:
        out = name + "弹"
    return out


def ts_of(iso):
    if not iso:
        return None
    try:
        return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())
    except Exception:
        return None


def main():
    with open(STORE, encoding="utf-8") as f:
        store = json.load(f)

    items = []
    zh = load_zh()
    for slug, rec in store.get("items", {}).items():
        name_en = rec.get("n") or slug
        name = zh.get(name_en) or ZH2CN(name_en)
        pts = rec.get("p") or []
        if not pts:
            continue
        last = pts[-1]
        prev = pts[-2] if len(pts) > 1 else None
        hist = [x[1] for x in pts]
        price = last[1]
        delta = (price - prev[1]) if prev else None
        pct = ((price - prev[1]) / prev[1] * 100) if prev and prev[1] else None
        items.append({
            "slug": slug, "name": name, "nameEn": name_en, "grade": rec.get("g"),
            "price": price, "prev": prev[1] if prev else None,
            "delta": delta, "pct": pct,
            "ch24": last[2] if len(last) > 2 else None,
            "ch7": last[3] if len(last) > 3 else None,
            "low": min(hist), "high": max(hist),
            "hist": hist[-48:],
        })

    feed_ts = ts_of(store.get("feed_at"))
    data = {
        "meta": {
            "generatedAt": int(time.time()),
            "feedAt": store.get("feed_at"),
            "feedTs": feed_ts,
            "syncAt": store.get("sync_at"),
            "nextSyncAt": store.get("next_sync_at"),
            "intervalMin": store.get("interval_min"),
            "count": len(items),
            "firstRound": all(i["delta"] is None for i in items),
        },
        "items": sorted(items, key=lambda x: -(abs(x["ch24"] or 0))),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("导出 data.json：%d 种子弹 | 价格时间 %s" % (len(items), store.get("feed_at")))


if __name__ == "__main__":
    main()
