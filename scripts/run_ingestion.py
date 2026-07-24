"""
run_ingestion.py — CLI to ingest statutes and precedents into the vector store.

Usage:
    python scripts/run_ingestion.py --type statute   --path data/raw/statutes/
    python scripts/run_ingestion.py --type precedent --path data/raw/precedents/
    python scripts/run_ingestion.py --all
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.config import settings
from backend.ingest import ingest_directory
from backend.logger import configure_root_logger, get_logger
from backend.schemas import DocumentType

configure_root_logger()
log = get_logger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="NyayaFlow ingestion CLI")
    parser.add_argument("--type", choices=["statute", "precedent"], help="Document type to ingest")
    parser.add_argument("--path", type=str, help="Path to file or directory")
    parser.add_argument("--all", action="store_true", help="Ingest both statutes and precedents from default paths")
    parser.add_argument("--no-recursive", action="store_true", help="Do not recurse into subdirectories")
    args = parser.parse_args()

    recursive = not args.no_recursive

    if args.all:
        log.info("Ingesting all statutes from %s", settings.raw_statutes_dir)
        r1 = ingest_directory(settings.raw_statutes_dir, DocumentType.STATUTE, recursive)
        log.info("Statutes done: %s", r1)

        log.info("Ingesting all precedents from %s", settings.raw_precedents_dir)
        r2 = ingest_directory(settings.raw_precedents_dir, DocumentType.PRECEDENT, recursive)
        log.info("Precedents done: %s", r2)
        return

    if not args.type or not args.path:
        parser.print_help()
        sys.exit(1)

    doc_type = DocumentType(args.type)
    path = Path(args.path)
    result = ingest_directory(path, doc_type, recursive) if path.is_dir() else __import__("backend.ingest", fromlist=["ingest_file"]).ingest_file(path, doc_type)
    log.info("Done: %s", result)


if __name__ == "__main__":
    main()
