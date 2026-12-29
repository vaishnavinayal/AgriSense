"""
PDF & Text Document Extractor using PyMuPDF (fitz).
Extracts text page-by-page while handling tables, reading order,
corrupted files, and scanned PDFs (flagging when OCR is required).
"""
import os
from dataclasses import dataclass, field
from typing import List, Optional
import pymupdf
from knowledge_engine import config


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    char_count: int
    has_images: bool = False
    tables_count: int = 0


@dataclass
class ExtractionResult:
    success: bool
    file_path: str
    file_type: str
    total_pages: int = 0
    pages: List[ExtractedPage] = field(default_factory=list)
    needs_ocr: bool = False
    error: Optional[str] = None
    pdf_metadata: dict = field(default_factory=dict)


def _format_table_rows(table_data: list) -> str:
    """Convert extracted PDF table cells into readable pipe-delimited rows."""
    lines = []
    for row in table_data or []:
        if not row:
            continue
        cells = [' '.join(str(c or '').split()) for c in row]
        if any(cells):
            lines.append(' | '.join(cells))
    return '\n'.join(lines)


def extract_pdf(file_path: str) -> ExtractionResult:
    """Extract text page-by-page from a PDF using PyMuPDF."""
    if not os.path.isfile(file_path):
        return ExtractionResult(
            success=False, file_path=file_path, file_type='pdf',
            error=f'File not found: {file_path}'
        )

    try:
        doc = pymupdf.open(file_path)
    except Exception as exc:
        return ExtractionResult(
            success=False, file_path=file_path, file_type='pdf',
            error=f'Unable to open PDF (corrupted or unsupported): {exc}'
        )

    try:
        if doc.is_encrypted and not doc.authenticate(''):
            return ExtractionResult(
                success=False, file_path=file_path, file_type='pdf',
                error='PDF is password-protected and cannot be read without decryption.'
            )

        num_pages = len(doc)
        if num_pages == 0:
            return ExtractionResult(
                success=False, file_path=file_path, file_type='pdf',
                error='PDF contains zero pages.'
            )

        pages: List[ExtractedPage] = []
        total_chars = 0
        pages_with_images = 0

        for idx in range(num_pages):
            page = doc[idx]
            raw_text = page.get_text('text', sort=True) or ''

            # Extract structured grid tables on concise documents (<= 30 pages) to avoid
            # slow layout graph scans on 100+ page illustrated publications where text sort captures rows.
            table_texts = []
            tables_found = 0
            if num_pages <= 30 and hasattr(page, 'find_tables'):
                try:
                    tabs = page.find_tables()
                    for tb in getattr(tabs, 'tables', []) or []:
                        extracted = tb.extract()
                        fmt = _format_table_rows(extracted)
                        if fmt:
                            table_texts.append(fmt)
                            tables_found += 1
                except Exception:
                    pass

            combined_text = raw_text.strip()
            if table_texts:
                # Append cleanly structured table rows only if not duplicated verbatim
                for tt in table_texts:
                    first_line = tt.splitlines()[0] if tt.splitlines() else ''
                    if first_line and first_line not in combined_text:
                        combined_text += '\n\n[Table Data]\n' + tt

            has_imgs = bool(page.get_images(full=False))
            if has_imgs:
                pages_with_images += 1

            char_len = len(combined_text)
            total_chars += char_len
            pages.append(ExtractedPage(
                page_number=idx + 1,
                text=combined_text,
                char_count=char_len,
                has_images=has_imgs,
                tables_count=tables_found,
            ))

        avg_chars = total_chars / max(num_pages, 1)
        if avg_chars < config.MIN_CHARS_PER_PAGE_FOR_TEXT_PDF:
            ocr_reason = (
                'Scanned or image-only PDF detected (average extractable text '
                f'{avg_chars:.1f} chars/page < {config.MIN_CHARS_PER_PAGE_FOR_TEXT_PDF}). '
                'OCR preprocessing (e.g., Tesseract / PyMuPDF OCR) is required before indexing.'
            )
            return ExtractionResult(
                success=False,
                file_path=file_path,
                file_type='pdf',
                total_pages=num_pages,
                pages=pages,
                needs_ocr=True,
                error=ocr_reason,
                pdf_metadata=dict(doc.metadata or {}),
            )

        return ExtractionResult(
            success=True,
            file_path=file_path,
            file_type='pdf',
            total_pages=num_pages,
            pages=pages,
            needs_ocr=False,
            pdf_metadata=dict(doc.metadata or {}),
        )
    except Exception as exc:
        return ExtractionResult(
            success=False, file_path=file_path, file_type='pdf',
            error=f'PDF extraction error: {exc}'
        )
    finally:
        doc.close()


def extract_text_file(file_path: str) -> ExtractionResult:
    """Extract text from UTF-8 plain text or markdown document."""
    if not os.path.isfile(file_path):
        return ExtractionResult(
            success=False, file_path=file_path, file_type='txt',
            error=f'File not found: {file_path}'
        )

    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        if not content.strip():
            return ExtractionResult(
                success=False, file_path=file_path, file_type='txt',
                error='Document file is empty.'
            )

        # Support explicit page breaks (\f) if multi-page structured text exists
        raw_pages = content.split('\f') if '\f' in content else [content]
        pages = [
            ExtractedPage(
                page_number=i + 1,
                text=pg.strip(),
                char_count=len(pg.strip()),
            )
            for i, pg in enumerate(raw_pages) if pg.strip()
        ]
        return ExtractionResult(
            success=True,
            file_path=file_path,
            file_type=os.path.splitext(file_path)[1].lower().lstrip('.') or 'txt',
            total_pages=len(pages),
            pages=pages,
        )
    except Exception as exc:
        return ExtractionResult(
            success=False, file_path=file_path, file_type='txt',
            error=f'Text extraction error: {exc}'
        )


def extract_document(file_path: str) -> ExtractionResult:
    """Dispatch extraction based on file extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        return extract_pdf(file_path)
    if ext in ('.txt', '.md', '.rst'):
        return extract_text_file(file_path)
    return ExtractionResult(
        success=False, file_path=file_path, file_type=ext.lstrip('.'),
        error=f'Unsupported document format: {ext}. Supported formats: .pdf, .txt, .md'
    )
