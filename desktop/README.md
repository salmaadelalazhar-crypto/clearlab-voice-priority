# Medical Analysis Reader

Windows desktop app for reading common medical-report files aloud. The app chooses Arabic for Arabic Windows and English otherwise; it does not offer a language switch or provide diagnoses.

## Source setup

Use Python 3.11, then install `desktop/requirements.txt`. Speech voices and Tesseract OCR data are downloaded by the Windows build workflow and are not included in this source package.

From the repository root in PowerShell:

```powershell
python -m pip install -r desktop/requirements.txt
$env:PYTHONPATH = "desktop"
python -m medical_analysis_reader
```

## Windows build

Run the **Build Medical Analysis Reader for Windows** GitHub Actions workflow. It checks Python syntax, downloads the Arabic and English speech voices plus OCR files, builds a single Windows executable, and runs that packaged app for a 30-second smoke check. The executable is uploaded as a workflow artifact.

The app exports MP3 audio. If the MP3 encoder is unavailable when running from source, it falls back to WAV.