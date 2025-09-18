# ScraperAi

A web scraper API for restaurant supply websites using FastAPI.

## Usage

### Running the API

1. Activate the virtual environment:
   ```
   venv\Scripts\activate  # On Windows
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Run the API server:
   ```
   uvicorn app:app --host 0.0.0.0 --port 8000
   ```

### Scraping a URL

Send a POST request to `/scrape` with the URL to scrape:

```bash
curl -X POST "http://localhost:8000/scrape" \
     -H "Content-Type: application/json" \
     -d '{"url": "https://www.webstaurantstore.com/category/12345/some-category"}'
```

Or using Python requests:

```python
import requests

response = requests.post("http://localhost:8000/scrape", json={"url": "https://www.webstaurantstore.com/category/12345/some-category"})
print(response.json())
```

### Supported Sites

- webstaurantstore.com
- wincous.com

Note: getserveware.com scraper is currently not working and is skipped.

### Output

Scraped data is automatically saved to `data/output.json`. The API returns the number of items scraped.

## Dependencies

pip install -r requirements.txt