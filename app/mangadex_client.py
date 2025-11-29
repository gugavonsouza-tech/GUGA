import httpx
from typing import Dict, Any, List

API_BASE = "https://api.mangadex.org"

async def get_manga_feed(manga_id: str, translated_language: str = "en", limit: int = 20, offset: int = 0) -> Dict[str, Any]:
    url = f"{API_BASE}/manga/{manga_id}/feed"
    params = {
        "translatedLanguage[]": translated_language,
        "limit": limit,
        "offset": offset,
        "order[volume]": "desc",
        "order[chapters]": "desc"
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()

def parse_chapters_from_feed(feed_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    data = feed_json.get("data", [])
    chapters = []
    for item in data:
        chap_id = item.get("id")
        attrs = item.get("attributes", {})
        chapters.append({
            "chapter_id": chap_id,
            "chapter": attrs.get("chapter"),
            "title": attrs.get("title"),
            "translatedLanguage": attrs.get("translatedLanguage"),
            "publish_at": attrs.get("publishAt") or attrs.get("createdAt")
        })
    return chapters