"""Free offline Arabic-to-English translation using Argos Translate."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TranslationAvailability:
    ready: bool
    message: str


class TranslationService:
    def availability(self) -> TranslationAvailability:
        try:
            import argostranslate.translate
        except ImportError:
            return TranslationAvailability(False, "Install the free Argos Translate package to enable translation.")

        installed_languages = argostranslate.translate.get_installed_languages()
        codes = {language.code for language in installed_languages}
        if not {"ar", "en"}.issubset(codes):
            return TranslationAvailability(False, "Install the free Arabic → English language model to enable translation.")
        return TranslationAvailability(True, "Free offline Arabic → English translation is ready.")

    def translate_arabic_to_english(self, text: str) -> str:
        status = self.availability()
        if not status.ready:
            raise RuntimeError(status.message)
        import argostranslate.translate

        # Translate manageable paragraphs to avoid overloading the local model.
        paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
        return "\n\n".join(argostranslate.translate.translate(paragraph, "ar", "en") for paragraph in paragraphs)
