import os
import re
import pdfplumber
import pymupdf

OUTPUT_PREFIX = "3"

RPS_PATTERNS = (
    re.compile(r"\bRPS\s*[:.\-#º°]?\s*(\d{6})\b", re.IGNORECASE),
    re.compile(r"N[ÚU]MERO\s+DA\s+DPS[^\n]*\r?\n\s*(\d{6})\b", re.IGNORECASE),
    re.compile(r"N[ÚU]MERO\s+DA\s+DPS\s*[:\-]?\s*(\d{6})\b", re.IGNORECASE),
)

INVOICE_PATTERNS = (
    re.compile(r"N[ÚU]MERO\s+DA\s+NFS-?E[^\n]*\r?\n\s*(\d{13})\b", re.IGNORECASE),
    re.compile(r"\b(\d{13})\s*/\s*\d{50}\b"),
    re.compile(r"N[ÚU]MERO\s+DA\s+NFS-?E\s*[:\-]?\s*(\d{13})\b", re.IGNORECASE),
)

ACCESS_KEY_50_PATTERN = re.compile(r"\b(\d{50})\b")


def extract_rps_and_invoice_from_text(text):
    """Extrai o número do RPS (6 dígitos) e da Nota Fiscal (13 dígitos) do texto da página."""
    if not text:
        return None, None

    rps = None
    for pattern in RPS_PATTERNS:
        match = pattern.search(text)
        if match:
            rps = match.group(1)
            break

    nota_fiscal = None
    for pattern in INVOICE_PATTERNS:
        match = pattern.search(text)
        if match:
            nota_fiscal = match.group(1)
            break

    # Fallback na Chave de Acesso Nacional (50 dígitos): o número da NFS-e ocupa as posições [23:36]
    if not nota_fiscal:
        key_match = ACCESS_KEY_50_PATTERN.search(text)
        if key_match:
            candidate = key_match.group(1)[23:36]
            if len(candidate) == 13 and candidate.isdigit():
                nota_fiscal = candidate

    return rps, nota_fiscal


def build_output_filename(rps, nota_fiscal, page_index):
    """Monta o nome do arquivo no padrão obrigatório 3.<RPS>.<NOTA_FISCAL>.pdf."""
    rps_part = rps if rps else f"RPS_NaoEncontrado_Pag_{page_index + 1}"
    nf_part = nota_fiscal if nota_fiscal else f"NF_NaoEncontrada_Pag_{page_index + 1}"
    return f"{OUTPUT_PREFIX}.{rps_part}.{nf_part}.pdf"


def extract_rps_and_invoice(pdf_path, page_index, fitz_doc=None, plumber_pdf=None):
    """Extrai RPS e Nota Fiscal de uma página usando PyMuPDF e pdfplumber com fallback."""
    rps = None
    nota_fiscal = None

    # 1. Tenta com PyMuPDF (rápido e preserva blocos verticais como NÚMERO DA NFS-E / DPS)
    try:
        doc = fitz_doc if fitz_doc is not None else pymupdf.open(pdf_path)
        try:
            fitz_text = doc[page_index].get_text("text")
            rps, nota_fiscal = extract_rps_and_invoice_from_text(fitz_text)
        finally:
            if fitz_doc is None:
                doc.close()
    except Exception:
        pass

    if rps and nota_fiscal:
        return rps, nota_fiscal

    # 2. Fallback/complemento com pdfplumber caso algum campo não tenha sido encontrado
    try:
        pdf = plumber_pdf if plumber_pdf is not None else pdfplumber.open(pdf_path)
        try:
            plumber_text = pdf.pages[page_index].extract_text()
            p_rps, p_nf = extract_rps_and_invoice_from_text(plumber_text)
            rps = rps or p_rps
            nota_fiscal = nota_fiscal or p_nf
        finally:
            if plumber_pdf is None:
                pdf.close()
    except Exception:
        pass

    return rps, nota_fiscal


def process_pdf(pdf_path, output_dir, progress_callback=None, log_callback=None):
    """Lê o PDF original, separa cada página e salva como 3.<RPS>.<NOTA_FISCAL>.pdf."""
    if not os.path.exists(output_dir):
        try:
            os.makedirs(output_dir)
        except Exception as e:
            return False, f"Não foi possível criar a pasta de destino: {str(e)}"

    doc = None
    plumber_pdf = None
    try:
        doc = pymupdf.open(pdf_path)
        try:
            plumber_pdf = pdfplumber.open(pdf_path)
        except Exception:
            plumber_pdf = None

        total_pages = len(doc)

        if log_callback:
            log_callback(f"Iniciando processamento de: {os.path.basename(pdf_path)}")
            log_callback(f"Total de páginas: {total_pages}")

        for i in range(total_pages):
            rps, nota_fiscal = extract_rps_and_invoice(
                pdf_path, i, fitz_doc=doc, plumber_pdf=plumber_pdf
            )

            if not rps and log_callback:
                log_callback(f"AVISO: Número do RPS (6 dígitos) não localizado na página {i + 1}.")
            if not nota_fiscal and log_callback:
                log_callback(f"AVISO: Número da Nota Fiscal (13 dígitos) não localizado na página {i + 1}.")

            output_filename = build_output_filename(rps, nota_fiscal, i)
            output_path = os.path.join(output_dir, output_filename)

            # Evita sobrescrever arquivo existente com o mesmo nome
            counter = 1
            name_base, ext = os.path.splitext(output_filename)
            while os.path.exists(output_path):
                output_path = os.path.join(output_dir, f"{name_base}_{counter}{ext}")
                counter += 1

            new_doc = pymupdf.open()
            new_doc.insert_pdf(doc, from_page=i, to_page=i)
            new_doc.save(output_path)
            new_doc.close()

            if log_callback:
                actual_filename = os.path.basename(output_path)
                log_callback(f"[{i + 1}/{total_pages}] Sucesso: {actual_filename}")

            if progress_callback:
                progress_callback((i + 1) / total_pages)

        return True, "Processamento concluído!"
    except Exception as e:
        return False, f"Erro crítico: {str(e)}"
    finally:
        if plumber_pdf is not None:
            try:
                plumber_pdf.close()
            except Exception:
                pass
        if doc is not None:
            try:
                doc.close()
            except Exception:
                pass
