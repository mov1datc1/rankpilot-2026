import sys
import unittest
import os
import tempfile
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


AI_ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_ENGINE))

from utils.doc_parser import DocumentParser  # noqa: E402
from docx import Document  # noqa: E402


def package(document_xml: str) -> bytes:
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", document_xml)
    return stream.getvalue()


class OoxmlValidationTests(unittest.TestCase):



    def test_docx_counter_ignores_inline_matter_reference(self):
        document = Document()
        table = document.add_table(rows=3, cols=1)
        table.cell(0, 0).text = "Publishable Matter 1"
        table.cell(1, 0).text = "D1 Name of client"
        table.cell(2, 0).text = "Not stated in source (Confidential Matter 2)"
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as temp:
            path = temp.name
        try:
            document.save(path)
            result = DocumentParser.count_source_matters(path)
            self.assertEqual(["Publishable Matter 1"], result["matter_labels"])
        finally:
            os.remove(path)





if __name__ == "__main__":
    unittest.main()
