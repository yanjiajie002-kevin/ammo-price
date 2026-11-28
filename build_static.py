# -*- coding: utf-8 -*-
"""把 data/store.json 导出成页面直接读的 data.json"""
import json, os, time
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(BASE, "data", "store.json")
OUT = os.path.join(BASE, "data.json")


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
    for slug, rec in store.get("items", {}).items():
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
            "slug": slug, "name": rec.get("n"), "grade": rec.get("g"),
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
