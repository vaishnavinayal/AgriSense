"""
Repeatable CLI Script to Build or Update the AgriSense Knowledge Base Index.
Usage:
  python -m knowledge_engine.build_index          # Incremental (skips unchanged files)
  python -m knowledge_engine.build_index --force  # Re-extract & re-embed all documents
"""
import argparse
import json
from knowledge_engine.ingestion.document_loader import ingest_from_manifest


def main():
    parser = argparse.ArgumentParser(description='Build/Update AgriSense RAG Knowledge Base Index')
    parser.add_argument('--force', action='store_true', help='Force re-indexing of all documents even if unchanged.')
    args = parser.parse_args()

    print('Building AgriSense Agricultural Knowledge Index (LLM-Free: PyMuPDF + MiniLM + FAISS + BM25)...')
    summary = ingest_from_manifest(force=args.force)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
