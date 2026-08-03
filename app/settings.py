"""Settings store with secure credentials management."""

import os

from PySide6.QtCore import QSettings

SERVICE_NAME = "ABSTranslationDocumentSuite"
KEY_USERNAME = "GeminiAPIKey"


def get_gemini_api_key() -> str:
    """Prefer a terminal environment key, then Windows Credential Manager (keyring), then QSettings."""
    if env_key := os.environ.get("GEMINI_API_KEY", "").strip():
        return env_key

    try:
        import keyring
        if key := keyring.get_password(SERVICE_NAME, KEY_USERNAME):
            return key.strip()
    except Exception:
        pass

    return str(QSettings("ABS", "ABS Translation Document Suite").value("gemini/api_key", "")).strip()


def set_gemini_api_key(api_key: str) -> None:
    """Store the API key securely in Windows Credential Manager and local settings."""
    api_key = api_key.strip()
    try:
        import keyring
        keyring.set_password(SERVICE_NAME, KEY_USERNAME, api_key)
    except Exception:
        pass

    QSettings("ABS", "ABS Translation Document Suite").setValue("gemini/api_key", api_key)

