# Building the Windows application

1. Double-click `build_exe.bat` in this project folder.
2. Wait for the build to finish.
3. Open the `dist` folder.
4. The folder named `ABS Translation Document Suite` is the portable application package. Copy that entire folder to another Windows computer.

## On each new computer

1. Install Tesseract OCR with Arabic (`ara`) and English (`eng`) language support.
2. Install Ghostscript.
3. Start `ABS Translation Document Suite.exe`.
4. Click **Set Gemini API Key** and paste that computer user's Gemini key. The app keeps it in that Windows user's local settings, not in the application folder.

The Gemini key is private. Do not include it when copying or sharing the application package.
