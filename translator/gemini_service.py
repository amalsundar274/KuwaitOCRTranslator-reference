"""Gemini-powered PDF translation with timeouts, retries, and progress updates."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import os
import time

from app.settings import get_gemini_api_key


@dataclass(frozen=True)
class GeminiAvailability:
    ready: bool
    message: str


class GeminiTranslationService:
    DEFAULT_REQUEST_TIMEOUT_SECONDS = 180
    DEFAULT_FILE_READY_TIMEOUT_SECONDS = 300
    MAX_PDF_BYTES = 50 * 1024 * 1024

    def availability(self) -> GeminiAvailability:
        if not get_gemini_api_key():
            return GeminiAvailability(False, "Set GEMINI_API_KEY on this computer to enable Gemini translation.")
        try:
            from google import genai  # noqa: F401
        except ImportError:
            return GeminiAvailability(False, "Install the Google GenAI package to enable Gemini translation.")
        return GeminiAvailability(True, "Gemini translation is ready.")

    DOMAIN_PROMPTS = {
        "legal": """Translate this Arabic document into clear, precise legal English suitable for Kuwait legal & judicial contexts.
Maintain standard legal terminology (e.g. 'State of Kuwait', 'Decree Law', 'Ministerial Decision', 'Court of Cassation', 'Court of Appeal', 'Preamble', 'Article').
Preserve article numbers, clause structure, dates (Gregorian/Hijri), monetary values in Kuwaiti Dinars (KWD), party names, and notary stamp notations.
Mark unreadable signatures/seals as [Seal/Signature] and unclear text as [unclear]. Return only the translated English text.""",

        "commercial": """Translate this Arabic document into formal commercial and financial English suitable for Kuwait corporate records.
Preserve company names, Commercial Registration (CR) numbers, capital amounts in KWD, shareholder percentages, table structures, and executive titles (e.g. 'Chairman', 'Managing Director', 'Ministry of Commerce and Industry').
Mark unreadable text as [unclear]. Return only the translated English text with clear formatting.""",

        "government": """Translate this official Arabic government document into formal official English.
Preserve official Ministry names (e.g. 'Ministry of Interior', 'Ministry of Justice', 'Public Authority for Civil Information'), Reference numbers, Issue Dates, Civil ID numbers, and letterhead layout.
Mark seals/stamps as [Official Stamp/Seal] and unreadable text as [unclear]. Return only the translated English text.""",

        "medical": """Translate this Arabic medical document into precise clinical English.
Preserve medical terminology, patient demographics, diagnosis details, laboratory values, prescription dosages, physician names, and health authority/hospital names.
Mark unreadable text as [unclear]. Return only the translated English text.""",

        "general": """Translate this Arabic document into clear professional English.
Preserve headings, numbered clauses, labels, dates, amounts, company names, and table-like structure where possible. Do not invent missing content. Mark unreadable text as [unclear]. Return only the English translation, with short paragraphs and headings. This is a draft and not a certified translation.""",
    }

    def translate_pdf(
        self,
        source: Path,
        on_status: Callable[[str], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
        domain: str = "general",
    ) -> str:
        status = self.availability()
        if not status.ready:
            raise RuntimeError(status.message)
        if not source.is_file():
            raise FileNotFoundError(f"PDF not found: {source}")
        if source.stat().st_size > self.MAX_PDF_BYTES:
            raise ValueError(f"{source.name} is larger than 50 MB. Reduce the PDF size or split it before sending it to Gemini.")

        from google import genai
        request_timeout = self._positive_int("GEMINI_REQUEST_TIMEOUT_SECONDS", self.DEFAULT_REQUEST_TIMEOUT_SECONDS)
        ready_timeout = self._positive_int("GEMINI_FILE_READY_TIMEOUT_SECONDS", self.DEFAULT_FILE_READY_TIMEOUT_SECONDS)
        client = genai.Client(api_key=get_gemini_api_key(), http_options={"timeout": request_timeout * 1000})
        uploaded_pdf = None
        prompt = self.DOMAIN_PROMPTS.get(domain.lower(), self.DOMAIN_PROMPTS["general"])

        models = [os.environ["GEMINI_MODEL"]] if os.environ.get("GEMINI_MODEL") else ["gemini-3.6-flash", "gemini-2.5-flash"]
        errors: list[str] = []
        try:
            self._check_cancelled(cancelled)
            self._status(on_status, f"Uploading {source.name} to Gemini...")
            uploaded_pdf = client.files.upload(file=source)
            self._wait_until_ready(client, uploaded_pdf, ready_timeout, on_status, cancelled)
            for model in models:
                for attempt in range(2):
                    self._check_cancelled(cancelled)
                    self._status(on_status, f"Gemini is translating with {model} (attempt {attempt + 1} of 2)...")
                    try:
                        response = client.models.generate_content(model=model, contents=[uploaded_pdf, prompt])
                        if response.text:
                            return response.text
                        errors.append(f"{model}: Gemini returned no translation text.")
                        break
                    except Exception as error:
                        message = str(error)
                        errors.append(f"{model}: {message}")
                        if self._is_retryable(message) and attempt == 0:
                            self._status(on_status, "Gemini is busy. Retrying once in 5 seconds...")
                            self._sleep_with_cancellation(5, cancelled)
                            continue
                        break
            raise RuntimeError(f"Gemini could not process the document. {errors[-1] if errors else 'No diagnostic was returned.'}")
        except TimeoutError as error:
            raise RuntimeError(f"Gemini did not respond within {request_timeout} seconds. Try again later or use a smaller PDF.") from error
        finally:
            if uploaded_pdf and getattr(uploaded_pdf, "name", None):
                try:
                    client.files.delete(name=uploaded_pdf.name)
                except Exception:
                    pass

    @staticmethod
    def _positive_int(name: str, default: int) -> int:
        try:
            return max(1, int(os.environ.get(name, default)))
        except ValueError:
            return default

    @staticmethod
    def _status(callback: Callable[[str], None] | None, message: str) -> None:
        if callback:
            callback(message)

    @staticmethod
    def _check_cancelled(cancelled: Callable[[], bool] | None) -> None:
        if cancelled and cancelled():
            raise RuntimeError("Gemini translation was stopped by the user.")

    def _wait_until_ready(self, client, uploaded_pdf, timeout: int, on_status, cancelled) -> None:
        deadline = time.monotonic() + timeout
        while True:
            self._check_cancelled(cancelled)
            state = getattr(getattr(uploaded_pdf, "state", None), "name", "ACTIVE")
            if state in {"ACTIVE", "READY"}:
                return
            if state in {"FAILED", "ERROR"}:
                raise RuntimeError(f"Gemini could not prepare the uploaded PDF (state: {state}).")
            remaining = int(deadline - time.monotonic())
            if remaining <= 0:
                raise TimeoutError("Timed out while Gemini was preparing the uploaded PDF.")
            self._status(on_status, f"Gemini is preparing the PDF ({state.lower()}; up to {remaining}s remaining)...")
            self._sleep_with_cancellation(5, cancelled)
            uploaded_pdf = client.files.get(name=uploaded_pdf.name)

    def _sleep_with_cancellation(self, seconds: int, cancelled: Callable[[], bool] | None) -> None:
        for _ in range(seconds):
            self._check_cancelled(cancelled)
            time.sleep(1)

    @staticmethod
    def _is_retryable(message: str) -> bool:
        upper = message.upper()
        return any(marker in upper for marker in ("429", "500", "502", "503", "504", "UNAVAILABLE", "RESOURCE_EXHAUSTED"))
