import os
import sys
import glob
import subprocess
import logging
import base64
import zlib
import re

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Suppress WeasyPrint debug/info logs
logging.getLogger('weasyprint').setLevel(logging.WARNING)
logging.getLogger('fontTools').setLevel(logging.WARNING)

def install_dependencies():
    """Install required packages if not present."""
    required_packages = ['markdown', 'weasyprint', 'Pygments']
    try:
        import markdown
        import weasyprint
        import pygments
    except ImportError:
        logging.info("Installing dependencies...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "markdown", "weasyprint", "Pygments"])

# --- Kroki Extension for Diagrams ---
from markdown.preprocessors import Preprocessor
from markdown.extensions import Extension

class KrokiPreprocessor(Preprocessor):
    """
    Finds fenced code blocks for diagrams (mermaid, plantuml, etc.)
    and replaces them with image links to the Kroki.io API.
    """
    def run(self, lines):
        new_lines = []
        in_block = False
        block_lines = []
        block_lang = ""
        block_indent = ""
        
        # Regex to detect code block start with language
        # Matches ```mermaid or ``` plantuml
        code_block_start = re.compile(r'^(\s*)```\s*(\w+)')
        code_block_end = re.compile(r'^(\s*)```\s*$')

        for line in lines:
            if not in_block:
                match = code_block_start.match(line)
                if match:
                    indent = match.group(1)
                    lang = match.group(2).lower()
                    if lang in ['mermaid', 'plantuml', 'graphviz', 'dot', 'ditaa', 'blockdiag', 'actdiag', 'nwdiag', 'packetdiag', 'rackdiag', 'c4plantuml', 'erd', 'nomnoml']:
                        in_block = True
                        block_lang = lang
                        block_indent = indent
                        block_lines = []
                        continue # Skip the opening fence line
                new_lines.append(line)
            else:
                # Check for end of block
                end_match = code_block_end.match(line)
                if end_match:
                    # check indentation matches
                    if end_match.group(1) == block_indent:
                        # End of block, process it
                        diagram_source = "\n".join(block_lines)
                        kroki_url = self.create_kroki_url(block_lang, diagram_source)
                        
                        # Insert image tag with proper indentation
                        new_lines.append(f'{block_indent}![{block_lang} diagram]({kroki_url})')
                        
                        in_block = False
                        block_lines = []
                        block_lang = ""
                        block_indent = ""
                        continue # Skip the closing fence line
                
                # If we are here, it's content inside the block
                block_lines.append(line)
        
        return new_lines

    def create_kroki_url(self, lang, source):
        # Kroki expects deflate + base64url encoding
        if lang == 'dot': lang = 'graphviz'
        
        # Encode
        payload = source.encode('utf-8')
        compressed = zlib.compress(payload, 9)
        encoded = base64.urlsafe_b64encode(compressed).decode('utf-8')
        
        return f"https://kroki.io/{lang}/svg/{encoded}"

class KrokiExtension(Extension):
    def extendMarkdown(self, md):
        md.preprocessors.register(KrokiPreprocessor(md), 'kroki', 175)

def make_extension(**kwargs):
    return KrokiExtension(**kwargs)

# ------------------------------------

def convert_md_to_pdf(input_dir):
    """Convert all markdown files in the given directory to PDF."""
    install_dependencies()
    
    import markdown
    from weasyprint import HTML, CSS
    from markdown.extensions.codehilite import CodeHiliteExtension

    # Default to current directory if not provided
    if not input_dir:
        input_dir = os.getcwd()

    if not os.path.isdir(input_dir):
        logging.error(f"Error: Directory '{input_dir}' not found.")
        return

    # Find all .md files
    md_files = glob.glob(os.path.join(input_dir, "*.md"))
    
    if not md_files:
        logging.info(f"No markdown files found in {input_dir}")
        return

    logging.info(f"Found {len(md_files)} markdown files in {input_dir}")

    # CSS for styling (GitHub-like)
    css_content = """
    @page {
        margin: 2cm;
        size: A4;
    }
    body {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
        line-height: 1.6;
        color: #24292e;
        font-size: 14px;
    }
    h1, h2, h3, h4, h5, h6 {
        margin-top: 24px;
        margin-bottom: 16px;
        font-weight: 600;
        line-height: 1.25;
    }
    h1 { font-size: 2em; border-bottom: 1px solid #eaecef; padding-bottom: 0.3em; }
    h2 { font-size: 1.5em; border-bottom: 1px solid #eaecef; padding-bottom: 0.3em; }
    h3 { font-size: 1.25em; }
    p { margin-bottom: 16px; }
    code {
        padding: 0.2em 0.4em;
        margin: 0;
        font-size: 85%;
        background-color: #f6f8fa;
        border-radius: 3px;
        font-family: SFMono-Regular, Consolas, "Liberation Mono", Menlo, monospace;
    }
    pre {
        padding: 16px;
        overflow: auto;
        font-size: 85%;
        line-height: 1.45;
        background-color: #f6f8fa;
        border-radius: 3px;
        margin-bottom: 16px;
    }
    pre code {
        background-color: transparent;
        padding: 0;
    }
    blockquote {
        padding: 0 1em;
        color: #6a737d;
        border-left: 0.25em solid #dfe2e5;
        margin: 0 0 16px 0;
    }
    table {
        border-spacing: 0;
        border-collapse: collapse;
        margin-bottom: 16px;
        width: 100%;
    }
    table th, table td {
        padding: 6px 13px;
        border: 1px solid #dfe2e5;
    }
    table tr:nth-child(2n) {
        background-color: #f6f8fa;
    }
    img {
        max-width: 100%;
        box-sizing: border-box;
    }
    /* Add diagram specific styling */
    img[src*="kroki.io"] {
        display: block;
        margin: 0 auto;
        max-width: 100%;
    }
    """

    css = CSS(string=css_content)

    for md_file in md_files:
        try:
            base_name = os.path.splitext(os.path.basename(md_file))[0]
            output_pdf = os.path.join(input_dir, f"{base_name}.pdf")
            
            logging.info(f"Converting {md_file} -> {output_pdf}")
            
            with open(md_file, 'r', encoding='utf-8') as f:
                text = f.read()
                
            # Convert Markdown to HTML with Kroki extension
            html_body = markdown.markdown(
                text, 
                extensions=['extra', 'codehilite', 'toc', 'tables', KrokiExtension()]
            )
            
            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
            </head>
            <body>
                {html_body}
            </body>
            </html>
            """
            
            HTML(string=full_html, base_url=input_dir).write_pdf(output_pdf, stylesheets=[css])
            logging.info(f"Successfully created {output_pdf}")
            
        except Exception as e:
            logging.error(f"Failed to convert {md_file}: {str(e)}")

if __name__ == "__main__":
    target_dir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    convert_md_to_pdf(target_dir)
