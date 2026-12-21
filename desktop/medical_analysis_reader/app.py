"""Accessible PySide6 interface for local medical report reading."""

from __future__ import annotations

from pathlib import Path
import shutil
import sys
import tempfile

from PySide6.QtCore import QThread, QTimer, QUrl, Signal, Qt
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .analysis import CONTEXT_KEYS, ReportAnalysis, analyze_report, make_spoken_report
from .documents import DocumentReadError, SUPPORTED_EXTENSIONS, read_document
from .language import detect_language
from .speech import SpeechError, available_voices, create_audio


TEXT = {
    "en": {
        "subtitle": "Local report reading for clinicians",
        "local_note": "Your report stays on this device.",
        "open": "Open report…",
        "voice": "Voice",
        "play": "Play / pause",
        "stop": "Stop",
        "save_audio": "Save audio (MP3)…",
        "save_audio_wav": "Save audio (WAV)…",
        "export": "Download key data (Excel)…",
        "patient": "Patient context",
        "results": "Key results",
        "test": "Test",
        "value": "Result",
        "unit": "Unit",
        "range": "Reference range",
        "status": "Status",
        "details": "Spoken report",
        "caution": "Automated extraction can be wrong. Check the original report; this app does not diagnose.",
        "welcome": "Open a report to extract and read its contents aloud.",
        "reading": "Reading the report and preparing its audio…",
        "analyzing": "Report details extracted. Creating the spoken report…",
        "playing": "Reading aloud.",
        "paused": "Audio paused.",
        "stopped": "Audio stopped.",
        "finished": "Report ready.",
        "no_facts": "No patient details extracted.",
        "no_results": "No structured lab results were extracted.",
        "file_filter": "Supported reports",
        "audio_filter": "MP3 audio",
        "audio_filter_wav": "WAV audio",
        "excel_filter": "Excel workbook",
        "error_title": "Could not open report",
        "unsupported": "This file type is not supported.",
        "not_found": "The selected file could not be found.",
        "unreadable": "The file could not be read. Check that it is not damaged or password-protected.",
        "empty": "No readable text was found in this file.",
        "ocr_unavailable": "OCR is not available. Install Tesseract or use the packaged Windows version.",
        "ocr_languages": "Arabic or English OCR data is missing. Use the packaged Windows version.",
        "ocr_failed": "The scanned page could not be read.",
        "voice_missing": "The local English voice is not installed. Use the packaged Windows version.",
        "speech_failed": "Speech could not be generated. Try another report or voice.",
        "player_failed": "Audio could not be played on this device.",
        "save_title": "Save spoken report",
        "excel_title": "Save important report data",
        "saved": "File saved.",
        "save_failed": "The file could not be saved.",
    },
    "ar": {
        "subtitle": "قارئ محلي للتقارير الطبية",
        "local_note": "يبقى التقرير على هذا الجهاز.",
        "open": "فتح تقرير…",
        "voice": "الصوت",
        "play": "تشغيل / إيقاف مؤقت",
        "stop": "إيقاف",
        "save_audio": "حفظ الصوت (MP3)…",
        "save_audio_wav": "حفظ الصوت (WAV)…",
        "export": "تنزيل أهم البيانات (Excel)…",
        "patient": "بيانات المريض",
        "results": "النتائج المهمة",
        "test": "التحليل",
        "value": "النتيجة",
        "unit": "الوحدة",
        "range": "المدى المرجعي",
        "status": "الحالة",
        "details": "النص المقروء",
        "caution": "قد يخطئ الاستخراج الآلي. راجع التقرير الأصلي؛ هذا التطبيق لا يقدم تشخيصًا.",
        "welcome": "افتح تقريرًا لاستخراج محتواه وقراءته بصوت واضح.",
        "reading": "جارٍ قراءة التقرير وتجهيز صوته…",
        "analyzing": "اكتمل استخراج البيانات. جارٍ إنشاء القراءة الصوتية…",
        "playing": "جارٍ قراءة التقرير بصوت مسموع.",
        "paused": "الصوت متوقف مؤقتًا.",
        "stopped": "تم إيقاف الصوت.",
        "finished": "التقرير جاهز.",
        "no_facts": "لم تُستخرج بيانات للمريض.",
        "no_results": "لم تُستخرج نتائج مخبرية منظمة.",
        "file_filter": "التقارير المدعومة",
        "audio_filter": "ملف صوت MP3",
        "audio_filter_wav": "ملف صوت WAV",
        "excel_filter": "ملف Excel",
        "error_title": "تعذرت قراءة التقرير",
        "unsupported": "صيغة هذا الملف غير مدعومة.",
        "not_found": "تعذر العثور على الملف المحدد.",
        "unreadable": "تعذرت قراءة الملف. تحقق من سلامته أو من عدم حمايته بكلمة مرور.",
        "empty": "لم يُعثر على نص قابل للقراءة في الملف.",
        "ocr_unavailable": "ميزة قراءة الصور غير متاحة. ثبّت Tesseract أو استخدم نسخة Windows المرفقة.",
        "ocr_languages": "بيانات القراءة الضوئية العربية أو الإنجليزية غير متوفرة. استخدم نسخة Windows المرفقة.",
        "ocr_failed": "تعذرت قراءة الصفحة المصورة.",
        "voice_missing": "الصوت العربي المحلي غير مثبت. استخدم نسخة Windows المرفقة.",
        "speech_failed": "تعذّر إنشاء الصوت. جرّب تقريرًا أو صوتًا آخر.",
        "player_failed": "تعذّر تشغيل الصوت على هذا الجهاز.",
        "save_title": "حفظ التقرير الصوتي",
        "excel_title": "حفظ أهم بيانات التقرير",
        "saved": "تم حفظ الملف.",
        "save_failed": "تعذر حفظ الملف.",
    },
}


def _failure_message(code: str, language: str) -> str:
    text = TEXT[language]
    if code in {"UNSUPPORTED_FORMAT", "FILE_NOT_FOUND", "NO_TEXT_FOUND"}:
        return text[{"UNSUPPORTED_FORMAT": "unsupported", "FILE_NOT_FOUND": "not_found", "NO_TEXT_FOUND": "empty"}[code]]
    if code in {"OCR_UNAVAILABLE", "PDF_OCR_FAILED"}:
        return text["ocr_unavailable"]
    if code == "OCR_LANGUAGES_UNAVAILABLE":
        return text["ocr_languages"]
    if code in {"OCR_FAILED", "IMAGE_UNREADABLE"}:
        return text["ocr_failed"]
    if code == "VOICE_UNAVAILABLE":
        return text["voice_missing"]
    if code == "SPEECH_FAILED":
        return text["speech_failed"]
    return text["unreadable"]


class ReportWorker(QThread):
    """Read, analyze, and synthesize without blocking keyboard access."""

    analysis_ready = Signal(object)
    audio_ready = Signal(str)
    failed = Signal(str)

    def __init__(self, path: str, language: str, voice_path: str | None, output_path: str):
        super().__init__()
        self.path = path
        self.language = language
        self.voice_path = voice_path
        self.output_path = output_path

    def run(self) -> None:
        try:
            content = read_document(self.path)
            analysis = analyze_report(content, self.language)
            self.analysis_ready.emit(analysis)
        except DocumentReadError as error:
            self.failed.emit(str(error))
            return
        except Exception:
            self.failed.emit("FILE_UNREADABLE")
            return

        if not self.voice_path:
            self.failed.emit("VOICE_UNAVAILABLE")
            return
        try:
            audio_path = create_audio(
                make_spoken_report(analysis), self.voice_path, self.output_path
            )
            self.audio_ready.emit(str(audio_path))
        except SpeechError as error:
            self.failed.emit(str(error))
        except Exception:
            self.failed.emit("SPEECH_FAILED")
class MainWindow(QMainWindow):
    def __init__(self, language: str):
        super().__init__()
        self.language = language
        self.text = TEXT[language]
        self.current_analysis: ReportAnalysis | None = None
        self.audio_path: Path | None = None
        self.worker: ReportWorker | None = None
        self.temp_dir = tempfile.TemporaryDirectory(prefix="medical-analysis-reader-")
        self.setWindowTitle("Medical Analysis Reader")
        self.setMinimumSize(820, 620)
        self.resize(1120, 760)

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.playbackStateChanged.connect(self._playback_state_changed)
        self.player.errorOccurred.connect(self._player_error)

        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget(self)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(26, 22, 26, 24)
        layout.setSpacing(14)

        title = QLabel("Medical Analysis Reader")
        title.setObjectName("appTitle")
        title.setStyleSheet("font-size: 22pt; font-weight: 700;")
        subtitle = QLabel(self.text["subtitle"])
        subtitle.setStyleSheet("font-size: 12pt;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        actions = QGridLayout()
        actions.setHorizontalSpacing(10)
        actions.setVerticalSpacing(8)
        self.open_button = QPushButton(self.text["open"])
        self.open_button.setDefault(True)
        self.open_button.clicked.connect(self._choose_report)
        actions.addWidget(self.open_button, 0, 0)

        self.voice_label = QLabel(self.text["voice"])
        self.voice_combo = QComboBox()
        self.voice_combo.setAccessibleName(self.text["voice"])
        self.voice_options = available_voices(self.language)
        for label, model_path in self.voice_options:
            self.voice_combo.addItem(label, str(model_path))
        if len(self.voice_options) > 1:
            actions.addWidget(self.voice_label, 0, 1)
            actions.addWidget(self.voice_combo, 0, 2)
        else:
            self.voice_label.hide()
            self.voice_combo.hide()

        self.play_button = QPushButton(self.text["play"])
        self.play_button.setEnabled(False)
        self.play_button.clicked.connect(self._toggle_playback)
        actions.addWidget(self.play_button, 1, 0)
        self.stop_button = QPushButton(self.text["stop"])
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop_playback)
        actions.addWidget(self.stop_button, 1, 1)
        self.save_audio_button = QPushButton(self.text["save_audio"])
        self.save_audio_button.setEnabled(False)
        self.save_audio_button.clicked.connect(self._save_audio)
        actions.addWidget(self.save_audio_button, 1, 2)
        self.export_button = QPushButton(self.text["export"])
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self._export_excel)
        actions.addWidget(self.export_button, 1, 3)
        actions.setColumnStretch(4, 1)
        layout.addLayout(actions)

        self.local_note = QLabel(self.text["local_note"])
        self.local_note.setStyleSheet("font-weight: 600;")
        layout.addWidget(self.local_note)
        self.status_label = QLabel(self.text["welcome"])
        self.status_label.setAccessibleName("Status")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.caution_label = QLabel(self.text["caution"])
        self.caution_label.setWordWrap(True)
        self.caution_label.setStyleSheet("font-weight: 600;")
        layout.addWidget(self.caution_label)

        self.patient_label = QLabel(self.text["no_facts"])
        self.patient_label.setAccessibleName(self.text["patient"])
        self.patient_label.setWordWrap(True)
        layout.addWidget(self.patient_label)

        self.results_table = QTableWidget(0, 5)
        self.results_table.setAccessibleName(self.text["results"])
        self.results_table.setHorizontalHeaderLabels(
            [self.text["test"], self.text["value"], self.text["unit"], self.text["range"], self.text["status"]]
        )
        self.results_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.results_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.results_table.setAlternatingRowColors(True)
        self.results_table.horizontalHeader().setStretchLastSection(True)
        self.results_table.horizontalHeader().setSectionResizeMode(
            0, self.results_table.horizontalHeader().ResizeMode.Stretch
        )
        layout.addWidget(self.results_table, 3)

        self.details_label = QLabel(self.text["details"])
        layout.addWidget(self.details_label)
        self.details = QPlainTextEdit()
        self.details.setAccessibleName(self.text["details"])
        self.details.setReadOnly(True)
        self.details.setPlaceholderText(self.text["welcome"])
        self.details.setMaximumBlockCount(4000)
        layout.addWidget(self.details, 2)

        self.setCentralWidget(root)

    def _choose_report(self) -> None:
        patterns = " ".join(f"*{extension}" for extension in sorted(SUPPORTED_EXTENSIONS))
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.text["open"],
            "",
            f"{self.text['file_filter']} ({patterns})",
        )
        if path:
            self._process_report(path)

    def _selected_voice(self) -> str | None:
        if not self.voice_options:
            return None
        if len(self.voice_options) > 1:
            selected = self.voice_combo.currentData()
            return str(selected) if selected else None
        return str(self.voice_options[0][1])

    def _process_report(self, path: str) -> None:
        if self.worker and self.worker.isRunning():
            return
        self.player.stop()
        self.current_analysis = None
        self.audio_path = None
        self.results_table.setRowCount(0)
        self.details.clear()
        self.patient_label.setText(self.text["no_facts"])
        self.export_button.setEnabled(False)
        self.play_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.save_audio_button.setEnabled(False)
        self.open_button.setEnabled(False)
        self.status_label.setText(self.text["reading"])

        output_path = Path(self.temp_dir.name) / "report-audio"
        self.worker = ReportWorker(path, self.language, self._selected_voice(), str(output_path))
        self.worker.analysis_ready.connect(self._show_analysis)
        self.worker.audio_ready.connect(self._audio_ready)
        self.worker.failed.connect(self._worker_failed)
        self.worker.finished.connect(self._worker_finished)
        self.worker.start()

    def _show_analysis(self, analysis: ReportAnalysis) -> None:
        self.current_analysis = analysis
        labels = CONTEXT_KEYS[self.language]
        if analysis.facts:
            self.patient_label.setText(
                self.text["patient"] + ": " + " • ".join(
                    f"{labels[fact.key]}: {fact.value}" for fact in analysis.facts
                )
            )
        else:
            self.patient_label.setText(self.text["no_facts"])

        self.results_table.setRowCount(max(1, len(analysis.results)))
        if not analysis.results:
            self.results_table.setItem(0, 0, QTableWidgetItem(self.text["no_results"]))
            self.results_table.setSpan(0, 0, 1, 5)
        else:
            self.results_table.clearSpans()
            for row, result in enumerate(analysis.results):
                values = [result.name, result.value, result.unit, result.reference_range, self._status_text(result.status)]
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.results_table.setItem(row, column, item)
        self.results_table.resizeRowsToContents()
        self.details.setPlainText(make_spoken_report(analysis))
        self.export_button.setEnabled(True)
        self.status_label.setText(self.text["analyzing"])

    def _status_text(self, status: str) -> str:
        english = {
            "critical": "Critical flag in report",
            "high": "Above reference range",
            "low": "Below reference range",
            "abnormal": "Flagged abnormal",
            "normal": "Within reference range",
            "unclassified": "Unclassified",
        }
        arabic = {
            "critical": "تنبيه حرج في التقرير",
            "high": "أعلى من المدى المرجعي",
            "low": "أقل من المدى المرجعي",
            "abnormal": "مُعلّم كغير طبيعي",
            "normal": "ضمن المدى المرجعي",
            "unclassified": "غير مصنف",
        }
        return (arabic if self.language == "ar" else english).get(status, status)

    def _audio_ready(self, path: str) -> None:
        self.audio_path = Path(path)
        format_key = "save_audio" if self.audio_path.suffix.lower() == ".mp3" else "save_audio_wav"
        self.save_audio_button.setText(self.text[format_key])
        self.player.setSource(QUrl.fromLocalFile(path))
        self.play_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.save_audio_button.setEnabled(True)
        self.player.play()

    def _worker_failed(self, code: str) -> None:
        self.status_label.setText(_failure_message(code, self.language))
        if self.current_analysis is None:
            QMessageBox.warning(self, self.text["error_title"], _failure_message(code, self.language))

    def _worker_finished(self) -> None:
        self.open_button.setEnabled(True)
        self.worker = None
        if self.audio_path is None and self.current_analysis is not None:
            self.play_button.setEnabled(False)

    def _toggle_playback(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        elif self.audio_path:
            self.player.play()

    def _stop_playback(self) -> None:
        self.player.stop()
        self.status_label.setText(self.text["stopped"])

    def _playback_state_changed(self, state: QMediaPlayer.PlaybackState) -> None:
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.status_label.setText(self.text["playing"])
        elif state == QMediaPlayer.PlaybackState.PausedState:
            self.status_label.setText(self.text["paused"])

    def _player_error(self, _error: QMediaPlayer.Error, _message: str) -> None:
        self.status_label.setText(self.text["player_failed"])

    def _save_audio(self) -> None:
        if not self.audio_path or not self.audio_path.is_file():
            return
        suffix = self.audio_path.suffix.lower()
        is_mp3 = suffix == ".mp3"
        filter_key = "audio_filter" if is_mp3 else "audio_filter_wav"
        format_label = "MP3" if is_mp3 else "WAV"
        path, _ = QFileDialog.getSaveFileName(
            self,
            self.text["save_title"],
            f"medical-report{suffix}",
            f"{self.text[filter_key]} (*{suffix})",
        )
        if not path:
            return
        destination = Path(path)
        if destination.suffix.lower() != suffix:
            destination = destination.with_suffix(suffix) if destination.suffix else Path(f"{path}{suffix}")
        try:
            shutil.copyfile(self.audio_path, destination)
            self.status_label.setText(self.text["saved"])
        except OSError:
            QMessageBox.warning(self, self.text["error_title"], self.text["save_failed"])

    def _export_excel(self) -> None:
        if not self.current_analysis:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, self.text["excel_title"], "important-report-data.xlsx", f"{self.text['excel_filter']} (*.xlsx)"
        )
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        try:
            from .export import export_excel

            export_excel(self.current_analysis, path)
            self.status_label.setText(self.text["saved"])
        except Exception:
            QMessageBox.warning(self, self.text["error_title"], self.text["save_failed"])

    def closeEvent(self, event) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.wait()
        self.player.stop()
        self.temp_dir.cleanup()
        event.accept()


def run_app() -> int:
    language = detect_language()
    app = QApplication([])
    app.setApplicationName("Medical Analysis Reader")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight)
    window = MainWindow(language)
    window.show()
    if "--smoke-test" in sys.argv:
        QTimer.singleShot(30_000, app.quit)
    return app.exec()
