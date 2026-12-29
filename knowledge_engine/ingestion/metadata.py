"""
Document Metadata Schema and Validation Utilities.
Preserves full provenance: title, organization, publication date, URL,
source type distinction, license info, and agronomic domain tags.
"""
import hashlib
import os
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from knowledge_engine import config


@dataclass
class DocumentMetadata:
    doc_id: str
    title: str
    document_name: str
    file_path: str
    category: str
    organization: str = 'AgriSense Curated Knowledge Base'
    publication_date: str = ''
    source_url: str = ''
    source_type: str = 'agrisense_curated_reference'
    license_info: str = 'Open-access / Academic educational reference'
    language: str = 'en'
    crops: List[str] = field(default_factory=list)
    diseases: List[str] = field(default_factory=list)
    regions: List[str] = field(default_factory=list)
    file_hash: str = ''
    total_pages: int = 1
    file_type: str = 'txt'

    def to_dict(self):
        return asdict(self)


def compute_file_sha256(file_path: str) -> str:
    """Compute SHA-256 digest of a file for incremental change detection."""
    h = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for block in iter(lambda: f.read(65536), b''):
            h.update(block)
    return h.hexdigest()


def compute_text_sha256(text: str) -> str:
    """Compute SHA-256 digest of normalized text to avoid duplicate chunk indexing."""
    normalized = ' '.join((text or '').lower().split())
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def normalize_category(category: Optional[str]) -> str:
    """Validate and normalize document category into supported taxonomy."""
    if not category:
        return 'crop_cultivation'
    cat = category.strip().lower().replace(' ', '_').replace('-', '_')
    if cat in config.CATEGORIES:
        return cat
    alias_map = {
        'crop': 'crop_cultivation',
        'crops': 'crop_cultivation',
        'disease': 'disease_management',
        'diseases': 'disease_management',
        'soil': 'soil_health',
        'fertilizer': 'fertilizer_nutrition',
        'nutrition': 'fertilizer_nutrition',
        'irrigation': 'irrigation_water',
        'water': 'irrigation_water',
        'weather': 'weather_advisory',
        'climate': 'weather_advisory',
        'scheme': 'government_schemes',
        'schemes': 'government_schemes',
        'sustainable': 'sustainable_farming',
        'uttarakhand': 'regional_uttarakhand',
        'regional': 'regional_uttarakhand',
    }
    return alias_map.get(cat, 'crop_cultivation')


def build_metadata_from_dict(raw_entry: dict, base_dir: str = None) -> DocumentMetadata:
    """Construct validated DocumentMetadata from a manifest dictionary."""
    file_path = raw_entry.get('file_path', '')
    if base_dir and file_path and not os.path.isabs(file_path):
        file_path = os.path.abspath(os.path.join(base_dir, file_path))

    ext = os.path.splitext(file_path)[1].lower().lstrip('.') or raw_entry.get('file_type', 'txt')
    file_hash = ''
    if file_path and os.path.isfile(file_path):
        file_hash = compute_file_sha256(file_path)

    source_type = raw_entry.get('source_type', 'agrisense_curated_reference')
    if source_type not in config.SOURCE_TYPES:
        source_type = 'agrisense_curated_reference'

    return DocumentMetadata(
        doc_id=str(raw_entry.get('doc_id') or os.path.splitext(os.path.basename(file_path))[0]),
        title=str(raw_entry.get('title') or os.path.basename(file_path)),
        document_name=str(raw_entry.get('document_name') or os.path.basename(file_path)),
        file_path=file_path,
        category=normalize_category(raw_entry.get('category')),
        organization=str(raw_entry.get('organization') or 'AgriSense Curated Knowledge Base'),
        publication_date=str(raw_entry.get('publication_date') or ''),
        source_url=str(raw_entry.get('source_url') or ''),
        source_type=source_type,
        license_info=str(raw_entry.get('license_info') or 'Open-access / Academic reference'),
        language=str(raw_entry.get('language') or 'en'),
        crops=[c.lower().strip() for c in raw_entry.get('crops', []) if c],
        diseases=[d.lower().strip() for d in raw_entry.get('diseases', []) if d],
        regions=[r.lower().strip() for r in raw_entry.get('regions', []) if r],
        file_hash=file_hash,
        total_pages=int(raw_entry.get('total_pages', 1)),
        file_type=ext,
    )
