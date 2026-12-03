import os
import sys
import tempfile
import unittest
import pymupdf

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from processor import (
    build_output_filename,
    extract_rps_and_invoice,
    extract_rps_and_invoice_from_text,
    process_pdf,
)


class TestProcessor(unittest.TestCase):
    def setUp(self):
        self.sample_pdf = os.path.join(PROJECT_DIR, "tests", "2600000239244.pdf")

    def test_extract_sample_pdf_fields(self):
        rps, nota_fiscal = extract_rps_and_invoice(self.sample_pdf, 0)
        self.assertEqual(rps, "240354")
        self.assertEqual(nota_fiscal, "2600000239244")
        self.assertEqual(build_output_filename(rps, nota_fiscal, 0), "3.240354.2600000239244.pdf")

    def test_process_sample_pdf_generates_exact_filename(self):
        logs = []
        progress_values = []

        with tempfile.TemporaryDirectory() as tmpdir:
            success, msg = process_pdf(
                self.sample_pdf,
                tmpdir,
                progress_callback=progress_values.append,
                log_callback=logs.append,
            )

            self.assertTrue(success, msg)
            expected_file = os.path.join(tmpdir, "3.240354.2600000239244.pdf")
            self.assertTrue(os.path.exists(expected_file), f"Arquivo esperado não encontrado: {expected_file}")
            self.assertEqual(os.listdir(tmpdir), ["3.240354.2600000239244.pdf"])
            self.assertEqual(progress_values, [1.0])
            self.assertTrue(any("3.240354.2600000239244.pdf" in line for line in logs))

            # Valida se o PDF separado contém exatamente 1 página íntegra
            with pymupdf.open(expected_file) as out_doc:
                self.assertEqual(len(out_doc), 1)
                self.assertIn("2600000239244", out_doc[0].get_text("text"))

    def test_extract_prompt_example_pattern(self):
        sample_text = (
            "NÚMERO DA NFS-E\n"
            "2600000237591\n"
            "NÚMERO DA DPS\n"
            "238706\n"
            "Descrição do Serviço\n"
            "DIARIA NET | RPS:238706 /UH:0101\n"
        )
        rps, nf = extract_rps_and_invoice_from_text(sample_text)
        self.assertEqual(rps, "238706")
        self.assertEqual(nf, "2600000237591")
        self.assertEqual(build_output_filename(rps, nf, 0), "3.238706.2600000237591.pdf")

    def test_extract_pdfplumber_multicolumn_and_dps_fallback(self):
        plumber_text = (
            "NÚMERO DA NFS-E COMPETÊNCIA DA NFS-E\n"
            "2600000237591 03/12/2026\n"
            "NÚMERO DA DPS SÉRIE DA DPS DATA E HORA\n"
            "238706 1 03/12/2026 00:00:00\n"
        )
        rps, nf = extract_rps_and_invoice_from_text(plumber_text)
        self.assertEqual(rps, "238706")
        self.assertEqual(nf, "2600000237591")

    def test_extract_access_key_50_fallback(self):
        text = (
            "CHAVE DE ACESSO DA NFS-E\n"
            "29325071213432810000169260000023759126120000479009\n"
            "Inf. Cont.: RPS: 238706 /UH:0202\n"
        )
        rps, nf = extract_rps_and_invoice_from_text(text)
        self.assertEqual(rps, "238706")
        self.assertEqual(nf, "2600000237591")

    def test_duplicate_file_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            first_success, _ = process_pdf(self.sample_pdf, tmpdir)
            second_success, _ = process_pdf(self.sample_pdf, tmpdir)
            self.assertTrue(first_success)
            self.assertTrue(second_success)
            self.assertEqual(
                sorted(os.listdir(tmpdir)),
                ["3.240354.2600000239244.pdf", "3.240354.2600000239244_1.pdf"],
            )


if __name__ == "__main__":
    unittest.main()
