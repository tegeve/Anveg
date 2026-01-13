from io import BytesIO
from decimal import Decimal
import unicodedata

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit, ImageReader


def ascii_clean(value) -> str:
    """
    Force ASCII-only output (remove diacritics + unsupported glyphs).
    """
    if value is None:
        return ""
    s = str(value)
    s = unicodedata.normalize("NFKD", s)
    s = s.encode("ascii", "ignore").decode("ascii")
    # Normalize common punctuation to ASCII
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2022", "*")
    return s


def _wrap(text: str, max_width_pts: float, font_name: str, font_size: int):
    if not text:
        return [""]
    return simpleSplit(ascii_clean(text), font_name, font_size, max_width_pts)


def _d(val) -> Decimal:
    try:
        return Decimal(str(val))
    except Exception:
        return Decimal("0.00")


def _money(val, currency: str):
    v = _d(val).quantize(Decimal("0.01"))
    return f"{v} {ascii_clean(currency)}"


def build_offer_pdf(offer, brand: dict) -> bytes:
    """
    Corporate PDF (Windows safe) with:
      - logo in header (PNG via brand['logo_path'])
      - hero background watermark (logo)
      - offer lines table
      - subtotal / VAT / total
    All output text is ASCII only (no diacritics).
    """
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    # Margins
    left = 18 * mm
    right = 18 * mm
    top = 18 * mm
    bottom = 18 * mm
    y = h - top

    FONT = "Helvetica"
    FONT_B = "Helvetica-Bold"

    currency = ascii_clean(getattr(offer, "currency", "EUR") or "EUR")
    vat_rate = getattr(offer, "vat_rate", None)

    def set_alpha(a: float):
        try:
            c.setFillAlpha(a)
            c.setStrokeAlpha(a)
        except Exception:
            pass

    def hero_background():
        """
        Futuristic subtle background:
          - cyan glow bar at top
          - centered watermark logo (very low alpha)
        """
        # top glow bar
        set_alpha(0.08)
        c.setFillColorRGB(0.0, 0.9, 1.0)
        c.rect(0, h - 45 * mm, w, 18 * mm, fill=1, stroke=0)

        # watermark logo centered
        logo_path = brand.get("logo_path")
        if logo_path:
            try:
                set_alpha(0.04)
                img = ImageReader(logo_path)
                size = 120 * mm
                c.drawImage(
                    img,
                    (w - size) / 2,
                    (h - size) / 2,
                    width=size,
                    height=size,
                    mask="auto",
                    preserveAspectRatio=True,
                    anchor="c",
                )
            except Exception:
                pass

        # reset
        set_alpha(1.0)
        c.setFillColorRGB(0, 0, 0)

    def new_page():
        nonlocal y
        c.showPage()
        y = h - top
        hero_background()

    def ensure_space(min_space=40):
        nonlocal y
        if y < bottom + min_space:
            new_page()

    def hr(gap=6):
        nonlocal y
        c.setStrokeColorRGB(0.85, 0.88, 0.92)
        c.setLineWidth(1)
        c.line(left, y, w - right, y)
        y -= gap

    def draw_kv(label, value):
        nonlocal y
        ensure_space(18)
        c.setFont(FONT_B, 10)
        c.drawString(left, y, f"{ascii_clean(label)}:")
        c.setFont(FONT, 10)
        c.drawString(left + 70, y, ascii_clean(value) or "-")
        y -= 14

    def draw_block(title, text):
        nonlocal y
        ensure_space(40)
        c.setFont(FONT_B, 11)
        c.drawString(left, y, ascii_clean(title))
        y -= 10
        hr()
        c.setFont(FONT, 10)
        lines = _wrap(text or "-", (w - left - right), FONT, 10)
        for line in lines:
            ensure_space(20)
            c.drawString(left, y, line)
            y -= 13
        y -= 6

    def draw_header_logo():
        logo_path = brand.get("logo_path")
        if not logo_path:
            return 0
        try:
            img = ImageReader(logo_path)
            logo_h = 14 * mm
            logo_w = 14 * mm
            c.drawImage(img, left, h - top - logo_h + 2, width=logo_w, height=logo_h, mask="auto")
            return logo_w + 2 * mm
        except Exception:
            return 0

    # Page background
    hero_background()

    # ---------- HEADER ----------
    logo_offset = draw_header_logo()

    c.setFont(FONT_B, 14)
    c.drawString(left + logo_offset, y, ascii_clean(brand.get("name", "Anveg Automation")))
    c.setFont(FONT, 9)
    y -= 14
    c.setFillColorRGB(0.35, 0.38, 0.42)
    header_line = f"{brand.get('website','')} • {brand.get('email','')} • {brand.get('phone','')}".strip(" •")
    c.drawString(left + logo_offset, y, ascii_clean(header_line))
    c.setFillColorRGB(0, 0, 0)

    c.setFont(FONT_B, 12)
    c.drawRightString(w - right, h - top, ascii_clean(getattr(offer, "number", "")))

    y -= 14
    hr()
    y -= 4

    # ---------- TITLE ----------
    c.setFont(FONT_B, 13)
    c.drawString(left, y, ascii_clean(getattr(offer, "title", "")) or "Offer")
    y -= 16

    c.setFont(FONT, 10)
    c.drawString(left, y, f"Client: {ascii_clean(getattr(offer, 'customer_company', ''))}")
    c.drawRightString(w - right, y, f"Status: {ascii_clean(offer.get_status_display())}")
    y -= 14

    if getattr(offer, "rfq_id", None):
        c.setFont(FONT, 9)
        c.setFillColorRGB(0.35, 0.38, 0.42)
        c.drawString(left, y, f"RFQ reference: #{ascii_clean(getattr(offer, 'rfq_id', ''))}")
        c.setFillColorRGB(0, 0, 0)
        y -= 14

    hr()
    y -= 6

    # ---------- CLIENT DETAILS ----------
    c.setFont(FONT_B, 11)
    c.drawString(left, y, "Client details")
    y -= 10
    hr()
    y -= 6
    draw_kv("Company", getattr(offer, "customer_company", "") or "-")
    draw_kv("Contact", getattr(offer, "customer_contact", "") or "-")
    draw_kv("Email", getattr(offer, "customer_email", "") or "-")
    y -= 6

    # ---------- BLOCKS ----------
    draw_block("Scope / Description", getattr(offer, "scope", ""))
    draw_block("Assumptions", getattr(offer, "assumptions", ""))

    # ---------- COMMERCIAL TERMS ----------
    ensure_space(60)
    c.setFont(FONT_B, 11)
    c.drawString(left, y, "Commercial terms")
    y -= 10
    hr()
    y -= 6
    draw_kv("Timeline", getattr(offer, "timeline", "") or "-")
    draw_kv("Warranty", getattr(offer, "warranty", "") or "-")
    draw_kv("Payment", getattr(offer, "payment_terms", "") or "-")

    # ---------- LINES TABLE ----------
    ensure_space(90)
    c.setFont(FONT_B, 11)
    c.drawString(left, y, "Offer lines")
    y -= 10
    hr()
    y -= 6

    col_w = {
        "no": 10 * mm,
        "title": 94 * mm,
        "qty": 16 * mm,
        "unit": 12 * mm,
        "unit_price": 25 * mm,
        "line_total": 25 * mm,
    }

    def table_header():
        nonlocal y
        ensure_space(22)
        c.setFont(FONT_B, 9)
        c.setFillColorRGB(0.22, 0.25, 0.30)
        x = left
        c.drawString(x, y, "#"); x += col_w["no"]
        c.drawString(x, y, "Description"); x += col_w["title"]
        c.drawRightString(x + col_w["qty"] - 2, y, "Qty"); x += col_w["qty"]
        c.drawString(x, y, "U"); x += col_w["unit"]
        c.drawRightString(x + col_w["unit_price"] - 2, y, "Unit"); x += col_w["unit_price"]
        c.drawRightString(x + col_w["line_total"] - 2, y, "Total")
        c.setFillColorRGB(0, 0, 0)
        y -= 10
        hr(gap=4)
        y -= 4

    table_header()

    c.setFont(FONT, 9)
    lines = list(offer.lines.all()) if hasattr(offer, "lines") else []

    if not lines:
        ensure_space(20)
        c.setFillColorRGB(0.35, 0.38, 0.42)
        c.drawString(left, y, "No offer lines.")
        c.setFillColorRGB(0, 0, 0)
        y -= 14
    else:
        for ln in lines:
            title = ascii_clean(getattr(ln, "title", "") or "-")
            desc = ascii_clean(getattr(ln, "description", "") or "")
            qty = _d(getattr(ln, "quantity", Decimal("0.00")))
            unit = ascii_clean(getattr(ln, "unit", "") or "")
            unit_price = _d(getattr(ln, "unit_price", Decimal("0.00")))
            line_total = _d(getattr(ln, "total", None) or (qty * unit_price))

            main_text = title if not desc else f"{title} - {desc}"
            wrapped = _wrap(main_text, col_w["title"] - 4, FONT, 9)

            row_height = max(1, len(wrapped)) * 11 + 2
            ensure_space(row_height + 14)

            if y < bottom + row_height + 24:
                new_page()
                table_header()

            x = left
            c.drawString(x, y, ascii_clean(getattr(ln, "position", "")) or "")
            x += col_w["no"]

            yy = y
            for tline in wrapped[:6]:
                c.drawString(x, yy, tline)
                yy -= 11
            x += col_w["title"]

            c.drawRightString(x + col_w["qty"] - 2, y, f"{qty}")
            x += col_w["qty"]
            c.drawString(x, y, unit)
            x += col_w["unit"]
            c.drawRightString(x + col_w["unit_price"] - 2, y, f"{unit_price.quantize(Decimal('0.01'))}")
            x += col_w["unit_price"]
            c.drawRightString(x + col_w["line_total"] - 2, y, f"{line_total.quantize(Decimal('0.01'))}")

            y -= row_height
            hr(gap=4)
            y -= 4

    # ---------- TOTALS ----------
    ensure_space(70)
    c.setFont(FONT_B, 10)

    subtotal = getattr(offer, "subtotal", None)
    vat_amount = getattr(offer, "vat_amount", None)
    total = getattr(offer, "total", None)

    c.drawRightString(w - right, y, f"Subtotal: {_money(subtotal, currency)}")
    y -= 14
    vat_label = f"VAT ({ascii_clean(vat_rate)}%)" if vat_rate is not None else "VAT"
    c.drawRightString(w - right, y, f"{vat_label}: {_money(vat_amount, currency)}")
    y -= 16

    c.setFont(FONT_B, 12)
    c.drawRightString(w - right, y, f"TOTAL: {_money(total, currency)}")
    y -= 10

    # ---------- SIGNATURES ----------
    ensure_space(90)
    y -= 8
    c.setFont(FONT_B, 11)
    c.drawString(left, y, "Signatures")
    y -= 10
    hr()
    y -= 24

    c.setFont(FONT, 10)
    c.drawString(left, y, "Provider")
    c.drawString(left + 90 * mm, y, "Client")
    y -= 28
    c.line(left, y, left + 70 * mm, y)
    c.line(left + 90 * mm, y, w - right, y)
    y -= 14

    c.setFont(FONT, 9)
    c.setFillColorRGB(0.35, 0.38, 0.42)
    c.drawString(left, y, ascii_clean(brand.get("name", "Anveg Automation")))
    c.drawString(left + 90 * mm, y, ascii_clean(getattr(offer, "customer_company", "")))
    c.setFillColorRGB(0, 0, 0)

    # ---------- FOOTER ----------
    c.setFont(FONT, 8)
    c.setFillColorRGB(0.45, 0.48, 0.52)
    footer = f"Auto generated document - {brand.get('website','')}".strip()
    c.drawCentredString(w / 2, bottom - 6, ascii_clean(footer))
    c.setFillColorRGB(0, 0, 0)

    c.showPage()
    c.save()
    return buf.getvalue()
