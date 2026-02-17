#!/usr/bin/env python3
"""
Web to PDF Converter with Image Support
Scrapes a website and its first-level links, including all images, and converts to PDF.
Supports full UTF-8, Chinese, and multi-language content.
"""

import os
import sys
import json
import time
import logging
import mimetypes
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin, urlparse
from io import BytesIO
from typing import List, Dict, Tuple, Optional, Set

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_and_install_dependencies():
    """Check and install required dependencies."""
    required_packages = {
        'requests': 'requests',
        'bs4': 'beautifulsoup4',
        'lxml': 'lxml',
        'reportlab': 'reportlab',
    }
    
    missing = []
    for import_name, pip_name in required_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            missing.append(pip_name)
    
    if missing:
        logger.info(f"Installing missing packages: {', '.join(missing)}")
        import subprocess
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q'] + missing)
    
    logger.info("All dependencies available")

# Install dependencies first
check_and_install_dependencies()

import requests
import html
import re
from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, 
    PageBreak, Image as RLImage, KeepTogether
)
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register Chinese fonts for PDF support
def register_chinese_fonts():
    """Register Chinese fonts for PDF generation."""
    try:
        # Try Droid Sans Fallback (best CJK support)
        droid_font_path = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
        if os.path.exists(droid_font_path):
            try:
                pdfmetrics.registerFont(TTFont('CJKFont', droid_font_path))
                logger.info("✓ Registered DroidSansFallback font for Chinese support")
                return 'CJKFont'
            except Exception as e:
                logger.warning(f"Could not register DroidSansFallback: {e}")
        
        # Fallback fonts
        fallback_fonts = [
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans"),
            ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "LiberationSans"),
        ]
        
        for font_path, font_name in fallback_fonts:
            if os.path.exists(font_path):
                try:
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                    logger.info(f"✓ Registered {font_name} font")
                    return font_name
                except Exception as e:
                    logger.debug(f"Could not register {font_name}: {e}")
        
        logger.warning("No suitable fonts found, will use default fonts")
        return None
    except Exception as e:
        logger.warning(f"Error registering fonts: {e}")
        return None

# Register fonts at startup
CHINESE_FONT = register_chinese_fonts()


class WebToPDFConverter:
    """Convert web content to PDF with image support."""
    
    def __init__(self, root_url: str, output_filename: Optional[str] = None, 
                 max_images_per_page: int = 100, max_image_width: float = 6.0,
                 timeout: int = 30, delay_between_requests: float = 0.5,
                 quick_test: bool = False):
        """
        Initialize the converter.
        
        Args:
            root_url: The starting URL to scrape
            output_filename: Optional custom output filename
            max_images_per_page: Maximum images to include per page
            max_image_width: Maximum image width in inches
            timeout: Request timeout in seconds
            delay_between_requests: Delay between requests in seconds
            quick_test: If True, only fetch 1 linked page for testing
        """
        self.root_url = root_url.rstrip('/')
        self.parsed_url = urlparse(root_url)
        self.domain = self.parsed_url.netloc
        self.scheme = self.parsed_url.scheme
        
        self.output_filename = output_filename or self._generate_filename()
        self.max_images_per_page = max_images_per_page
        self.max_image_width = max_image_width
        self.timeout = timeout
        self.delay = delay_between_requests
        self.quick_test = quick_test
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        self.pages_data = {}
        self.all_images = {}
        self.visited_urls: Set[str] = set()
        
    def _generate_filename(self) -> str:
        """Generate output filename based on domain and timestamp."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        domain_safe = self.domain.replace('.', '_').replace(':', '_')[:30]
        return f"{domain_safe}_{timestamp}.pdf"
    
    def _is_internal_url(self, url: str) -> bool:
        """Check if URL is internal to the same domain."""
        parsed = urlparse(url)
        return parsed.netloc == self.domain or parsed.netloc == ''
    
    def _clean_url(self, url: str, base_url: str) -> Optional[str]:
        """Clean and normalize URL."""
        try:
            # Handle relative URLs
            full_url = urljoin(base_url, url)
            parsed = urlparse(full_url)
            
            # Skip certain URLs
            if parsed.scheme not in ('http', 'https'):
                return None
            if not self._is_internal_url(full_url):
                return None
            if parsed.fragment:
                # Remove fragment
                full_url = full_url.split('#')[0]
            
            return full_url
        except Exception as e:
            logger.debug(f"Error cleaning URL '{url}': {e}")
            return None
    
    def _fetch_page(self, url: str) -> Optional[Tuple[str, BeautifulSoup]]:
        """Fetch a page and return its content."""
        if url in self.visited_urls:
            return None
        
        self.visited_urls.add(url)
        
        try:
            logger.info(f"Fetching: {url}")
            time.sleep(self.delay)
            
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # Detect encoding
            if 'charset' in response.headers.get('content-type', ''):
                encoding = response.encoding
            else:
                encoding = response.apparent_encoding or 'utf-8'
            
            response.encoding = encoding
            
            soup = BeautifulSoup(response.text, 'lxml')
            return url, soup
            
        except requests.RequestException as e:
            logger.warning(f"Failed to fetch {url}: {e}")
            return None
        except Exception as e:
            logger.warning(f"Error processing {url}: {e}")
            return None
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title."""
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text().strip()
        
        h1_tag = soup.find('h1')
        if h1_tag:
            return h1_tag.get_text().strip()
        
        return "Untitled"
    
    def _extract_internal_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract internal links from main content area only (not nav/sidebar/footer)."""
        links = []
        seen = set()
        
        # Try to find main content area
        content_area = None
        
        # Try common content area identifiers (by priority)
        # Use find() with specific selectors in order of preference
        content_area = soup.find('main')
        if not content_area:
            content_area = soup.find('article')
        
        # Try div with content-related class names
        if not content_area:
            for div in soup.find_all('div', limit=100):
                div_class = div.get('class')
                if div_class:
                    # BeautifulSoup returns class as a list
                    div_class_str = ' '.join(div_class) if isinstance(div_class, list) else str(div_class)
                    div_class_str = div_class_str.lower()
                    
                    if any(keyword in div_class_str for keyword in ['content', 'post', 'entry', 'article']):
                        content_area = div
                        logger.info(f"Found content area div with class: {div.get('class', '')}")
                        break
        
        # Try div with content-related id
        if not content_area:
            for div in soup.find_all('div', limit=100):
                div_id = div.get('id')
                if div_id and isinstance(div_id, str):
                    div_id_str = div_id.lower()
                    if 'content' in div_id_str:
                        content_area = div
                        logger.info(f"Found content area div with id: {div.get('id', '')}")
                        break
        
        # Fallback to body or full soup
        if not content_area:
            content_area = soup.find('body') or soup
            logger.info("No specific content area found, using full page")
        else:
            logger.info(f"Found content area: {content_area.name}")
        
        # Extract links from content area only
        for link in content_area.find_all('a', href=True):
            href_attr = link.get('href')
            if not href_attr:
                continue
            href = str(href_attr).strip() if href_attr else ''
            if not href:
                continue
            
            # Skip certain link types
            if any(x in href.lower() for x in ['javascript:', 'mailto:', '#', 'tel:']):
                continue
            
            clean_url = self._clean_url(href, base_url)
            if clean_url and clean_url not in seen and clean_url != base_url:
                links.append(clean_url)
                seen.add(clean_url)
                logger.debug(f"Extracted link: {clean_url}")
        
        logger.info(f"Total content links found: {len(links)}")
        return links
    
    def _extract_images(self, soup: BeautifulSoup, base_url: str, page_key: str) -> List[str]:
        """Extract all image URLs from the page including lazy-loaded images."""
        images = []
        seen = set()
        remaining_quota = self.max_images_per_page
        
        # 1. Look for img tags with src attribute
        for img in soup.find_all('img'):
            if remaining_quota <= 0:
                break
                
            src_attr = img.get('src')
            if src_attr:
                src = str(src_attr).strip()
                if src and src.startswith(('http://', 'https://')):
                    img_url = src
                elif src:
                    img_url = urljoin(base_url, src)
                else:
                    continue
                
                if img_url not in seen and img_url.startswith(('http://', 'https://')):
                    images.append(img_url)
                    seen.add(img_url)
                    remaining_quota -= 1
                    logger.debug(f"Found img src: {img_url}")
        
        # 2. Look for lazy-loaded images (data-src attribute)
        for img in soup.find_all('img'):
            if remaining_quota <= 0:
                break
                
            # Skip if already processed via src
            if img.get('src') and img.get('src') in seen:
                continue
            
            data_src = img.get('data-src')
            if data_src:
                data_src_str = str(data_src).strip()
                if data_src_str:
                    if data_src_str.startswith(('http://', 'https://')):
                        img_url = data_src_str
                    else:
                        img_url = urljoin(base_url, data_src_str)
                    
                    if img_url not in seen and img_url.startswith(('http://', 'https://')):
                        images.append(img_url)
                        seen.add(img_url)
                        remaining_quota -= 1
                        logger.debug(f"Found img data-src: {img_url}")
        
        # 3. Look for picture sources (srcset)
        for picture in soup.find_all('picture'):
            if remaining_quota <= 0:
                break
                
            for source in picture.find_all('source'):
                if remaining_quota <= 0:
                    break
                    
                srcset_attr = source.get('srcset')
                if srcset_attr:
                    # srcset can contain multiple images, take first one
                    srcset = str(srcset_attr).split(',')[0].split()[0].strip()
                    if srcset:
                        if srcset.startswith(('http://', 'https://')):
                            img_url = srcset
                        else:
                            img_url = urljoin(base_url, srcset)
                        
                        if img_url not in seen and img_url.startswith(('http://', 'https://')):
                            images.append(img_url)
                            seen.add(img_url)
                            remaining_quota -= 1
                            logger.debug(f"Found picture srcset: {img_url}")
        
        # 4. Look for CSS background-image styles
        import re
        css_pattern = re.compile(r'url\(["\']?([^"\'()]+)["\']?\)', re.IGNORECASE)
        
        for element in soup.find_all(style=True):
            if remaining_quota <= 0:
                break
                
            style_attr = element.get('style')
            if style_attr:
                style_str = str(style_attr)
                matches = css_pattern.findall(style_str)
                for match in matches:
                    if remaining_quota <= 0:
                        break
                    
                    url = match.strip()
                    if url and not url.lower().startswith('data:'):
                        if url.startswith(('http://', 'https://')):
                            img_url = url
                        else:
                            img_url = urljoin(base_url, url)
                        
                        if img_url not in seen and img_url.startswith(('http://', 'https://')):
                            images.append(img_url)
                            seen.add(img_url)
                            remaining_quota -= 1
                            logger.debug(f"Found background-image: {img_url}")
        
        logger.info(f"Extracted {len(images)} images from page")
        return images
    
    def _download_image(self, img_url: str) -> Optional[bytes]:
        """Download image and return bytes."""
        try:
            time.sleep(self.delay)
            response = self.session.get(img_url, timeout=10)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if not any(ct in content_type for ct in ['image/', 'application/octet-stream']):
                logger.warning(f"Skipping non-image URL: {img_url}")
                return None
            
            # Limit image size (5MB)
            if len(response.content) > 5 * 1024 * 1024:
                logger.warning(f"Image too large, skipping: {img_url}")
                return None
            
            return response.content
            
        except Exception as e:
            logger.warning(f"Failed to download image {img_url}: {e}")
            return None
    
    def _process_page_images(self, url: str, soup: BeautifulSoup) -> List[str]:
        """Download and store images from a page."""
        image_urls = self._extract_images(soup, url, url)
        downloaded_keys = []
        
        for img_url in image_urls:
            try:
                img_data = self._download_image(img_url)
                if img_data:
                    # Create unique key
                    img_key = f"{len(self.all_images)}_{urlparse(img_url).path.split('/')[-1]}"
                    self.all_images[img_key] = img_data
                    downloaded_keys.append(img_key)
            except Exception as e:
                logger.debug(f"Error processing image {img_url}: {e}")
        
        return downloaded_keys
    
    def _find_best_content_area(self, soup: BeautifulSoup) -> Tag:
        """Find the most likely main content area using heuristics."""
        # 1. High priority IDs/Classes (common in CMS)
        high_priority = [
            {'id': 'cnblogs_post_body'},
            {'class': 'blogpost-body'},
            {'class': 'cnblogs-markdown'},
            {'id': 'article_content'},
            {'class': 'article-content'},
            {'class': 'entry-content'},
            {'class': 'post-content'},
            {'role': 'main'},
        ]
        
        for attrs in high_priority:
            if 'id' in attrs:
                element = soup.find(id=attrs['id'])
                if element:
                    logger.info(f"Found content area by ID: {attrs['id']}")
                    return element
            elif 'class' in attrs:
                element = soup.find(class_=attrs['class'])
                if element:
                    logger.info(f"Found content area by Class: {attrs['class']}")
                    return element
        
        # 2. Semantic tags
        for tag in ['main', 'article']:
            element = soup.find(tag)
            if element:
                logger.info(f"Found content area by Tag: {tag}")
                return element
        
        # 3. Fallback to keyword search in divs
        for div in soup.find_all('div', limit=50):
            div_id = str(div.get('id', '')).lower()
            div_class_raw = div.get('class')
            if div_class_raw:
                if isinstance(div_class_raw, list):
                    div_class = ' '.join(div_class_raw).lower()
                else:
                    div_class = str(div_class_raw).lower()
            else:
                div_class = ''
            
            if 'content' in div_id or 'post' in div_id or 'article' in div_id:
                logger.info(f"Found content area by heuristic ID: {div.get('id')}")
                return div
            if 'content' in div_class or 'post' in div_class or 'article' in div_class:
                logger.info(f"Found content area by heuristic Class: {div_class}")
                return div
                
        logger.warning("No specific content area found, using body")
        return soup.find('body') or soup

    def _traverse_dom(self, element: Tag, url: str, image_map: Dict) -> List[Dict]:
        """Recursively traverse DOM to extract structured content with better text handling."""
        blocks = []
        current_text_parts = []
        
        def flush_text():
            if current_text_parts:
                full_text = ''.join(current_text_parts).strip()
                if full_text:
                    blocks.append({'type': 'text', 'tag': 'p', 'content': full_text})
                current_text_parts.clear()
        
        # Tags that start a new block context
        BLOCK_TAGS = ['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'div', 'section', 'article', 'main', 'ul', 'ol', 'li', 'blockquote', 'pre', 'hr', 'table']
        # Atomic blocks (we extract text from them, don't recurse)
        ATOMIC_BLOCKS = ['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote', 'pre']
        
        children = element.children if hasattr(element, 'children') else []
        
        for child in children:
            if isinstance(child, NavigableString):
                text = str(child)
                # Only skip if it's purely whitespace AND we are essentially between blocks
                # But to be safe and avoid joining words, we just append.
                # Later strip() in flush_text will handle purely empty blocks.
                current_text_parts.append(text)
                continue
            
            if not isinstance(child, Tag):
                continue
                
            tag_name = child.name.lower()
            
            # 1. Handle Images (Immediate flush)
            if tag_name == 'img':
                flush_text()
                src_attr = child.get('src') or child.get('data-src')
                if src_attr:
                    src = str(src_attr).strip()
                    img_url = urljoin(url, src) if not src.startswith('http') else src
                    if img_url.startswith(('http://', 'https://')):
                        if img_url not in image_map:
                             img_data = self._download_image(img_url)
                             if img_data:
                                 img_key = f"{len(self.all_images)}_{urlparse(img_url).path.split('/')[-1]}"
                                 self.all_images[img_key] = img_data
                                 image_map[img_url] = img_key
                        
                        if img_url in image_map:
                            blocks.append({
                                'type': 'image',
                                'key': image_map[img_url],
                                'url': img_url
                            })
                continue
            
            # 2. Handle Block Tags
            if tag_name in BLOCK_TAGS:
                flush_text()
                
                # Special Case: Code Block
                child_classes = child.get('class')
                is_highlighter = False
                if child_classes:
                     if isinstance(child_classes, list):
                         if any('Highlighter' in c for c in child_classes) or 'cnblogs_code' in child_classes:
                             is_highlighter = True
                     elif 'Highlighter' in str(child_classes) or 'cnblogs_code' in str(child_classes):
                         is_highlighter = True
                
                if is_highlighter or tag_name == 'pre':
                     text = child.get_text(separator='\n', strip=True)
                     blocks.append({'type': 'text', 'tag': 'pre', 'content': text})
                
                elif tag_name in ATOMIC_BLOCKS:
                    # Extract text content from atomic block
                    text = child.get_text(separator='', strip=True) # separator='' to keep inline words together? No, ' ' is safer.
                    # Wait, if p has "Hello <span>World</span>", get_text() gives "HelloWorld" if sep empty.
                    # Default is empty string.
                    # Let's use ' ' or just rely on natural spacing if present.
                    # Actually, get_text(strip=True) removes spacing.
                    # Better: get_text().strip()
                    text = child.get_text().strip()
                    if text:
                        blocks.append({'type': 'text', 'tag': tag_name, 'content': text})
                    
                    # Check for images inside
                    for img in child.find_all('img'):
                        src_attr = img.get('src') or img.get('data-src')
                        if src_attr:
                            src = str(src_attr).strip()
                            img_url = urljoin(url, src) if not src.startswith('http') else src
                            if img_url.startswith(('http://', 'https://')):
                                if img_url not in image_map:
                                     img_data = self._download_image(img_url)
                                     if img_data:
                                         img_key = f"{len(self.all_images)}_{urlparse(img_url).path.split('/')[-1]}"
                                         self.all_images[img_key] = img_data
                                         image_map[img_url] = img_key
                                
                                if img_url in image_map:
                                    blocks.append({
                                        'type': 'image',
                                        'key': image_map[img_url],
                                        'url': img_url
                                    })
                
                else:
                    # Recurse into Container Block (div, section, etc)
                    blocks.extend(self._traverse_dom(child, url, image_map))
            
            # 3. Handle Inline Tags (span, a, b, etc.) - Treat as text
            else:
                # Append text to current buffer
                current_text_parts.append(child.get_text())
                
                # Check for images inside inline tag (e.g. <a><img/></a>)
                imgs = child.find_all('img')
                if imgs:
                    flush_text()
                    for img in imgs:
                        src_attr = img.get('src') or img.get('data-src')
                        if src_attr:
                            src = str(src_attr).strip()
                            img_url = urljoin(url, src) if not src.startswith('http') else src
                            if img_url.startswith(('http://', 'https://')):
                                if img_url not in image_map:
                                     img_data = self._download_image(img_url)
                                     if img_data:
                                         img_key = f"{len(self.all_images)}_{urlparse(img_url).path.split('/')[-1]}"
                                         self.all_images[img_key] = img_data
                                         image_map[img_url] = img_key
                                
                                if img_url in image_map:
                                    blocks.append({
                                        'type': 'image',
                                        'key': image_map[img_url],
                                        'url': img_url
                                    })

        flush_text()
        return blocks
    
    def _extract_structured_content(self, url: str, soup: BeautifulSoup) -> Dict:
        """Extract content using recursive DOM traversal."""
        # Remove script and style elements
        for tag in soup.find_all(['script', 'style', 'nav', 'footer', 'iframe', 'noscript']):
            tag.decompose()
        
        # Get title
        title = self._extract_title(soup)
        
        # Find main content area
        content_area = self._find_best_content_area(soup)
        
        # Extract content maintaining structure
        image_map = {}
        structured_content = self._traverse_dom(content_area, url, image_map)
        
        logger.info(f"Extracted {len(structured_content)} content blocks ({len([x for x in structured_content if x['type'] == 'image'])} images)")
        
        return {
            'url': url,
            'title': title,
            'structured_content': structured_content,
            'image_count': len([x for x in structured_content if x['type'] == 'image'])
        }
    
    def _extract_text_content(self, url: str, soup: BeautifulSoup) -> Dict:
        """Extract text content and images from page (legacy method)."""
        # Remove script and style elements
        for tag in soup.find_all(['script', 'style', 'nav', 'footer']):
            tag.decompose()
        
        # Get title
        title = self._extract_title(soup)
        
        # Download images and get image keys
        image_keys = self._process_page_images(url, soup)
        
        # Get main content
        content = soup.get_text(separator='\n', strip=True)
        
        return {
            'url': url,
            'title': title,
            'content': content,
            'image_keys': image_keys
        }
    
    def scrape(self) -> bool:
        """Scrape the website."""
        logger.info(f"Starting scrape of {self.root_url}")
        
        # Fetch root page
        result = self._fetch_page(self.root_url)
        if not result:
            logger.error(f"Failed to fetch root URL: {self.root_url}")
            return False
        
        root_url, root_soup = result
        self.pages_data['root'] = self._extract_structured_content(root_url, root_soup)
        
        # Extract internal links
        links = self._extract_internal_links(root_soup, root_url)
        logger.info(f"Found {len(links)} internal links")
        
        # Scrape linked pages
        for idx, link in enumerate(links, 1):
            # In quick_test mode, only fetch 1 linked page
            if self.quick_test and idx > 1:
                logger.info(f"Quick test mode: skipping remaining {len(links) - idx + 1} pages")
                break
                
            logger.info(f"Scraping linked page {idx}/{len(links)}: {link}")
            result = self._fetch_page(link)
            if result:
                url, soup = result
                self.pages_data[url] = self._extract_structured_content(url, soup)
        
        logger.info(f"Scraped {len(self.pages_data)} pages with {len(self.all_images)} images")
        return True
    
    def _create_cover_page(self, doc: SimpleDocTemplate, story: List):
        """Add cover page."""
        styles = getSampleStyleSheet()
        
        # Determine font
        title_font = CHINESE_FONT or 'Helvetica-Bold'
        body_font = CHINESE_FONT or 'Helvetica'
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=28,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName=title_font
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=16,
            textColor=colors.grey,
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName=body_font
        )
        
        info_style = ParagraphStyle(
            'Info',
            parent=styles['Normal'],
            fontSize=12,
            textColor=colors.black,
            spaceAfter=12,
            alignment=TA_LEFT,
            fontName=body_font
        )
        
        # Add title
        story.append(Spacer(1, 2 * inch))
        story.append(Paragraph("Web Content Archive", title_style))
        story.append(Spacer(1, 0.3 * inch))
        
        # Add metadata
        story.append(Paragraph(f"Source: {self.root_url}", subtitle_style))
        story.append(Spacer(1, 0.5 * inch))
        
        story.append(Paragraph(f"<b>Archive Information:</b>", info_style))
        story.append(Paragraph(f"URL: {self.root_url}", info_style))
        story.append(Paragraph(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}", info_style))
        story.append(Paragraph(f"Pages: {len(self.pages_data)}", info_style))
        story.append(Paragraph(f"Images: {len(self.all_images)}", info_style))
        story.append(Spacer(1, 0.5 * inch))
        
        story.append(PageBreak())
    
    def _create_toc(self, doc: SimpleDocTemplate, story: List):
        """Add table of contents."""
        styles = getSampleStyleSheet()
        
        # Determine font
        title_font = CHINESE_FONT or 'Helvetica-Bold'
        body_font = CHINESE_FONT or 'Helvetica'
        
        toc_title = ParagraphStyle(
            'TOCTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=20,
            fontName=title_font
        )
        
        toc_entry = ParagraphStyle(
            'TOCEntry',
            parent=styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#0047ab'),
            spaceAfter=6,
            leftIndent=0.2 * inch,
            fontName=body_font
        )
        
        story.append(Paragraph("Table of Contents", toc_title))
        story.append(Spacer(1, 0.2 * inch))
        
        # Add root page
        root_data = self.pages_data.get('root', {})
        story.append(Paragraph(f"1. {root_data.get('title', 'Root Page')}", toc_entry))
        
        # Add linked pages
        for idx, (key, page_data) in enumerate(sorted(self.pages_data.items())[1:], 2):
            title = page_data.get('title', f'Page {idx}')
            story.append(Paragraph(f"{idx}. {title}", toc_entry))
        
        story.append(PageBreak())
    
    def _format_mixed_text(self, text: str) -> str:
        """
        Format text to ensure Latin characters use a standard font.
        This fixes issues where CJK fonts might drop or misrender Latin text.
        """
        if not text:
            return ""
            
        # First escape HTML to ensure safety
        escaped_text = html.escape(text)
        
        # Regex to match ASCII characters (printable range)
        # We capture runs of ASCII characters
        # But we need to handle entities like &lt; which are ASCII but represent symbols.
        # Since we escaped FIRST, &lt; is safely just text characters.
        # But wait! <font> tag will be added.
        # If I have "&lt;", it is ASCII characters '&', 'l', 't', ';'.
        # Wrapping it as <font>...&lt;...</font> is valid XML.
        # The parser will see <font> node, then text "&lt;", which decodes to "<".
        # This is correct.
        
        # Pattern: [ -~] matches ASCII printable characters (space through tilde)
        # We want to wrap continuous runs of ASCII.
        # However, we must preserve the 'CJKFont' for the rest.
        
        def replace_ascii(match):
            content = match.group(0)
            # Use Helvetica for Latin text as it's a standard built-in font
            return f'<font face="Helvetica">{content}</font>'
            
        # Replace runs of 1 or more ASCII characters
        return re.sub(r'[\x20-\x7E]+', replace_ascii, escaped_text)

    def _add_page_content(self, story: List, page_data: Dict, page_num: int):
        """Add page content to story with proper image/text interleaving."""
        styles = getSampleStyleSheet()
        
        # Determine font to use (Chinese font or fallback)
        body_font = CHINESE_FONT or 'Helvetica'
        
        # Page title
        title_style = ParagraphStyle(
            'PageTitle',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=12,
            fontName=body_font,
            borderPadding=6,
            borderColor=colors.HexColor('#e0e0e0'),
            borderWidth=1
        )
        
        story.append(Paragraph(f"Page {page_num}: {page_data.get('title', 'Untitled')}", title_style))
        
        # URL
        url_style = ParagraphStyle(
            'URL',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#0047ab'),
            spaceAfter=12,
            fontName='Courier'
        )
        story.append(Paragraph(f"<a href='{page_data.get('url', '')}' color='#0047ab'>{page_data.get('url', '')}</a>", url_style))
        
        # Check if this is new structured content or old format
        structured_content = page_data.get('structured_content')
        
        if structured_content:
            # New format: interleave images and text
            logger.info(f"Rendering {len(structured_content)} content blocks")
            
            # Define styles for different element types
            text_style = ParagraphStyle(
                'BodyText',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.black,
                spaceAfter=6,
                alignment=TA_JUSTIFY,
                leading=12,
                fontName=body_font
            )
            
            heading_style = ParagraphStyle(
                'Heading',
                parent=styles['Heading3'],
                fontSize=12,
                textColor=colors.HexColor('#1f4788'),
                spaceAfter=8,
                spaceBefore=8,
                fontName=body_font,
                fontBold=True
            )
            
            # Process structured content, maintaining order
            for block in structured_content:
                block_type = block.get('type')
                
                if block_type == 'text':
                    tag = block.get('tag', 'p')
                    content = block.get('content', '')
                    
                    if not content.strip():
                        continue
                    
                    # Choose appropriate style based on tag
                    if tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                        style = heading_style
                    else:
                        style = text_style
                    
                    try:
                        # Escape HTML content to avoid ReportLab markup errors
                        # And handle mixed language fonts
                        safe_content = self._format_mixed_text(content).replace('\n', '<br/>')
                        story.append(Paragraph(safe_content, style))
                    except Exception as e:
                        logger.debug(f"Error adding text block: {e}")
                
                elif block_type == 'image':
                    img_key = block.get('key')
                    if img_key and img_key in self.all_images:
                        try:
                            img_data = BytesIO(self.all_images[img_key])
                            
                            from PIL import Image as PILImage
                            try:
                                pil_img = PILImage.open(img_data)
                                orig_width, orig_height = pil_img.size
                                
                                # Calculate scaled dimensions
                                max_width = self.max_image_width * inch
                                max_height = 4 * inch
                                
                                ratio = min(max_width / orig_width, max_height / orig_height)
                                scaled_width = orig_width * ratio
                                scaled_height = orig_height * ratio
                                
                                img_data.seek(0)
                                img = RLImage(img_data, width=scaled_width, height=scaled_height)
                                story.append(img)
                                story.append(Spacer(1, 0.1 * inch))
                            except Exception as e:
                                logger.debug(f"Could not process image {img_key}: {e}")
                        except Exception as e:
                            logger.debug(f"Error adding image {img_key}: {e}")
        else:
            # Fallback for old format content
            image_keys = page_data.get('image_keys', [])
            if image_keys:
                story.append(Spacer(1, 0.15 * inch))
                for img_key in image_keys[:self.max_images_per_page]:
                    try:
                        if img_key in self.all_images:
                            img_data = BytesIO(self.all_images[img_key])
                            
                            from PIL import Image as PILImage
                            try:
                                pil_img = PILImage.open(img_data)
                                orig_width, orig_height = pil_img.size
                                
                                max_width = self.max_image_width * inch
                                max_height = 5 * inch
                                
                                ratio = min(max_width / orig_width, max_height / orig_height)
                                scaled_width = orig_width * ratio
                                scaled_height = orig_height * ratio
                                
                                img_data.seek(0)
                                img = RLImage(img_data, width=scaled_width, height=scaled_height)
                                story.append(img)
                                story.append(Spacer(1, 0.1 * inch))
                            except Exception as e:
                                logger.debug(f"Could not process image {img_key}: {e}")
                    except Exception as e:
                        logger.debug(f"Error adding image {img_key}: {e}")
            
            # Old format text content
            content_style = ParagraphStyle(
                'Content',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.black,
                spaceAfter=12,
                alignment=TA_JUSTIFY,
                leading=14,
                fontName=body_font
            )
            
            content_text = page_data.get('content', '').strip()
            if content_text:
                if len(content_text) > 50000:
                    content_text = content_text[:50000] + "\n\n[Content truncated...]"
                
                for paragraph_text in content_text.split('\n'):
                    if paragraph_text.strip():
                        try:
                            story.append(Paragraph(paragraph_text.strip(), content_style))
                        except Exception as e:
                            logger.debug(f"Error adding paragraph: {e}")
        
        story.append(Spacer(1, 0.2 * inch))
        story.append(PageBreak())
    
    def _add_references(self, story: List):
        """Add references page."""
        styles = getSampleStyleSheet()
        
        ref_title = ParagraphStyle(
            'RefTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=12,
            fontName='Helvetica-Bold'
        )
        
        ref_entry = ParagraphStyle(
            'RefEntry',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            spaceAfter=6,
            leftIndent=0.2 * inch
        )
        
        story.append(Paragraph("References", ref_title))
        story.append(Spacer(1, 0.2 * inch))
        
        for idx, (key, page_data) in enumerate(sorted(self.pages_data.items()), 1):
            url = page_data.get('url', '')
            if url:
                story.append(Paragraph(f"[{idx}] <a href='{url}' color='#0047ab'>{url}</a>", ref_entry))
    
    def generate_pdf(self) -> bool:
        """Generate the PDF file."""
        try:
            logger.info(f"Generating PDF: {self.output_filename}")
            
            # Create document
            doc = SimpleDocTemplate(
                self.output_filename,
                pagesize=letter,
                rightMargin=0.75 * inch,
                leftMargin=0.75 * inch,
                topMargin=0.75 * inch,
                bottomMargin=0.75 * inch,
                title="Web Content Archive"
            )
            
            story = []
            
            # Add cover page
            self._create_cover_page(doc, story)
            
            # Add TOC
            self._create_toc(doc, story)
            
            # Add pages
            for page_num, (key, page_data) in enumerate(sorted(self.pages_data.items()), 1):
                self._add_page_content(story, page_data, page_num)
            
            # Add references
            self._add_references(story)
            
            # Build PDF
            doc.build(story)
            
            logger.info(f"PDF generated successfully: {self.output_filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            return False
    
    def run(self) -> bool:
        """Run the complete conversion process."""
        try:
            if not self.scrape():
                return False
            
            if not self.generate_pdf():
                return False
            
            return True
        except Exception as e:
            logger.error(f"Conversion failed: {e}")
            return False


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python web_to_pdf.py <url> [output_filename] [--quick-test]")
        sys.exit(1)
    
    url = sys.argv[1]
    output_filename = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None
    quick_test = '--quick-test' in sys.argv or '-q' in sys.argv
    
    converter = WebToPDFConverter(url, output_filename, quick_test=quick_test)
    
    if converter.run():
        print(f"✓ PDF created: {converter.output_filename}")
        print(f"  Pages: {len(converter.pages_data)}")
        print(f"  Images: {len(converter.all_images)}")
        sys.exit(0)
    else:
        print("✗ PDF generation failed")
        sys.exit(1)


if __name__ == '__main__':
    main()
