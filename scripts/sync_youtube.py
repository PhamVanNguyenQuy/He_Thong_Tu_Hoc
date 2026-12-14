#!/usr/bin/env python3
"""
Tự động quét kênh YouTube và cập nhật data/videos.json trên GitHub Pages.
- Chế độ 1 (Đầy đủ 100% video trên kênh): Đặt Secret YOUTUBE_API_KEY + YOUTUBE_CHANNEL_ID.
- Chế độ 2 (Không cần API Key — dùng RSS công khai): Chỉ cần điền channelId trong data/channel_config.json hoặc Secret YOUTUBE_CHANNEL_ID.
"""
import os
import re
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "data" / "channel_config.json"
OUT_PATH = ROOT / "data" / "videos.json"

DAY_REGEX = re.compile(r"(?:ngày|ngay|day|bài|bai)\s*0*(\d{1,4})", re.IGNORECASE)

def load_json(path: Path, default: dict) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return dict(default)

def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "GitHubActions-YouTubeSync/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))

def sync_via_api(api_key: str, channel_id: str, existing: dict) -> tuple[dict, str, str]:
    videos = dict(existing.get("videos", {}))
    ch_name = existing.get("channelName", "")
    ch_url = existing.get("channelUrl", f"https://www.youtube.com/channel/{channel_id}?sub_confirmation=1")

    # 1. Lấy thông tin kênh + uploads playlist
    ch_api = (
        "https://www.googleapis.com/youtube/v3/channels?"
        + urllib.parse.urlencode({"part": "snippet,contentDetails", "id": channel_id, "key": api_key})
    )
    ch_data = fetch_json(ch_api)
    items = ch_data.get("items", [])
    if not items:
        raise RuntimeError(f"Không tìm thấy kênh YouTube với ID: {channel_id}")
    ch = items[0]
    snippet = ch.get("snippet", {})
    ch_name = snippet.get("title") or ch_name
    custom = snippet.get("customUrl", "")
    if custom:
        handle = custom if custom.startswith("@") else f"@{custom}"
        ch_url = f"https://www.youtube.com/{handle}?sub_confirmation=1"
    else:
        ch_url = f"https://www.youtube.com/channel/{channel_id}?sub_confirmation=1"

    uploads_id = ch.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads_id:
        return videos, ch_name, ch_url

    # 2. Quét toàn bộ video công khai trong playlist uploads
    page_token = ""
    for _ in range(50):  # tối đa 2.500 video
        params = {"part": "snippet,status", "playlistId": uploads_id, "maxResults": 50, "key": api_key}
        if page_token:
            params["pageToken"] = page_token
        pl_url = "https://www.googleapis.com/youtube/v3/playlistItems?" + urllib.parse.urlencode(params)
        pl = fetch_json(pl_url)
        for it in pl.get("items", []):
            privacy = (it.get("status") or {}).get("privacyStatus", "")
            if privacy and privacy != "public":
                continue
            sn = it.get("snippet") or {}
            title = sn.get("title", "")
            vid = (sn.get("resourceId") or {}).get("videoId", "")
            m = DAY_REGEX.search(title)
            if m and vid:
                day_key = str(int(m.group(1)))
                videos[day_key] = {
                    "id": vid,
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "title": title
                }
        page_token = pl.get("nextPageToken", "")
        if not page_token:
            break
    return videos, ch_name, ch_url

def sync_via_rss(channel_id: str, existing: dict) -> tuple[dict, str, str]:
    videos = dict(existing.get("videos", {}))
    ch_name = existing.get("channelName", "")
    ch_url = f"https://www.youtube.com/channel/{channel_id}?sub_confirmation=1"

    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={urllib.parse.quote(channel_id)}"
    req = urllib.request.Request(rss_url, headers={"User-Agent": "GitHubActions-YouTubeRSS/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    title_el = root.find("atom:title", ns)
    if title_el is not None and title_el.text:
        ch_name = title_el.text.strip()
    for entry in root.findall("atom:entry", ns):
        vid_el = entry.find("yt:videoId", ns)
        t_el = entry.find("atom:title", ns)
        if vid_el is None or t_el is None:
            continue
        vid = (vid_el.text or "").strip()
        title = (t_el.text or "").strip()
        m = DAY_REGEX.search(title)
        if m and vid:
            day_key = str(int(m.group(1)))
            videos[day_key] = {
                "id": vid,
                "url": f"https://www.youtube.com/watch?v={vid}",
                "title": title
            }
    return videos, ch_name, ch_url

def main():
    cfg = load_json(CFG_PATH, {})
    existing = load_json(OUT_PATH, {"videos": {}})

    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    channel_id = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip() or str(cfg.get("channelId", "")).strip()

    if not channel_id or "DAN_YOUTUBE" in channel_id:
        print("Chưa cấu hình YOUTUBE_CHANNEL_ID (trong GitHub Secrets hoặc data/channel_config.json). Bỏ qua lượt quét này.")
        return

    if api_key:
        print(f"Đang quét toàn bộ kênh {channel_id} qua YouTube Data API v3...")
        videos, ch_name, ch_url = sync_via_api(api_key, channel_id, existing)
    else:
        print(f"Chưa có YOUTUBE_API_KEY -> quét video mới công khai qua YouTube RSS cho kênh {channel_id}...")
        videos, ch_name, ch_url = sync_via_rss(channel_id, existing)

    vn_tz = timezone(timedelta(hours=7))
    now_str = datetime.now(vn_tz).strftime("%Y-%m-%d %H:%M:%S GMT+7")
    sorted_videos = {k: videos[k] for k in sorted(videos.keys(), key=lambda x: int(x))}

    result = {
        "updatedAt": now_str,
        "channelName": ch_name or cfg.get("channelName", ""),
        "channelUrl": ch_url or cfg.get("channelUrl", "https://www.youtube.com/"),
        "totalPublicVideos": len(sorted_videos),
        "videos": sorted_videos
    }
    OUT_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Đã đồng bộ xong {len(sorted_videos)} video công khai lúc {now_str}.")

if __name__ == "__main__":
    main()
