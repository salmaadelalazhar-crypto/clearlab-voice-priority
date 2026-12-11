"""Local readers for common laboratory report files and scanned pages."""

from __future__ import annotations

import csv
import os
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET


SUPPORTED_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp",
    ".heic", ".heif", ".docx", ".odt", ".pptx", ".xlsx", ".xlsm", ".xls",
    ".csv", ".tsv", ".txt", ".rtf", ".html", ".htm", ".xml",
}


class DocumentReadError(Exception):
    """A report could not be opened or recognized by the local readers."""


def resource_path(relative: str | Path) -> Path:
    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        return Path(bundle_root) / "medical_analysis_reader" / relative
    return Path(__file__).resolve().parent / relative


def _configure_tesseract() -> None:
    import pytesseract

    bundled = resource_path(Path("assets") / "tesseract")
    executable = bundled / "tesseract.exe"
    if executable.is_file():
        pytesseract.pytesseract.tesseract_cmd = str(executable)
        os.environ["PATH"] = str(bundled) + os.pathsep + os.environ.get("PATH", "")
        tessdata = bundled / "tessdata"
        if tessdata.is_dir():
            os.environ["TESSDATA_PREFIX"] = str(tessdata)
        return

    system_executable = shutil.which("tesseract")
    if system_executable:
        pytesseract.pytesseract.tesseract_cmd = system_executable
        return
    raise DocumentReadError("OCR_UNAVAILABLE")


def _ocr_image(image) -> str:
    _configure_tesseract()
    import pytesseract

    try:
        return pytesseract.image_to_string(image, lang="eng+ara", config="--psm 6")
    except Exception as error:
        message = str(error).lower()
        if "traineddata" in message or "failed loading language" in message:
            raise DocumentReadError("OCR_LANGUAGES_UNAVAILABLE") from error
        raise DocumentReadError("OCR_FAILED") from error


def _image_pages(path: Path) -> list[str]:
    from PIL import Image, ImageSequence

    try:
        try:
            from pillow_heif import register_heif_opener

            register_heif_opener()
        except ImportError:
            pass
        with Image.open(path) as image:
            return [_ocr_image(frame.convert("RGB")) for frame in ImageSequence.Iterator(image)]
    except DocumentReadError:
        raise
    except Exception as error:
        raise DocumentReadError("IMAGE_UNREADABLE") from error


def _page_is_image_only(text: str) -> bool:
    useful = re.sub(r"\s+", "", text)
    return len(useful) < 30 or not re.search(r"[A-Za-z\u0600-\u06FF]", useful)


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        collected: list[str] = []
        needs_ocr: list[int] = []
        for index, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            collected.append(text)
            if _page_is_image_only(text):
                needs_ocr.append(index)
        if not needs_ocr:
            return "\n".join(collected)

        try:
            import fitz
            from PIL import Image
            import io

            pdf = fitz.open(str(path))
            for index in needs_ocr:
                pixmap = pdf[index].get_pixmap(matrix=fitz.Matrix(2.5, 2.5), alpha=False)
                image = Image.open(io.BytesIO(pixmap.tobytes("png"))).convert("RGB")
                ocr_text = _ocr_image(image)
                if ocr_text.strip():
                    collected[index] = ocr_text
            pdf.close()
        except DocumentReadError:
            raise
        except Exception as error:
            raise DocumentReadError("PDF_OCR_FAILED") from error
        return "\n".join(collected)
    except DocumentReadError:
        raise
    except Exception as error:
        raise DocumentReadError("PDF_UNREADABLE") from error


def _read_docx(path: Path) -> str:
    from docx import Document

    document = Document(str(path))
    lines = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            lines.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(lines)


def _read_pptx(path: Path) -> str:
    from pptx import Presentation

    presentation = Presentation(str(path))
    return "\n".join(
        shape.text.strip()
        for slide in presentation.slides
        for shape in slide.shapes
        if getattr(shape, "has_text_frame", False) and shape.text.strip()
    )


def _read_spreadsheet(path: Path, legacy: bool = False) -> str:
    lines: list[str] = []
    if legacy:
        import xlrd

        workbook = xlrd.open_workbook(str(path), on_demand=True)
        for sheet in workbook.sheets():
            lines.append(sheet.name)
            for row_index in range(sheet.nrows):
                values = [str(value).strip() for value in sheet.row_values(row_index) if str(value).strip()]
                if values:
                    lines.append(" | ".join(values))
    else:
        from openpyxl import load_workbook

        workbook = load_workbook(str(path), read_only=True, data_only=True)
        for sheet in workbook.worksheets:
            lines.append(sheet.title)
            for row in sheet.iter_rows(values_only=True):
                values = [str(value).strip() for value in row if value is not None and str(value).strip()]
                if values:
                    lines.append(" | ".join(values))
        workbook.close()
    return "\n".join(lines)


def _read_csv(path: Path, delimiter: str) -> str:
    lines: list[str] = []
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        for row in csv.reader(handle, delimiter=delimiter):
            values = [value.strip() for value in row if value.strip()]
            if values:
                lines.append(" | ".join(values))
    return "\n".join(lines)


def _read_text(path: Path) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1256", "cp1252", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def read_document(file_path: str | Path) -> str:
    """Read text locally from supported formats, using OCR for scanned pages."""
    path = Path(file_path)
    extension = path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise DocumentReadError("UNSUPPORTED_FORMAT")
    if not path.is_file():
        raise DocumentReadError("FILE_NOT_FOUND")

    try:
        if extension == ".pdf":
            text = _read_pdf(path)
        elif extension in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".heic", ".heif"}:
            text = "\n".join(_image_pages(path))
        elif extension == ".docx":
            text = _read_docx(path)
        elif extension == ".pptx":
            text = _read_pptx(path)
        elif extension in {".xlsx", ".xlsm"}:
            text = _read_spreadsheet(path)
        elif extension == ".xls":
            text = _read_spreadsheet(path, legacy=True)
        elif extension == ".csv":
            text = _read_csv(path, ",")
        elif extension == ".tsv":
            text = _read_csv(path, "\t")
        elif extension in {".html", ".htm"}:
            from bs4 import BeautifulSoup

            text = BeautifulSoup(_read_text(path), "html.parser").get_text("\n")
        elif extension == ".xml":
            root = ET.parse(path).getroot()
            text = "\n".join(value.strip() for value in root.itertext() if value.strip())
        elif extension == ".rtf":
            from striprtf.striprtf import rtf_to_text

            text = rtf_to_text(_read_text(path))
        elif extension == ".odt":
            from odf import teletype
            from odf.opendocument import load

            document = load(str(path))
            text = teletype.extractText(document.text)
        else:
            text = _read_text(path)
    except DocumentReadError:
        raise
    except Exception as error:
        raise DocumentReadError("FILE_UNREADABLE") from error

    cleaned = text.strip()
    if not cleaned:
        raise DocumentReadError("NO_TEXT_FOUND")
    return cleaned