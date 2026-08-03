"""Background worker for Gemini PDF translations."""

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.models import DocumentRecord
from pdf.writer import (
    write_bilingual_overlay_pdf,
    write_english_draft_docx,
    write_english_draft_pdf,
    write_side_by_side_pdf,
)
from translator.gemini_service import GeminiTranslationService


class GeminiTranslationWorker(QThread):
    document_translated = Signal(int, object)
    log_message = Signal(str)
    progress_changed = Signal(int, int)
    completed = Signal(bool)

    def __init__(
        self,
        documents: list[DocumentRecord],
        output_folder: Path,
        output_format: str = "pdf",
        domain: str = "general",
        layout_mode: str = "standard",
    ) -> None:
        super().__init__()
        self.documents = documents
        self.output_folder = output_folder
        self.output_format = output_format
        self.domain = domain
        self.layout_mode = layout_mode
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    def run(self) -> None:
        service = GeminiTranslationService()
        successful = False
        for index, record in enumerate(self.documents):
            if self._cancel_requested:
                self.log_message.emit("Gemini translation stopped by the user.")
                break
            self.log_message.emit(f"Sending {record.filename} to Gemini for {self.domain.title()} translation...")
            try:
                translated = service.translate_pdf(
                    record.path,
                    self.log_message.emit,
                    lambda: self._cancel_requested,
                    domain=self.domain,
                )

                extension = "docx" if self.output_format == "docx" else "pdf"
                destination = record.mirrored_destination(self.output_folder, f"_Translated.{extension}")
                if destination.exists():
                    destination = record.mirrored_destination(self.output_folder, f"_Translated_revised.{extension}")

                if self.output_format == "docx":
                    write_english_draft_docx(translated, destination, f"English Draft Translation - {record.filename}")
                elif self.layout_mode == "searchable_overlay":
                    write_bilingual_overlay_pdf(record.path, translated, destination, f"Bilingual Overlay - {record.filename}")
                elif self.layout_mode == "side_by_side":
                    write_side_by_side_pdf(record.path, translated, destination, f"Side-by-Side Draft - {record.filename}")
                else:
                    write_english_draft_pdf(translated, destination, f"English Draft Translation - {record.filename}")

                record.status = "Gemini Translation Complete"
                record.details = f"Saved: {destination.name}"
                self.log_message.emit(f"Gemini translation complete: {destination.name}")
                successful = True
            except Exception as error:
                record.status = "Gemini Translation Error"
                record.details = str(error)
                self.log_message.emit(f"Gemini translation failed for {record.filename}: {error}")
            self.document_translated.emit(index, record)
            self.progress_changed.emit(index + 1, len(self.documents))
        self.completed.emit(successful)
