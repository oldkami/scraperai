from .base_scraper import BaseScraper
import json
from pydantic import BaseModel
# from pydantic_ai import Agent
from deep_translator import GoogleTranslator
import re
import logging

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
    upc: str = ""
    shape: str = ""
    diameter: float = 0.0
    barcode: str = ""
    case_cube: float = 0.0

# Translator
translator = GoogleTranslator(source='en', target='es')

# PydanticAI agent for parsing
# agent = Agent('openai:gpt-4')

def translate_to_spanish(text):
    if text and text != 'N/A':
        try:
            return translator.translate(text)
        except:
            return text
    return text

def parse_getserveware_specs(description):
    item_length = 0.0
    item_width = 0.0
    item_height = 0.0
    package_weight = 0.0
    item_weight = 0.0
    color = 'N/A'
    materials = 'N/A'
    upc = ''
    case_pack = 1
    features_en = ''

    # Extract dimensions
    length_match = re.search(r'Length\s*([\d.]+)\s*in\s*([\d.]+)\s*cm', description, re.IGNORECASE)
    if length_match:
        item_length = float(length_match.group(2))

    width_match = re.search(r'Width\s*([\d.]+)\s*in\s*([\d.]+)\s*cm', description, re.IGNORECASE)
    if width_match:
        item_width = float(width_match.group(2))

    height_match = re.search(r'Height\s*([\d.]+)\s*in\s*([\d.]+)\s*cm', description, re.IGNORECASE)
    if height_match:
        item_height = float(height_match.group(2))

    # Extract diameter (for pouches, etc.)
    diameter_match = re.search(r'([\d.]+)"?\s*(?:Top\s*)?Dia\.?', description, re.IGNORECASE)
    if diameter_match:
        dia = float(diameter_match.group(1))
        item_length = dia
        item_width = dia

    # Extract height from title
    height_match_title = re.search(r'([\d.]+)"?\s*Tall', description, re.IGNORECASE)
    if height_match_title:
        item_height = float(height_match_title.group(1))

    # Extract case weight
    case_weight_match = re.search(r'Case Weight\s*([\d.]+)\s*lbs\s*([\d.]+)\s*kg', description, re.IGNORECASE)
    if case_weight_match:
        package_weight = float(case_weight_match.group(2))

    # Extract case pack
    case_pack_match = re.search(r'Case Pack\s*(\d+)\s*Each', description, re.IGNORECASE)
    if case_pack_match:
        case_pack = int(case_pack_match.group(1))
    else:
        # Try from title
        pcs_match = re.search(r'(\d+)\s*pcs?\s*per\s*Case', description, re.IGNORECASE)
        if pcs_match:
            case_pack = int(pcs_match.group(1))

    if case_pack > 0 and package_weight > 0:
        item_weight = package_weight / case_pack

    # Extract color
    color_match = re.search(r'Color\s*(\w+(?:\s+\w+)?)', description, re.IGNORECASE)
    if color_match:
        color = color_match.group(1).strip()
    else:
        # Try from title
        color_match_title = re.search(r'\b(Clear|White|Black|Red|Blue|Green|Yellow|Orange|Purple|Pink|Brown|Gray|Silver|Gold)\b', description, re.IGNORECASE)
        if color_match_title:
            color = color_match_title.group(1).strip()

    # Extract materials
    material_match = re.search(r'Material\s*(\w+(?:\s+\w+)?)', description, re.IGNORECASE)
    if material_match:
        materials = material_match.group(1).strip()
    else:
        # Try from title
        material_match_title = re.search(r'\b(Plastic|Metal|Wood|Ceramic|Glass|Paper|Fabric|Leather|Rubber|Silicone)\b', description, re.IGNORECASE)
        if material_match_title:
            materials = material_match_title.group(1).strip()

    # Extract features_en
    features_match = re.search(r'(Dishwasher Safe[^,\n]*)', description, re.IGNORECASE)
    if features_match:
        features_en = features_match.group(1).strip()

    # Extract UPC/Barcode
    barcode_match = re.search(r'Barcode\s*(\d+)', description, re.IGNORECASE)
    if barcode_match:
        upc = barcode_match.group(1)

    return item_length, item_width, item_height, item_weight, package_weight, color, materials, upc, features_en

class GetservewareScraper(BaseScraper):
    def extract_data(self, soup):
        print(f"Debug: Starting extract_data for {self.url} - page fetched")
        specs_div = soup.find('div', class_='salsify-product-specifications')
        print(f"Extracting data for {self.url}, specs_div found: {specs_div is not None}, product in url: {'/product/' in self.url}")
        if '/product/' in self.url:
            print("Doing single product")
            # Single product page
            title_elem = soup.find('h1', class_='product_title')
            name = title_elem.get_text(strip=True) if title_elem else 'N/A'
            sku = name.split(' – ')[0] if ' – ' in name else 'N/A'
            desc_elem = soup.find('div', class_='woocommerce-product-details__short-description')
            description_en = desc_elem.get_text(strip=True) if desc_elem else 'N/A'
            images = []
            base_url = 'https://www.getserveware.com'
            for img in soup.find_all('img'):
                src = img.get('src')
                if src:
                    if src.startswith('/'):
                        full_url = base_url + src
                    else:
                        full_url = src
                    images.append(full_url)
            images_str = '|'.join(images)
            price = 'N/A'
            parsed = ParsedData()
            brand = ''
            if specs_div:
                specs_text = specs_div.get_text()
                try:
                    prompt = f"""Extract the following specifications from the text:

                    - materials (string)
                    - color (string)
                    - shape (string)
                    - diameter (float)
                    - height (float)
                    - barcode (string)
                    - case_pack (int)
                    - case_weight (float)
                    - case_length (float)
                    - case_width (float)
                    - case_height (float)
                    - case_cube (float)

                    Text: {specs_text}"""
                    # result = agent.run_sync(prompt, output_type=ParsedData, model_settings={'max_tokens': 2000})
                    # parsed = result.output
                    # logging.info(f"AI parsed specs for {name}: {parsed.dict()}")
                except Exception as e:
                    logging.error(f"AI parsing failed for {name}: {e}")
                    parsed = ParsedData()
            # Parse case_pack from title
            pcs_match = re.search(r'(\d+)\s*pcs?\s*per\s*Case', name, re.IGNORECASE)
            if pcs_match:
                parsed.case_pack = int(pcs_match.group(1))
                logging.info(f"Set case_pack to {parsed.case_pack} from title")
            # Parse specs from description
            item_l, item_w, item_h, item_weight, package_weight, color_regex, materials_regex, upc_regex, features_en = parse_getserveware_specs(description_en)
            # Use PydanticAI
            try:
                if description_en and description_en != 'N/A':
                    prompt_desc = f"""Extract the following information from the product description.

Extract:
- color (string)
- brand (string)
- materials (string)

Text: {description_en}"""
                    # result_desc = agent.run_sync(prompt_desc, output_type=ParsedData, model_settings={'max_tokens': 2000})
                    # ai_parsed = result_desc.output
                    # color_ai = ai_parsed.color
                    # brand_ai = ai_parsed.brand
                    # materials_ai = ai_parsed.materials
                    # logging.info(f"AI parsed for {name}: color={color_ai}, brand={brand_ai}, materials={materials_ai}")
            except Exception as e:
                logging.error(f"AI parsing failed for {name}: {e}")
                color_ai = ''
                brand_ai = ''
                materials_ai = ''
            # Brand fallback
            brand_match = re.search(r'(Cyclone|G\.E\.T)', name, re.IGNORECASE)
            brand = brand_ai or (brand_match.group(1) if brand_match else 'G.E.T.')
            # Adjust weights and dimensions
            if parsed.case_weight > 0:
                package_weight_final = parsed.case_weight
                item_weight = parsed.case_weight / parsed.case_pack if parsed.case_pack > 1 else parsed.case_weight
            else:
                package_weight_final = package_weight
            if parsed.case_length > 0:
                package_length = parsed.case_length
                item_length = parsed.case_length / parsed.case_pack if parsed.case_pack > 1 else parsed.case_length
            else:
                package_length = 0.0
                item_length = item_l
            if parsed.case_width > 0:
                package_width = parsed.case_width
                item_width = parsed.case_width / parsed.case_pack if parsed.case_pack > 1 else parsed.case_width
            else:
                package_width = 0.0
                item_width = item_w
            if parsed.case_height > 0:
                package_height = parsed.case_height
                item_height = parsed.case_height / parsed.case_pack if parsed.case_pack > 1 else parsed.case_height
            else:
                package_height = 0.0
                item_height = item_h
            # Use item dimensions from parsed
            if parsed.item_length > 0:
                item_length = parsed.item_length
            if parsed.item_width > 0:
                item_width = parsed.item_width
            if parsed.item_height > 0:
                item_height = parsed.item_height
            # Use color and materials
            color = parsed.color or color_ai or color_regex
            materials = parsed.materials or materials_ai or materials_regex
            upc = parsed.upc or upc_regex
            # Translate
            title = translate_to_spanish(name)
            description = translate_to_spanish(description_en)
            features = translate_to_spanish(features_en) if features_en else ''
            is_discontinued = 'descontinuado' in description.lower()
            # Create ProductData
            logging.info(f"Final for {name}: item_weight={item_weight}, package_weight={package_weight_final}, item_length={item_length}, item_width={item_width}, item_height={item_height}, package_length={package_length}, package_width={package_width}, package_height={package_height}, color={color}, materials={materials}, upc={upc}")
            product_data = ProductData(
                title=title,
                TitleEn=name,
                description=description,
                Item_weight=item_weight,
                Package_weight=parsed.case_weight,
                Item_length=item_length,
                Item_width=item_width,
                Item_height=item_height,
                Package_length=parsed.case_length,
                Package_width=parsed.case_width,
                Package_height=parsed.case_height,
                color=color,
                brand=brand,
                price=price,
                Features=features,
                FeaturesEn=features_en,
                materials=materials,
                quantity=0 if is_discontinued else 5,
                Code=sku,
                Provider_sku=sku,
                Seller_sku=sku,
                Upc=upc,
                Url=self.url,
                Images=images_str
            )
            products = [product_data.dict()]
        else:
            # Category page
            products = []
            category_parsed = ParsedData()
            if specs_div:
                tables = specs_div.find_all('table')
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        th = row.find('th')
                        if th:
                            label = th.get_text(strip=True).lower()
                            tds = row.find_all(['th', 'td'])
                            if tds:
                                value = tds[0].get_text(strip=True)
                                if 'case pack' in label:
                                    match = re.search(r'(\d+)', value)
                                    if match and 'case' not in value.lower():
                                        category_parsed.case_pack = int(match.group(1))
                                elif 'case weight' in label:
                                    match = re.search(r'([\d.]+)\s*kg', value)
                                    if match:
                                        category_parsed.case_weight = float(match.group(1))
                                    else:
                                        match = re.search(r'(\d+\.?\d*) ?lbs', value)
                                        if match:
                                            category_parsed.case_weight = float(match.group(1)) * 0.453592
                                elif 'case length' in label:
                                    match = re.search(r'([\d.]+)\s*cm', value)
                                    if match:
                                        category_parsed.case_length = float(match.group(1))
                                    else:
                                        match = re.search(r'(\d+\.?\d*) ?in', value)
                                        if match:
                                            category_parsed.case_length = float(match.group(1)) * 2.54
                                elif 'case width' in label:
                                    match = re.search(r'([\d.]+)\s*cm', value)
                                    if match:
                                        category_parsed.case_width = float(match.group(1))
                                    else:
                                        match = re.search(r'(\d+\.?\d*) ?in', value)
                                        if match:
                                            category_parsed.case_width = float(match.group(1)) * 2.54
                                elif 'case height' in label:
                                    match = re.search(r'([\d.]+)\s*cm', value)
                                    if match:
                                        category_parsed.case_height = float(match.group(1))
                                    else:
                                        match = re.search(r'(\d+\.?\d*) ?in', value)
                                        if match:
                                            category_parsed.case_height = float(match.group(1)) * 2.54
                                elif 'material' in label:
                                    category_parsed.materials = value
                                elif 'color' in label:
                                    category_parsed.color = value
                                elif 'diameter' in label:
                                    match = re.search(r'([\d.]+)\s*cm', value)
                                    if match:
                                        category_parsed.item_length = float(match.group(1))
                                        category_parsed.item_width = float(match.group(1))
                                    else:
                                        match = re.search(r'([\d.]+)\s*in', value)
                                        if match:
                                            dia_cm = float(match.group(1)) * 2.54
                                            category_parsed.item_length = dia_cm
                                            category_parsed.item_width = dia_cm
                                elif 'height' in label:
                                    match = re.search(r'([\d.]+)\s*cm', value)
                                    if match:
                                        category_parsed.item_height = float(match.group(1))
                                    else:
                                        match = re.search(r'([\d.]+)\s*in', value)
                                        if match:
                                            category_parsed.item_height = float(match.group(1)) * 2.54
                                elif 'width' in label:
                                    match = re.search(r'([\d.]+)\s*cm', value)
                                    if match:
                                        category_parsed.item_width = float(match.group(1))
                                    else:
                                        match = re.search(r'([\d.]+)\s*in', value)
                                        if match:
                                            category_parsed.item_width = float(match.group(1)) * 2.54
                                elif 'barcode' in label:
                                    category_parsed.upc = value
            for product in soup.find_all('li', class_=lambda x: x and 'product' in x):
                # Extract name and link
                title_elem = product.find('h2', class_=lambda x: x and 'product__title' in x)
            if title_elem:
                link_elem = title_elem.find('a')
                if link_elem:
                    name = link_elem.text.strip()
                    product_link = link_elem.get('href')
                    if product_link and not product_link.startswith('http'):
                        product_link = 'https://www.getserveware.com' + product_link
                else:
                    name = title_elem.text.strip()
                    product_link = None
            else:
                name = 'N/A'
                product_link = None
            sku = name.split(' – ')[0] if ' – ' in name else 'N/A'
            # Extract description
            desc_elem = product.find('div', class_=lambda x: x and 'excerpt' in x)
            description_en = desc_elem.find('p').text.strip() if desc_elem and desc_elem.find('p') else 'N/A'
            # Extract images
            images = []
            base_url = 'https://www.getserveware.com'
            for img in product.find_all('img'):
                src = img.get('src')
                if src:
                    if src.startswith('/'):
                        full_url = base_url + src
                    elif not src.startswith('http'):
                        full_url = base_url + '/' + src if not src.startswith('/') else base_url + src
                    else:
                        full_url = src
                    images.append(full_url)
            images_str = '|'.join(images)
            # Extract price (not present in category page, so empty)
            price = 'N/A'

            # Fetch individual product page and parse case data
            parsed = category_parsed.model_copy()
            brand = ''
            if product_link:
                try:
                    product_html = self.get_page(product_link)
                    if product_html:
                        product_soup = self.parse_html(product_html)
                        # Find the specifications table
                        specs_div = product_soup.find('div', class_='salsify-product-specifications')
                        if specs_div:
                            specs_text = specs_div.get_text()
                            try:
                                prompt = f"""Extract the following specifications from the text:

                                - materials (string)
                                - color (string)
                                - shape (string)
                                - diameter (float)
                                - height (float)
                                - barcode (string)
                                - case_pack (int)
                                - case_weight (float)
                                - case_length (float)
                                - case_width (float)
                                - case_height (float)
                                - case_cube (float)

                                Text: {specs_text}"""
                                # result = agent.run_sync(prompt, output_type=ParsedData, model_settings={'max_tokens': 2000})
                                # parsed = result.output
                                # logging.info(f"AI parsed specs for {name}: {parsed.dict()}")
                            except Exception as e:
                                logging.error(f"AI parsing failed for {name}: {e}")
                                parsed = category_parsed.model_copy()
                        logging.info(f"Extracted case data for {name}: pack={parsed.case_pack}, weight={parsed.case_weight}")
                        logging.info(f"Parsed data after table: {parsed.dict()}")
                    else:
                        # Fallback: parse specs from product title and description
                        product_title_elem = product_soup.find('h1', class_='product_title')
                        product_title = product_title_elem.get_text(strip=True) if product_title_elem else ''
                        product_desc_elem = product_soup.find('div', class_='woocommerce-product-details__short-description')
                        product_desc = product_desc_elem.get_text(strip=True) if product_desc_elem else ''
                        full_text = product_title + ' ' + product_desc
                        item_l, item_w, item_h, item_weight, package_weight, color_fallback, materials_fallback, upc_fallback, features_en = parse_getserveware_specs(full_text)
                        parsed.item_length = item_l
                        parsed.item_width = item_w
                        parsed.item_height = item_h
                        parsed.item_weight = item_weight
                        parsed.package_weight = package_weight
                        parsed.color = color_fallback
                        parsed.materials = materials_fallback
                        parsed.upc = upc_fallback
                        logging.info(f"Fallback parsed for {name}: length={item_l}, width={item_w}, height={item_h}, weight={item_weight}, color={color_fallback}, materials={materials_fallback}, upc={upc_fallback}")
                except Exception as e:
                    logging.error(f"Failed to fetch product page for {name}: {e}")

            # Parse specs from category description
            item_l, item_w, item_h, item_weight, package_weight, color_regex, materials_regex, upc_regex, features_en = parse_getserveware_specs(description_en)

            # Use PydanticAI to parse additional info from description
            try:
                if description_en and description_en != 'N/A':
                    prompt_desc = f"""Extract the following information from the product description.

Extract:
- color (string)
- brand (string)
- materials (string)

Text: {description_en}"""
                    # result_desc = agent.run_sync(prompt_desc, output_type=ParsedData, model_settings={'max_tokens': 2000})
                    # ai_parsed = result_desc.output
                    # color_ai = ai_parsed.color
                    # brand_ai = ai_parsed.brand
                    # materials_ai = ai_parsed.materials
                    # logging.info(f"AI parsed for {name}: color={color_ai}, brand={brand_ai}, materials={materials_ai}")
            except Exception as e:
                logging.error(f"AI parsing failed for {name}: {e}")
                color_ai = ''
                brand_ai = ''
                materials_ai = ''
            # Since AI is commented out, set to empty
            color_ai = ''
            brand_ai = ''
            materials_ai = ''
            # Since AI is commented out, set to empty
            color_ai = ''
            brand_ai = ''
            materials_ai = ''
            # Since AI is commented out, set to empty
            color_ai = ''
            brand_ai = ''
            materials_ai = ''

            # Brand fallback
            brand_match = re.search(r'(Cyclone|G\.E\.T)', name, re.IGNORECASE)
            brand = brand_ai or (brand_match.group(1) if brand_match else 'G.E.T.')

            # Adjust weights and dimensions based on case data
            if parsed.case_weight > 0:
                package_weight_final = parsed.case_weight
                item_weight = parsed.case_weight / parsed.case_pack if parsed.case_pack > 1 else parsed.case_weight
            else:
                package_weight_final = package_weight

            if parsed.case_length > 0:
                package_length = parsed.case_length
                item_length = parsed.case_length / parsed.case_pack if parsed.case_pack > 1 else parsed.case_length
            else:
                package_length = 0.0
                item_length = item_l

            if parsed.case_width > 0:
                package_width = parsed.case_width
                item_width = parsed.case_width / parsed.case_pack if parsed.case_pack > 1 else parsed.case_width
            else:
                package_width = 0.0
                item_width = item_w

            if parsed.case_height > 0:
                package_height = parsed.case_height
                item_height = parsed.case_height / parsed.case_pack if parsed.case_pack > 1 else parsed.case_height
            else:
                package_height = 0.0
                item_height = item_h

            # Use item dimensions from table if available
            if parsed.item_length > 0:
                item_length = parsed.item_length
            if parsed.item_width > 0:
                item_width = parsed.item_width
            if parsed.item_height > 0:
                item_height = parsed.item_height

            # Use color and materials from table
            color = parsed.color or color_ai or color_regex
            materials = parsed.materials or materials_ai or materials_regex
            upc = parsed.upc or upc_regex

            # Adjust title if case_pack > 1
            if parsed.case_pack > 1:
                name += f" (Case of {parsed.case_pack})"

            # Translate
            title = translate_to_spanish(name)
            description = translate_to_spanish(description_en)
            features = translate_to_spanish(features_en) if features_en else ''
            is_discontinued = 'descontinuado' in description.lower()

            # Create ProductData
            logging.info(f"Final assignments for {name}: color={color}, materials={materials}, upc={upc}, item_weight={item_weight}, package_weight={package_weight_final}, item_length={item_length}, item_width={item_width}, item_height={item_height}")
            product_data = ProductData(
                title=title,
                TitleEn=name,
                description=description,
                Item_weight=item_weight,
                Package_weight=parsed.case_weight,
                Item_length=item_length,
                Item_width=item_width,
                Item_height=item_height,
                Package_length=parsed.case_length,
                Package_width=parsed.case_width,
                Package_height=parsed.case_height,
                color=color,
                brand=brand,
                price=price,
                Features=features,
                FeaturesEn=features_en,
                materials=materials,
                quantity=0 if is_discontinued else 5,
                Code=sku,
                Provider_sku=sku,
                Seller_sku=sku,
                Upc=upc,
                Url=product_link or '',
                Images=images_str
            )
            products.append(product_data.dict())
            logging.info(f"Processed product: {name}")
        return products

    def scrape_cyclone_baskets_category(self, html_file_path):
        with open(html_file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        soup = self.parse_html(html_content)
        products = []
        products_ul = soup.find('ul', class_=lambda x: x and 'products' in x)
        if products_ul:
            for product in products_ul.find_all('li', class_=lambda x: x and 'product' in x):
                # Extract name and link
                title_elem = product.find('h2', class_=lambda x: x and 'product__title' in x)
                if title_elem:
                    link_elem = title_elem.find('a')
                    if link_elem:
                        name = link_elem.text.strip()
                        product_link = link_elem.get('href')
                    else:
                        name = title_elem.text.strip()
                        product_link = None
                else:
                    name = 'N/A'
                    product_link = None
                sku = name.split(' – ')[0] if ' – ' in name else 'N/A'
                # Extract description
                desc_elem = product.find('div', class_=lambda x: x and 'excerpt' in x)
                description_en = desc_elem.find('p').text.strip() if desc_elem and desc_elem.find('p') else 'N/A'
                # Extract images
                images = []
                base_url = 'https://www.getserveware.com'
                for img in product.find_all('img'):
                    src = img.get('src')
                    if src:
                        if src.startswith('/'):
                            full_url = base_url + src
                        elif not src.startswith('http'):
                            full_url = base_url + '/' + src if not src.startswith('/') else base_url + src
                        else:
                            full_url = src
                        images.append(full_url)
                images_str = '|'.join(images)
                # Extract price (not present in category page, so empty)
                price = 'N/A'

                # Parse specs from description
                item_l, item_w, item_h, item_weight, package_weight, color, materials, upc, features_en = parse_getserveware_specs(description_en)

                # Brand
                brand_match = re.search(r'(Cyclone|G\.E\.T)', name, re.IGNORECASE)
                brand = brand_match.group(1) if brand_match else 'G.E.T'

                # Translate
                title = translate_to_spanish(name)
                description = translate_to_spanish(description_en)

                features = translate_to_spanish(features_en) if features_en else ''

                # Create ProductData
                product_data = ProductData(
                    title=title,
                    TitleEn=name,
                    description=description,
                    Item_weight=item_weight,
                    Package_weight=package_weight,
                    Item_length=item_l,
                    Item_width=item_w,
                    Item_height=item_h,
                    color=color,
                    brand=brand,
                    price=price,
                    Features=features,
                    FeaturesEn=features_en,
                    materials=materials,
                    Code=sku,
                    Provider_sku=sku,
                    Seller_sku=sku,
                    Upc=upc,
                    Url=product_link or '',
                    Images=images_str
                )
                products.append(product_data.dict())
        return products

    def scrape(self):
        if '/product/' in self.url:
            html = self.get_page()
            if html:
                soup = self.parse_html(html)
                return self.extract_data(soup)
        else:
            html = self.get_page()
            if html:
                soup = self.parse_html(html)
                products = []
                products_ul = soup.find('ul', class_=lambda x: x and 'products' in x)
                if products_ul:
                    for product in products_ul.find_all('li', class_=lambda x: x and 'product' in x):
                        # Extract name and link
                        title_elem = product.find('h2', class_=lambda x: x and 'product__title' in x)
                        if title_elem:
                            link_elem = title_elem.find('a')
                            if link_elem:
                                name = link_elem.text.strip()
                                product_link = link_elem.get('href')
                            else:
                                name = title_elem.text.strip()
                                product_link = None
                        else:
                            name = 'N/A'
                            product_link = None
                        sku = name.split(' – ')[0] if ' – ' in name else 'N/A'
                        # Extract description
                        desc_elem = product.find('div', class_=lambda x: x and 'excerpt' in x)
                        description_en = desc_elem.find('p').text.strip() if desc_elem and desc_elem.find('p') else 'N/A'
                        # Extract images
                        images = []
                        base_url = 'https://www.getserveware.com'
                        for img in product.find_all('img'):
                            src = img.get('src')
                            if src:
                                if src.startswith('/'):
                                    full_url = base_url + src
                                elif not src.startswith('http'):
                                    full_url = base_url + '/' + src if not src.startswith('/') else base_url + src
                                else:
                                    full_url = src
                                images.append(full_url)
                        images_str = '|'.join(images)
                        # Extract price (not present in category page, so empty)
                        price = 'N/A'

                        # Parse specs from description
                        item_l, item_w, item_h, item_weight, package_weight, color, materials, upc, features_en = parse_getserveware_specs(description_en)

                        # Brand
                        brand_match = re.search(r'(Cyclone|G\.E\.T)', name, re.IGNORECASE)
                        brand = brand_match.group(1) if brand_match else 'G.E.T'

                        # Translate
                        title = translate_to_spanish(name)
                        description = translate_to_spanish(description_en)

                        features = translate_to_spanish(features_en) if features_en else ''
                        is_discontinued = 'descontinuado' in description.lower()

                        # Create ProductData
                        product_data = ProductData(
                            title=title,
                            TitleEn=name,
                            description=description,
                            Item_weight=item_weight,
                            Package_weight=package_weight,
                            Item_length=item_l,
                            Item_width=item_w,
                            Item_height=item_h,
                            color=color,
                            brand=brand,
                            price=price,
                            Features=features,
                            FeaturesEn=features_en,
                            materials=materials,
                            quantity=0 if is_discontinued else 5,
                            Code=sku,
                            Provider_sku=sku,
                            Seller_sku=sku,
                            Upc=upc,
                            Url=product_link or '',
                            Images=images_str
                        )
                        products.append(product_data.dict())
                return products
            return []