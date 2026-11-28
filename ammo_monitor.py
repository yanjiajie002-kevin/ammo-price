# -*- coding: utf-8 -*-
"""GitHub Actions 采集器：拉取三角洲国际服子弹价格，并进 data/store.json（只保留子弹）"""
import json, os, sys, time, urllib.request
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(BASE, "data", "store.json")
OVERVIEW = "https://deltaforce.arenyze.com/api/exchange/overview"
CATALOG = "https://deltaforce.arenyze.com/api/exchange/catalog"
SERIES = "https://deltaforce.arenyze.com/api/exchange/series?sym="
KEEP_DAYS = 30
MAX_POINTS = 240


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "ammo-price-collector/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def ts_of(iso):
    if not iso:
        return None
    try:
        return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())
    except Exception:
        return None


def load_store():
    if os.path.exists(STORE):
        with open(STORE, encoding="utf-8") as f:
            return json.load(f)
    return {"key": None, "sync_at": None, "feed_at": None, "next_sync_at": None,
            "interval_min": None, "items": {}}


def save_store(s):
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    tmp = STORE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, STORE)


def collect():
    ov = fetch(OVERVIEW)
    store = load_store()
    meta = (ov.get("syncAt"), ov.get("feedAt"), ov.get("nextSyncAt"), ov.get("intervalMin"))
    if store.get("key") and ov.get("key") == store["key"]:
        store.update(sync_at=meta[0], feed_at=meta[1], next_sync_at=meta[2], interval_min=meta[3])
        save_store(store)
        print("源没有新一轮（仍是 %s），只更新同步时间" % meta[1])
        return False

    cat = fetch(CATALOG)
    items = [it for it in cat.get("items", []) if it.get("t") == "ammo" and (it.get("p") or 0) > 0]
    if not items:
        print("接口没有返回子弹数据，跳过本轮")
        return False

    feed_ts = ts_of(cat.get("feedAt")) or ts_of(meta[1]) or int(time.time())
    cutoff = int(time.time()) - KEEP_DAYS * 86400

    for it in items:
        slug = it["s"]
        rec = store["items"].setdefault(slug, {"n": it["n"], "g": it.get("g"), "p": []})
        rec["n"] = it["n"]
        rec["g"] = it.get("g")
        rec["p"] = [x for x in rec["p"] if x[0] >= cutoff and x[0] != feed_ts]
        rec["p"].append([feed_ts, int(it["p"]), it.get("c"), it.get("w")])
        rec["p"] = sorted(rec["p"], key=lambda x: x[0])[-MAX_POINTS:]

    # 源已下架/无报价的子弹保留历史，但不再更新
    store["key"] = ov.get("key")
    store.update(sync_at=meta[0], feed_at=meta[1], next_sync_at=meta[2], interval_min=meta[3])
    save_store(store)
    print("新一轮入库：%d 种子弹 | 价格时间 %s | 源延迟 %s 分钟"
          % (len(items), meta[1], ov.get("feedLagMin")))
    return True


def seed():
    """首次部署用：把每个子弹的 7 天 K 线拉一遍，塞进 store，页面一上线就有走势曲线。"""
    ov = fetch(OVERVIEW)
    cat = fetch(CATALOG)
    items = [it for it in cat.get("items", []) if it.get("t") == "ammo" and (it.get("p") or 0) > 0]
    store = load_store()
    ok = 0
    for it in items:
        slug = it["s"]
        try:
            s = fetch(SERIES + slug)
        except Exception as e:
            print("跳过 %s：%s" % (slug, e))
            continue
        rec = store["items"].setdefault(slug, {"n": it["n"], "g": it.get("g"), "p": []})
        rec["n"] = it["n"]; rec["g"] = it.get("g")
        pts = []
        for c in (s.get("candles") or []):
            t = c.get("t") or c.get("time") or c.get("ts")
            price = c.get("c") or c.get("close") or c.get("v") or c.get("value")
            if t and price:
                pts.append([int(t / 1000) if t > 10 ** 11 else int(t), int(price), None, None])
        at, val = ts_of(s.get("priceAt")), s.get("value")
        if at and val:
            pts.append([at, int(val), s.get("ch24"), s.get("ch7")])
        merged = {x[0]: x for x in rec["p"]}
        for x in pts:
            merged[x[0]] = x
        rec["p"] = sorted(merged.values(), key=lambda x: x[0])[-MAX_POINTS:]
        ok += 1
    store["key"] = ov.get("key")
    store.update(sync_at=ov.get("syncAt") or cat.get("syncAt"),
                 feed_at=ov.get("feedAt") or cat.get("feedAt"),
                 next_sync_at=ov.get("nextSyncAt"),
                 interval_min=ov.get("intervalMin"))
    save_store(store)
    print("种子完成：%d 种子弹" % ok)


if __name__ == "__main__":
    if "--seed" in sys.argv:
        seed()
    else:
        changed = collect()
    sys.exit(0)
