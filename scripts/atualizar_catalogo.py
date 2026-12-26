#!/usr/bin/env python3
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYLISTS_FILE = os.path.join(ROOT_DIR, "playlists.json")
CATALOG_FILE = os.path.join(ROOT_DIR, "catalogo.json")
MAX_PER_PLAYLIST = 200


def extract_playlist_id(raw_value: str) -> str:
    val = (raw_value or "").strip()
    if not val or val.startswith("COLE_AQUI"):
        return ""
    if "list=" in val:
        parsed = urllib.parse.urlparse(val)
        qs = urllib.parse.parse_qs(parsed.query)
        if "list" in qs and qs["list"]:
            return qs["list"][0].strip()
    match = re.search(r"(?:PL|UU|FL|RD|OLAK5uy_)[A-Za-z0-9_-]{10,}", val)
    return match.group(0) if match else val


def api_get(endpoint: str, params: dict) -> dict:
    query = urllib.parse.urlencode(params)
    url = f"https://www.googleapis.com/youtube/v3/{endpoint}?{query}"
    req = urllib.request.Request(url, headers={"User-Agent": "KaraokeBox-Updater/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="ignore")
        print(f"Erro HTTP {err.code} em {endpoint}: {body}", file=sys.stderr)
        return {}
    except Exception as err:
        print(f"Erro de rede em {endpoint}: {err}", file=sys.stderr)
        return {}


def fetch_playlist_video_ids(playlist_id: str, api_key: str) -> list:
    video_ids = []
    page_token = ""
    while len(video_ids) < MAX_PER_PLAYLIST:
        params = {
            "part": "contentDetails",
            "playlistId": playlist_id,
            "maxResults": 50,
            "key": api_key,
        }
        if page_token:
            params["pageToken"] = page_token
        data = api_get("playlistItems", params)
        items = data.get("items", [])
        if not items:
            break
        for item in items:
            vid = item.get("contentDetails", {}).get("videoId")
            if vid:
                video_ids.append(vid)
        page_token = data.get("nextPageToken", "")
        if not page_token:
            break
    return video_ids[:MAX_PER_PLAYLIST]


def parse_iso_duration(iso_str: str) -> str:
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_str or "")
    if not match:
        return ""
    h = int(match.group(1) or 0)
    m = int(match.group(2) or 0)
    s = int(match.group(3) or 0)
    return f"{h * 60 + m}:{s:02d}"


def fetch_embeddable_videos(video_ids: list, api_key: str) -> list:
    valid_songs = []
    seen = set()
    unique_ids = []
    for vid in video_ids:
        if vid not in seen:
            seen.add(vid)
            unique_ids.append(vid)

    for i in range(0, len(unique_ids), 50):
        chunk = unique_ids[i : i + 50]
        data = api_get(
            "videos",
            {
                "part": "snippet,status,contentDetails",
                "id": ",".join(chunk),
                "key": api_key,
            },
        )
        for item in data.get("items", []):
            status = item.get("status", {})
            snippet = item.get("snippet", {})
            content = item.get("contentDetails", {})

            if not status.get("embeddable", False):
                continue
            if status.get("privacyStatus") == "private":
                continue

            vid = item.get("id", "")
            title = re.sub(r"\s+", " ", (snippet.get("title", "") or "").strip())
            if not vid or not title or title.lower() in ("private video", "deleted video"):
                continue

            valid_songs.append(
                {
                    "id": vid,
                    "title": title,
                    "channel": snippet.get("channelTitle", ""),
                    "duration": parse_iso_duration(content.get("duration", "")),
                }
            )
    return valid_songs


def main() -> int:
    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        print("ERRO: Variável YOUTUBE_API_KEY não configurada.", file=sys.stderr)
        return 1

    with open(PLAYLISTS_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)

    genres_out = []
    songs_out = []

    for genre in config.get("generos", []):
        gid = genre.get("id", "").strip()
        nome = genre.get("nome", gid).strip()
        emoji = genre.get("emoji", "🎵").strip()
        if not gid:
            continue

        genres_out.append({"id": gid, "nome": nome, "emoji": emoji})

        all_vids = []
        for raw_pl in genre.get("playlists", []):
            pl_id = extract_playlist_id(raw_pl)
            if not pl_id:
                continue
            print(f"[{nome}] Lendo playlist {pl_id}...")
            vids = fetch_playlist_video_ids(pl_id, api_key)
            print(f"  -> {len(vids)} vídeos encontrados")
            all_vids.extend(vids)

        valid = fetch_embeddable_videos(all_vids, api_key)
        print(f"[{nome}] {len(valid)} vídeos liberados para tocar na TV.")

        for song in valid:
            song["genre"] = gid
            songs_out.append(song)

    output = {
        "updatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "totalSongs": len(songs_out),
        "genres": genres_out,
        "songs": songs_out,
    }

    with open(CATALOG_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Concluído! Total de {len(songs_out)} músicas salvas em catalogo.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
