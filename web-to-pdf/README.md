# Web to PDF Converter - Full Image Support

This skill scrapes a website and all its first-level linked pages, **including all images**, and converts them to a professional PDF with a table of contents.

## Key Features

✅ **Complete Image Support**
- Extracts images from the root page
- **NEW: Extracts ALL images from first-level linked pages**
- Automatically downloads and embeds images in PDF
- Maintains image aspect ratios
- Gracefully handles broken image links

✅ **Multi-language Support**
- Full UTF-8 encoding detection
- Native Chinese, Japanese, Korean character support
- Works with mixed-language content

✅ **Professional PDF Output**
- Cover page with metadata
- Auto-generated table of contents
- Clickable hyperlinks throughout
- Clean, readable formatting
- Reference section with all source URLs

## Quick Start

### Usage with Python

```bash
# Basic usage
python web_to_pdf.py https://example.com

# With custom output filename
python web_to_pdf.py https://example.com output.pdf
```

### Output

```
✓ PDF created: example_com_20260216_120000.pdf
  Pages: 15
  Images: 42
```

## How It Works

1. **Scrapes root page** - Downloads and parses the main URL
2. **Finds internal links** - Extracts all links pointing to the same domain
3. **Processes each page** - Downloads each linked page
4. **Extracts images** - From BOTH root page AND all linked pages
5. **Downloads images** - Stores them with optimization
6. **Generates PDF** - Creates professional PDF with all content and images

## Configuration Options

When instantiating `WebToPDFConverter`, you can customize:

```python
converter = WebToPDFConverter(
    root_url="https://example.com",
    output_filename="custom_name.pdf",      # Optional custom filename
    max_images_per_page=20,                 # Max images per page (default: 20)
    max_image_width=6.0,                    # Max image width in inches (default: 6.0)
    timeout=30,                             # Request timeout in seconds (default: 30)
    delay_between_requests=0.5              # Delay between requests (default: 0.5s)
)
```

## What Gets Included in PDF

- **Cover page** with archive date and metadata
- **Table of contents** with page numbers
- **Root page content** with images
- **All linked page content** with images ✅ (This is the key improvement!)
- **References section** with clickable URLs
- **Page numbers and headers**

## Image Handling

- Maximum 20 images per page (configurable)
- 5MB size limit per image
- Automatic resizing to fit page width (6 inches by default)
- Aspect ratio preserved
- Supports: JPEG, PNG, WebP, GIF
- Broken image links are skipped gracefully

## Performance

- Typical website: 1-3 minutes
- Large sites: 5-15 minutes
- Delays between requests help respect server resources

## Requirements

- Python 3.7+
- Dependencies (auto-installed):
  - `requests` - HTTP client
  - `beautifulsoup4` - HTML parsing
  - `reportlab` - PDF generation
  - `lxml` - XML processing
  - `Pillow` - Image handling

## Examples

### Archive a Documentation Site

```bash
python web_to_pdf.py https://docs.example.com output.pdf
```

Creates a PDF with all documentation pages and any diagrams/screenshots.

### Archive a Blog or Article Collection

```bash
python web_to_pdf.py https://blog.example.com/posts output.pdf
```

Captures all linked articles with their featured images.

### Archive a Chinese Website

```bash
python web_to_pdf.py https://www.cnblogs.com/author/p/12345 output.pdf
```

Full Chinese character support, all images included.

## Troubleshooting

### Images not appearing?
- Verify images are accessible (not behind login)
- Check that images are under 5MB
- Some JavaScript-loaded images may not be captured

### PDF very large?
- Images are included by design - this is expected
- Reduce `max_images_per_page` if needed
- Consider splitting very large sites

### Encoding issues?
- Encoding is auto-detected
- Should work with UTF-8, GBK, and other common encodings

### Slow processing?
- Large sites with many images take time
- Delays between requests (0.5s) are intentional
- First-level link extraction is thorough

## Technical Details

### What It Extracts

1. **Text Content**
   - Main article/page text
   - Headers, paragraphs, lists
   - Removes navigation, scripts, styles

2. **Images**
   - All `<img>` tags
   - Picture element sources
   - From all pages (root + linked)

3. **Structure**
   - Page titles
   - URL references
   - Link relationships

### What It Skips

- External domain links
- Duplicate URLs
- Non-image files
- Media that's JavaScript-only
- Images larger than 5MB
- Broken/unreachable images (gracefully)

## License

MIT - See SKILL.md for details

## Support

For issues or suggestions, visit: https://github.com/anomalyco/opencode
