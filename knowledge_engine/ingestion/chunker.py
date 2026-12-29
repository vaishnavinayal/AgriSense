"""
Heading-Aware, Overlapping Passage Chunker.
Groups meaningful paragraphs (~400-700 tokens target via 320-460 word budget)
with overlap, page provenance tracking, and SHA-256 deduplication.
"""
import re
from dataclasses import dataclass
from typing import List, Set
from knowledge_engine import config
from knowledge_engine.ingestion.text_cleaner import is_heading_line
from knowledge_engine.ingestion.metadata import compute_text_sha256


@dataclass
class TextChunk:
    chunk_id: str
    doc_id: str
    chunk_index: int
    text: str
    section_heading: str
    page_start: int
    page_end: int
    word_count: int
    approx_tokens: int
    chunk_hash: str


def _split_into_blocks(page_text: str) -> List[tuple]:
    """Split cleaned page text into (heading, block_text) tuples."""
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', page_text or '') if p.strip()]
    blocks = []
    current_heading = ''
    for para in paragraphs:
        lines = para.splitlines()
        if len(lines) == 1 and is_heading_line(lines[0]):
            current_heading = lines[0].lstrip('#').strip()
            blocks.append((current_heading, f"[{current_heading}]"))
        elif len(lines) > 1 and is_heading_line(lines[0]):
            current_heading = lines[0].lstrip('#').strip()
            body = '\n'.join(lines[1:]).strip()
            blocks.append((current_heading, f"[{current_heading}]\n{body}" if body else f"[{current_heading}]"))
        else:
            blocks.append((current_heading, para))
    return blocks


def _split_oversized_block(text: str, max_words: int, overlap_words: int) -> List[str]:
    """Split an unusually long block by sentences while preserving overlap."""
    sentences = re.split(r'(?<=[.!?])\s+|\n', text.strip())
    segments = []
    curr_words: List[str] = []

    for sent in sentences:
        s_words = sent.split()
        if not s_words:
            continue
        if len(curr_words) + len(s_words) > max_words and curr_words:
            segments.append(' '.join(curr_words))
            curr_words = curr_words[-overlap_words:] if overlap_words > 0 else []
        curr_words.extend(s_words)

    if curr_words:
        segments.append(' '.join(curr_words))
    return segments


def chunk_document_pages(
    doc_id: str,
    cleaned_pages: List[tuple],
    target_words: int = config.CHUNK_TARGET_WORDS,
    max_words: int = config.CHUNK_MAX_WORDS,
    overlap_words: int = config.CHUNK_OVERLAP_WORDS,
    existing_hashes: Set[str] = None,
) -> List[TextChunk]:
    """
    Create deduplicated, overlapping chunks from [(page_number, cleaned_text), ...].
    Preserves exact page ranges and nearest section heading for citations.
    """
    seen_hashes: Set[str] = set(existing_hashes or set())
    chunks: List[TextChunk] = []

    buffer_texts: List[str] = []
    buffer_pages: List[int] = []
    buffer_heading = ''
    running_heading = ''
    buffer_word_count = 0

    def _flush_buffer():
        nonlocal buffer_texts, buffer_pages, buffer_word_count
        if not buffer_texts:
            return
        full_text = '\n\n'.join(buffer_texts).strip()
        words = full_text.split()
        if len(words) < config.CHUNK_MIN_WORDS and chunks:
            # Skip tiny trailing fragments already covered by previous overlap
            buffer_texts = []
            buffer_pages = []
            buffer_word_count = 0
            return

        c_hash = compute_text_sha256(full_text)
        if c_hash in seen_hashes:
            buffer_texts = []
            buffer_pages = []
            buffer_word_count = 0
            return
        seen_hashes.add(c_hash)

        idx = len(chunks)
        chunks.append(TextChunk(
            chunk_id=f"{doc_id}::chunk_{idx:04d}",
            doc_id=doc_id,
            chunk_index=idx,
            text=full_text,
            section_heading=buffer_heading or running_heading or 'General',
            page_start=min(buffer_pages) if buffer_pages else 1,
            page_end=max(buffer_pages) if buffer_pages else 1,
            word_count=len(words),
            approx_tokens=int(round(len(words) * 1.33)),
            chunk_hash=c_hash,
        ))

        # Carry trailing overlap words into next chunk buffer for continuity
        if overlap_words > 0 and len(words) > overlap_words:
            overlap_snippet = ' '.join(words[-overlap_words:])
            last_page = max(buffer_pages) if buffer_pages else 1
            buffer_texts = [overlap_snippet]
            buffer_pages = [last_page]
            buffer_word_count = len(overlap_snippet.split())
        else:
            buffer_texts = []
            buffer_pages = []
            buffer_word_count = 0

    for page_num, page_text in cleaned_pages:
        for heading, block in _split_into_blocks(page_text):
            if heading:
                running_heading = heading
                if not buffer_heading:
                    buffer_heading = heading

            b_words = len(block.split())
            if b_words > max_words:
                # Flush current buffer before slicing oversized block
                _flush_buffer()
                for sub_piece in _split_oversized_block(block, max_words, overlap_words):
                    sub_words = len(sub_piece.split())
                    buffer_texts = [sub_piece]
                    buffer_pages = [page_num]
                    buffer_heading = heading or running_heading
                    buffer_word_count = sub_words
                    _flush_buffer()
                continue

            if buffer_word_count + b_words > target_words and buffer_word_count >= config.CHUNK_MIN_WORDS:
                _flush_buffer()
                buffer_heading = heading or running_heading

            buffer_texts.append(block)
            buffer_pages.append(page_num)
            if not buffer_heading and running_heading:
                buffer_heading = running_heading
            buffer_word_count += b_words

    _flush_buffer()
    return chunks
