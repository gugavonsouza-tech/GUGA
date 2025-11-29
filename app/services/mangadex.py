# app/services/mangadex.py
import httpx

BASE_URL = "https://api.mangadex.org"

async def get_latest_chapter(manga_id: str):
    url = f"{BASE_URL}/manga/{manga_id}/feed?translatedLanguage[]=pt-br&order[chapter]=desc&limit=1"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        data = response.json()
        if data["result"] != "ok":
            return None
        if len(data["data"]) == 0:
            return None

        return data["data"][0]
