import streamlit as st
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import io
import re

# =====================================================================================
# App Config
# =====================================================================================
st.set_page_config(
    page_title="Fix My PDF",
    page_icon="📄",
    layout="centered"
)

st.title("📄 Fix My PDF")
st.caption("Merge • Split • Unlock • Rotate • Extract • Watermark • Compress")

# =====================================================================================
# Utility Functions
# =====================================================================================

def decrypt_reader(reader: PdfReader, password: str):
    if reader.is_encrypted:
        if not password:
            raise ValueError("Password required for encrypted PDF.")
        result = reader.decrypt(password)
        if result == 0:
            raise ValueError("Incorrect password or unsupported encryption.")

def build_writer_from_reader(reader: PdfReader) -> PdfWriter:
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    return writer

def download(data: io.BytesIO, filename: str):
    st.download_button(
        "⬇️ Download Result",
        data=data,
        file_name=filename,
        mime="application/pdf"
    )

def parse_page_ranges(input_text: str, total_pages: int):
    pages = set()
    for part in input_text.split(","):
        part = part.strip()
        if re.match(r"^\d+-\d+$", part):
            start, end = map(int, part.split("-"))
            if start < 1 or end > total_pages:
                raise ValueError("Page range out of bounds.")
            pages.update(range(start - 1, end))
        elif part.isdigit():
            p = int(part)
            if p < 1 or p > total_pages:
                raise ValueError("Page number out of bounds.")
            pages.add(p - 1)
        else:
            raise ValueError("Invalid page range format.")
    return sorted(pages)

# =====================================================================================
# UI Inputs
# =====================================================================================

operation = st.selectbox(
    "Choose Operation",
    [
        "Merge PDFs",
        "Split PDF",
        "Unlock PDF",
        "Rotate PDF",
        "Extract Pages",
        "Add Watermark",
        "Compress PDF",
    ]
)

uploaded_files = st.file_uploader(
    "Upload PDF file(s)",
    type=["pdf"],
    accept_multiple_files=True
)

password = st.text_input("PDF Password (if applicable)", type="password")

# =====================================================================================
# Operations
# =====================================================================================

try:
    # ============================ MERGE ============================
    if operation == "Merge PDFs" and uploaded_files:
        writer = PdfWriter()

        for f in uploaded_files:
            reader = PdfReader(f)
            decrypt_reader(reader, password)
            for page in reader.pages:
                writer.add_page(page)

        buf = io.BytesIO()
        writer.write(buf)
        buf.seek(0)

        st.success("PDFs merged successfully.")
        download(buf, "merged.pdf")

    # ============================ SPLIT ============================
    elif operation == "Split PDF" and uploaded_files:
        reader = PdfReader(uploaded_files[0])
        decrypt_reader(reader, password)

        if len(reader.pages) < 2:
            st.error("PDF must have at least 2 pages.")
            st.stop()

        split_at = st.number_input(
            "Split after page",
            min_value=1,
            max_value=len(reader.pages) - 1
        )

        w1, w2 = PdfWriter(), PdfWriter()
        for i, page in enumerate(reader.pages):
            (w1 if i < split_at else w2).add_page(page)

        b1, b2 = io.BytesIO(), io.BytesIO()
        w1.write(b1); w2.write(b2)
        b1.seek(0); b2.seek(0)

        st.success("PDF split successfully.")
        download(b1, "split_part_1.pdf")
        download(b2, "split_part_2.pdf")

    # ============================ UNLOCK ============================
    elif operation == "Unlock PDF" and uploaded_files:
        reader = PdfReader(uploaded_files[0])

        if not reader.is_encrypted:
            st.info("PDF is already unlocked.")
            st.stop()

        decrypt_reader(reader, password)

        writer = build_writer_from_reader(reader)
        writer.encrypt(user_pwd=None, owner_pwd=None)

        buf = io.BytesIO()
        writer.write(buf)
        buf.seek(0)

        st.success("PDF unlocked successfully.")
        download(buf, "unlocked.pdf")

    # ============================ ROTATE ============================
    elif operation == "Rotate PDF" and uploaded_files:
        angle = st.selectbox("Rotation Angle", [90, 180, 270])
        reader = PdfReader(uploaded_files[0])
        decrypt_reader(reader, password)

        writer = PdfWriter()
        for page in reader.pages:
            page.rotate(angle)
            writer.add_page(page)

        buf = io.BytesIO()
        writer.write(buf)
        buf.seek(0)

        st.success("PDF rotated successfully.")
        download(buf, "rotated.pdf")

    # ============================ EXTRACT ============================
    elif operation == "Extract Pages" and uploaded_files:
        pages_input = st.text_input("Pages (e.g. 1,3,5-7)", value="1")

        reader = PdfReader(uploaded_files[0])
        decrypt_reader(reader, password)

        indices = parse_page_ranges(pages_input, len(reader.pages))
        writer = PdfWriter()

        for i in indices:
            writer.add_page(reader.pages[i])

        buf = io.BytesIO()
        writer.write(buf)
        buf.seek(0)

        st.success("Pages extracted successfully.")
        download(buf, "extracted_pages.pdf")

    # ============================ WATERMARK ============================
    elif operation == "Add Watermark" and uploaded_files:
        watermark_text = st.text_input("Watermark Text")

        if not watermark_text:
            st.warning("Enter watermark text.")
            st.stop()

        reader = PdfReader(uploaded_files[0])
        decrypt_reader(reader, password)

        wm_buf = io.BytesIO()
        c = canvas.Canvas(wm_buf, pagesize=A4)
        c.setFont("Helvetica", 40)
        c.setFillAlpha(0.2)
        c.drawCentredString(300, 400, watermark_text)
        c.save()
        wm_buf.seek(0)

        wm_page = PdfReader(wm_buf).pages[0]
        writer = PdfWriter()

        for page in reader.pages:
            page.merge_page(wm_page)
            writer.add_page(page)

        buf = io.BytesIO()
        writer.write(buf)
        buf.seek(0)

        st.success("Watermark added successfully.")
        download(buf, "watermarked.pdf")

    # ============================ COMPRESS ============================
    elif operation == "Compress PDF" and uploaded_files:
        reader = PdfReader(uploaded_files[0])
        decrypt_reader(reader, password)

        writer = PdfWriter()
        writer.add_metadata(reader.metadata)

        for page in reader.pages:
            writer.add_page(page)

        writer.compress_content_streams = True

        buf = io.BytesIO()
        writer.write(buf)
        buf.seek(0)

        st.success("PDF compressed (lossless).")
        download(buf, "compressed.pdf")

    else:
        st.info("Upload PDF file(s) to begin.")

except ValueError as e:
    st.error(f"❌ {e}")

except Exception:
    st.error("⚠️ Unexpected error. This PDF may use unsupported encryption.")
