"""Windows scanner integration that saves acquired pages as a PDF."""

from __future__ import annotations

from datetime import datetime
from importlib.util import find_spec
from pathlib import Path
import sys
import uuid

import fitz


class ScannerError(RuntimeError):
    """Raised when a scanner cannot provide a usable document."""


class ScanCancelledError(ScannerError):
    """Raised when the user closes the Windows scanner dialog."""


class ScannerService:
    """Acquire pages through the Windows Image Acquisition dialog."""

    @staticmethod
    def availability() -> tuple[bool, str]:
        if sys.platform != "win32":
            return False, "Scanning is available only on Windows."
        if find_spec("win32com.client") is None:
            return False, "Install scanner support: python -m pip install pywin32"
        return True, "Choose a connected scanner and scan directly into a PDF."

    def scan_to_pdf(self, output_folder: Path) -> Path:
        ready, message = self.availability()
        if not ready:
            raise ScannerError(message)
        try:
            import win32com.client  # type: ignore[import-not-found]
            dialog = win32com.client.Dispatch("WIA.CommonDialog")
            # WIA device type 1 is a scanner. Without this argument, Windows
            # can offer phones and cameras, which only import pictures.
            device = dialog.ShowSelectDevice(1)
            if device is None:
                raise ScanCancelledError("Scanning was cancelled before a scanner was selected.")
            items = dialog.ShowSelectItems(device)
            if items is None or items.Count == 0:
                raise ScanCancelledError("No pages were selected for scanning.")
        except ScanCancelledError:
            raise
        except Exception as error:
            raise ScannerError(f"Could not open the Windows scanner dialog: {error}") from error

        scan_folder = output_folder / "scans"
        scan_folder.mkdir(parents=True, exist_ok=True)
        temporary_images: list[Path] = []
        try:
            for index in range(1, items.Count + 1):
                image_path = scan_folder / f".scan-{uuid.uuid4().hex}.jpg"
                image = dialog.ShowTransfer(items.Item(index))
                if image is None:
                    continue
                image.SaveFile(str(image_path))
                temporary_images.append(image_path)
            if not temporary_images:
                raise ScanCancelledError("The scanner did not return any pages.")

            destination = scan_folder / f"scanned-document-{datetime.now():%Y%m%d-%H%M%S}.pdf"
            document = fitz.open()
            try:
                for image_path in temporary_images:
                    image = fitz.open(image_path)
                    try:
                        rect = image[0].rect
                        page = document.new_page(width=rect.width, height=rect.height)
                        page.insert_image(rect, filename=str(image_path))
                    finally:
                        image.close()
                document.save(destination)
            finally:
                document.close()
            return destination
        except ScanCancelledError:
            raise
        except Exception as error:
            raise ScannerError(f"The scanned pages could not be saved as a PDF: {error}") from error
        finally:
            for image_path in temporary_images:
                image_path.unlink(missing_ok=True)
