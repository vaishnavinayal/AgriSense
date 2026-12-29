"""
Text Cleaning and Normalization Pipeline.
Cleans PDF extraction artifacts (hyphenation across line breaks, boilerplate
page headers/footers, excessive spacing) while preserving headings, bullets, and tables.
"""
import re
import unicodedata


_PAGE_BOILERPLATE_RE = re.compile(
    r'^\s*(?:page\s+\d+(?:\s+of\s+\d+)?|-\s*\d+\s*-|\d+\s*\|\s*page)\s*$',
    re.IGNORECASE | re.MULTILINE
)
_HYPHEN_BREAK_RE = re.compile(r'([A-Za-z]{2,})-\s*\n\s*([a-z]{2,})')
_MULTI_SPACE_RE = re.compile(r'[ \t]{2,}')
_MULTI_NEWLINE_RE = re.compile(r'\n{3,}')


def clean_page_text(text: str) -> str:
    """Clean extracted text from a single page while preserving structure."""
    if not text:
        return ''

    # Normalize unicode characters cleanly (NFKC fixes ligatures like fi/fl)
    cleaned = unicodedata.normalize('NFKC', text)

    # Normalize line endings
    cleaned = cleaned.replace('\r\n', '\n').replace('\r', '\n')

    # Remove common standalone page number footers/headers
    cleaned = _PAGE_BOILERPLATE_RE.sub('', cleaned)

    # Re-join words broken by PDF line-wrap hyphens
    cleaned = _HYPHEN_BREAK_RE.sub(r'\1\2', cleaned)

    # Clean line-by-line trailing/excess spaces without merging structured lines
    out_lines = []
    for line in cleaned.split('\n'):
        stripped = _MULTI_SPACE_RE.sub(' ', line.strip())
        # Preserve explicit bullets / headings / table rows
        if stripped:
            out_lines.append(stripped)
        elif out_lines and out_lines[-1] != '':
            out_lines.append('')

    result = '\n'.join(out_lines).strip()
    result = _MULTI_NEWLINE_RE.sub('\n\n', result)
    return result


def is_heading_line(line: str) -> bool:
    """Detect whether a line is a section heading to preserve context during chunking."""
    s = (line or '').strip()
    if not s or len(s) > 110:
        return False
    if s.startswith('#'):
        return True
    if s.endswith(':'):
        return False
    # Numbered sections like "1. Soil Preparation" or "3.2 Fertilizer Schedule"
    if re.match(r'^\d+(?:\.\d+)*\.?\s+[A-Z][A-Za-z0-9\s,&/\-()]+$', s) and len(s.split()) <= 12:
        return True
    # ALL CAPS headings with >= 2 letters
    if s.isupper() and sum(c.isalpha() for c in s) >= 4 and len(s.split()) <= 10:
        return True
    return False
