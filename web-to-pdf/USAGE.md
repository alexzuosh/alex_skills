# Web-to-PDF Skill Usage Guide

## Overview

This skill now has **complete image support** - it extracts and embeds images from:
- ✅ The root page
- ✅ **ALL first-level linked pages** (NEW!)

The previously missing feature of extracting photos from first-level links has been fully implemented.

## Quick Example

### Basic Usage

```bash
python web_to_pdf.py https://example.com/docs
```

This will:
1. Scrape the root page at `https://example.com/docs`
2. Find all internal links on that page
3. Scrape each linked page
4. **Extract ALL images from root + linked pages** ✅
5. Generate a PDF with all content and images

### Output

```
✓ PDF created: example_com_20260216_120000.pdf
  Pages: 15
  Images: 42
```

## What Gets Included

### Content
- Page titles
- All text content
- Paragraphs and headers
- Lists and structured data

### Images (NEW FEATURE!)
- All images from root page
- **All images from every first-level linked page** ✅
- Automatically sized to fit page width
- Aspect ratios maintained
- Broken images handled gracefully

### Structure
- Professional cover page
- Auto-generated table of contents
- Page numbers
- Clickable hyperlinks
- Reference section with all URLs

## Advanced Usage

### With Custom Output Filename

```bash
python web_to_pdf.py https://blog.example.com my_archive.pdf
```

### Programmatic Usage

```python
from web_to_pdf import WebToPDFConverter

converter = WebToPDFConverter(
    root_url="https://example.com",
    output_filename="archive.pdf",
    max_images_per_page=30,      # More images per page
    max_image_width=7.0,          # Wider images (inches)
    timeout=60,                   # Longer timeout
    delay_between_requests=1.0    # Longer delay between requests
)

if converter.run():
    print(f"Success! Created {converter.output_filename}")
    print(f"Pages: {len(converter.pages_data)}")
    print(f"Images: {len(converter.all_images)}")
else:
    print("Failed to create PDF")
```

## Configuration Options

| Parameter | Default | Description |
|-----------|---------|-------------|
| `root_url` | - | The starting URL (required) |
| `output_filename` | `{domain}_{timestamp}.pdf` | Output PDF filename |
| `max_images_per_page` | 20 | Max images to include per page |
| `max_image_width` | 6.0 | Max image width in inches |
| `timeout` | 30 | Page fetch timeout (seconds) |
| `delay_between_requests` | 0.5 | Delay between requests (seconds) |

## Common Scenarios

### Archive Documentation Site

```bash
python web_to_pdf.py https://docs.python.org/3/ docs.pdf
```

Creates a PDF with all documentation pages and diagrams.

### Save Blog Posts with Featured Images

```bash
python web_to_pdf.py https://medium.com/@author medium_posts.pdf
```

All linked articles appear with their featured images.

### Create Offline Copy of Intranet

```bash
python web_to_pdf.py https://internal.company.com/wiki company_wiki.pdf
```

Entire wiki with all embedded images becomes a standalone PDF.

### Archive Chinese Website

```bash
python web_to_pdf.py https://www.cnblogs.com/author cnblogs_archive.pdf
```

Full UTF-8 support, Chinese characters display perfectly.

## Image Features

### Automatic Optimization
- Large images (>5MB) are skipped
- Images are automatically resized to fit page
- Aspect ratios are maintained
- Compression happens automatically

### Image Types Supported
- JPEG (.jpg, .jpeg)
- PNG (.png)
- WebP (.webp)
- GIF (.gif)
- Most standard web image formats

### Image Extraction Details
- Extracts from `<img>` tags
- Extracts from `<picture>` elements
- Follows relative URLs
- Only includes same-domain images
- Skips images that fail to download

## Performance Tips

### Faster Processing
```bash
# Reduce images per page
# Edit script to use:
max_images_per_page=5  # Instead of 20
```

### More Comprehensive
```bash
# Increase images per page
# Edit script to use:
max_images_per_page=50  # Include more images
```

### Respect Servers
- Default 0.5s delay between requests is respectful
- Increase it for busy servers
- Large sites with many images may take 5-15 minutes

## Troubleshooting

### Images Still Missing?

**Check:**
1. Are images accessible when you view the page in browser?
2. Are images behind authentication/login? (Not supported)
3. Check image size (>5MB images are skipped)
4. Some JavaScript-loaded images may not appear (static HTML only)

**Solution:**
- Verify URL accessibility
- Check network connectivity
- Look at console output for warnings
- Try increasing `timeout` parameter

### PDF Very Large?

This is expected when including many images. To reduce size:

1. Reduce `max_images_per_page` parameter
2. Reduce `max_image_width` parameter
3. Run with smaller sites first

### Chinese Characters Not Displaying?

- Ensure PDF viewer supports UTF-8
- All Chinese characters are properly encoded
- Try with different PDF viewer

### Timeouts?

Increase the timeout value:

```python
converter = WebToPDFConverter(
    root_url="https://slow-server.com",
    timeout=60  # Increase from default 30
)
```

## What Happened Before (OLD BEHAVIOR)

Previously, the skill would:
- ✗ Extract images from root page only
- ✗ Miss images from linked pages
- ✗ Generate incomplete PDFs

This required users to manually add images or export multiple PDFs.

## What Happens Now (NEW BEHAVIOR)

Now the skill:
- ✅ Extracts images from root page
- ✅ **Extracts images from ALL linked pages** (The key improvement!)
- ✅ Embeds all images in single PDF
- ✅ Complete, ready-to-share archive

## Dependencies

Automatically installed on first run:
- `requests` - HTTP requests
- `beautifulsoup4` - HTML parsing
- `reportlab` - PDF generation
- `lxml` - XML parsing
- `Pillow` - Image handling

## Examples Output

### Simple Blog

Input:
```
python web_to_pdf.py https://myblog.com/articles
```

Output PDF includes:
- Main articles page with images
- Each linked article with its images
- Total: 5-8 pages with 10-15 images

### Documentation Site

Input:
```
python web_to_pdf.py https://docs.example.com/guide
```

Output PDF includes:
- Main guide page with diagrams
- Each API documentation page
- Each example with code snippets
- All screenshots embedded
- Total: 20-50 pages with 30-100 images

### News Website

Input:
```
python web_to_pdf.py https://news.example.com/today
```

Output PDF includes:
- Today's headlines page
- Each linked article with featured photos
- All article images embedded
- Total: 10-20 pages with 20-40 images

## Key Improvement Summary

### Before
- Root page images: ✅ Yes
- Linked page images: ❌ No
- Result: Incomplete PDFs, missing photos

### After
- Root page images: ✅ Yes
- Linked page images: ✅ **YES - NOW INCLUDED!**
- Result: Complete, ready-to-share PDFs

---

For more information, see README.md or SKILL.md
