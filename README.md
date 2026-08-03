# ABS Translation Document Suite

A Windows desktop foundation for processing Arabic and English PDFs. The first milestone provides PDF loading, drag-and-drop, document inspection, progress reporting, and activity logs. OCR, translation, and output generation are intentionally separated into modules so they can be added safely in later milestones.

## Run the application

Open a terminal in this folder and activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
python main.py
```

If PowerShell blocks activation, use Command Prompt instead:

```cmd
.venv\Scripts\activate.bat
python main.py
```

## Current features

- Drag and drop PDF files or folders
- Add multiple PDFs and scan a whole folder
- Detect page count and whether selectable text is present
- Progress bar, document table, and live log
- Choose an output folder
- Scan a document from a connected Windows scanner directly into a PDF
- Print selected PDFs using the Windows default printer
- Processing architecture ready for OCR, translation, and export

## Enable OCR conversion

OCR conversion uses two free Windows tools: **Tesseract OCR** and
**OCRmyPDF**. Both must be installed before the **Convert Scanned PDFs**
button becomes available. Install Arabic (`ara`) and English (`eng`) language
data in Tesseract. Converted copies are saved in the selected output folder;
the original PDFs are never changed.

## Scan and print

Connect a Windows-compatible scanner, then select **Scan Document**. The
Windows scanner dialog lets you choose a device and pages; the app saves the
result as a PDF in the selected output folder and adds it to the file list.
Install the scanner support once with `python -m pip install -r requirements.txt`.

To print, select one or more PDFs in the file list and choose **Print Selected**.
They are sent to the printer configured as the Windows default.

## Enable free offline translation

The project uses Argos Translate for free offline Arabic-to-English draft
translations. Once, while connected to the internet, run:

```cmd
python -m pip install -r requirements.txt
python scripts\install_free_translation.py
```

After that, translation runs locally. Its output is a clean English draft PDF
that must be reviewed before it is used as an official translation.

## Enable Gemini translation

Gemini reads the original PDF directly and can produce a better draft than the
offline translator. Install the updated requirements, then set your private key
in a PowerShell terminal before starting the app:

```powershell
python -m pip install -r requirements.txt
$env:GEMINI_API_KEY = "paste-your-private-key-here"
python main.py
```

The key is held only in that terminal session and is not written into this
project. Gemini translation sends the original PDF to Google's API.

### Gemini reliability controls

The activity log now shows uploading, preparing, translating, and retrying
states. Gemini API calls time out after three minutes by default, while file
preparation has a five-minute limit. For a longer one-time limit, set these
before starting the app:

```powershell
$env:GEMINI_REQUEST_TIMEOUT_SECONDS = "240"
$env:GEMINI_FILE_READY_TIMEOUT_SECONDS = "360"
python main.py
```

The default model is `gemini-3.6-flash`, with `gemini-2.5-flash` as a fallback.
Set `GEMINI_MODEL` before launching the app if your account needs a different
available model. PDFs larger than 50 MB must be compressed or split first.

## Planned modules

- `ocr/`: Arabic OCR and searchable-PDF conversion
- `translator/`: Arabic-to-English translation and terminology memory
- `pdf/`: PDF inspection and professional output generation
- `app/`: shared models, settings, and processing workflow
