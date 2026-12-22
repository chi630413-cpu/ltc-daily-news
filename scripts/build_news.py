import datetime
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

RSS_FEEDS = [
    ("衛福部新聞", "https://www.mohw.gov.tw/rss-16-1.html"),
    ("Google 新聞・長照", "https://news.google.com/rss/search?q=%E9%95%B7%E7%85%A7+OR+%E5%A4%B1%E6%99%BA+OR+1966&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
]
KEYWORDS = ["長照", "失智", "1966", "喘息", "輔具", "照服", "居服", "日照", "高齡", "老人", "交通接送"]

def clean_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()

def classify(title: str) -> str:
    if any(k in title for k in ["失智", "認知"]):
        return "失智照護"
    if "喘息" in title:
        return "喘息服務"
    if any(k in title for k in ["輔具", "科技", "智慧"]):
        return "輔具科技"
    if any(k in title for k in ["交通", "接送"]):
        return "交通接送"
    return "政策"

def fetch_items():
    items = []
    seen = set()
    for source_name, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for node in root.findall(".//item"):
                title = clean_text(node.findtext("title", ""))
                link = clean_text(node.findtext("link", ""))
                pub = clean_text(node.findtext("pubDate", ""))[:16]
                desc = clean_text(node.findtext("description", ""))
                if not title or not link or link in seen:
                    continue
                if not any(k in (title + desc) for k in KEYWORDS):
                    continue
                seen.add(link)
                summary = desc[:120] + ("..." if len(desc) > 120 else "")
                items.append({
                    "id": f"rss-{len(items)+1}",
                    "title": title,
                    "published_at": pub or "近期",
                    "category": classify(title),
                    "source": source_name,
                    "url": link,
                    "bullets": [summary or "請點擊閱讀原文查看完整說明。"],
                    "caregiver_impact": "建議比對家庭照護需求與 1966 最新公告。"
                })
                if len(items) >= 12:
                    return items
        except Exception as e:
            print(f"[WARN] {source_name} fetch failed: {e}")
    return items

def main():
    out_path = "data/news.json"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    old_data = {"updated_at": "", "items": []}
    if os.path.exists(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except Exception:
            pass

    new_items = fetch_items()
    if not new_items:
        print("[INFO] No new items fetched; keeping previous data/news.json")
        return

    now_tw = datetime.datetime.now(ZoneInfo("Asia/Taipei")).strftime("%Y-%m-%d %H:%M (UTC+8)")
    payload = {"updated_at": now_tw, "items": new_items}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[OK] Updated {out_path} with {len(new_items)} items")

if __name__ == "__main__":
    main()
