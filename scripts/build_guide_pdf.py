"""Pure Python 3.11 PDF 1.4 generator for the Simple User Guide with embedded JPEGs.

Produces: public/assets/XAI_Fraud_Detection_User_Guide.pdf (8-page A4 guide).
Zero external dependencies.
"""

from __future__ import annotations

import os
import struct
from typing import Any

# A4 dimensions in points (72 pt = 1 inch)
PAGE_W = 595.28
PAGE_H = 841.89
MARGIN = 44.0
CONTENT_W = PAGE_W - 2 * MARGIN

# Brand palette (normalized RGB 0..1)
NAVY = (0.118, 0.227, 0.373)        # #1E3A5F
INK = (0.059, 0.090, 0.165)         # #0F172A
SECONDARY = (0.278, 0.333, 0.412)   # #475569
MUTED = (0.392, 0.455, 0.545)       # #64748B
BORDER = (0.875, 0.894, 0.925)      # #DFE4EC
SOFT_BG = (0.973, 0.976, 0.984)     # #F8F9FB
PANEL_BG = (0.945, 0.961, 0.976)    # #F1F5F9
WHITE = (1.0, 1.0, 1.0)
RISK = (0.784, 0.196, 0.196)        # #C83232
RISK_BG = (0.996, 0.949, 0.949)     # #FEF2F2
SAFE = (0.114, 0.357, 0.600)        # #1D5B99
SAFE_BG = (0.937, 0.965, 1.0)       # #EFF6FF
GREEN = (0.082, 0.502, 0.239)       # #15803D
GREEN_BG = (0.941, 0.992, 0.957)    # #F0FDF4
AMBER = (0.706, 0.325, 0.035)       # #B45309
AMBER_BG = (1.0, 0.984, 0.922)      # #FFFBEB


def escape_pdf_text(text: str) -> str:
    safe = (
        text.replace("\u2014", " - ")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "-")
        .replace("\u00d7", "x")
        .replace("\u2192", "->")
        .replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )
    return safe.encode("latin-1", "replace").decode("latin-1")


def estimate_width(text: str, font_size: float, bold: bool = False) -> float:
    # Conservative Helvetica average width ratio
    factor = 0.54 if bold else 0.50
    w = 0.0
    for ch in text:
        if ch in "il.,;:|!'":
            w += 0.26
        elif ch in "mwMW@":
            w += 0.80
        elif ch.isupper():
            w += 0.64
        elif ch == " ":
            w += 0.28
        else:
            w += factor
    return w * font_size


def wrap_text(text: str, max_width: float, font_size: float, bold: bool = False) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        candidate = f"{cur} {word}".strip()
        if estimate_width(candidate, font_size, bold) <= max_width or not cur:
            cur = candidate
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def parse_jpeg_size(path: str) -> tuple[bytes, int, int]:
    with open(path, "rb") as f:
        data = f.read()
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        while i < len(data) and data[i] == 0xFF:
            i += 1
        marker = data[i]
        i += 1
        if marker in (0xD8, 0xD9):
            continue
        seg_len = struct.unpack(">H", data[i : i + 2])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[i + 3 : i + 7])
            return data, width, height
        i += seg_len
    raise ValueError(f"Could not read JPEG dimensions for {path}")


class PageCanvas:
    """Drawing helper using top-down y coordinates (y=0 at top of page)."""

    def __init__(self) -> None:
        self.ops: list[str] = []

    def _y(self, y_top: float) -> float:
        return PAGE_H - y_top

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: tuple[float, float, float] | None = None,
        stroke: tuple[float, float, float] | None = None,
        line_width: float = 0.75,
    ) -> None:
        by = PAGE_H - y - h
        parts: list[str] = ["q"]
        if stroke is not None:
            parts.append(f"{line_width:.2f} w {stroke[0]:.3f} {stroke[1]:.3f} {stroke[2]:.3f} RG")
        if fill is not None:
            parts.append(f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg")
        parts.append(f"{x:.2f} {by:.2f} {w:.2f} {h:.2f} re")
        if fill is not None and stroke is not None:
            parts.append("B")
        elif fill is not None:
            parts.append("f")
        elif stroke is not None:
            parts.append("S")
        parts.append("Q")
        self.ops.append(" ".join(parts))

    def rounded_rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        r: float = 6.0,
        fill: tuple[float, float, float] | None = None,
        stroke: tuple[float, float, float] | None = None,
        line_width: float = 0.75,
    ) -> None:
        r = min(r, w / 2, h / 2)
        k = 0.55228475 * r
        y0 = PAGE_H - y - h  # bottom
        y1 = PAGE_H - y      # top
        x0 = x
        x1 = x + w
        p = [
            "q",
            f"{line_width:.2f} w",
        ]
        if stroke is not None:
            p.append(f"{stroke[0]:.3f} {stroke[1]:.3f} {stroke[2]:.3f} RG")
        if fill is not None:
            p.append(f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg")
        p.append(f"{x0+r:.2f} {y0:.2f} m")
        p.append(f"{x1-r:.2f} {y0:.2f} l")
        p.append(f"{x1-r+k:.2f} {y0:.2f} {x1:.2f} {y0+r-k:.2f} {x1:.2f} {y0+r:.2f} c")
        p.append(f"{x1:.2f} {y1-r:.2f} l")
        p.append(f"{x1:.2f} {y1-r+k:.2f} {x1-r+k:.2f} {y1:.2f} {x1-r:.2f} {y1:.2f} c")
        p.append(f"{x0+r:.2f} {y1:.2f} l")
        p.append(f"{x0+r-k:.2f} {y1:.2f} {x0:.2f} {y1-r+k:.2f} {x0:.2f} {y1-r:.2f} c")
        p.append(f"{x0:.2f} {y0+r:.2f} l")
        p.append(f"{x0:.2f} {y0+r-k:.2f} {x0+r-k:.2f} {y0:.2f} {x0+r:.2f} {y0:.2f} c")
        if fill is not None and stroke is not None:
            p.append("B")
        elif fill is not None:
            p.append("f")
        else:
            p.append("S")
        p.append("Q")
        self.ops.append(" ".join(p))

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: tuple[float, float, float] = BORDER,
        width: float = 0.75,
        dashed: bool = False,
    ) -> None:
        dash_cmd = "[4 3] 0 d" if dashed else "[] 0 d"
        self.ops.append(
            f"q {width:.2f} w {dash_cmd} {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG "
            f"{x1:.2f} {self._y(y1):.2f} m {x2:.2f} {self._y(y2):.2f} l S Q"
        )

    def circle(
        self,
        cx: float,
        cy: float,
        r: float,
        fill: tuple[float, float, float] | None = None,
        stroke: tuple[float, float, float] | None = None,
        line_width: float = 1.0,
    ) -> None:
        self.rounded_rect(cx - r, cy - r, 2 * r, 2 * r, r=r, fill=fill, stroke=stroke, line_width=line_width)

    def text(
        self,
        x: float,
        y: float,
        text: str,
        size: float = 10.5,
        font: str = "F1",
        color: tuple[float, float, float] = INK,
        align: str = "left",
    ) -> None:
        bold = font == "F2"
        tx = x
        if align == "center":
            tx = x - estimate_width(text, size, bold) / 2.0
        elif align == "right":
            tx = x - estimate_width(text, size, bold)
        escaped = escape_pdf_text(text)
        by = self._y(y + size * 0.78)
        self.ops.append(
            f"BT /{font} {size:.2f} Tf {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg "
            f"1 0 0 1 {tx:.2f} {by:.2f} Tm ({escaped}) Tj ET"
        )

    def paragraph(
        self,
        x: float,
        y: float,
        text: str,
        max_width: float,
        size: float = 10.2,
        leading: float = 15.0,
        font: str = "F1",
        color: tuple[float, float, float] = SECONDARY,
    ) -> float:
        lines = wrap_text(text, max_width, size, bold=(font == "F2"))
        cy = y
        for ln in lines:
            self.text(x, cy, ln, size=size, font=font, color=color)
            cy += leading
        return cy

    def image(self, name: str, x: float, y: float, w: float, h: float) -> None:
        by = PAGE_H - y - h
        self.ops.append(f"q {w:.2f} 0 0 {h:.2f} {x:.2f} {by:.2f} cm /{name} Do Q")


class PdfBuilder:
    def __init__(self) -> None:
        self.pages: list[PageCanvas] = []
        self.images: dict[str, tuple[bytes, int, int]] = {}

    def register_image(self, name: str, path: str) -> tuple[int, int]:
        data, w, h = parse_jpeg_size(path)
        self.images[name] = (data, w, h)
        return w, h

    def new_page(self) -> PageCanvas:
        p = PageCanvas()
        self.pages.append(p)
        return p

    def write(self, output_path: str) -> None:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        objects: list[bytes] = []

        def add_obj(body: bytes) -> int:
            objects.append(body)
            return len(objects)

        # Reserve 1: Catalog, 2: Pages
        add_obj(b"")
        add_obj(b"")

        # Fonts
        f1_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        f3_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")

        # Images
        img_ids: dict[str, int] = {}
        for name, (data, w, h) in self.images.items():
            header = (
                f"<< /Type /XObject /Subtype /Image /Width {w} /Height {h} "
                f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(data)} >>\nstream\n"
            ).encode("ascii")
            img_ids[name] = add_obj(header + data + b"\nendstream")

        xobj_dict = " ".join(f"/{n} {oid} 0 R" for n, oid in img_ids.items())
        resources = (
            f"<< /Font << /F1 {f1_id} 0 R /F2 {f2_id} 0 R /F3 {f3_id} 0 R >> "
            f"/XObject << {xobj_dict} >> >>"
        ).encode("ascii")

        page_ids: list[int] = []
        for canvas in self.pages:
            stream_bytes = "\n".join(canvas.ops).encode("latin-1")
            c_id = add_obj(
                f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
                + stream_bytes
                + b"\nendstream"
            )
            p_id = add_obj(
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] "
                f"/Resources ".encode("ascii")
                + resources
                + f" /Contents {c_id} 0 R >>".encode("ascii")
            )
            page_ids.append(p_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("ascii"))
            out.extend(obj)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        out.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
        )

        with open(output_path, "wb") as f:
            f.write(out)


def add_chrome(page: PageCanvas, page_num: int, total_pages: int, section_label: str) -> None:
    page.rect(0, 0, PAGE_W, 5, fill=NAVY)
    page.text(MARGIN, 24, "XAI Fraud Detection  |  Simple User Guide", size=8.5, font="F2", color=MUTED)
    page.text(PAGE_W - MARGIN, 24, section_label, size=8.5, font="F1", color=MUTED, align="right")
    page.line(MARGIN, 40, PAGE_W - MARGIN, 40, color=BORDER, width=0.75)

    page.line(MARGIN, PAGE_H - 42, PAGE_W - MARGIN, PAGE_H - 42, color=BORDER, width=0.75)
    page.text(MARGIN, PAGE_H - 31, "Synthetic educational dataset  -  No real customer data", size=8, color=MUTED)
    page.text(PAGE_W - MARGIN, PAGE_H - 31, f"Page {page_num} of {total_pages}", size=8, font="F2", color=MUTED, align="right")


def section_heading(page: PageCanvas, y: float, step_tag: str, title: str, subtitle: str = "") -> float:
    page.text(MARGIN, y, step_tag, size=8.5, font="F2", color=NAVY)
    y += 15
    page.text(MARGIN, y, title, size=19, font="F2", color=INK)
    y += 28
    if subtitle:
        y = page.paragraph(MARGIN, y, subtitle, CONTENT_W, size=10.2, leading=14.8, color=SECONDARY)
        y += 8
    return y


def draw_fit_image(
    page: PageCanvas,
    img_name: str,
    iw: int,
    ih: int,
    x: float,
    y: float,
    box_w: float,
    box_h: float,
    border: bool = True,
) -> None:
    scale = min(box_w / iw, box_h / ih)
    dw = iw * scale
    dh = ih * scale
    dx = x + (box_w - dw) / 2.0
    dy = y + (box_h - dh) / 2.0
    if border:
        page.rounded_rect(x, y, box_w, box_h, r=8, fill=WHITE, stroke=BORDER, line_width=0.75)
    page.image(img_name, dx, dy, dw, dh)


def build_pdf() -> str:
    pdf = PdfBuilder()
    total_pages = 8

    img_cover = pdf.register_image("ImCover", "src/assets/images/guide_cover_xai_1798485487752.jpg")
    img_how = pdf.register_image("ImHow", "src/assets/images/guide_how_it_works_1798485489084.jpg")
    img_shap = pdf.register_image("ImShap", "src/assets/images/guide_shap_bars_1798485490787.jpg")
    img_review = pdf.register_image("ImReview", "src/assets/images/guide_analyst_review_1798485489880.jpg")

    # =========================================================================
    # PAGE 1: COVER PAGE
    # =========================================================================
    p = pdf.new_page()
    p.rect(0, 0, PAGE_W, PAGE_H, fill=SOFT_BG)
    p.rect(0, 0, PAGE_W, 8, fill=NAVY)

    p.text(MARGIN, 58, "EASY VISUAL GUIDE", size=10, font="F2", color=NAVY)
    p.text(MARGIN, 84, "Explainable AI", size=34, font="F2", color=INK)
    p.text(MARGIN, 124, "for Fraud Detection", size=34, font="F2", color=NAVY)

    p.paragraph(
        MARGIN,
        178,
        "A plain-language guide with pictures showing what this web app is used for, "
        "how it checks card payments for fraud, and how to read every red and blue explanation bar.",
        CONTENT_W - 30,
        size=12,
        leading=18,
        color=SECONDARY,
    )

    # Cover illustration framed nicely
    draw_fit_image(p, "ImCover", img_cover[0], img_cover[1], MARGIN, 250, CONTENT_W, 285, border=True)

    # 3 quick highlights bar
    hy = 564
    card_w = (CONTENT_W - 24) / 3
    highlights = [
        ("What It Does", "Scores 40,000 test card payments and flags suspicious ones."),
        ("Why It Matters", "Shows clear reasons behind every alert instead of a guess."),
        ("Who It Helps", "Students, reviewers, and analysts learning fair AI tools."),
    ]
    for i, (head, desc) in enumerate(highlights):
        cx = MARGIN + i * (card_w + 12)
        p.rounded_rect(cx, hy, card_w, 86, r=7, fill=WHITE, stroke=BORDER)
        p.text(cx + 14, hy + 16, head, size=10.5, font="F2", color=NAVY)
        p.paragraph(cx + 14, hy + 36, desc, card_w - 28, size=9.2, leading=13.2, color=SECONDARY)

    # Contents mini strip
    cy = 682
    p.line(MARGIN, cy, PAGE_W - MARGIN, cy, color=BORDER)
    p.text(MARGIN, cy + 14, "Inside This Guide", size=9.5, font="F2", color=INK)
    p.text(MARGIN, cy + 32, "1. What Is This App? (p. 2)    2. How It Works (p. 3)    3. Overview & Slider (p. 4)    4. Score & Explain (p. 5)", size=8.6, color=SECONDARY)
    p.text(MARGIN, cy + 48, "5. Browse & Verify (p. 6)    6. Real Examples (p. 7)    7. Good Reminders & Glossary (p. 8)", size=8.6, color=SECONDARY)

    p.text(MARGIN, PAGE_H - 52, "Rajeev Institute of Technology, Hassan  -  Dept. of Information Science & Engineering", size=8.5, font="F2", color=MUTED)
    p.text(MARGIN, PAGE_H - 36, "Academic Year 2026-27  -  Visvesvaraya Technological University (VTU)", size=8.2, color=MUTED)

    # =========================================================================
    # PAGE 2: WHAT IS THIS APP & WHY DOES IT MATTER?
    # =========================================================================
    p = pdf.new_page()
    add_chrome(p, 2, total_pages, "1. What Is This App?")
    y = section_heading(
        p, 58, "CHAPTER 1", "What Is This App and Why Use It?",
        "Every day, banks process millions of online card payments. Almost all are honest, "
        "but a tiny handful are stolen or fraudulent. Finding those few without blocking real customers is hard."
    )

    # Everyday analogy card
    p.rounded_rect(MARGIN, y, CONTENT_W, 86, r=8, fill=PANEL_BG, stroke=BORDER)
    p.text(MARGIN + 18, y + 16, "Think of a Doctor Giving You a Checkup", size=11, font="F2", color=NAVY)
    p.paragraph(
        MARGIN + 18, y + 36,
        "Imagine a doctor saying 'You are unwell!' and walking out without telling you why. "
        "You would not trust that answer. A normal AI ('black box') works the same way - it only gives a number. "
        "Explainable AI (XAI) tells you the exact symptoms it saw, so a human can double-check before taking action.",
        CONTENT_W - 36, size=9.8, leading=14.2, color=INK
    )
    y += 108

    # Side-by-side comparison: Black Box vs Explainable AI
    col_w = (CONTENT_W - 18) / 2
    # Left box: Black Box
    p.rounded_rect(MARGIN, y, col_w, 178, r=8, fill=RISK_BG, stroke=(0.93, 0.78, 0.78))
    p.text(MARGIN + 16, y + 18, "Normal 'Black-Box' AI", size=11.5, font="F2", color=RISK)
    p.rounded_rect(MARGIN + 16, y + 44, col_w - 32, 42, r=5, fill=WHITE, stroke=(0.93, 0.78, 0.78))
    p.text(MARGIN + col_w / 2, y + 60, "Score: 0.78  ->  BLOCKED", size=11, font="F2", color=INK, align="center")
    bx = MARGIN + 16
    by = y + 100
    for line in [
        "- Gives a score, zero explanation.",
        "- Hard for bank staff to trust the alert.",
        "- Customers get frustrated with no reason.",
        "- Mistakes stay hidden for months.",
    ]:
        p.text(bx, by, line, size=9.2, color=SECONDARY)
        by += 17

    # Right box: Explainable AI
    rx = MARGIN + col_w + 18
    p.rounded_rect(rx, y, col_w, 178, r=8, fill=GREEN_BG, stroke=(0.74, 0.89, 0.78))
    p.text(rx + 16, y + 18, "This App: Explainable AI", size=11.5, font="F2", color=GREEN)
    p.rounded_rect(rx + 16, y + 44, col_w - 32, 42, r=5, fill=WHITE, stroke=(0.74, 0.89, 0.78))
    p.text(rx + col_w / 2, y + 54, "Score: 0.78  ->  CHECK THESE CLUES:", size=9.4, font="F2", color=INK, align="center")
    p.text(rx + col_w / 2, y + 69, "1 AM  -  113 km away  -  3.2x usual spend", size=8.4, color=RISK, align="center")
    by = y + 100
    for line in [
        "- Shows exact factors that raised risk.",
        "- Shows factors that lowered risk.",
        "- Helps humans verify with the customer.",
        "- Lets you test 'what-if' changes safely.",
    ]:
        p.text(rx + 16, by, line, size=9.2, color=SECONDARY)
        by += 17

    y += 200

    # Key uses list
    p.text(MARGIN, y, "What Can You Use This Web App For?", size=13, font="F2", color=INK)
    y += 24
    uses = [
        ("1. Compare 3 AI Models Side by Side", "See how Logistic Regression, Random Forest, and Gradient Boosting perform on 12,000 test payments."),
        ("2. Practice Adjusting Alert Strictness", "Slide a bar to see how catching more fraud also increases false alarms on honest shoppers."),
        ("3. Understand Any Single Payment", "Enter your own numbers (amount, time, distance, device) and watch the red/blue reason chart update."),
        ("4. Review & Log Human Decisions", "Mark reviewed payments as Confirmed Fraud, False Alarm, or Escalated, and export them as CSV."),
        ("5. Prove the Math Is Honest", "Run 5 built-in checks confirming that explanations add up cleanly and never change randomly."),
    ]
    for head, desc in uses:
        p.rounded_rect(MARGIN, y, CONTENT_W, 44, r=6, fill=WHITE, stroke=BORDER)
        p.text(MARGIN + 14, y + 10, head, size=9.8, font="F2", color=NAVY)
        p.text(MARGIN + 14, y + 25, desc, size=8.8, color=SECONDARY)
        y += 51

    # =========================================================================
    # PAGE 3: HOW IT WORKS (3 STEPS + 8 CLUES)
    # =========================================================================
    p = pdf.new_page()
    add_chrome(p, 3, total_pages, "2. How It Works")
    y = section_heading(
        p, 58, "CHAPTER 2", "How It Works in 3 Simple Steps",
        "Behind the scenes, a Python program learns patterns from 40,000 practice card payments "
        "(613 frauds, or 1.53%). Here is the entire journey from payment to explanation."
    )

    draw_fit_image(p, "ImHow", img_how[0], img_how[1], MARGIN, y, CONTENT_W, 225, border=True)
    y += 240

    # 3 step caption cards
    sw = (CONTENT_W - 20) / 3
    steps = [
        ("Step 1: Read 8 Clues", "Looks at safe numbers like amount, time, and distance. Never uses names or card numbers."),
        ("Step 2: Calculate Score", "AI assigns a risk score between 0 (looks very safe) and 1 (looks very suspicious)."),
        ("Step 3: Explain Why", "Compares every combination (256 ways) to show how much each clue moved the score."),
    ]
    for i, (st, sd) in enumerate(steps):
        sx = MARGIN + i * (sw + 10)
        p.rounded_rect(sx, y, sw, 82, r=6, fill=PANEL_BG, stroke=BORDER)
        p.text(sx + 12, y + 13, st, size=9.8, font="F2", color=NAVY)
        p.paragraph(sx + 12, y + 31, sd, sw - 24, size=8.6, leading=12.6, color=SECONDARY)
    y += 102

    # 8 clues table
    p.text(MARGIN, y, "The 8 Payment Clues Explained in Simple Words", size=12.5, font="F2", color=INK)
    y += 22

    # Table header
    p.rect(MARGIN, y, CONTENT_W, 26, fill=NAVY)
    p.text(MARGIN + 10, y + 8, "Clue Name", size=8.8, font="F2", color=WHITE)
    p.text(MARGIN + 128, y + 8, "Field in App", size=8.8, font="F2", color=WHITE)
    p.text(MARGIN + 226, y + 8, "What It Means in Plain English", size=8.8, font="F2", color=WHITE)
    y += 26

    clues = [
        ("Transaction Amount", "amount", "How much money is being spent (in INR)."),
        ("Hour of Day", "hour", "When it happened (0 = midnight, 14 = 2 PM)."),
        ("Distance from Home", "dist_home_km", "How far from home (km) the purchase occurred."),
        ("Transactions (24h)", "txn_last_24h", "Card payments made in the past 24 hours."),
        ("Spending Ratio", "amt_to_avg", "Size vs usual spend (3.2x = over 3x normal)."),
        ("New Device", "new_device", "Is this device new to the account? (1=Yes, 0=No)."),
        ("International", "foreign", "Purchase outside home country? (1=Yes, 0=No)."),
        ("Account Age", "account_age_days", "Age of account in days. Older is usually safer."),
    ]
    for idx, (label, field, desc) in enumerate(clues):
        bg = WHITE if idx % 2 == 0 else SOFT_BG
        p.rect(MARGIN, y, CONTENT_W, 30, fill=bg, stroke=BORDER, line_width=0.5)
        p.text(MARGIN + 10, y + 10, label, size=8.7, font="F2", color=INK)
        p.text(MARGIN + 128, y + 10, field, size=8.0, font="F3", color=NAVY)
        p.text(MARGIN + 226, y + 10, desc, size=8.2, color=SECONDARY)
        y += 30

    y += 18
    p.rounded_rect(MARGIN, y, CONTENT_W, 44, r=6, fill=SAFE_BG, stroke=(0.75, 0.85, 0.96))
    p.text(MARGIN + 14, y + 10, "Privacy First:", size=9.2, font="F2", color=SAFE)
    p.text(
        MARGIN + 84, y + 10,
        "Notice what is missing? Your name, phone number, email, and card number are NEVER used.",
        size=9, color=INK,
    )
    p.text(MARGIN + 14, y + 26, "The app only learns from anonymous behavior patterns.", size=8.6, color=SECONDARY)

    # =========================================================================
    # PAGE 4: OVERVIEW TAB & THRESHOLD SLIDER
    # =========================================================================
    p = pdf.new_page()
    add_chrome(p, 4, total_pages, "3. Overview & Threshold Slider")
    y = section_heading(
        p, 58, "CHAPTER 3", "Using the Overview Page",
        "When you open the app, you land on the Overview page. It lets you compare all three AI models "
        "and test how strict the fraud alarm should be."
    )

    # Simple definitions of Precision, Recall, F1
    mw = (CONTENT_W - 20) / 3
    metrics_info = [
        ("Precision", "Alarm Accuracy", "When the app raises an alarm, how often is it really fraud? High precision = fewer annoyed honest customers."),
        ("Recall", "Fraud Caught", "Out of all real frauds, how many did the app catch? High recall = less stolen money missed."),
        ("F1-Score", "The Balance", "A single score that balances Precision and Recall together so you can compare models fairly."),
    ]
    for i, (mname, msub, mdesc) in enumerate(metrics_info):
        mx = MARGIN + i * (mw + 10)
        p.rounded_rect(mx, y, mw, 98, r=7, fill=WHITE, stroke=BORDER)
        p.text(mx + 14, y + 14, mname, size=11, font="F2", color=NAVY)
        p.text(mx + 14, y + 31, msub, size=8.5, font="F2", color=MUTED)
        p.paragraph(mx + 14, y + 48, mdesc, mw - 28, size=8.5, leading=12.4, color=SECONDARY)
    y += 118

    # Vector chart: Model comparison from our report / live concept
    p.rounded_rect(MARGIN, y, CONTENT_W, 200, r=8, fill=WHITE, stroke=BORDER)
    p.text(MARGIN + 18, y + 16, "Visual Example: Comparing the 3 AI Models (Report Table 7.1)", size=10.5, font="F2", color=INK)
    p.text(MARGIN + 18, y + 32, "Higher bars are better. Gradient Boosting was picked because it has the best overall balance.", size=8.6, color=MUTED)

    # Legend
    lx = MARGIN + 18
    ly = y + 52
    for label, col in [("Precision", NAVY), ("Recall", AMBER), ("F1-Score", GREEN), ("PR-AUC", RISK)]:
        p.rect(lx, ly, 9, 9, fill=col)
        p.text(lx + 14, ly + 0.5, label, size=8.2, color=SECONDARY)
        lx += 78

    # Draw bars
    chart_x = MARGIN + 56
    chart_y = y + 72
    chart_w = CONTENT_W - 86
    chart_h = 98
    p.line(chart_x, chart_y + chart_h, chart_x + chart_w, chart_y + chart_h, color=BORDER, width=1.0)
    for t_val in [0.0, 0.2, 0.4]:
        gy = chart_y + chart_h - (t_val / 0.45) * chart_h
        p.line(chart_x, gy, chart_x + chart_w, gy, color=BORDER, width=0.5, dashed=(t_val > 0))
        p.text(chart_x - 8, gy - 4, f"{t_val:.1f}", size=7.8, font="F3", color=MUTED, align="right")

    model_bars = [
        ("Logistic Regression", [0.202, 0.376, 0.263, 0.224]),
        ("Random Forest", [0.261, 0.331, 0.292, 0.210]),
        ("Gradient Boosting *", [0.313, 0.337, 0.324, 0.245]),
    ]
    bar_colors = [NAVY, AMBER, GREEN, RISK]
    gw = chart_w / 3
    bw = 22
    for gi, (mname, vals) in enumerate(model_bars):
        gx = chart_x + gi * gw
        start_x = gx + (gw - (4 * bw + 9)) / 2
        for bi, val in enumerate(vals):
            bh = (val / 0.45) * chart_h
            p.rect(start_x + bi * (bw + 3), chart_y + chart_h - bh, bw, bh, fill=bar_colors[bi])
        p.text(gx + gw / 2, chart_y + chart_h + 10, mname, size=8.6, font="F2" if gi == 2 else "F1", color=INK, align="center")

    y += 220

    # Visual slider track
    p.rounded_rect(MARGIN, y, CONTENT_W, 142, r=8, fill=PANEL_BG, stroke=BORDER)
    p.text(MARGIN + 18, y + 16, "How to Use the Alert Threshold Slider", size=11.5, font="F2", color=NAVY)
    p.paragraph(
        MARGIN + 18, y + 36,
        "The threshold is the 'alarm cutoff'. Any payment scoring ABOVE this line gets flagged for review. "
        "Drag the slider left or right on the Overview page to see the trade-off live!",
        CONTENT_W - 36, size=9.2, leading=13.5, color=SECONDARY
    )
    sx1 = MARGIN + 26
    sx2 = PAGE_W - MARGIN - 26
    sy = y + 80
    p.rounded_rect(sx1, sy, sx2 - sx1, 8, r=4, fill=(0.82, 0.85, 0.89))
    p.rounded_rect(sx1, sy, (sx2 - sx1) * 0.22, 8, r=4, fill=RISK)
    p.circle(sx1 + (sx2 - sx1) * 0.22, sy + 4, 8, fill=NAVY, stroke=WHITE, line_width=2)
    p.text(sx1, sy + 18, "Slide LEFT (0.02 - 0.10)", size=8.4, font="F2", color=RISK)
    p.text(sx1, sy + 31, "Catches more fraud, more false alarms", size=8.0, color=SECONDARY)
    p.text(sx2, sy + 18, "Slide RIGHT (0.50 - 0.95)", size=8.4, font="F2", color=SAFE, align="right")
    p.text(sx2, sy + 31, "Fewer false alarms, misses more fraud", size=8.0, color=SECONDARY, align="right")
    y += 162

    # 2x2 Confusion Matrix explained simply
    p.text(MARGIN, y, "Reading the 4-Box Matrix (Confusion Matrix)", size=11.5, font="F2", color=INK)
    y += 22
    cw = (CONTENT_W - 12) / 2
    boxes = [
        ("True Negative (Dark Blue)", "Honest payment cleared correctly. Everything worked smoothly!", PANEL_BG, NAVY),
        ("False Alarm (Amber)", "Honest payment flagged by mistake. Analyst checks & clears it.", AMBER_BG, AMBER),
        ("Missed Fraud (Light Red)", "Real fraud slipped under the cutoff. Risk of money loss.", RISK_BG, RISK),
        ("Caught Fraud (Green)", "Real fraud spotted and stopped before loss!", GREEN_BG, GREEN),
    ]
    for i, (bt, bd, bfill, bcol) in enumerate(boxes):
        bx = MARGIN + (i % 2) * (cw + 12)
        by = y + (i // 2) * 58
        p.rounded_rect(bx, by, cw, 50, r=6, fill=bfill, stroke=BORDER)
        p.text(bx + 12, by + 11, bt, size=9.2, font="F2", color=bcol)
        p.text(bx + 12, by + 28, bd, size=8.2, color=SECONDARY)

    # =========================================================================
    # PAGE 5: HOW TO USE "SCORE & EXPLAIN"
    # =========================================================================
    p = pdf.new_page()
    add_chrome(p, 5, total_pages, "4. Score & Explain")
    y = section_heading(
        p, 58, "CHAPTER 4", "Using 'Score & Explain' Step by Step",
        "This is the heart of the app. You can test any payment and immediately see a tug-of-war chart "
        "showing which clues raised the risk and which clues kept it safe."
    )

    draw_fit_image(p, "ImShap", img_shap[0], img_shap[1], MARGIN, y, CONTENT_W, 208, border=True)
    y += 224

    # Color key strip
    kw = (CONTENT_W - 14) / 2
    p.rounded_rect(MARGIN, y, kw, 56, r=6, fill=RISK_BG, stroke=(0.93, 0.78, 0.78))
    p.text(MARGIN + 14, y + 11, "RED Bars -> Push Risk UP", size=10.2, font="F2", color=RISK)
    p.paragraph(MARGIN + 14, y + 28, "Suspicious clues like 1 AM timing, 113 km away, or 3.2x usual spend.", kw - 28, size=8.3, leading=11.6, color=SECONDARY)

    p.rounded_rect(MARGIN + kw + 14, y, kw, 56, r=6, fill=SAFE_BG, stroke=(0.75, 0.85, 0.96))
    p.text(MARGIN + kw + 28, y + 11, "BLUE Bars -> Push Risk DOWN", size=10.2, font="F2", color=SAFE)
    p.paragraph(MARGIN + kw + 28, y + 28, "Reassuring clues like a known device, daytime hour, or old account.", kw - 28, size=8.3, leading=11.6, color=SECONDARY)
    y += 74

    # 5 Numbered steps
    p.text(MARGIN, y, "Follow These 5 Easy Steps", size=12.5, font="F2", color=INK)
    y += 20
    how_steps = [
        ("1", "Pick a Ready-Made Example (or Enter Your Own)", "Click any preset button at the top - like 'Report Fig. 7.3 Flagged Case' or 'Account Takeover Pattern' - or drag the 8 sliders to invent your own test payment."),
        ("2", "Click 'Score & Explain Transaction'", "The Python backend checks the payment score and evaluates all 256 clue combinations to find each clue's exact fair share (Shapley value)."),
        ("3", "Check the Score Bar & Red/Blue Chart", "See if the score crossed the black threshold line. Longest bars at the top had the biggest impact on the AI's opinion."),
        ("4", "Try the 'Counterfactual Check' (What-If)", "See what happens if the payment came from a known device in the home country. Click 'Apply to form' to test it live!"),
        ("5", "Record Your Analyst Decision", "Choose Confirm Fraud, False Alarm, or Escalate Review, add a short note (like 'customer confirmed travel'), and click Save Decision."),
    ]
    for num, title, body in how_steps:
        p.rounded_rect(MARGIN, y, CONTENT_W, 53, r=6, fill=WHITE, stroke=BORDER)
        p.circle(MARGIN + 22, y + 26.5, 11.5, fill=NAVY)
        p.text(MARGIN + 22, y + 22, num, size=9.8, font="F2", color=WHITE, align="center")
        p.text(MARGIN + 44, y + 10, title, size=9.8, font="F2", color=INK)
        p.paragraph(MARGIN + 44, y + 25, body, CONTENT_W - 58, size=8.4, leading=11.8, color=SECONDARY)
        y += 60

    # =========================================================================
    # PAGE 6: TRANSACTIONS, DECISION LOG & VERIFICATION
    # =========================================================================
    p = pdf.new_page()
    add_chrome(p, 6, total_pages, "5. Browse, Log & Verify")
    y = section_heading(
        p, 58, "CHAPTER 5", "Other Tabs: Browse, Log & Verify",
        "Beyond scoring one payment at a time, the left sidebar gives you three more handy tools "
        "to inspect real test data, keep records, and double-check the math."
    )

    draw_fit_image(p, "ImReview", img_review[0], img_review[1], MARGIN, y, CONTENT_W, 225, border=True)
    y += 245

    tabs = [
        (
            "Transactions Tab  (Browse 12,000 Test Payments)",
            "Filter payments by Flagged Alerts, Actual Fraud, False Alarms, Missed Fraud, or Genuine. "
            "Type an ID in the search box (like TXN-1420) to jump straight to it. Click ANY row in the table "
            "to open its full red and blue explanation chart automatically.",
            WHITE, NAVY
        ),
        (
            "Decision Log Tab  (Your Saved Reviews)",
            "Every time you click 'Save Decision' on a payment, it appears here with the time, score, "
            "model name, and your note. Filter by Confirmed Fraud, False Alarms, or Escalated, re-open any "
            "case, or click 'Download CSV' to save a spreadsheet copy.",
            SOFT_BG, GREEN
        ),
        (
            "Verification Tab  (5 Built-In Self-Checks)",
            "Click 'Run Verification Tests' to test the live engine on five rules from Chapter 6 of the report: "
            "(1) Fraud rate check, (2) Explanations add up accurately, (3) Same input gives identical answer, "
            "(4) High-risk fraud is caught, and (5) Incomplete inputs with only 5 clues are safely rejected.",
            WHITE, SAFE
        ),
        (
            "Report & Ethics Tab  (Full Background)",
            "View the system diagram, exact Shapley formula, original offline report numbers, ethical notes, "
            "and team credits. You can also open the original research report PDF directly from that page.",
            SOFT_BG, MUTED
        ),
    ]
    for title, body, bg, accent in tabs:
        p.rounded_rect(MARGIN, y, CONTENT_W, 86, r=7, fill=bg, stroke=BORDER)
        p.text(MARGIN + 16, y + 14, title, size=10.8, font="F2", color=accent)
        p.paragraph(MARGIN + 16, y + 34, body, CONTENT_W - 32, size=9.1, leading=13.5, color=SECONDARY)
        y += 96

    # =========================================================================
    # PAGE 7: REAL SIDE-BY-SIDE EXAMPLES
    # =========================================================================
    p = pdf.new_page()
    add_chrome(p, 7, total_pages, "6. Simple Examples")
    y = section_heading(
        p, 58, "CHAPTER 6", "Two Real Examples in Simple Words",
        "Compare how the live Gradient Boosting model scores a risky night-time payment "
        "versus a calm everyday purchase."
    )

    # Example A: High-risk flagged transaction (exact Fig. 7.3 live output!)
    p.rounded_rect(MARGIN, y, CONTENT_W, 290, r=8, fill=WHITE, stroke=(0.90, 0.72, 0.72))
    p.rect(MARGIN, y, CONTENT_W, 38, fill=RISK_BG)
    p.text(MARGIN + 16, y + 13, "Example A: Suspicious Payment (Report Fig. 7.3 Case)", size=11, font="F2", color=RISK)
    p.text(PAGE_W - MARGIN - 16, y + 13, "Score: 0.7847  -  FLAGGED!", size=10.5, font="F2", color=RISK, align="right")

    p.paragraph(
        MARGIN + 16, y + 48,
        "Story: At 1:00 AM, someone spends Rs. 11,768.93 (over 3x the usual amount) internationally, "
        "113 km away from home, on an account that is only 173 days old. Even though it is a known device, "
        "the other clues strongly push the score above the 0.085 cutoff.",
        CONTENT_W - 32, size=9.2, leading=13.4, color=SECONDARY
    )

    # Mini diverging bar chart for Example A (clean non-overlapping columns)
    ex_a_bars = [
        ("Distance (113.2 km)", 1.93, True),
        ("Amt / Avg (3.20x)", 1.62, True),
        ("Hour (1:00 AM)", 1.24, True),
        ("International (Yes)", 0.78, True),
        ("Account Age (173 d)", 0.56, True),
        ("Txns 24h (4)", 0.14, True),
        ("New Device (No)", -0.18, False),
        ("Amount (11,769)", -0.09, False),
    ]
    label_x = MARGIN + 22
    center_x = MARGIN + 305
    max_bar_w = 135.0
    by = y + 104
    p.line(center_x, by - 4, center_x, by + len(ex_a_bars) * 21, color=(0.75, 0.78, 0.84), width=1.0)
    max_phi = 2.0
    for label, phi, is_pos in ex_a_bars:
        p.text(label_x, by + 3, label, size=8.4, color=INK)
        bar_len = (abs(phi) / max_phi) * max_bar_w
        if is_pos:
            p.rect(center_x, by + 1, bar_len, 12, fill=RISK)
            p.text(center_x + bar_len + 6, by + 3, f"+{phi:.2f}", size=8, font="F3", color=RISK)
        else:
            p.rect(center_x - bar_len, by + 1, bar_len, 12, fill=SAFE)
            p.text(center_x - bar_len - 6, by + 3, f"{phi:.2f}", size=8, font="F3", color=SAFE, align="right")
        by += 21

    y += 308

    # Example B: Normal low-risk transaction
    p.rounded_rect(MARGIN, y, CONTENT_W, 240, r=8, fill=WHITE, stroke=(0.74, 0.85, 0.96))
    p.rect(MARGIN, y, CONTENT_W, 38, fill=SAFE_BG)
    p.text(MARGIN + 16, y + 13, "Example B: Everyday Honest Purchase (Low Risk)", size=11, font="F2", color=SAFE)
    p.text(PAGE_W - MARGIN - 16, y + 13, "Score: ~0.008  -  CLEAR", size=10.5, font="F2", color=GREEN, align="right")

    p.paragraph(
        MARGIN + 16, y + 48,
        "Story: At 2:00 PM, a long-time customer (620-day-old account) spends Rs. 1,250 near home (6.5 km), "
        "matching their normal spending (1.0x), on their regular phone inside their home country. "
        "Nearly every clue pulls the risk score DOWN, so the payment clears easily.",
        CONTENT_W - 32, size=9.2, leading=13.4, color=SECONDARY
    )

    ex_b_bars = [
        ("Amt / Avg (1.00x)", -0.52, False),
        ("Hour (2:00 PM)", -0.44, False),
        ("Distance (6.5 km)", -0.35, False),
        ("New Device (No)", -0.24, False),
        ("International (No)", -0.18, False),
        ("Account Age (620 d)", -0.12, False),
    ]
    by = y + 102
    p.line(center_x, by - 4, center_x, by + len(ex_b_bars) * 21, color=(0.75, 0.78, 0.84), width=1.0)
    for label, phi, is_pos in ex_b_bars:
        p.text(label_x, by + 3, label, size=8.4, color=INK)
        bar_len = (abs(phi) / 0.65) * 110.0
        p.rect(center_x - bar_len, by + 1, bar_len, 12, fill=SAFE)
        p.text(center_x - bar_len - 6, by + 3, f"{phi:.2f}", size=8, font="F3", color=SAFE, align="right")
        by += 21

    y += 260
    p.rounded_rect(MARGIN, y, CONTENT_W, 56, r=6, fill=PANEL_BG, stroke=BORDER)
    p.text(MARGIN + 16, y + 12, "What Should a Human Do After Seeing Example A?", size=9.8, font="F2", color=NAVY)
    p.paragraph(
        MARGIN + 16, y + 28,
        "Ask simple questions: Is the customer travelling? Was the Rs. 11,769 purchase expected? "
        "Do NOT blindly block just because a chart looks red - always confirm and log the outcome.",
        CONTENT_W - 32, size=8.9, leading=12.8, color=SECONDARY
    )

    # =========================================================================
    # PAGE 8: IMPORTANT REMINDERS, GLOSSARY & CREDITS
    # =========================================================================
    p = pdf.new_page()
    add_chrome(p, 8, total_pages, "7. Reminders & Glossary")
    y = section_heading(
        p, 58, "CHAPTER 7", "Good Things to Remember",
        "Before presenting or exploring the project, keep these four simple principles in mind."
    )

    reminders = [
        ("1. Synthetic Data Only", "All 40,000 transactions are computer-generated for learning and testing. Real banks have different patterns and stricter rules."),
        ("2. Clue, Not Proof", "A high score or big red bar shows what the AI noticed - it does NOT prove a customer committed fraud."),
        ("3. Clear Reasons Need Human Review", "Explainable AI makes alerts easy to understand, but it does not magically raise accuracy. Human judgment still matters."),
        ("4. Keep Thresholds Internal", "In real life, exact cutoff numbers should stay inside the fraud team so scammers cannot game the system."),
    ]
    rw = (CONTENT_W - 14) / 2
    for i, (rt, rd) in enumerate(reminders):
        rx = MARGIN + (i % 2) * (rw + 14)
        ry = y + (i // 2) * 86
        p.rounded_rect(rx, ry, rw, 76, r=7, fill=WHITE, stroke=BORDER)
        p.text(rx + 14, ry + 14, rt, size=10.2, font="F2", color=NAVY)
        p.paragraph(rx + 14, ry + 32, rd, rw - 28, size=8.7, leading=12.6, color=SECONDARY)
    y += 192

    # Simple Glossary
    p.text(MARGIN, y, "Quick Glossary (6 Key Words in One Line Each)", size=12.5, font="F2", color=INK)
    y += 22
    p.rect(MARGIN, y, CONTENT_W, 24, fill=NAVY)
    p.text(MARGIN + 12, y + 7, "Term", size=9, font="F2", color=WHITE)
    p.text(MARGIN + 150, y + 7, "Simple Meaning", size=9, font="F2", color=WHITE)
    y += 24

    glossary = [
        ("Fraud Score", "A number from 0 to 1 showing how risky the payment looks to the AI."),
        ("Threshold (Cutoff)", "The line where a score turns into an alert for a human to review."),
        ("False Alarm", "An honest payment that accidentally crossed the alert cutoff."),
        ("Shapley Value (phi)", "How much one clue pushed the score up (red) or down (blue)."),
        ("Counterfactual", "A 'what-if' check showing how the score changes if a clue is different."),
        ("PR-AUC", "A quality score for rare-event detection (like finding 15 frauds in 1,000)."),
    ]
    for i, (term, meaning) in enumerate(glossary):
        bg = WHITE if i % 2 == 0 else SOFT_BG
        p.rect(MARGIN, y, CONTENT_W, 30, fill=bg, stroke=BORDER, line_width=0.5)
        p.text(MARGIN + 12, y + 10, term, size=9, font="F2", color=NAVY)
        p.text(MARGIN + 150, y + 10, meaning, size=8.9, color=SECONDARY)
        y += 30

    y += 30
    # Credits card
    p.rounded_rect(MARGIN, y, CONTENT_W, 178, r=8, fill=PANEL_BG, stroke=BORDER)
    p.text(MARGIN + 20, y + 18, "Project Team & Academic Credit", size=11.5, font="F2", color=INK)
    p.text(MARGIN + 20, y + 38, "Department of Information Science and Engineering", size=9.4, color=SECONDARY)
    p.text(MARGIN + 20, y + 53, "Rajeev Institute of Technology, Hassan - 573201", size=9.4, font="F2", color=NAVY)
    p.text(MARGIN + 20, y + 68, "Visvesvaraya Technological University (VTU), Belagavi  -  2026-27", size=8.8, color=MUTED)

    p.line(MARGIN + 20, y + 88, PAGE_W - MARGIN - 20, y + 88, color=BORDER)
    team = [
        ("Anusha BN", "4RA25IS400"),
        ("Prarthana KM", "4RA24IS029"),
        ("Pruthvi", "4RA24IS033"),
        ("Sanjana CM", "4RA24IS039"),
    ]
    for i, (name, usn) in enumerate(team):
        tx = MARGIN + 20 + (i % 2) * 235
        ty = y + 102 + (i // 2) * 22
        p.text(tx, ty, name, size=9.4, font="F2", color=INK)
        p.text(tx + 120, ty, usn, size=8.8, font="F3", color=MUTED)

    p.text(MARGIN + 20, y + 152, "Project Guide: Mrs. Deepa R  (BE, M.Tech., Dept. of ISE)", size=9.2, font="F2", color=NAVY)

    out_path = "public/assets/XAI_Fraud_Detection_User_Guide.pdf"
    pdf.write(out_path)
    return out_path


if __name__ == "__main__":
    path = build_pdf()
    size_kb = os.path.getsize(path) / 1024
    print(f"Generated {path} ({size_kb:.1f} KB)")
