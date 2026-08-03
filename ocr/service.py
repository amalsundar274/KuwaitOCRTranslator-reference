"""Arabic and English searchable-PDF conversion through OCRmyPDF."""

from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import subprocess


@dataclass(frozen=True)
class OCRAvailability:
    ready: bool
    message: str


class OCRService:
    """Wrap the local OCRmyPDF command without changing the original file."""

    @staticmethod
    def _make_tesseract_available() -> bool:
        """Use the normal Windows installation location when PATH is not set."""
        if shutil.which("tesseract"):
            return True
        standard_location = Path(r"C:\Program Files\Tesseract-OCR")
        executable = standard_location / "tesseract.exe"
        if executable.exists():
            os.environ["PATH"] = f"{standard_location}{os.pathsep}{os.environ.get('PATH', '')}"
            return True
        return False

    def availability(self) -> OCRAvailability:
        missing = []
        if not self._make_tesseract_available():
            missing.append("Tesseract OCR")
        if not shutil.which("ocrmypdf"):
            missing.append("OCRmyPDF")
        if missing:
            return OCRAvailability(False, f"Install {' and '.join(missing)} to enable OCR conversion.")
        return OCRAvailability(True, "OCR conversion is ready (Arabic + English).")

    def convert_to_searchable_pdf(self, source: Path, destination: Path) -> Path:
        status = self.availability()
        if not status.ready:
            raise RuntimeError(status.message)

        destination.parent.mkdir(parents=True, exist_ok=True)
        command = [
            "ocrmypdf", "--language", "ara+eng", "--rotate-pages", "--deskew",
            "--skip-text", "--output-type", "pdf", "--jobs", "1",
            str(source), str(destination),
        ]
        run_options = {"capture_output": True, "text": True, "check": False}
        if os.name == "nt":
            run_options["creationflags"] = subprocess.CREATE_NO_WINDOW
        result = subprocess.run(command, **run_options)
        if result.returncode != 0:
            details = (result.stderr or result.stdout).strip()
            raise RuntimeError(details or "OCRmyPDF could not convert this file.")
        return destination
