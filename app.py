from fastapi import FastAPI, HTTPException
from scraper.webstaurantstore_scraper import WebstaurantstoreScraper
from scraper.wincous_scraper import WincousScraper
import json
import os
import asyncio

app = FastAPI()

# Lock to prevent concurrent writes to output.json
file_lock = asyncio.Lock()

@app.post("/scrape")
async def scrape_url(url: str):
    # Detect scraper based on URL
    if 'webstaurantstore.com' in url:
        scraper_class = WebstaurantstoreScraper
    elif 'wincous.com' in url:
        scraper_class = WincousScraper
    elif 'getserveware.com' in url:
        raise HTTPException(status_code=400, detail="Getserveware scraper is not working correctly")
    else:
        raise HTTPException(status_code=400, detail="Unsupported URL domain")

    # Instantiate scraper
    scraper = scraper_class(url)

    # Scrape
    try:
        results = scraper.scrape()
        if results is None:
            raise HTTPException(status_code=500, detail="Scraping failed")

        # Save to output.json with thread safety
        output_path = 'data/output.json'
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        async with file_lock:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=4)

        return {"message": "Scraping completed", "results_count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)