# Medical Analysis Reader — قارئ التحاليل الطبية

Windows desktop app for reading common medical lab-report files aloud **100% locally and offline**. The app selects **Arabic** on Arabic Windows and **English** otherwise; it does not offer a manual language switch or provide medical diagnoses.

> **Medical notice:** Extracted results and spoken summaries are assistive only and do not replace evaluation by a qualified physician.

## Features
- **Local document & OCR reading:** Supports `.pdf`, images (`.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.bmp`, `.webp`, `.heic`, `.heif`), `.docx`, `.odt`, `.pptx`, `.xlsx`, `.xlsm`, `.xls`, `.csv`, `.tsv`, `.txt`, `.rtf`, `.html`, `.htm`, and `.xml`, using local **Tesseract OCR** (`eng+ara`) for scanned pages.
- **Prioritized lab extraction:** Separates patient context from lab rows and orders results by priority (critical, abnormal, within range, unclassified).
- **Offline neural speech (MP3):** Uses **Piper TTS** (`ar_JO-kareem-medium` for Arabic, `en_US-lessac-medium` for English) encoded to **MP3** via `lameenc`, falling back to **WAV** if `lameenc` is unavailable when running from source.
- **Excel export:** Exports structured `.xlsx` reports with two sheets (`Key results` and `Patient context`), formatted right-to-left for Arabic.

## Source setup

Use Python 3.11, then install `desktop/requirements.txt`. Piper speech voices and Tesseract OCR data are downloaded by the Windows build workflow and are not included in this source package.

From the repository root in PowerShell:

```powershell
python -m pip install -r desktop/requirements.txt
$env:PYTHONPATH = "desktop"
python -m medical_analysis_reader
```

## Windows build

Run the **Build Medical Analysis Reader for Windows** GitHub Actions workflow. It checks Python syntax, downloads the Arabic and English Piper voices plus OCR files, builds the app as a complete folder, and runs its executable for a 30-second smoke check. The complete folder is compressed as `Medical-Analysis-Reader-Windows.zip` and uploaded as a workflow artifact; extract it completely before launching `MedicalAnalysisReader.exe`.

## بالعربية

تطبيق ويندوز لقراءة تقارير التحاليل الطبية بصوت واضح **محلياً بالكامل بدون إنترنت**. يختار التطبيق اللغة العربية تلقائياً على ويندوز العربي والإنجليزية في غير ذلك، دون زر تبديل لغة أو إصدار تشخيصات طبية.

- **قراءة الملفات محلياً:** يدعم PDF والصور (بما فيها الممسوحة ضوئياً عبر **Tesseract OCR** بالعربية والإنجليزية) وملفات Word وExcel وPowerPoint وODT وCSV/TSV وTXT وRTF وHTML وXML.
- **ترتيب النتائج حسب الأولوية:** يفصل بيانات المريض عن نتائج التحاليل ويرتب النتائج من الحرجة وغير الطبيعية إلى الطبيعية وغير المصنفة.
- **نطق محلي أوفلاين (`MP3`):** يعتمد على **Piper TTS** (العربي `ar_JO-kareem-medium` والإنجليزي `en_US-lessac-medium`) مع ترميز `MP3` عبر `lameenc` (ويرجع إلى `WAV` عند غياب `lameenc` أثناء التشغيل من المصدر).
- **تصدير `Excel`:** يصدّر ملف `.xlsx` بورقتين (النتائج المهمة وبيانات المريض) متوافق مع القراءة من اليمين لليسار في العربية.
- **البناء لويندوز:** شغّل سير العمل **Build Medical Analysis Reader for Windows** في تبويب Actions، ثم نزّل `Medical-Analysis-Reader-Windows.zip` وفك ضغطه كاملاً قبل تشغيل `MedicalAnalysisReader.exe`.
