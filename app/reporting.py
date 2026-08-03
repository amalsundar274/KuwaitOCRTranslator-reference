"""Batch reporting for document-processing results."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from app.models import DocumentRecord


def summarize(documents: list[DocumentRecord]) -> dict[str, int]:
    """Return simple, auditable counts for the dashboard and exported report."""
    statuses = [document.status.lower() for document in documents]
    return {
        "total": len(documents),
        "ready": sum(status in {"queued", "ready"} for status in statuses),
        "ocr_complete": sum(status == "ocr complete" for status in statuses),
        "offline_complete": sum(status == "translation complete" for status in statuses),
        "gemini_complete": sum(status == "gemini translation complete" for status in statuses),
        "errors": sum("error" in status for status in statuses),
    }


def export_csv_report(documents: list[DocumentRecord], output_folder: Path) -> Path:
    """Create a UTF-8 CSV report that opens directly in Microsoft Excel."""
    output_folder.mkdir(parents=True, exist_ok=True)
    destination = output_folder / f"translation_batch_report_{datetime.now():%Y%m%d-%H%M%S}.csv"
    summary = summarize(documents)
    with destination.open("w", newline="", encoding="utf-8-sig") as report:
        writer = csv.writer(report)
        writer.writerow(["ABS Translation Document Suite - Batch Report"])
        writer.writerow(["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
        writer.writerow([])
        writer.writerow(["Summary", "Count"])
        writer.writerows([
            ["Total documents", summary["total"]],
            ["Ready / queued", summary["ready"]],
            ["OCR complete", summary["ocr_complete"]],
            ["Offline translation complete", summary["offline_complete"]],
            ["Gemini translation complete", summary["gemini_complete"]],
            ["Errors", summary["errors"]],
        ])
        writer.writerow([])
        writer.writerow(["File", "Pages", "Searchable", "Status", "Details", "Source path", "Output path"])
        for document in documents:
            writer.writerow([
                document.filename,
                document.pages if document.pages is not None else "",
                "Yes" if document.searchable else ("No" if document.searchable is False else ""),
                document.status,
                document.details,
                str(document.path),
                str(document.processable_path or ""),
            ])
    return destination
