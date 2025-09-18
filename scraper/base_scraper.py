import requests
from bs4 import BeautifulSoup
import time
import logging
import os
import urllib.parse

class BaseScraper:
    def __init__(self, url):
        self.url = url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        })
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def get_page(self, url=None, retries=3):
        if url is None:
            url = self.url
        api_key = os.getenv('SCRAPERAPI_API_KEY')
        if api_key:
            escaped_url = urllib.parse.quote(url)
            print(f"Escaped URL: {escaped_url}")
            url = f"https://api.scraperapi.com/?api_key={api_key}&url={escaped_url}&retry_404=true&country_code=us"
        for attempt in range(retries):
            try:
                response = self.session.get(url)
                response.raise_for_status()
                time.sleep(1)  # delay to be respectful
                return response.text
            except requests.RequestException as e:
                self.logger.error(f"Attempt {attempt+1} failed for {url}: {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)  # exponential backoff
        return None

    def parse_html(self, html):
        return BeautifulSoup(html, 'html.parser')

    def scrape(self):
        html = self.get_page()
        if html:
            soup = self.parse_html(html)
            return self.extract_data(soup)
        return None

    def extract_data(self, soup):
        # To be implemented by subclasses
        raise NotImplementedError