import sys
import unittest
from pathlib import Path


AI_ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_ENGINE))

from utils.evidence_validation import classify_matter_cross_border
from utils.doc_parser import DocumentParser  # noqa: E402
from utils.canonical_builder import merge_lawyer_roster, reconcile_extracted_matters_to_source


class _FakeMessage:
    content = (
        '{"optimized_text":"Client A instructed the team on the stated mandate.",'
        '"evidence_quotes":["Client A instructed the team on the stated mandate."]}'
    )


class _FakeMatterModel:
    def bind(self, **_kwargs):
        return self

    def invoke(self, _messages):
        return _FakeMessage()


class _FakeMatterModelWithoutQuotes(_FakeMatterModel):
    def invoke(self, _messages):
        return type("Message", (), {
            "content": '{"optimized_text":"Client A instructed the team on the stated mandate."}'
        })()


class _FakeMatterModelWithUnsupportedCrossBorder(_FakeMatterModel):
    def invoke(self, _messages):
        return type("Message", (), {
            "content": (
                '{"optimized_text":"Client A handled a cross-border mandate.",'
                '"evidence_quotes":["D4 Is this a cross-border matter?"]}'
            )
        })()


class _NeverInvokeModel(_FakeMatterModel):
    def invoke(self, _messages):
        raise AssertionError("targeted retry invoked an unaffected model component")


class _CountingMatterModel(_FakeMatterModel):
    def __init__(self):
        self.calls = 0

    def invoke(self, _messages):
        self.calls += 1
        return type("Message", (), {
            "content": (
                '{"optimized_text":"Client B handled the source mandate.",'
                '"evidence_quotes":["Client B handled the source mandate."]}'
            )
        })()




class EvidenceContractTests(unittest.TestCase):
    def test_legacy_doc_text_count_detects_duplicate_heading(self):
        text = """
        Publishable Matter 1
        Publishable Matter 2
        Confidential Matter 1
        Confidential Matter 2
        Confidential Matter 2
        """
        result = DocumentParser._count_matter_labels_in_text(text)
        self.assertEqual(5, result["total"])
        self.assertEqual(2, result["publishable"])
        self.assertEqual(3, result["confidential"])
        self.assertFalse(result["label_validation"]["passed"])
        self.assertEqual(
            ["Confidential Matter 2"],
            result["label_validation"]["duplicate_labels"],
        )

    def test_inline_matter_reference_is_not_a_heading(self):
        text = """Publishable Matter 1
Client A
Not stated in source (Confidential Matter 2)
Confidential Matter 1
Client B
"""
        result = DocumentParser._count_matter_labels_in_text(text)
        self.assertEqual(2, result["total"])
        self.assertTrue(result["label_validation"]["passed"])

    def test_contiguous_register_preserves_non_numeric_physical_order(self):
        result = DocumentParser.validate_matter_labels([
            "Publishable Matter 1",
            "Confidential Matter 1",
            "Confidential Matter 3",
            "Confidential Matter 2",
        ])
        self.assertTrue(result["passed"])

    def test_generated_source_is_rejected(self):
        result = DocumentParser.detect_rankpilot_generated_source(
            "Current ranking: Band 2\nSuggested ranking: Suggested for ranking"
        )
        self.assertFalse(result["passed"])
        self.assertTrue(result["is_generated_output"])
        filename_result = DocumentParser.detect_rankpilot_generated_source(
            "SUBMISSION FORM",
            "/tmp/RankPilot_Submission_Form_Real_Estate.docx",
        )
        self.assertFalse(filename_result["passed"])

    def test_renamed_legacy_generated_submission_is_rejected_by_content(self):
        result = DocumentParser.detect_rankpilot_generated_source(
            """SUBMISSION FORM
Chambers and Partners should recognize that market leadership is defined by
high-stakes regulatory risk management and complex institutional governance.
The firm combines senior regulatory memory with active front-line partner leadership.
""",
            "/tmp/Original.docx",
        )
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("generated positioning" in error for error in result["errors"])
        )

    def test_matter_fields_are_recovered_from_exact_source_section(self):
        fields = DocumentParser.extract_matter_fields("""D1 Name of client
SANU Corp, C.A. and HAS Higiene, Agua y Saneamiento, C.A.
D2 Summary
Joint restructuring mandate.
D3 Value
US$14 million
D4 Cross-border
Venezuela and Colombia
D5 Lead partner
María Carolina Cano
""")
        self.assertEqual(
            "SANU Corp, C.A. and HAS Higiene, Agua y Saneamiento, C.A.",
            fields["client"],
        )
        self.assertEqual("US$14 million", fields["matter_value"])
        self.assertEqual("María Carolina Cano", fields["lead_partner"])

    def test_matter_field_parser_removes_template_instructions(self):
        fields = DocumentParser.extract_matter_fields("""D1 Name of client
this will be publishable. If you cannot reveal the client name, give a general description.
Gruppo Montenegro (Montenegro S.r.l.)
D2 Summary
Please say why this matter was important. Also, tell us exactly what role your department played.
Advised Gruppo Montenegro on the Pampero acquisition.
D3 Matter value
include currency and amount in figures
Confidential
""")
        self.assertEqual("Gruppo Montenegro (Montenegro S.r.l.)", fields["client"])
        self.assertEqual(
            "Advised Gruppo Montenegro on the Pampero acquisition.", fields["summary"]
        )
        self.assertEqual("Confidential", fields["matter_value"])

    def test_legacy_form_cleaner_removes_ole_prefix_and_xml_postamble(self):
        raw = """WordDocument
binary metadata
SUBMISSION FORM
A. PRELIMINARY INFORMATION
A1 Firm name
Firm A
A2 Practice Area
Corporate M&A
A3 Location (Jurisdiction)
Venezuela
Publishable Matter 1
D1 Name of client
Client A
Ref: PAB006
Please upload completed submissions online at
<xs:schema>container metadata</xs:schema>
"""
        cleaned = DocumentParser._clean_legacy_doc_text(raw)
        self.assertTrue(cleaned.startswith("SUBMISSION FORM"))
        self.assertNotIn("WordDocument", cleaned)
        self.assertNotIn("Ref: PAB006", cleaned)
        self.assertNotIn("xs:schema", cleaned)

    def test_source_identity_and_all_department_heads_are_deterministic(self):
        text = """SUBMISSION FORM
A1 Firm name
ARAQUEREYNA
A2 Practice Area
CORPORATE M&A
A3 Location (Jurisdiction)
Venezuela
B7 Head or Heads of department
Name
Email
Telephone number
Pedro Ignacio Sosa Mendoza
Manuel Reyna\x07 HYPERLINK "mailto:person@example.com"
+58 414 000 0000
B8 Hires / Departures
"""
        self.assertEqual(
            {
                "firm_name": "ARAQUEREYNA",
                "practice_area": "CORPORATE M&A",
                "jurisdiction": "Venezuela",
            },
            DocumentParser.extract_chambers_preliminary_fields(text),
        )
        self.assertEqual(
            ["Pedro Ignacio Sosa Mendoza", "Manuel Reyna"],
            DocumentParser.extract_department_heads(text),
        )

    def test_docx_pipe_table_header_is_not_a_department_head(self):
        text = """B7 Head or Heads of department
Name | Email | Telephone number
José Pablo Ramos Castillo | j.ramos@ramoscastillo.com | (+52) 33 1003 1135
B8 Hires / Departures
"""
        self.assertEqual(
            ["José Pablo Ramos Castillo"],
            DocumentParser.extract_department_heads(text),
        )



    def test_explicit_no_is_not_cross_border_evidence(self):
        self.assertIs(
            False,
            classify_matter_cross_border({
                "is_cross_border": False,
                "cross_border_jurisdictions": "No.",
            }),
        )
        self.assertIs(
            False,
            classify_matter_cross_border({"is_cross_border": "False"}),
        )
        self.assertIs(
            True,
            classify_matter_cross_border({
                "cross_border_jurisdictions": "Mexico and the United States",
            }),
        )
        self.assertIsNone(classify_matter_cross_border({}))

    def test_source_no_with_period_overrides_stale_cross_border_boolean(self):
        source = """Publishable Matter 1
D1 Name of client
Client A
D2 Summary
Client A instructed the firm on a domestic property matter.
D4 Cross-border jurisdictions
No.
D5 Lead partner
Lawyer A
"""
        reconciled, report = reconcile_extracted_matters_to_source(
            [{
                "source_label": "Publishable Matter 1",
                "client": "Client A",
                "is_cross_border": True,
            }],
            ["Publishable Matter 1"],
            source,
        )
        self.assertTrue(report["passed"])
        self.assertFalse(reconciled[0]["is_cross_border"])



    def test_publishable_matter_stops_before_confidential_register_heading(self):
        text = """Publishable Matter 10
D1 Name of client
Client A
E. CONFIDENTIAL INFORMATION
CONFIDENTIAL CLIENTS
Secret Client
Confidential Matter 1
E1 Name of client
Secret Client
"""
        section = DocumentParser.extract_numbered_matter_sections(text)[
            "publishable matter 10"
        ]["text"]
        self.assertIn("Client A", section)
        self.assertNotIn("CONFIDENTIAL CLIENTS", section)
        self.assertNotIn("Secret Client", section)

    def test_explicit_blank_source_field_clears_model_inference(self):
        source = """Confidential Matter 1
E1 Name of client
Client A
E2 Summary
Source summary.
E3 Matter value
Confidential
E4 Is this a cross-border matter?
E5 Lead partner
Partner One
"""
        matters, report = reconcile_extracted_matters_to_source(
            [{
                "source_label": "Confidential Matter 1",
                "client": "Client A",
                "summary": "Source summary.",
                "cross_border_jurisdictions": "Spain and Venezuela",
            }],
            ["Confidential Matter 1"],
            source,
        )
        self.assertTrue(report["passed"])
        self.assertEqual("", matters[0]["cross_border_jurisdictions"])

    def test_numbered_sections_preserve_verbatim_text(self):
        text = """
Publishable Matter 1
D1 Name of client
Gruppo Montenegro
D2 Summary
Advised Gruppo Montenegro on its acquisition of Pampero from Diageo.
Confidential Matter 1
E1 Name of client
Confidential client
"""
        sections = DocumentParser.extract_numbered_matter_sections(text)
        self.assertIn("publishable matter 1", sections)
        self.assertIn(
            "acquisition of Pampero from Diageo",
            sections["publishable matter 1"]["text"],
        )
        self.assertNotIn(
            "Confidential client",
            sections["publishable matter 1"]["text"],
        )

    def test_numbered_sections_accept_docx_row_and_concatenated_field_headings(self):
        text = """Publishable Matter 7 | D1 Name of client | Client Seven
D2 Summary | Source seven.
Publishable Matter 8D1 Name of client
Client Eight
D2 Summary
Source eight.
Confidential Matter 1
E1 Name of client
Client Nine
"""
        sections = DocumentParser.extract_numbered_matter_sections(text)
        self.assertEqual(
            {"publishable matter 7", "publishable matter 8", "confidential matter 1"},
            set(sections),
        )
        self.assertIn("Client Seven", sections["publishable matter 7"]["text"])
        self.assertIn("Client Eight", sections["publishable matter 8"]["text"])

    def test_final_legacy_doc_matter_stops_after_completion_field(self):
        text = """Confidential Matter 1
E1 Name of client
Client One
E2 Summary
Source-backed matter summary.
E8 Completion date
June 2026
Rob Howe Microsoft Office Word
Extracted Text
Content Type
"""
        section = DocumentParser.extract_numbered_matter_sections(text)[
            "confidential matter 1"
        ]["text"]
        self.assertIn("June 2026", section)
        self.assertNotIn("Microsoft Office", section)
        self.assertNotIn("Extracted Text", section)








    def test_matter_parser_removes_template_questions_and_duplicate_copy(self):
        repeated = (
            "Client A protected its property. Legal/Technical Complexities of Various Types? "
            "Tight deadlines? A multitude of parties involved in the case across different "
            "jurisdictions? Does your client hold a dominant position in the market? "
            "A suspension protected the property."
        )
        section = (
            "Publishable Matter 1\nD1 Name of client\nClient A\nD2 Summary\n"
            + repeated + "\n" + repeated + "\nD4 Cross-border jurisdictions\nNo."
        )
        fields = DocumentParser.extract_matter_fields(section)
        self.assertNotIn("Legal/Technical", fields["summary"])
        self.assertEqual(1, fields["summary"].count("Client A protected its property."))

    def test_matter_parser_repairs_concatenated_client_paragraphs(self):
        fields = DocumentParser.extract_matter_fields(
            "D1 Name of client\nFirst client description.PROYECTOS, S.A. DE C.V. "
            "is the second client.\nD2 Summary\nSource-backed work."
        )
        self.assertIn("description. PROYECTOS", fields["client"])
        self.assertIn("S.A. DE C.V.", fields["client"])



    def test_c2_source_extraction_does_not_cross_into_matters(self):
        text = """C2 Feedback on our coverage | The guide should address the new regulatory category.
C3 Referee information
Names omitted
Publishable Matter 1
Client 1
"""
        c2 = DocumentParser.extract_c2_source(text)
        self.assertIn("new regulatory category", c2)
        self.assertNotIn("Client 1", c2)

    def test_c2_stops_before_work_highlights_heading(self):
        text = """C2 Feedback on our coverage
Specific source-backed feedback.
WORK HIGHLIGHTS AND CLIENTS
Provide up to 20 matters.
"""
        self.assertEqual(
            "Specific source-backed feedback.",
            DocumentParser.extract_c2_source(text),
        )

    def test_missing_c2_remains_blank(self):
        self.assertEqual("", DocumentParser.extract_c2_source("Publishable Matter 1\nClient"))

    def test_c2_collapses_exact_content_control_repetition(self):
        text = "C2 Feedback on our coverage\nSource answer.Source answer.Source answer.\nC3 Next"
        self.assertEqual("Source answer.", DocumentParser.extract_c2_source(text))

    def test_lawyer_roster_recovers_rows_without_inventing_rank_flags_from_urls(self):
        text = """Information regarding Ranked and Unranked lawyers in this practice area.
Pedro I Sosa Mendoza
https://chambers.com/lawyer/pedro-ignacio-sosa-mendoza-latin-america-9:1
Juan José Figueroa
https://firm.example/juan-jose-figueroa
B10 What is this department best known for?
"""
        roster = DocumentParser.extract_lawyer_roster(text)
        self.assertEqual(2, len(roster))
        self.assertIsNone(roster[0]["is_ranked"])
        self.assertIsNone(roster[1]["is_ranked"])

    def test_deterministic_lawyer_roster_overrides_model_omission(self):
        source = [
            {"name": "Pedro I Sosa Mendoza", "is_ranked": True, "current_ranking": "Ranked"},
            {"name": "Juan José Figueroa", "is_ranked": False, "current_ranking": None},
        ]
        merged = merge_lawyer_roster(source, [{"name": "Pedro I Sosa Mendoza", "is_ranked": False}])
        self.assertEqual(2, len(merged))
        self.assertTrue(merged[0]["is_ranked"])
        self.assertEqual("Juan José Figueroa", merged[1]["name"])

    def test_source_current_ranking_overrides_model_value(self):
        source = [{"name": "Pedro Sosa", "is_ranked": True, "current_ranking": "Band 2"}]
        merged = merge_lawyer_roster(
            source,
            [{"name": "Pedro Sosa", "is_ranked": False, "current_ranking": "Unranked"}],
        )
        self.assertTrue(merged[0]["is_ranked"])
        self.assertEqual("Band 2", merged[0]["current_ranking"])

    def test_numbered_register_drops_unsupported_26th_record(self):
        source = """Publishable Matter 1
Client A acquisition
Confidential Matter 1
Client B restructuring
"""
        reconciled, report = reconcile_extracted_matters_to_source(
            [
                {"source_label": "Publishable Matter 1", "client": "Client A"},
                {"source_label": "Confidential Matter 1", "client": "Client B"},
                {"source_label": "Publishable Matter 11", "client": "Unsupported"},
            ],
            ["Publishable Matter 1", "Confidential Matter 1"],
            source,
        )
        self.assertTrue(report["passed"])
        self.assertEqual(2, len(reconciled))
        self.assertEqual(["Publishable Matter 11"], report["dropped_records"])
        self.assertEqual("confidential", reconciled[1]["publish_status"])

    def test_reconciliation_locks_all_non_narrative_source_fields(self):
        source = """Publishable Matter 1
D1 Name of client
Joint Client A and Client B
D2 Summary
Source summary.
D3 Value
US$20 million
D4 Cross-border
Venezuela and Spain
D5 Lead partner
Lead Lawyer
D6 Team
Associate One
D7 Other firms
Firm X
D8 Completion
Ongoing
"""
        reconciled, report = reconcile_extracted_matters_to_source(
            [{
                "source_label": "Publishable Matter 1",
                "client": "Wrong Client",
                "matter_value": "Wrong Value",
                "lead_partner": "Wrong Lawyer",
            }],
            ["Publishable Matter 1"],
            source,
        )
        self.assertTrue(report["passed"])
        locked = reconciled[0]
        self.assertEqual("Joint Client A and Client B", locked["client"])
        self.assertEqual("US$20 million", locked["matter_value"])
        self.assertEqual("Lead Lawyer", locked["lead_partner"])
        self.assertEqual("Firm X", locked["other_firms"])

    def test_numbered_register_fails_when_real_label_is_missing(self):
        reconciled, report = reconcile_extracted_matters_to_source(
            [{"source_label": "Publishable Matter 1", "client": "Client A"}],
            ["Publishable Matter 1", "Publishable Matter 2"],
            "Publishable Matter 1\nClient A\nPublishable Matter 2\nClient B",
        )
        self.assertFalse(report["passed"])
        self.assertEqual(["Publishable Matter 2"], report["missing_labels"])
        self.assertEqual(1, len(reconciled))

































if __name__ == "__main__":
    unittest.main()
