"""Background PDF inspection worker.

Long-running PDF work stays out of the interface thread, keeping the window
responsive. Future OCR and translation steps will plug into this worker.
"""

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.models import DocumentRecord
from pdf.reader import inspect_pdf


class DocumentInspectionWorker(QThread):
    document_scanned = Signal(int, object)
    log_message = Signal(str)
    progress_changed = Signal(int, int)
    completed = Signal()

    def __init__(self, documents: list[DocumentRecord]) -> None:
        super().__init__()
        self.documents = documents
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    def run(self) -> None:
        total = len(self.documents)
        for index, document in enumerate(self.documents):
            if self._cancel_requested:
                self.log_message.emit("Inspection stopped by the user.")
                break

            self.log_message.emit(f"Inspecting {document.filename}…")
            try:
                result = inspect_pdf(Path(document.path))
                document.pages = result.page_count
                document.searchable = result.has_selectable_text
                document.status = "Ready"
                document.details = result.summary
                self.log_message.emit(f"Ready: {document.filename} — {result.summary}")
            except Exception as error:  # Keep a bad PDF from stopping the batch.
                document.status = "Error"
                document.details = str(error)
                self.log_message.emit(f"Could not read {document.filename}: {error}")

            self.document_scanned.emit(index, document)
            self.progress_changed.emit(index + 1, total)

        self.completed.emit()
