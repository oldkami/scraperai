from .base_scraper import BaseScraper
from pydantic import BaseModel
# from pydantic_ai import Agent
from deep_translator import GoogleTranslator
import re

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
    case_pack: int = 1
    case_weight: float = 0.0
    case_length: float = 0.0
    case_width: float = 0.0
    case_height: float = 0.0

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

def translate_to_spanish(text):
    if text and text != 'N/A':
        try:
            return translator.translate(text)
        except:
            return text
    return text

class WincousScraper(BaseScraper):
    def extract_data(self, soup):
        products = []
        for product in soup.find_all('li', class_='grid__item'):
            # Extract title from img alt
            img = product.find('img')
            name = img.get('alt', 'N/A') if img else 'N/A'
            # Extract SKU from title
            sku = name.split(' - ')[0] if ' - ' in name else name
            # Extract price: find text containing '$'
            price_element = product.find(text=lambda text: text and '$' in text)
            price = price_element.strip() if price_element else 'N/A'
            # Handle images
            images = []
            for img in product.find_all('img'):
                src = img.get('src')
                if src:
                    if src.startswith('http'):
                        full_url = src
                    elif src.startswith('//'):
                        full_url = 'https:' + src
                    elif src.startswith('/'):
                        full_url = 'https://www.wincous.com' + src
                    else:
                        full_url = 'https://www.wincous.com/' + src
                    images.append(full_url)
            images_str = '|'.join(images)
            # Add description from card__content
            description = 'N/A'
            card_content = product.find(class_='card__content')
            if card_content:
                description = card_content.get_text(strip=True)
            # Extract product link
            link_elem = product.find('a')
            if link_elem and link_elem.get('href'):
                href = link_elem['href']
                if href.startswith('http'):
                    url = href
                elif href.startswith('/'):
                    url = 'https://www.wincous.com' + href
                else:
                    url = 'https://www.wincous.com/' + href
            else:
                url = self.url  # base URL if no link

            # Use PydanticAI to parse specs from description
            # Commented out due to import issues
            parsed = ParsedData()

            # Fetch individual product page and parse case data directly
            try:
                product_html = self.get_page(url)
                if product_html:
                    product_soup = self.parse_html(product_html)
                    table = product_soup.select_one('.tfg-product-case-specifications li:nth-of-type(2) .rte table')
                    if table:
                        # case_pack from tr:nth-child(2) td
                        tr2 = table.select_one('tr:nth-child(2)')
                        if tr2:
                            td = tr2.select_one('td')
                            if td:
                                text = td.get_text(strip=True)
                                case_pack = int(text) if text.isdigit() else 1
                            else:
                                case_pack = 1
                        else:
                            case_pack = 1
                        # case_weight_kg from tr:nth-child(4) td:nth-child(3), remove 'kg', convert to float
                        tr4 = table.select_one('tr:nth-child(4)')
                        if tr4:
                            td3 = tr4.select_one('td:nth-child(3)')
                            if td3:
                                text = td3.get_text(strip=True).replace('kg', '').strip()
                                case_weight_kg = float(text) if text.replace('.', '').replace('-', '').isdigit() else 0.0
                            else:
                                case_weight_kg = 0.0
                        else:
                            case_weight_kg = 0.0
                        # case_length_cm from tr:nth-child(5) td:nth-child(3)
                        tr5 = table.select_one('tr:nth-child(5)')
                        if tr5:
                            td3 = tr5.select_one('td:nth-child(3)')
                            if td3:
                                text = td3.get_text(strip=True)
                                match = re.search(r'([\d.]+)', text)
                                case_length_cm = float(match.group(1)) if match else 0.0
                            else:
                                case_length_cm = 0.0
                        else:
                            case_length_cm = 0.0
                        # case_width_cm from tr:nth-child(6) td:nth-child(3)
                        tr6 = table.select_one('tr:nth-child(6)')
                        if tr6:
                            td3 = tr6.select_one('td:nth-child(3)')
                            if td3:
                                text = td3.get_text(strip=True)
                                match = re.search(r'([\d.]+)', text)
                                case_width_cm = float(match.group(1)) if match else 0.0
                            else:
                                case_width_cm = 0.0
                        else:
                            case_width_cm = 0.0
                        # case_height_cm from tr:nth-child(7) td:nth-child(3)
                        tr7 = table.select_one('tr:nth-child(7)')
                        if tr7:
                            td3 = tr7.select_one('td:nth-child(3)')
                            if td3:
                                text = td3.get_text(strip=True)
                                match = re.search(r'([\d.]+)', text)
                                case_height_cm = float(match.group(1)) if match else 0.0
                            else:
                                case_height_cm = 0.0
                        else:
                            case_height_cm = 0.0
                        # Set to parsed
                        parsed.case_pack = case_pack
                        parsed.case_weight = case_weight_kg
                        parsed.case_length = case_length_cm
                        parsed.case_width = case_width_cm
                        parsed.case_height = case_height_cm
            except Exception as e:
                print(f"Direct extraction failed for case data: {e}, using defaults")

            # Adjust titles if case_pack > 1
            if parsed.case_pack > 1:
                name += f" (Case of {parsed.case_pack})"
                title_es = translate_to_spanish(name)  # re-translate with appended
            else:
                title_es = translate_to_spanish(name)

            # Set weights and dimensions based on case data
            if parsed.case_weight > 0:
                package_weight_final = parsed.case_weight
                item_weight = parsed.case_weight / parsed.case_pack if parsed.case_pack > 1 else parsed.case_weight
            else:
                item_weight = parsed.item_weight
                shipping_weight = parsed.shipping_weight
                package_weight = parsed.package_weight
                if item_weight > 0:
                    package_weight_final = item_weight
                elif shipping_weight > 0:
                    package_weight_final = shipping_weight
                elif package_weight > 0:
                    package_weight_final = package_weight
                else:
                    package_weight_final = 0.0

            if parsed.case_length > 0:
                package_length = parsed.case_length
                item_length = parsed.case_length / parsed.case_pack if parsed.case_pack > 1 else parsed.case_length
            else:
                package_length = parsed.package_length
                item_length = parsed.item_length

            if parsed.case_width > 0:
                package_width = parsed.case_width
                item_width = parsed.case_width / parsed.case_pack if parsed.case_pack > 1 else parsed.case_width
            else:
                package_width = parsed.package_width
                item_width = parsed.item_width

            if parsed.case_height > 0:
                package_height = parsed.case_height
                item_height = parsed.case_height / parsed.case_pack if parsed.case_pack > 1 else parsed.case_height
            else:
                package_height = parsed.package_height
                item_height = parsed.item_height

            color = parsed.color or 'N/A'
            brand = parsed.brand or 'N/A'
            materials = parsed.materials or 'N/A'

            description_es = translate_to_spanish(description)
            features_en = description  # Use description as features
            features_es = description_es

            # Create product dict
            product_dict = {
                'title': title_es,
                'TitleEn': name,
                'description': description_es,
                'Item_weight': item_weight,
                'Package_weight': package_weight_final,
                'Item_length': item_length,
                'Item_width': item_width,
                'Item_height': item_height,
                'Package_length': package_length,
                'Package_width': package_width,
                'Package_height': package_height,
                'color': color,
                'brand': brand,
                'quantity': 5,
                'prime': False,
                'price': price,
                'Features': features_es,
                'FeaturesEn': features_en,
                'materials': materials,
                'Code': sku,
                'Parent_code': '',
                'Seller_sku': sku,
                'Provider_sku': sku,
                'Upc': '',
                'DeliveryDays': 0,
                'Url': url,
                'Images': images_str
            }
            products.append(product_dict)
        return products