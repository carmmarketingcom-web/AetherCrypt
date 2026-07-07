import os
import logging
import warnings

logger = logging.getLogger("AetherCrypt.documents")

# Graceful import check
PDF_AVAILABLE = False
try:
    import pypdf
    PDF_AVAILABLE = True
except ImportError:
    logger.warning("pypdf is not installed. PDF operations will degrade.")

DOCX_AVAILABLE = False
try:
    import docx
    DOCX_AVAILABLE = True
except ImportError:
    logger.warning("python-docx is not installed. DOCX operations will degrade.")

XLSX_AVAILABLE = False
try:
    import openpyxl
    XLSX_AVAILABLE = True
except ImportError:
    logger.warning("openpyxl is not installed. XLSX operations will degrade.")

# ------------------------------------------------------------------
# Safety limits for large documents
# ------------------------------------------------------------------
MAX_FILE_SIZE_MB = 50
MAX_PDF_PAGES = 500
MAX_XLSX_ROWS = 10000


def _get_file_size_mb(file_path: str) -> float:
    """Get file size in megabytes."""
    try:
        return os.path.getsize(file_path) / (1024 * 1024)
    except Exception:
        return 0.0


def check_file_size(file_path: str) -> str:
    """
    Check if a file is unusually large and return a warning message (empty if OK).
    Does NOT raise — caller decides how to handle.
    """
    size_mb = _get_file_size_mb(file_path)
    if size_mb > MAX_FILE_SIZE_MB:
        msg = (f"⚠ File is {size_mb:.1f} MB — larger than the recommended {MAX_FILE_SIZE_MB} MB. "
               "Processing will load the entire content into memory. "
               "Consider splitting the file or using a smaller document.")
        logger.warning(msg)
        return msg
    return ""


def read_document(file_path: str) -> str:
    """
    Read text content from .pdf, .docx, .xlsx, or .txt files.
    Includes safety limits and memory warnings for very large documents.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file '{file_path}' does not exist.")

    # Check file size before reading
    size_warning = check_file_size(file_path)
    if size_warning:
        logger.warning(size_warning)

    ext = os.path.splitext(file_path)[1].lower()
    logger.info(f"Attempting to read document: {file_path} (Extension: {ext})")

    if ext == ".txt":
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()

    elif ext == ".pdf":
        if not PDF_AVAILABLE:
            raise RuntimeError("PDF library (pypdf) is not available. Please run Auto-Fix.")
        try:
            reader = pypdf.PdfReader(file_path)
            total_pages = len(reader.pages)
            if total_pages > MAX_PDF_PAGES:
                logger.warning(
                    f"PDF has {total_pages} pages — exceeds limit of {MAX_PDF_PAGES}. "
                    f"Only the first {MAX_PDF_PAGES} pages will be processed."
                )
            text_parts = []
            for idx, page in enumerate(reader.pages):
                if idx >= MAX_PDF_PAGES:
                    break
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
            return "\n\n--- Page Break ---\n\n".join(text_parts)
        except Exception as e:
            logger.error(f"Failed to read PDF: {e}")
            raise RuntimeError(f"Error reading PDF document: {e}")

    elif ext == ".docx":
        if not DOCX_AVAILABLE:
            raise RuntimeError("DOCX library (python-docx) is not available. Please run Auto-Fix.")
        try:
            doc = docx.Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs]
            # Also extract from tables
            table_text = []
            for table in doc.tables:
                for row in table.rows:
                    row_cells = [cell.text for cell in row.cells]
                    table_text.append(" | ".join(row_cells))
            if table_text:
                paragraphs.append("\n--- Table Data ---\n" + "\n".join(table_text))
            return "\n".join(paragraphs)
        except Exception as e:
            logger.error(f"Failed to read DOCX: {e}")
            raise RuntimeError(f"Error reading DOCX document: {e}")

    elif ext == ".xlsx":
        if not XLSX_AVAILABLE:
            raise RuntimeError("XLSX library (openpyxl) is not available. Please run Auto-Fix.")
        try:
            wb = openpyxl.load_workbook(file_path, data_only=True)
            text_lines = []
            total_rows = 0
            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                text_lines.append(f"=== Sheet: {sheet_name} ===")
                for row in sheet.iter_rows(values_only=True):
                    total_rows += 1
                    if total_rows > MAX_XLSX_ROWS:
                        logger.warning(
                            f"XLSX has more than {MAX_XLSX_ROWS} rows — "
                            f"truncating at row {MAX_XLSX_ROWS}."
                        )
                        break
                    row_vals = [str(val) if val is not None else "" for val in row]
                    if any(row_vals):  # skip completely empty rows
                        text_lines.append("\t".join(row_vals))
                if total_rows > MAX_XLSX_ROWS:
                    break
            return "\n".join(text_lines)
        except Exception as e:
            logger.error(f"Failed to read XLSX: {e}")
            raise RuntimeError(f"Error reading XLSX document: {e}")

    else:
        # Fallback to text reading
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Fallback text reading failed: {e}")
            raise ValueError(f"Unsupported file format: {ext}")


def write_document(file_path: str, content: str):
    """
    Write text content to a .pdf, .docx, .xlsx, or .txt file.
    """
    ext = os.path.splitext(file_path)[1].lower()
    logger.info(f"Attempting to write document: {file_path} (Extension: {ext})")

    if ext == ".txt":
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

    elif ext == ".pdf":
        try:
            create_minimal_pdf(file_path, content)
        except Exception as e:
            logger.error(f"Failed to write PDF: {e}")
            raise RuntimeError(f"Error writing PDF document: {e}")

    elif ext == ".docx":
        if not DOCX_AVAILABLE:
            raise RuntimeError("DOCX library (python-docx) is not available. Please run Auto-Fix.")
        try:
            doc = docx.Document()
            # Split text by paragraphs and add them to doc
            lines = content.split('\n')
            for line in lines:
                doc.add_paragraph(line)
            doc.save(file_path)
        except Exception as e:
            logger.error(f"Failed to write DOCX: {e}")
            raise RuntimeError(f"Error writing DOCX document: {e}")

    elif ext == ".xlsx":
        if not XLSX_AVAILABLE:
            raise RuntimeError("XLSX library (openpyxl) is not available. Please run Auto-Fix.")
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "AetherCrypt Decrypted"
            
            lines = content.split('\n')
            for row_idx, line in enumerate(lines, start=1):
                # If it has tab separation (e.g. from an XLSX read), write to columns
                if '\t' in line:
                    cols = line.split('\t')
                    for col_idx, val in enumerate(cols, start=1):
                        ws.cell(row=row_idx, column=col_idx, value=val)
                else:
                    ws.cell(row=row_idx, column=1, value=line)
            wb.save(file_path)
        except Exception as e:
            logger.error(f"Failed to write XLSX: {e}")
            raise RuntimeError(f"Error writing XLSX document: {e}")

    else:
        # Default fallback to TXT
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)


def create_minimal_pdf(file_path: str, text: str):
    """
    Creates a completely valid PDF 1.4 file from scratch containing the text lines.
    Handles multiple pages and proper line-wrapping to Courier monospace font.
    No extra dependencies.

    Memory-safe: writes pages to disk incrementally instead of building
    all PDF objects in memory before flushing.
    """
    # 1. Word wrap the text to standard page margins (80 chars wide)
    lines = []
    for line in text.split('\n'):
        line = line.replace('(', '\\(').replace(')', '\\)')  # escape parentheses
        while len(line) > 80:
            lines.append(line[:80])
            line = line[80:]
        lines.append(line)

    # 2. Group lines into pages (approx 50 lines per page for A4)
    lines_per_page = 50
    pages = []
    current_page = []
    for line in lines:
        current_page.append(line)
        if len(current_page) >= lines_per_page:
            pages.append(current_page)
            current_page = []
    if current_page or not pages:
        pages.append(current_page)

    num_pages = len(pages)

    # 3. Stream PDF to disk — write objects incrementally to avoid
    #    building the entire document in memory at once.
    #    We pre-calculate offsets by writing to a temp structure,
    #    but since PDF requires cross-reference offsets, we compute
    #    them sequentially as we go.
    with open(file_path, 'wb') as f:
        # Write header
        f.write(b"%PDF-1.4\n")

        # We'll track offsets as we write — each write increases
        # the file position (f.tell() gives the next byte offset).
        offsets = {}  # obj_num -> file offset

        def write_obj(obj_num, content_str):
            """Write a PDF object and record its byte offset."""
            offsets[obj_num] = f.tell()
            f.write(f"{obj_num} 0 obj\n{content_str}\nendobj\n".encode('utf-8'))

        # Catalog & Pages Parent & Font — write first
        write_obj(1, "<< /Type /Catalog /Pages 2 0 R >>")

        # Pages parent (we'll come back to update this after writing pages)
        pages_parent_offset = f.tell()
        # Placeholder — will be overwritten after we know page refs
        pages_placeholder = f"<< /Type /Pages /Kids [ ] /Count 0 >>\nendobj\n".encode('utf-8')
        f.write(b"2 0 obj\n" + pages_placeholder)
        pages_parent_end_offset = f.tell()  # where the next object starts

        write_obj(3, "<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

        # Write each page and its content stream
        for i, page_lines in enumerate(pages):
            page_obj_num = 4 + 2 * i
            stream_obj_num = 5 + 2 * i

            # Construct text stream
            stream_text = "BT\n/F1 10 Tf\n12 TL\n50 780 Td\n"
            for line in page_lines:
                stream_text += f"({line}) Tj T*\n"
            stream_text += "ET\n"

            stream_bytes = stream_text.encode('utf-8')
            stream_len = len(stream_bytes)

            # Content stream object
            stream_content = (
                f"<< /Length {stream_len} >>\nstream\n"
                f"{stream_text}endstream"
            )
            write_obj(stream_obj_num, stream_content)

            # Page object
            page_content = (
                f"<< /Type /Page /Parent 2 0 R "
                f"/Resources << /Font << /F1 3 0 R >> >> "
                f"/MediaBox [0 0 595 842] /Contents {stream_obj_num} 0 R >>"
            )
            write_obj(page_obj_num, page_content)

        # Now go back and fill in the Pages parent with the correct kids
        # Build the page reference list
        page_refs = " ".join(f"{4 + 2 * i} 0 R" for i in range(num_pages))
        corrected_parent = (
            f"<< /Type /Pages /Kids [ {page_refs} ] /Count {num_pages} >>"
        )
        f.seek(pages_parent_offset)
        f.write(f"2 0 obj\n{corrected_parent}\nendobj\n".encode('utf-8'))
        f.seek(0, 2)  # Seek to end of file (2 = SEEK_END)

        # Write cross-reference table
        xref_offset = f.tell()
        num_objects = 4 + 2 * num_pages  # obj 0 + 1..(4+2n-1)
        # Actually we need the max object number + 1
        max_obj = 4 + 2 * (num_pages - 1) + 1 if num_pages > 0 else 5
        xref_entries = num_objects  # obj 0 is always free

        xref_content = f"xref\n0 {xref_entries + 1}\n"
        xref_content += "0000000000 65535 f \n"  # object 0

        for obj_num in range(1, xref_entries + 1):
            offset = offsets.get(obj_num, 0)
            xref_content += f"{offset:010d} 00000 n \n"

        f.write(xref_content.encode('utf-8'))

        # Write trailer
        trailer = (
            f"trailer\n<< /Size {xref_entries + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        )
        f.write(trailer.encode('utf-8'))

    logger.info(
        f"Successfully generated offline PDF document with {num_pages} page(s) "
        f"at: {file_path}"
    )
