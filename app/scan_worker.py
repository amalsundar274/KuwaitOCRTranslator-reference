"""Background worker for scanning without freezing the interface."""

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.scanner_service import ScanCancelledError, ScannerError, ScannerService


class ScanWorker(QThread):
    log_message = Signal(str)
    scan_completed = Signal(object)
    completed = Signal(bool)

    def __init__(self, output_folder: Path) -> None:
        super().__init__()
        self.output_folder = output_folder

    def run(self) -> None:
        self.log_message.emit("Opening the Windows scanner dialog.")
        try:
            destination = ScannerService().scan_to_pdf(self.output_folder)
        except ScanCancelledError as error:
            self.log_message.emit(str(error))
            self.completed.emit(False)
        except ScannerError as error:
            self.log_message.emit(f"Scanner error: {error}")
            self.completed.emit(False)
        else:
            self.scan_completed.emit(destination)
            self.log_message.emit(f"Scanned PDF saved to: {destination}")
            self.completed.emit(True)
