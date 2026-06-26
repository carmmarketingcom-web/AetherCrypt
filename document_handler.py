import os
import logging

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


def read_document(file_path: str) -> str:
    """
    Read text content from .pdf, .docx, .xlsx, or .txt files.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file '{file_path}' does not exist.")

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
            text_parts = []
            for idx, page in enumerate(reader.pages):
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
            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                text_lines.append(f"=== Sheet: {sheet_name} ===")
                for row in sheet.iter_rows(values_only=True):
                    row_vals = [str(val) if val is not None else "" for val in row]
                    if any(row_vals): # skip completely empty rows
                        text_lines.append("\t".join(row_vals))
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
    """
    # 1. Word wrap the text to standard page margins (80 chars wide)
    lines = []
    for line in text.split('\n'):
        line = line.replace('(', '\\(').replace(')', '\\)') # escape parentheses for PDF string compatibility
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

    # 3. Compile PDF objects sequentially with byte offset calculations
    body_parts = []
    offsets = []
    
    # Helper to append an object and save its offset
    def add_object(obj_num, content_str):
        current_offset = sum(len(part) for part in body_parts)
        offsets.append((obj_num, current_offset))
        body_parts.append(f"{obj_num} 0 obj\n{content_str}\nendobj\n")

    # Fixed header
    header = "%PDF-1.4\n"
    body_parts.append(header)

    # Calculate object numbers:
    # Obj 1: Catalog
    # Obj 2: Pages (Parent)
    # Obj 3: Font
    # Obj 4 + 2*i: Page object (for page i)
    # Obj 5 + 2*i: Content stream object (for page i)

    # We will generate page refs dynamically
    num_pages = len(pages)
    page_refs = " ".join(f"{4 + 2*i} 0 R" for i in range(num_pages))

    # Catalog & Pages Parent & Font
    add_object(1, "<< /Type /Catalog /Pages 2 0 R >>")
    add_object(2, f"<< /Type /Pages /Kids [ {page_refs} ] /Count {num_pages} >>")
    add_object(3, "<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

    for i, page_lines in enumerate(pages):
        page_obj_num = 4 + 2*i
        stream_obj_num = 5 + 2*i

        # Construct text stream content
        stream_text = "BT\n/F1 10 Tf\n12 TL\n50 780 Td\n"
        for line in page_lines:
            # Tj displays a string, T* starts a new line
            stream_text += f"({line}) Tj T*\n"
        stream_text += "ET\n"
        
        stream_bytes = stream_text.encode('utf-8')
        stream_len = len(stream_bytes)

        # Content stream object
        stream_content = f"<< /Length {stream_len} >>\nstream\n{stream_text}endstream"
        
        # Add page object and stream object
        add_object(page_obj_num, f"<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 3 0 R >> >> /MediaBox [0 0 595 842] /Contents {stream_obj_num} 0 R >>")
        add_object(stream_obj_num, stream_content)

    # 4. Write XRef Table
    xref_offset = sum(len(part) for part in body_parts)
    
    xref_content = "xref\n"
    # 0 to len(offsets) + 1 objects (including object 0)
    xref_content += f"0 {len(offsets) + 1}\n"
    xref_content += "0000000000 65535 f \n" # Object 0 is always free
    for obj_num, offset in offsets:
        # Offsets must be formatted to 10 digits
        xref_content += f"{offset:010d} 00000 n \n"

    trailer_content = f"trailer\n<< /Size {len(offsets) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n"
    
    # Complete file output
    with open(file_path, 'wb') as f:
        # Write body parts
        for part in body_parts:
            f.write(part.encode('utf-8'))
        # Write xref & trailer
        f.write(xref_content.encode('utf-8'))
        f.write(trailer_content.encode('utf-8'))

    logger.info(f"Successfully generated offline PDF document with {num_pages} page(s) at: {file_path}")
