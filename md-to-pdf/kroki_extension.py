import base64
import zlib
import re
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
        
        # Regex to detect code block start with language
        # Matches ```mermaid or ``` plantuml
        code_block_start = re.compile(r'^```\s*(\w+)')
        code_block_end = re.compile(r'^```\s*$')

        for line in lines:
            if not in_block:
                match = code_block_start.match(line)
                if match:
                    lang = match.group(1).lower()
                    if lang in ['mermaid', 'plantuml', 'graphviz', 'dot', 'ditaa', 'blockdiag', 'actdiag', 'nwdiag', 'packetdiag', 'rackdiag', 'c4plantuml']:
                        in_block = True
                        block_lang = lang
                        block_lines = []
                        continue
                new_lines.append(line)
            else:
                if code_block_end.match(line):
                    # End of block, process it
                    diagram_source = "\n".join(block_lines)
                    kroki_url = self.create_kroki_url(block_lang, diagram_source)
                    
                    # Insert image tag
                    new_lines.append(f'![{block_lang} diagram]({kroki_url})')
                    
                    in_block = False
                    block_lines = []
                    block_lang = ""
                else:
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
