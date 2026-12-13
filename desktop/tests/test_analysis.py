import unittest

from medical_analysis_reader.analysis import analyze_report, make_spoken_report


class AnalyzeReportTests(unittest.TestCase):
    def test_patient_context_precedes_abnormal_results_and_supplemental_details(self):
        report = """
Patient Name: Lina Nasser
Age: 46 years
Sex: Female
Glucose: 132 mg/dL (70 - 99)
Hemoglobin: 13.4 g/dL (12.0 - 16.0)
Note: Sample received in good condition.
"""
        analysis = analyze_report(report, "en")

        self.assertEqual([(fact.key, fact.value) for fact in analysis.facts], [
            ("name", "Lina Nasser"), ("age", "46 years"), ("sex", "Female")
        ])
        self.assertEqual(analysis.results[0].name, "Glucose")
        self.assertEqual(analysis.results[0].status, "high")
        self.assertEqual(analysis.results[0].priority, 1)
        self.assertEqual(analysis.results[1].name, "Hemoglobin")
        self.assertEqual(analysis.results[1].status, "normal")

        spoken = make_spoken_report(analysis)
        self.assertLess(spoken.index("Patient information"), spoken.index("Glucose"))
        self.assertLess(spoken.index("Glucose"), spoken.index("Hemoglobin"))
        self.assertLess(spoken.index("Hemoglobin"), spoken.index("Additional report details"))

    def test_critical_flag_is_ordered_before_other_abnormal_values(self):
        analysis = analyze_report(
            "Potassium: 6.8 mmol/L Critical\nGlucose: 132 mg/dL (70 - 99)", "en"
        )

        self.assertEqual(analysis.results[0].name, "Potassium")
        self.assertEqual(analysis.results[0].priority, 0)
        self.assertEqual(analysis.results[0].status, "critical")
        self.assertEqual(analysis.results[1].name, "Glucose")

    def test_unit_suffix_l_does_not_override_reference_range(self):
        analysis = analyze_report("Potassium: 6.8 mmol/L (3.5 - 5.1)", "en")

        self.assertEqual(analysis.results[0].status, "high")
        self.assertEqual(analysis.results[0].priority, 1)

    def test_arabic_locale_labels_are_used_for_spoken_context(self):
        analysis = analyze_report("العمر: 38 سنة\nالجنس: أنثى\nالسكر: 90 mmol/L", "ar")

        self.assertEqual(analysis.language, "ar")
        self.assertEqual([fact.key for fact in analysis.facts], ["age", "sex"])
        self.assertIn("بيانات المريض", make_spoken_report(analysis))


if __name__ == "__main__":
    unittest.main()