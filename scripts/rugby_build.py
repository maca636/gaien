#!/usr/bin/env python3
"""秩父宮ラグビー場の公式イベント情報から rugby.json を生成する（標準ライブラリのみ）。"""
import html
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = "https://www.jpnsport.go.jp/rugby/event/"
MONTHS_AHEAD = 3
JST = timezone(timedelta(hours=9))


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "ignore")


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def hhmm(block, label):
    m = re.search(label + r"</span>\s*<span class=\"num\">\s*(\d{1,2})時(\d{1,2})分", block)
    return "%02d:%02d" % (int(m.group(1)), int(m.group(2))) if m else ""


def parse(page):
    for block in re.split(r'<li class="event-list__item"', page)[1:]:
        title = re.search(r'class="event-list__title">(.*?)</h3>', block, re.S)
        day = re.search(r'datetime="(\d{4}-\d{2}-\d{2})"', block)
        if not title or not day:
            continue
        lines = [x for x in (clean(p) for p in re.split(r"<br\s*/?>", title.group(1))) if x]
        if not lines:
            continue
        name, sub = lines[0], " ".join(lines[1:])
        sub = re.sub(r"\s*(?:vs\.?|ＶＳ|ｖｓ|VS)\s*", " vs ", sub)
        start, opening = hhmm(block, "開始時間"), hhmm(block, "開場時間")
        if not sub and opening:
            sub = "開場 " + opening
        yield day.group(1), {"time": start, "name": name, "sub": sub}


def main():
    today = datetime.now(JST).date()
    urls = [BASE + "index.html"]
    y, m = today.year, today.month
    for _ in range(MONTHS_AHEAD):
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        urls.append(BASE + "%d%02d.html" % (y, m))
    days = {}
    for i, url in enumerate(urls):
        try:
            page = fetch(url)
        except urllib.error.URLError as e:
            if i == 0:
                sys.exit(f"failed to fetch {url}: {e}")
            print("skip", url, e)
            continue
        if i == 0 and "のイベント" not in page:
            sys.exit("unexpected page: " + url)
        for d, ev in parse(page):
            if d >= today.isoformat() and ev not in days.setdefault(d, []):
                days[d].append(ev)
    days = {d: sorted(days[d], key=lambda e: e["time"] or "99") for d in sorted(days) if days[d]}
    out = {"source": BASE, "updated": datetime.now(JST).isoformat(timespec="seconds"), "days": days}
    # 画面は updated で鮮度を判定するため、毎回書き換える
    with open("rugby.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"rugby.json: wrote {len(days)} days")


if __name__ == "__main__":
    main()
