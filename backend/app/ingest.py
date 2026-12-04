import argparse
import json
import sqlite3
from pathlib import Path

import httpx
import pymupdf

from .database import DATA, default_database, initialize
from .legal_sections import index_reviewed_provisions
from .legal_catalogue import link_verified_edition, seed_legal_catalogue
from .knowledge import download_pdf, ingest_pdf, load_registry, quality_report, read_specs, seed_knowledge


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest reviewed official PDFs into AmendLens")
    parser.add_argument("--db", type=Path, default=default_database())
    parser.add_argument("--dataset", type=Path, default=DATA)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="Import bundled official Constitution PDFs")
    commands.add_parser("report", help="Print the extraction quality report as JSON")
    link = commands.add_parser("link-legal-edition", help="Publish an independently verified archival edition")
    link.add_argument("instrument_id")
    link.add_argument("document_key")
    link.add_argument("version")
    for command in ("download", "import"):
        action = commands.add_parser(command)
        action.add_argument("manifest", type=Path, help="JSON list containing the edition record")
        action.add_argument("document_key")
        action.add_argument("version")
        if command == "import":
            action.add_argument("pdf", type=Path)
    index = commands.add_parser("index-legal-sections", help="Index reviewed slices of a verified legal PDF")
    index.add_argument("instrument_id")
    index.add_argument("version")
    index.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        initialize(args.db)
        if args.command == "seed":
            result = seed_knowledge(args.db, args.dataset)
        elif args.command == "report":
            result = quality_report(args.db)
        elif args.command == "link-legal-edition":
            seed_legal_catalogue(args.db)
            link_verified_edition(args.db, args.instrument_id, args.document_key, args.version)
            result = "linked"
        elif args.command == "index-legal-sections":
            result = index_reviewed_provisions(args.db, args.dataset, args.instrument_id, args.version, args.manifest)
        else:
            spec = next((item for item in read_specs(args.manifest)
                         if item.document_key == args.document_key and item.version == args.version), None)
            if spec is None:
                raise ValueError("Edition is absent from the supplied manifest")
            registry = load_registry(args.dataset)
            if args.command == "download":
                owner = registry.get(spec.source_id)
                if not owner or owner["verification"] != "verified":
                    raise ValueError("Download requires a verified registry source")
                with httpx.Client(timeout=30.0) as client, download_pdf(spec.official_url, owner["hosts"], client) as path:
                    result = ingest_pdf(args.db, args.dataset, spec, path, registry)
            else:
                result = ingest_pdf(args.db, args.dataset, spec, args.pdf, registry)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        if args.command == "seed" and "missing" in result.values():
            parser.exit(1, "Missing bundled PDF(s); use the manifest's official URLs to download them.\n")
    except (OSError, ValueError, httpx.HTTPError, pymupdf.FileDataError, sqlite3.Error) as error:
        parser.exit(1, f"Ingestion failed: {error}\n")


if __name__ == "__main__":
    main()
