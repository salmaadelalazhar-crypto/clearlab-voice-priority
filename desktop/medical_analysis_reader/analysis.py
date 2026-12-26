"""Deterministic, local extraction and prioritization of report text."""

from __future__ import annotations

from dataclasses import dataclass
import re


NUMBER_RE = re.compile(r"(?:[<>≤≥]\s*)?[+-]?\d+(?:[.,]\d+)?")
RANGE_RE = re.compile(
    r"(?:\(?\s*)([+-]?\d+(?:[.,]\d+)?)\s*(?:-|–|—|\bto\b)\s*"
    r"([+-]?\d+(?:[.,]\d+)?)(?:\s*\)?)",
    re.IGNORECASE,
)
WORD_VALUE_RE = re.compile(
    r"\b(?:positive|negative|reactive|non[- ]?reactive|detected|not detected)\b",
    re.IGNORECASE,
)
UNIT_RE = re.compile(r"^\s*(%|10\^\d+/[A-Za-zµμ]+|[A-Za-zµμ][A-Za-zµμ0-9./^*_-]{0,15})")
FLAG_RE = re.compile(
    r"\b(critical|panic|high|low|abnormal|positive|H|L|HH|LL)\b|"
    r"(حرج|خطير|مرتفع|عالي|منخفض|غير\s+طبيعي)",
    re.IGNORECASE,
)
CONTEXT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "name",
        re.compile(r"(?:patient\s*name|patient|اسم\s*المريض|اسم\s*المراجع)\s*[:：-]\s*(.+)", re.I),
    ),
    (
        "age",
        re.compile(r"(?:\bage\b|العمر|السن)\s*[:：-]?\s*(\d{1,3}(?:\s*(?:years?|yrs?|y/o|سنة|سنوات))?)", re.I),
    ),
    (
        "sex",
        re.compile(r"(?:\bsex\b|\bgender\b|الجنس)\s*[:：-]?\s*([A-Za-z\u0600-\u06FF-]+)", re.I),
    ),
    (
        "patient_id",
        re.compile(r"(?:patient\s*id|medical\s*record\s*(?:no|number)|MRN|رقم\s*المريض|رقم\s*الملف)\s*[:：-]\s*([A-Za-z0-9-]+)", re.I),
    ),
    (
        "date",
        re.compile(r"(?:collection\s*date|sample\s*date|report\s*date|date\s*of\s*collection|تاريخ\s*(?:العينة|الفحص|التقرير))\s*[:：-]\s*(.+)", re.I),
    ),
)

CONTEXT_KEYS: dict[str, dict[str, str]] = {
    "en": {
        "name": "Patient name",
        "age": "Age",
        "sex": "Sex",
        "patient_id": "Patient ID",
        "date": "Report date",
    },
    "ar": {
        "name": "اسم المريض",
        "age": "العمر",
        "sex": "الجنس",
        "patient_id": "رقم المريض",
        "date": "تاريخ التقرير",
    },
}

ANALYTE_HINTS = (
    "glucose", "hemoglobin", "haemoglobin", "hgb", "hba1c", "wbc", "rbc",
    "platelet", "creatinine", "bilirubin", "sodium", "potassium", "calcium",
    "albumin", "cholesterol", "triglyceride", "triglycerides", "tsh", "t3", "t4",
    "alt", "ast", "crp", "esr", "ferritin", "vitamin", "iron", "urea", "bun",
    "ldl", "hdl", "protein", "الكرياتينين", "الهيموجلوبين", "الهيموغلوبين",
    "السكر", "الجلوكوز", "الصفائح", "الكريات البيضاء", "الكريات الحمراء", "الصوديوم",
    "البوتاسيوم", "الكالسيوم", "الكوليسترول", "فيتامين", "الحديد", "البيليروبين",
    "الغدة الدرقية", "هرمون", "الدهون الثلاثية", "البروتين",
)

DECORATION_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\x00-\x1f]+")
FOOTER_RE = re.compile(
    r"(?:page\s+\d+(?:\s+of\s+\d+)?|\d+\s*/\s*\d+|confidential|"
    r"electronically\s+verified|generated\s+by|\bbarcode\b|\bqr\s*code\b|"
    r"صفحة\s*\d+|سري|تم\s*(?:إنشاء|طباعة)\s*التقرير)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class PatientFact:
    key: str
    value: str


@dataclass(frozen=True)
class LabResult:
    name: str
    value: str
    unit: str
    reference_range: str
    status: str
    priority: int
    source_line: str


@dataclass(frozen=True)
class ReportAnalysis:
    language: str
    facts: tuple[PatientFact, ...]
    results: tuple[LabResult, ...]
    supplemental: tuple[str, ...]
    original_text: str

    @property
    def has_structured_data(self) -> bool:
        return bool(self.facts or self.results)


def _plain_line(line: str) -> str:
    return re.sub(r"\s+", " ", DECORATION_RE.sub(" ", line)).strip(" \t|;•·")


def _normal_number(value: str) -> float | None:
    cleaned = re.sub(r"^[<>≤≥]+", "", value.strip()).replace(",", ".").replace(" ", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _context_for_line(line: str) -> tuple[str, str] | None:
    for key, pattern in CONTEXT_PATTERNS:
        match = pattern.search(line)
        if match:
            value = _plain_line(match.group(1))
            if value and len(value) <= 120:
                return key, value
    return None


def _status_for_line(line: str, value: str, tail: str) -> tuple[str, int]:
    flags = []
    for match in FLAG_RE.finditer(line):
        flag_text = match.group(0).strip().lower()
        if flag_text in {"h", "l"} and match.start() > 0 and line[match.start() - 1] == "/":
            continue
        flags.append(flag_text)

    if any(flag in {"critical", "panic", "حرج", "خطير"} for flag in flags):
        return "critical", 0
    for flag_text in flags:
        if flag_text in {"high", "h", "hh", "مرتفع", "عالي"}:
            return "high", 1
        if flag_text in {"low", "l", "ll", "منخفض"}:
            return "low", 1
        if flag_text in {"abnormal", "غير طبيعي"}:
            return "abnormal", 1

    range_match = RANGE_RE.search(tail)
    if range_match:
        observed = _normal_number(value)
        low = _normal_number(range_match.group(1))
        high = _normal_number(range_match.group(2))
        if observed is not None and low is not None and high is not None:
            if observed < low:
                return "low", 1
            if observed > high:
                return "high", 1
            return "normal", 2

    if re.search(r"\bnormal\b|طبيعي", line, re.I):
        return "normal", 2
    if WORD_VALUE_RE.search(value):
        normalized = value.lower()
        if normalized in {"positive", "reactive", "detected"}:
            return "abnormal", 1
        return "unclassified", 3
    return "unclassified", 3


def _extract_result(line: str) -> LabResult | None:
    value_matches = list(NUMBER_RE.finditer(line))
    first_candidate: tuple[re.Match[str], str, str] | None = None

    for match in value_matches:
        if match.start() > 0 and line[match.start() - 1].isalpha():
            continue
        if match.end() < len(line) and line[match.end()].isalpha():
            continue
        prefix = line[: match.start()].strip(" :：|\t-•·")
        if not prefix or not re.search(r"[A-Za-z\u0600-\u06FF]", prefix):
            continue
        tail = line[match.end() :]
        unit_match = UNIT_RE.match(tail)
        unit = unit_match.group(1) if unit_match else ""
        tail_after_unit = tail[unit_match.end() :] if unit_match else tail
        range_match = RANGE_RE.search(tail_after_unit)
        explicit_flag = FLAG_RE.search(line)
        has_lab_hint = any(hint in prefix.lower() for hint in ANALYTE_HINTS)
        if not (unit or range_match or explicit_flag or has_lab_hint):
            continue
        first_candidate = (match, prefix, tail)
        break

    word_match = WORD_VALUE_RE.search(line)
    if first_candidate is None and word_match:
        prefix = line[: word_match.start()].strip(" :：|\t-•·")
        if prefix and re.search(r"[A-Za-z\u0600-\u06FF]", prefix):
            first_candidate = (word_match, prefix, line[word_match.end() :])
    if first_candidate is None:
        return None

    match, raw_name, tail = first_candidate
    name = _plain_line(raw_name)
    value = _plain_line(match.group(0))
    unit_match = UNIT_RE.match(tail)
    unit = unit_match.group(1).rstrip(".,") if unit_match else ""
    search_tail = tail[unit_match.end() :] if unit_match else tail
    range_match = RANGE_RE.search(search_tail)
    reference_range = (
        f"{range_match.group(1)}–{range_match.group(2)}" if range_match else ""
    )
    status, priority = _status_for_line(line, value, search_tail)
    return LabResult(name, value, unit, reference_range, status, priority, line)


def _result_name(result: LabResult) -> str:
    return re.sub(r"[^a-zA-Z\u0600-\u06FF]", "", result.name).lower()


def analyze_report(text: str, language: str = "en") -> ReportAnalysis:
    """Extract common patient context and lab rows, retaining clean supplementary text."""
    lang = "ar" if language.lower().startswith("ar") else "en"
    lines = [_plain_line(part) for part in text.replace("\r", "\n").split("\n")]
    lines = [line for line in lines if line and not FOOTER_RE.search(line)]

    facts: list[PatientFact] = []
    fact_line_indexes: set[int] = set()
    seen_fact_keys: set[str] = set()
    results: list[LabResult] = []
    result_line_indexes: set[int] = set()
    seen_results: set[tuple[str, str, str]] = set()

    for index, line in enumerate(lines):
        context = _context_for_line(line)
        if context:
            key, value = context
            fact_line_indexes.add(index)
            if key not in seen_fact_keys:
                facts.append(PatientFact(key, value))
                seen_fact_keys.add(key)
            continue

        result = _extract_result(line)
        if result:
            identity = (_result_name(result), result.value, result.unit)
            if identity not in seen_results:
                results.append(result)
                seen_results.add(identity)
            result_line_indexes.add(index)

    results.sort(key=lambda result: (result.priority, result.name.casefold()))
    supplemental = tuple(
        line
        for index, line in enumerate(lines)
        if index not in fact_line_indexes
        and index not in result_line_indexes
        and len(re.findall(r"[A-Za-z\u0600-\u06FF]", line)) >= 5
    )
    return ReportAnalysis(lang, tuple(facts), tuple(results), supplemental, text)


def _status_label(status: str, language: str) -> str:
    labels = {
        "en": {
            "critical": "Critical flag in report",
            "high": "Above reference range",
            "low": "Below reference range",
            "abnormal": "Flagged abnormal in report",
            "normal": "Within stated reference range",
            "unclassified": "No range classification available",
        },
        "ar": {
            "critical": "يوجد تنبيه حرج في التقرير",
            "high": "أعلى من المدى المرجعي",
            "low": "أقل من المدى المرجعي",
            "abnormal": "مُعلّم كغير طبيعي في التقرير",
            "normal": "ضمن المدى المرجعي المذكور",
            "unclassified": "لا يتوفر تصنيف للمدى",
        },
    }
    return labels[language][status]


def format_result_for_speech(result: LabResult, language: str) -> str:
    if language == "ar":
        parts = [f"نتيجة {result.name}: {result.value} {result.unit}".strip()]
        if result.reference_range:
            parts.append(f"المدى المرجعي: {result.reference_range}")
        parts.append(_status_label(result.status, language))
    else:
        parts = [f"{result.name}: {result.value} {result.unit}".strip()]
        if result.reference_range:
            parts.append(f"Reference range: {result.reference_range}")
        parts.append(_status_label(result.status, language))
    return ". ".join(parts) + "."


def make_spoken_report(analysis: ReportAnalysis) -> str:
    """Speak context first, then critical/abnormal and routine results, then details."""
    language = analysis.language
    labels = CONTEXT_KEYS[language]
    sections: list[str] = []

    if analysis.facts:
        heading = "بيانات المريض." if language == "ar" else "Patient information."
        sections.append(heading + " " + ". ".join(
            f"{labels[fact.key]}: {fact.value}" for fact in analysis.facts
        ) + ".")

    if analysis.results:
        for result in analysis.results:
            sections.append(format_result_for_speech(result, language))

    if analysis.supplemental:
        if analysis.results:
            heading = "تفاصيل إضافية." if language == "ar" else "Additional report details."
        else:
            heading = "التقرير النصي." if language == "ar" else "Text report."
        clean_lines = [line.rstrip(".۔ ").strip() for line in analysis.supplemental if line.strip()]
        sections.append(heading + " " + ". ".join(clean_lines) + ("" if not clean_lines else "."))

    if not sections:
        raw_lines = [_plain_line(line) for line in analysis.original_text.splitlines()]
        readable = [line for line in raw_lines if line and not FOOTER_RE.search(line)]
        if language == "ar":
            return "لا توجد نتائج منظمة قابلة للاستخراج. نص التقرير: " + ". ".join(readable)
        return "No structured results could be extracted. Report text: " + ". ".join(readable)
    return " ".join(sections)


def important_rows(analysis: ReportAnalysis) -> list[tuple[str, str, str, str, str]]:
    """Return prioritized Excel columns: test, result, unit, range, status."""
    return [
        (result.name, result.value, result.unit, result.reference_range, result.status)
        for result in analysis.results
    ]
