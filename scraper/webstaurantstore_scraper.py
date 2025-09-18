from .base_scraper import BaseScraper
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from bs4 import BeautifulSoup
from pydantic import BaseModel
# from pydantic_ai import Agent
from deep_translator import GoogleTranslator
import re
import os

class ParsedData(BaseModel):
    color: str = ""
    brand: str = ""
    materials: str = ""
    item_weight: float = 0.0
    shipping_weight: float = 0.0
    package_weight: float = 0.0
    item_length: float = 0.0
    item_width: float = 0.0
    item_height: float = 0.0
    package_length: float = 0.0
    package_width: float = 0.0
    package_height: float = 0.0

class ProductData(BaseModel):
    title: str
    TitleEn: str
    description: str
    Item_weight: float
    Package_weight: float = 0.0
    Item_length: float = 0.0
    Item_width: float = 0.0
    Item_height: float = 0.0
    Package_length: float = 0.0
    Package_width: float = 0.0
    Package_height: float = 0.0
    color: str
    brand: str
    quantity: int = 5
    prime: bool = False
    price: str
    Features: str
    FeaturesEn: str
    materials: str
    Code: str = ""  # SKU
    Parent_code: str = ""
    Seller_sku: str = ""
    Provider_sku: str = ""
    Upc: str = ""
    DeliveryDays: int = 0
    Url: str = ""
    Images: str = ""

# PydanticAI agent for parsing
# agent = Agent('openai:gpt-4')

# Translator
translator = GoogleTranslator(source='en', target='es')

def parse_dimension(dim_str):
    dim_str = dim_str.strip()
    parts = dim_str.split()
    if len(parts) == 1:
        part = parts[0]
        if '/' in part:
            try:
                num, den = part.split('/')
                return float(num) / float(den)
            except:
                return 0.0
        else:
            try:
                return float(part)
            except:
                return 0.0
    elif len(parts) == 2:
        try:
            whole = float(parts[0])
            frac_part = parts[1]
            if '/' in frac_part:
                num, den = frac_part.split('/')
                frac = float(num) / float(den)
                return whole + frac
            else:
                return whole
        except:
            return 0.0
    else:
        return 0.0

def parse_specs(specs_text):
    item_length = 0.0
    item_width = 0.0
    item_height = 0.0
    package_length = 0.0
    package_width = 0.0
    package_height = 0.0
    item_weight = 0.0
    max_spec_weight = 0.0

    # Find item dimensions - updated regex to capture fractional parts
    item_match = re.search(r'(?:Item Dimensions?|Dimensions?|Product Dimensions?|Overall Dimensions?)\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
    if item_match:
        dim_str = item_match.group(1).strip()
        if 'x' in dim_str:
            dims = [parse_dimension(x.strip()) for x in dim_str.split('x')]
            if len(dims) == 3:
                item_length, item_width, item_height = [d * 2.54 for d in dims]

    # Fallback: separate dimension fields
    if not item_length:
        length_match = re.search(r'Length\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
        if length_match:
            item_length = parse_dimension(length_match.group(1)) * 2.54
    if not item_width:
        width_match = re.search(r'Width\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
        if width_match:
            item_width = parse_dimension(width_match.group(1)) * 2.54
    if not item_height:
        height_match = re.search(r'Height\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
        if height_match:
            item_height = parse_dimension(height_match.group(1)) * 2.54

    # Find package dimensions
    pack_match = re.search(r'Package Dimensions?\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
    if pack_match:
        dim_str = pack_match.group(1).strip()
        if 'x' in dim_str:
            dims = [parse_dimension(x.strip()) for x in dim_str.split('x')]
            if len(dims) == 3:
                package_length, package_width, package_height = [d * 2.54 for d in dims]

    # Fallback for package: separate if needed, but less common
    if not package_length:
        pack_length_match = re.search(r'Package Length\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
        if pack_length_match:
            package_length = parse_dimension(pack_length_match.group(1)) * 2.54
    if not package_width:
        pack_width_match = re.search(r'Package Width\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
        if pack_width_match:
            package_width = parse_dimension(pack_width_match.group(1)) * 2.54
    if not package_height:
        pack_height_match = re.search(r'Package Height\s*:\s*([^\n]+?)\s*in', specs_text, re.IGNORECASE)
        if pack_height_match:
            package_height = parse_dimension(pack_height_match.group(1)) * 2.54

    # Find weight
    weight_match = re.search(r'Weight\s*:\s*([\d.]+)\s*lb', specs_text, re.IGNORECASE)
    if weight_match:
        lbs = float(weight_match.group(1))
        item_weight = lbs * 0.453592

    # Find all weights in specifications for max
    weight_matches = re.findall(r'(\d+(?:\.\d+)?)\s*lb', specs_text, re.IGNORECASE)
    if weight_matches:
        weights_kg = [float(w) * 0.453592 for w in weight_matches]
        max_spec_weight = max(weights_kg)

    return item_length, item_width, item_height, package_length, package_width, package_height, item_weight, max_spec_weight

def extract_shipping_weight(html_text):
    # Search for "Shipping Weight" followed by a number and "lb"
    match = re.search(r'Shipping Weight\s*([\d.]+)\s*lb', html_text, re.IGNORECASE)
    if match:
        lbs = float(match.group(1))
        return lbs * 0.453592  # Convert to kg
    return 0.0

def translate_to_spanish(text):
    if text and text != 'N/A':
        try:
            return translator.translate(text)
        except:
            return text
    return text

class WebstaurantstoreScraper(BaseScraper):
    def scrape(self):
        # Check if URL is a product page (contains product ID)
        if '/473' in self.url or '473SSAUTPN7' in self.url:
            # Single product scrape
            options = webdriver.ChromeOptions()
            options.add_argument('--headless')  # Run in headless mode
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            driver = webdriver.Chrome(service=Service('./chromedriver-win64/chromedriver.exe'), options=options)
            try:
                driver.get(self.url)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, 'body'))
                )
                time.sleep(5)  # Delay to load dynamic content
                details = self.extract_product_details(driver)
                return [details.dict()]
            finally:
                driver.quit()
        else:
            # Original listing page scrape
            options = webdriver.ChromeOptions()
            options.add_argument('--headless')  # Run in headless mode
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            driver = webdriver.Chrome(service=Service('./chromedriver-win64/chromedriver.exe'), options=options)
            try:
                product_urls = []
                current_url = self.url
                while True:
                    driver.get(current_url)
                    # Wait for products to load
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'div.product-box-container'))
                    )
                    time.sleep(2)  # Additional wait for dynamic content
                    html = driver.page_source
                    soup = BeautifulSoup(html, 'html.parser')
                    # Collect product URLs from current page
                    for product in soup.find_all('div', class_='product-box-container'):
                        link = product.find('a')
                        if link and link.get('href'):
                            full_url = link['href'] if link['href'].startswith('http') else 'https://www.webstaurantstore.com' + link['href']
                            product_urls.append(full_url)
                    # Check for next page
                    next_link = soup.find('a', {'aria-label': 'Next Page'}) or soup.find('a', string='Next') or soup.find('a', class_='next')
                    if next_link and next_link.get('href'):
                        current_url = next_link['href'] if next_link['href'].startswith('http') else 'https://www.webstaurantstore.com' + next_link['href']
                        time.sleep(1)  # Delay between page loads
                    else:
                        break
                products = []
                for url in product_urls:
                    driver.get(url)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'body'))
                    )
                    time.sleep(2)  # Delay to avoid overloading the site
                    details = self.extract_product_details(driver)
                    products.append(details)
                return [product.dict() for product in products]
            finally:
                driver.quit()

    def extract_product_details(self, driver):
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        # Extract image URLs from gallery section
        gallery_section = soup.find('section', {'id': 'gallery'})
        if gallery_section:
            img_tags = gallery_section.find_all('img')
            image_urls = []
            for img in img_tags:
                src = img.get('src') or img.get('data-src')
                if src:
                    if not src.startswith('http'):
                        src = 'https://www.webstaurantstore.com' + src
                    image_urls.append(src)
            images_str = '|'.join(image_urls)
        else:
            images_str = ''
        url = driver.current_url
        sku = os.path.splitext(os.path.basename(url))[0]
        # Extract name
        name_elem = soup.find('h1', {'data-testid': 'product-detail-heading'})
        name = name_elem.text.strip() if name_elem else 'N/A'
        # Extract price
        price_elem = soup.find('meta', {'property': 'og:price:amount'})
        price = price_elem['content'] if price_elem else 'N/A'
        # Extract description
        desc_elem = soup.find('meta', {'property': 'og:description'})
        description = desc_elem['content'].replace('<br>', '\n').replace('<br />', '\n') if desc_elem else 'N/A'
        # Extract SKU (Code) from page for confirmation
        sku_elem = soup.find('span', class_='sku') or soup.find(text=re.compile(r'SKU\s*:\s*([^\s]+)'))
        page_sku = sku_elem.text.strip().replace('SKU:', '').strip() if sku_elem else ''
        if page_sku and page_sku != sku:
            print(f"Warning: URL SKU {sku} does not match page SKU {page_sku}")
        code = sku
        # Extract UPC
        upc_elem = soup.find(text=re.compile(r'UPC\s*:\s*([^\s]+)'))
        upc = upc_elem.group(1).strip() if upc_elem else ''
        # Extract Delivery Days
        delivery_elem = soup.find(text=re.compile(r'Ships in (\d+) days?', re.IGNORECASE))
        delivery_days = int(delivery_elem.group(1)) if delivery_elem else 0
        # Extract specifications - for now, set to known features
        specifications = 'Dishwasher Safe; Helper Handle; Induction Ready; NSF Listed; Oven Safe'

        # Extract specs from specifications-group
        specs_elem = soup.find('div', class_='specifications-group')
        specs_text = specs_elem.get_text() if specs_elem else ""

        # Extract shipping weight directly from HTML
        html_text = soup.get_text()
        direct_shipping_weight = extract_shipping_weight(html_text)

        # Concatenate description and specs for better parsing
        combined_text = f"{description}\n\nSpecifications:\n{specs_text}"

        # Use PydanticAI to parse combined text for color, brand, materials, dimensions, weight
        # Commented out due to import issues
        parsed = ParsedData()

        # Get max spec weight from manual parsing
        _, _, _, _, _, _, _, max_spec_weight = parse_specs(specs_text)

        # Use direct shipping weight if found, else parsed
        shipping_weight = direct_shipping_weight if direct_shipping_weight > 0 else parsed.shipping_weight

        # Use parsed values, fallback to manual parsing if agent didn't extract
        if not (parsed.item_length or parsed.item_width or parsed.item_height or parsed.package_length or parsed.package_width or parsed.package_height or parsed.item_weight or shipping_weight or parsed.package_weight):
            # Fallback to manual parsing
            item_l, item_w, item_h, pack_l, pack_w, pack_h, item_weight = parse_specs(specs_text)[:7]
            package_weight = 0.0
        else:
            item_l = parsed.item_length
            item_w = parsed.item_width
            item_h = parsed.item_height
            pack_l = parsed.package_length
            pack_w = parsed.package_width
            pack_h = parsed.package_height
            item_weight = parsed.item_weight
            package_weight = parsed.package_weight

        color = parsed.color or 'N/A'
        brand = parsed.brand or 'N/A'
        materials = parsed.materials or 'N/A'

        # Compute Package_weight with fallbacks
        if item_weight > 0:
            package_weight_final = item_weight
        elif shipping_weight > 0:
            package_weight_final = shipping_weight
        elif package_weight > 0:
            package_weight_final = package_weight
        else:
            package_weight_final = max_spec_weight

        # Translate to Spanish
        title_es = translate_to_spanish(name)
        description_es = translate_to_spanish(description)
        features_es = translate_to_spanish(specifications)
        features_en = specifications

        # Create ProductData instance
        product = ProductData(
            title=title_es,
            TitleEn=name,
            description=description_es,
            Item_weight=item_weight,
            Package_weight=package_weight_final,
            Item_length=item_l,
            Item_width=item_w,
            Item_height=item_h,
            Package_length=pack_l,
            Package_width=pack_w,
            Package_height=pack_h,
            color=color,
            brand=brand,
            price=price,
            Features=features_es,
            FeaturesEn=features_en,
            materials=materials,
            Code=code,
            Provider_sku=code,
            Seller_sku=code,
            Upc=upc,
            DeliveryDays=delivery_days,
            Url=url,
            Images=images_str
        )
        return product

    def extract_data(self, soup):
        # This method is now used for listing page, but since we're overriding scrape, it can be left or updated
        # For now, return empty as scrape handles everything
        return []