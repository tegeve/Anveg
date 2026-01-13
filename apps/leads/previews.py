import io
import os
import subprocess
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
from django.core.files.base import ContentFile

def _safe_png_bytes_from_pil(img: Image.Image, max_size=(1600, 1600)) -> bytes:
    img = img.convert("RGBA")
    img.thumbnail(max_size, Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()

def generate_pdf_preview(attachment, zoom: float = 1.8) -> ContentFile | None:
    # randăm prima pagină din PDF
    with fitz.open(attachment.file.path) as doc:
        if doc.page_count < 1:
            return None
        page = doc.load_page(0)
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        img = Image.open(io.BytesIO(pix.tobytes("png")))
        data = _safe_png_bytes_from_pil(img)
        return ContentFile(data, name=f"att_{attachment.id}_pdf.png")

def generate_video_preview(attachment) -> ContentFile | None:
    # extrage un frame la 1 secunda
    # necesită ffmpeg în PATH
    video_path = attachment.file.path

    # scriem frame-ul în memorie via fișier temporar local
    # (ffmpeg nu scrie ușor direct în stdout pe Windows pentru PNG)
    tmp_dir = Path(video_path).parent
    tmp_out = tmp_dir / f"__preview_{attachment.id}.png"

    try:
        cmd = [
            "ffmpeg",
            "-y",
            "-ss", "00:00:01",
            "-i", video_path,
            "-frames:v", "1",
            "-vf", "scale='min(1600,iw)':-2",
            str(tmp_out),
        ]
        # capture output ca să nu polueze consola
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        if not tmp_out.exists():
            return None

        img = Image.open(tmp_out)
        data = _safe_png_bytes_from_pil(img)
        return ContentFile(data, name=f"att_{attachment.id}_video.png")
    finally:
        # cleanup
        try:
            if tmp_out.exists():
                tmp_out.unlink()
        except Exception:
            pass

def generate_attachment_preview(attachment) -> bool:
    """
    Return True dacă a generat preview.
    """
    if not attachment.file:
        return False

    if attachment.is_image():
        # pentru imagine, preview = imaginea originală (opțional o putem comprima)
        img = Image.open(attachment.file.path)
        data = _safe_png_bytes_from_pil(img)
        attachment.preview_image.save(f"att_{attachment.id}_img.png", ContentFile(data), save=True)
        return True

    if attachment.is_pdf():
        cf = generate_pdf_preview(attachment)
        if cf:
            attachment.preview_image.save(cf.name, cf, save=True)
            return True
        return False

    if attachment.is_video():
        cf = generate_video_preview(attachment)
        if cf:
            attachment.preview_image.save(cf.name, cf, save=True)
            return True
        return False

    return False
