"""Background job that creates searchable copies of scanned PDFs."""

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.models import DocumentRecord
from ocr.service import OCRService


class OCRWorker(QThread):
    document_converted = Signal(int, object)
    log_message = Signal(str)
    progress_changed = Signal(int, int)
    completed = Signal()

    def __init__(self, documents: list[DocumentRecord], output_folder: Path) -> None:
        super().__init__()
        self.documents = documents
        self.output_folder = output_folder
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    def run(self) -> None:
        service = OCRService()
        targets = [document for document in self.documents if document.searchable is False]
        for index, document in enumerate(targets):
            if self._cancel_requested:
                self.log_message.emit("OCR conversion stopped by the user.")
                break
            destination = document.mirrored_destination(self.output_folder, "_OCR.pdf")
            if destination.exists():
                destination = document.mirrored_destination(self.output_folder, "_OCR_revised.pdf")
            self.log_message.emit(f"Converting {document.filename} to a searchable PDF…")
            try:
                service.convert_to_searchable_pdf(document.path, destination)
                document.processable_path = destination
                document.status = "OCR Complete"
                document.details = f"Saved: {destination.name}"
                self.log_message.emit(f"OCR complete: {destination.name}")
            except Exception as error:
                document.status = "OCR Error"
                document.details = str(error)
                self.log_message.emit(f"OCR failed for {document.filename}: {error}")
            self.document_converted.emit(self.documents.index(document), document)
            self.progress_changed.emit(index + 1, len(targets))
        self.completed.emit()
