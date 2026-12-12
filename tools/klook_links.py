"""Klook 門票與活動比價連結：只產生搜尋連結，不抓 Klook 頁面、不登入、不代訂。

Klook 沒有給一般旅客的公開 API，robots.txt 也禁止搜尋頁被爬，
所以這裡只把 trip.json「門票與活動」的項目清理成關鍵字、組出搜尋連結，
價格由使用者點連結現查（或由 Muse 用內建 connector 查好後寫入 research/）。
不需要 AI、不需要金鑰，執行時零費用。

  python tools/klook_links.py --trip trips/<slug>   # 產生 trips/<slug>/research/klook-links.json
  python tools/klook_links.py 清水寺 門票            # 直接印出關鍵字的 Klook 搜尋連結
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

SEARCH_URL = "https://www.klook.com/zh-TW/search/?query={}"
TICKET_CAT = "門票與活動"


def clean_label(label):
    """label → 搜尋關鍵字：去掉全形括號內的補充與「×N」「N 張」等數量字樣。"""
    q = re.sub(r"（[^）]*）", "", str(label or ""))
    q = re.sub(r"[×xX]\s*\d+", "", q)
    q = re.sub(r"\d+\s*張", "", q)
    q = re.sub(r"\s+", " ", q).strip(" \t、，,／/・-—")
    return q


def search_url(query):
    return SEARCH_URL.format(quote(query))


def build_links(trip, checked_at=None):
    """trip dict → [{label, query, url, checkedAt}]，只取門票與活動、同 query 去重。"""
    checked_at = checked_at or dt.date.today().isoformat()
    links, seen = [], set()
    for c in (trip or {}).get("costs") or []:
        if not isinstance(c, dict) or c.get("cat") != TICKET_CAT:
            continue
        label = str(c.get("label") or "").strip()
        query = clean_label(label)
        if not query or query in seen:
            continue
        seen.add(query)
        links.append({"label": label, "query": query,
                      "url": search_url(query), "checkedAt": checked_at})
    return links


def write_links(trip_dir, trip=None):
    """讀 <trip>/trip.json（或直接給 trip dict），寫 research/klook-links.json，回傳連結清單。"""
    d = Path(trip_dir)
    if trip is None:
        trip = json.loads((d / "trip.json").read_text(encoding="utf-8"))
    links = build_links(trip)
    (d / "research").mkdir(parents=True, exist_ok=True)
    (d / "research" / "klook-links.json").write_text(
        json.dumps(links, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return links


def main(argv=None):
    ap = argparse.ArgumentParser(description="產生 Klook 門票與活動比價搜尋連結（不抓頁面、不代訂）")
    ap.add_argument("--trip", help="trips/<slug> 目錄；產生 research/klook-links.json")
    ap.add_argument("keywords", nargs="*", help="直接印出這些關鍵字的 Klook 搜尋連結")
    a = ap.parse_args(argv)
    if a.trip:
        links = write_links(a.trip)
        print(f"Klook 比價連結：{len(links)} 筆 → {Path(a.trip) / 'research' / 'klook-links.json'}")
    elif a.keywords:
        print(search_url(clean_label(" ".join(a.keywords)) or " ".join(a.keywords)))
    else:
        ap.error("請給 --trip trips/<slug> 或搜尋關鍵字")
    return 0


if __name__ == "__main__":
    sys.exit(main())
