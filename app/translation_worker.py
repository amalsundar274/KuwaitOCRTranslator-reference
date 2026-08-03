"""Background worker for free offline Arabic-to-English draft PDFs."""

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.models import DocumentRecord
from pdf.reader import extract_text
from pdf.writer import write_english_draft_docx, write_english_draft_pdf
from translator.service import TranslationService


class TranslationWorker(QThread):
    document_translated = Signal(int, object)
    log_message = Signal(str)
    progress_changed = Signal(int, int)
    completed = Signal()

    def __init__(self, documents: list[DocumentRecord], output_folder: Path, output_format: str = "pdf") -> None:
        super().__init__()
        self.documents = documents
        self.output_folder = output_folder
        self.output_format = output_format

    def run(self) -> None:
        service = TranslationService()
        eligible = [record for record in self.documents if record.searchable or record.processable_path]
        for index, record in enumerate(eligible):
            source = record.processable_path or record.path
            self.log_message.emit(f"Translating {record.filename} with the free offline engine…")
            try:
                source_text = extract_text(source)
                if not source_text:
                    raise ValueError("No selectable text was found. Run OCR conversion first.")
                translated = service.translate_arabic_to_english(source_text)
                extension = "docx" if self.output_format == "docx" else "pdf"
                destination = record.mirrored_destination(self.output_folder, f"_Translated.{extension}")
                if destination.exists():
                    destination = record.mirrored_destination(self.output_folder, f"_Translated_revised.{extension}")
                writer = write_english_draft_docx if self.output_format == "docx" else write_english_draft_pdf
                writer(translated, destination, f"English Draft Translation - {record.filename}")
                record.status = "Translation Complete"
                record.details = f"Saved: {destination.name}"
                self.log_message.emit(f"Translation complete: {destination.name}")
            except Exception as error:
                record.status = "Translation Error"
                record.details = str(error)
                self.log_message.emit(f"Translation failed for {record.filename}: {error}")
            self.document_translated.emit(self.documents.index(record), record)
            self.progress_changed.emit(index + 1, len(eligible))
        self.completed.emit()
