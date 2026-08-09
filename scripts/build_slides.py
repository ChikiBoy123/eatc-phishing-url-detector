"""
Generates the EATC Assignment 2 presentation deck using python-pptx
(pptxgenjs needs Node.js, which is not available on this machine).

16 slides, 16:9 widescreen, designed for a ~12-minute talk leaving time
for the live application demo within the assignment's 20-minute limit.

Run: python scripts/build_slides.py
"""

import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

ROOT = os.path.join(os.path.dirname(__file__), "..")
ASSETS = os.path.join(ROOT, "reports_assets")

# --- Palette ---------------------------------------------------------------
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
NAVY_LIGHT = RGBColor(0x35, 0x57, 0x84)
ICE = RGBColor(0xCA, 0xDC, 0xFC)
BLUE = RGBColor(0x2E, 0x86, 0xAB)
RED = RGBColor(0xE6, 0x39, 0x46)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_BG = RGBColor(0xF7, 0xF9, 0xFC)
DARK_TEXT = RGBColor(0x1B, 0x22, 0x2D)
GREY_TEXT = RGBColor(0x5A, 0x66, 0x75)
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x2A, 0x9D, 0x8F)

FONT = "Arial"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def new_presentation():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    return prs


def blank_slide(prs, bg=LIGHT_BG):
    layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(layout)
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    rect.fill.solid()
    rect.fill.fore_color.rgb = bg
    rect.line.fill.background()
    rect.shadow.inherit = False
    # send to back
    spTree = slide.shapes._spTree
    spTree.remove(rect._element)
    spTree.insert(2, rect._element)
    return slide


def add_text(slide, x, y, w, h, text, size=14, color=DARK_TEXT, bold=False,
             italic=False, align=PP_ALIGN.LEFT, font=FONT, anchor=None, line_spacing=1.0):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    if anchor:
        tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
        run.font.name = font
    return box


def add_bullets(slide, x, y, w, h, items, size=14, color=DARK_TEXT, bold_first=False,
                 font=FONT, space_after=10, bullet_char="•", line_spacing=1.15):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = f"{bullet_char}  {item}"
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.name = font
    return box


def add_rect(slide, x, y, w, h, color, radius=False, line_color=None, shadow=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, x, y, w, h)
    if radius:
        try:
            shape.adjustments[0] = 0.06
        except Exception:
            pass
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if line_color:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(0.75)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def add_circle(slide, cx, cy, d, color, text=None, text_color=WHITE, font_size=18, bold=True):
    x, y = cx - d // 2, cy - d // 2
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y, d, d)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False
    if text is not None:
        tf = shape.text_frame
        tf.word_wrap = False
        tf.margin_left = 0
        tf.margin_right = 0
        tf.margin_top = 0
        tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = text
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = text_color
        run.font.name = FONT
    return shape


def add_picture_fit(slide, path, x, y, max_w, max_h, align="center"):
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    ar = iw / ih
    box_ar = max_w / max_h
    if ar > box_ar:
        w = max_w
        h = int(w / ar)
    else:
        h = max_h
        w = int(h * ar)
    if align == "center":
        px = x + (max_w - w) // 2
    else:
        px = x
    py = y + (max_h - h) // 2
    slide.shapes.add_picture(path, px, py, width=w, height=h)
    return px, py, w, h


def add_decorative_circles(slide, dark=True):
    c1 = RGBColor(0x2A, 0x4A, 0x73) if dark else RGBColor(0xE3, 0xEC, 0xF9)
    c2 = RGBColor(0x35, 0x57, 0x84) if dark else RGBColor(0xD3, 0xE1, 0xF7)
    o1 = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(11.2), Inches(-1.8), Inches(4.2), Inches(4.2))
    o1.fill.solid(); o1.fill.fore_color.rgb = c1; o1.line.fill.background(); o1.shadow.inherit = False
    o2 = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(12.4), Inches(0.3), Inches(2.4), Inches(2.4))
    o2.fill.solid(); o2.fill.fore_color.rgb = c2; o2.line.fill.background(); o2.shadow.inherit = False
    spTree = slide.shapes._spTree
    for shp in (o1, o2):
        spTree.remove(shp._element)
        spTree.insert(3, shp._element)


def footer(slide, text, page_no, dark=False):
    color = ICE if dark else GREY_TEXT
    add_text(slide, Inches(0.5), Inches(7.12), Inches(9), Inches(0.3), text, size=9,
              color=color, italic=True)
    add_text(slide, Inches(12.5), Inches(7.12), Inches(0.5), Inches(0.3), str(page_no), size=9,
              color=color, align=PP_ALIGN.RIGHT)


def section_title(slide, text, color=NAVY, y=Inches(0.45)):
    add_text(slide, Inches(0.6), y, Inches(11), Inches(0.8), text, size=30, color=color, bold=True)


# ---------------------------------------------------------------------------
# Slide 1: Title
# ---------------------------------------------------------------------------

def slide_title(prs):
    slide = blank_slide(prs, bg=NAVY)
    add_decorative_circles(slide, dark=True)

    add_circle(slide, Inches(1.55), Inches(1.55), Inches(1.1), BLUE, text="\U0001F6E1", font_size=32)
    add_text(slide, Inches(0.6), Inches(2.9), Inches(9.5), Inches(0.5),
              "EATC ASSIGNMENT 2  |  EMERGING AI TRENDS IN CYBERSECURITY", size=13,
              color=ICE, bold=True)
    add_text(slide, Inches(0.6), Inches(3.35), Inches(11), Inches(1.3),
              "Phishing URL Detector", size=48, color=WHITE, bold=True)
    add_text(slide, Inches(0.6), Inches(4.35), Inches(10.5), Inches(0.7),
              "An AI-Powered Web Application for Real-Time Phishing URL Classification",
              size=18, color=ICE, italic=True)

    add_text(slide, Inches(0.6), Inches(5.6), Inches(8), Inches(0.4),
              "Louis Vanhoucke  |  S10266929F", size=15, color=WHITE, bold=True)
    add_text(slide, Inches(0.6), Inches(6.0), Inches(9), Inches(0.4),
              "Diploma in Cybersecurity & Digital Forensics  |  School of InfoComm Technology",
              size=12, color=ICE)
    return slide


# ---------------------------------------------------------------------------
# Slide 2: Agenda
# ---------------------------------------------------------------------------

def slide_agenda(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "What We'll Cover")

    items = [
        ("1", "Problem & Motivation", "Why phishing URLs matter and why an AI, URL-only approach"),
        ("2", "Dataset & Feature Engineering", "3,000 URLs, 27 lexical/structural features"),
        ("3", "Modelling & Results", "4 models compared - classical ML vs. deep learning"),
        ("4", "Application & Live Demo", "Architecture, and the app running end-to-end"),
        ("5", "Testing & Deployment", "30 unit tests, Streamlit Community Cloud"),
        ("6", "Findings & Future Work", "What we learned and what's next"),
    ]
    y = Inches(1.6)
    row_h = Inches(0.85)
    for num, header, desc in items:
        add_circle(slide, Inches(1.05), y + Emu(row_h.emu // 2), Inches(0.55), NAVY, text=num, font_size=18)
        add_text(slide, Inches(1.55), y, Inches(4.2), Inches(0.4), header, size=16, color=DARK_TEXT, bold=True)
        add_text(slide, Inches(1.55), y + Inches(0.4), Inches(9.5), Inches(0.4), desc, size=12.5, color=GREY_TEXT)
        y += row_h
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 2)
    return slide


# ---------------------------------------------------------------------------
# Slide 3: The Problem
# ---------------------------------------------------------------------------

def slide_problem(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "The Problem: Phishing at Scale")

    stats = [
        ("3.8M", "phishing attacks\nobserved in 2025", RED),
        ("853K", "attacks in Q4 2025 alone\n(APWG)", NAVY),
        ("20.3%", "of Q4 attacks each hit\nSocial Media & SaaS/Webmail", BLUE),
    ]
    x = Inches(0.6)
    card_w = Inches(3.9)
    gap = Inches(0.25)
    for number, label, color in stats:
        add_rect(slide, x, Inches(1.55), card_w, Inches(2.1), CARD_BG, radius=True)
        add_text(slide, x, Inches(1.75), card_w, Inches(1.0), number, size=44, color=color,
                  bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, x + Inches(0.3), Inches(2.75), card_w - Inches(0.6), Inches(0.8), label,
                  size=13, color=GREY_TEXT, align=PP_ALIGN.CENTER, line_spacing=1.15)
        x += card_w + gap

    add_text(slide, Inches(0.6), Inches(4.05), Inches(11.8), Inches(0.4),
              "Source: APWG Phishing Activity Trends Report, Q4 2025", size=10.5, color=GREY_TEXT, italic=True)

    add_bullets(slide, Inches(0.6), Inches(4.65), Inches(11.8), Inches(2.2), [
        "The overwhelming majority of phishing attacks are delivered through a malicious hyperlink - "
        "a fake login page, fraudulent payment portal, or drive-by-download disguised as a trusted service.",
        "Newly registered phishing domains typically survive only hours to a few days, so detection has "
        "to be automated and generalise to domains never seen before.",
        "The URL is the one artefact present in every phishing attempt, and is available before any page "
        "content is even fetched - making it an ideal detection surface.",
    ], size=14.5, color=DARK_TEXT, space_after=12)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 3)
    return slide


# ---------------------------------------------------------------------------
# Slide 4: Why AI + Why URL-only
# ---------------------------------------------------------------------------

def slide_motivation(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Why AI, and Why URL-Only?")

    rows = [
        ("Generalises", "Learns the patterns behind phishing (IP hosts, free TLDs, brand-impersonation "
                          "keywords) rather than memorising specific bad domains - catches URLs blocklists haven't seen yet."),
        ("Instant", "No DNS lookup, WHOIS query, page fetch, or third-party API call - a verdict in "
                      "milliseconds, not seconds."),
        ("Deployable anywhere", "Zero external dependencies means the tool works offline or air-gapped - "
                                   "suitable for an email gateway, browser extension, or analyst triage tool."),
        ("SOC-relevant skill", "URL-based phishing triage is a day-one skill for a security analyst; this "
                                  "project mirrors how a real detection-engineering team justifies a model choice."),
    ]
    y = Inches(1.65)
    row_h = Inches(1.2)
    for header, desc in rows:
        add_circle(slide, Inches(1.0), y + Inches(0.32), Inches(0.5), BLUE, text="✓", font_size=20)
        add_text(slide, Inches(1.5), y, Inches(10.3), Inches(0.4), header, size=16, color=NAVY, bold=True)
        add_text(slide, Inches(1.5), y + Inches(0.38), Inches(10.5), Inches(0.7), desc, size=13,
                  color=DARK_TEXT, line_spacing=1.15)
        y += row_h
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 4)
    return slide


# ---------------------------------------------------------------------------
# Slide 5: Dataset
# ---------------------------------------------------------------------------

def slide_dataset(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Dataset")

    facts = [
        ("3,000", "URLs, perfectly balanced"),
        ("50 / 50", "legitimate / phishing"),
        ("2,100 / 450 / 450", "train / validation / test split"),
        ("Kaggle -> Hugging Face", "\"Phishing Site URLs\" corpus"),
    ]
    y = Inches(1.65)
    for number, label in facts:
        add_circle(slide, Inches(0.85), y + Inches(0.35), Inches(0.5), BLUE, text="", font_size=1)
        add_text(slide, Inches(1.25), y - Inches(0.02), Inches(4.6), Inches(0.4), number, size=19, color=NAVY, bold=True)
        add_text(slide, Inches(1.25), y + Inches(0.38), Inches(4.6), Inches(0.35), label, size=12.5, color=GREY_TEXT)
        y += Inches(0.95)

    add_text(slide, Inches(0.6), Inches(5.85), Inches(5.6), Inches(1.1),
              "Test split (450 URLs) was never used for training or model selection - reserved "
              "exclusively for the final, unbiased evaluation.",
              size=12.5, color=DARK_TEXT, line_spacing=1.2)

    add_picture_fit(slide, os.path.join(ASSETS, "class_balance.png"),
                     Inches(6.1), Inches(1.5), Inches(6.6), Inches(5.4))
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 5)
    return slide


# ---------------------------------------------------------------------------
# Slide 6: EDA Insights
# ---------------------------------------------------------------------------

def slide_eda(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "What the Data Told Us")

    add_picture_fit(slide, os.path.join(ASSETS, "indicator_prevalence.png"),
                     Inches(0.6), Inches(1.5), Inches(6.8), Inches(5.4))

    add_bullets(slide, Inches(7.7), Inches(1.75), Inches(5.0), Inches(5.0), [
        "IP-literal hosts and high-risk free TLDs (.tk, .xyz, .top...) are almost exclusively a "
        "phishing pattern in this dataset.",
        "Phishing URLs contain far more credential-harvesting keywords (login, verify, secure...) "
        "than legitimate ones.",
        "Counter-intuitively, scheme-based signals (is_https, starts_with_www) are weak here - many "
        "URLs in this dataset simply omit the http(s):// prefix.",
        "These EDA findings foreshadow which features end up mattering most to the trained model "
        "(see Slide 10).",
    ], size=13.5, color=DARK_TEXT, space_after=14)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 6)
    return slide


# ---------------------------------------------------------------------------
# Slide 7: Feature Engineering
# ---------------------------------------------------------------------------

def slide_features(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Feature Engineering: 27 URL-Only Features")
    add_text(slide, Inches(0.6), Inches(1.05), Inches(11.5), Inches(0.5),
              "Every feature is computed purely from the URL string - the same function runs in "
              "training and inside the live app, so there's zero train/inference skew.",
              size=13, color=GREY_TEXT, italic=True)

    groups = [
        ("Length & Counts", "url_length, num_dots, num_hyphens, digit_ratio...", NAVY),
        ("Structural Red Flags", "has_ip_host, has_at_symbol, num_subdomains, double-slash redirect...", BLUE),
        ("Known-Bad Patterns", "uses_url_shortener, suspicious_tld, suspicious_keyword_count...", RED),
        ("Statistical", "hostname_entropy, digit_letter_ratio, longest_word_length...", GREEN),
    ]
    x = Inches(0.6)
    card_w = Inches(2.95)
    gap = Inches(0.15)
    for header, desc, color in groups:
        add_rect(slide, x, Inches(1.85), card_w, Inches(3.9), CARD_BG, radius=True)
        add_rect(slide, x + Inches(0.25), Inches(2.1), Inches(0.5), Inches(0.5), color, radius=True)
        add_text(slide, x + Inches(0.25), Inches(2.8), card_w - Inches(0.5), Inches(0.7), header,
                  size=15, color=NAVY, bold=True, line_spacing=1.1)
        add_text(slide, x + Inches(0.25), Inches(3.55), card_w - Inches(0.5), Inches(2.0), desc,
                  size=11.5, color=GREY_TEXT, line_spacing=1.25)
        x += card_w + gap
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 7)
    return slide


# ---------------------------------------------------------------------------
# Slide 8: Models Trained
# ---------------------------------------------------------------------------

def slide_models(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Four Models, One Fair Comparison")
    add_text(slide, Inches(0.6), Inches(1.05), Inches(11.5), Inches(0.5),
              "All four trained and evaluated on identical train/validation/test splits.",
              size=13, color=GREY_TEXT, italic=True)

    cards = [
        ("Logistic Regression", "Linear, highly interpretable baseline.", NAVY),
        ("Random Forest", "300-tree bagged ensemble; robust to overfitting.", BLUE),
        ("XGBoost", "Gradient-boosted trees - the tabular-data workhorse.", RED),
        ("Keras MLP (Deep Learning)", "Feed-forward neural network with dropout + early stopping.", GREEN),
    ]
    positions = [(Inches(0.6), Inches(1.85)), (Inches(6.5), Inches(1.85)),
                 (Inches(0.6), Inches(4.35)), (Inches(6.5), Inches(4.35))]
    card_w, card_h = Inches(5.9), Inches(2.2)
    for (x, y), (name, desc, color) in zip(positions, cards):
        add_rect(slide, x, y, card_w, card_h, CARD_BG, radius=True)
        add_circle(slide, x + Inches(0.55), y + Inches(0.55), Inches(0.55), color, text="", font_size=1)
        add_text(slide, x + Inches(1.05), y + Inches(0.3), card_w - Inches(1.3), Inches(0.6), name,
                  size=18, color=NAVY, bold=True)
        add_text(slide, x + Inches(0.4), y + Inches(1.0), card_w - Inches(0.7), Inches(1.0), desc,
                  size=13, color=DARK_TEXT, line_spacing=1.2)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 8)
    return slide


# ---------------------------------------------------------------------------
# Slide 9: Results
# ---------------------------------------------------------------------------

def slide_results(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Results: Model Comparison")

    headers = ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]
    rows = [
        ["Logistic Regression", "73.1%", "79.0%", "64.2%", "70.8%", "81.6%"],
        ["Random Forest", "84.4%", "88.8%", "79.5%", "83.9%", "92.7%"],
        ["XGBoost (production)", "87.1%", "89.4%", "84.7%", "87.0%", "93.6%"],
        ["Keras MLP (deep learning)", "83.3%", "83.8%", "83.4%", "83.6%", "91.8%"],
    ]
    tbl_x, tbl_y, tbl_w, tbl_h = Inches(0.6), Inches(1.5), Inches(6.3), Inches(2.6)
    gshape = slide.shapes.add_table(len(rows) + 1, len(headers), tbl_x, tbl_y, tbl_w, tbl_h)
    table = gshape.table
    col_widths = [Inches(1.8), Inches(1.0), Inches(1.0), Inches(0.85), Inches(0.75), Inches(0.9)]
    for i, w in enumerate(col_widths):
        table.columns[i].width = w
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        for p in cell.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.size = Pt(10.5)
                r.font.bold = True
                r.font.color.rgb = WHITE
                r.font.name = FONT
    for ri, row in enumerate(rows, start=1):
        highlight = "production" in row[0]
        for ci, val in enumerate(row):
            cell = table.cell(ri, ci)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(0xFF, 0xF3, 0xE0) if highlight else WHITE
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if ci else PP_ALIGN.LEFT
                for r in p.runs:
                    r.font.size = Pt(10.5)
                    r.font.bold = highlight
                    r.font.color.rgb = DARK_TEXT
                    r.font.name = FONT

    add_text(slide, Inches(0.6), Inches(4.3), Inches(6.3), Inches(1.6),
              "XGBoost wins on F1 (87.0%) and ROC-AUC (93.6%) - the model shipped in the "
              "production app. Highlighted row = production model.",
              size=13, color=DARK_TEXT, line_spacing=1.2)

    add_picture_fit(slide, os.path.join(ASSETS, "model_comparison.png"),
                     Inches(7.1), Inches(1.5), Inches(5.6), Inches(5.4))
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 9)
    return slide


# ---------------------------------------------------------------------------
# Slide 10: Why XGBoost Wins
# ---------------------------------------------------------------------------

def slide_why_xgboost(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Why XGBoost - and Why Not Deep Learning?")

    add_picture_fit(slide, os.path.join(ASSETS, "feature_importance_xgb.png"),
                     Inches(0.6), Inches(1.5), Inches(6.0), Inches(5.4))

    add_bullets(slide, Inches(6.9), Inches(1.75), Inches(5.9), Inches(5.0), [
        "suspicious_keyword_count (23.4%) and has_ip_host (14.3%) alone account for over a third "
        "of the model's decision weight.",
        "Top features map directly to human-understandable phishing tactics, not opaque statistical "
        "artefacts - a reassuring explainability result.",
        "The Keras deep-learning model did not beat gradient-boosted trees (83.6% vs 87.0% F1): with "
        "only ~2,000 training rows and 27 features, there isn't enough data for deep learning's extra "
        "capacity to pay off - consistent with the broader ML literature on tabular data.",
    ], size=13.5, color=DARK_TEXT, space_after=16)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 10)
    return slide


# ---------------------------------------------------------------------------
# Slide 11: Application Architecture
# ---------------------------------------------------------------------------

def slide_architecture(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Application Architecture")
    add_text(slide, Inches(0.6), Inches(1.05), Inches(11.8), Inches(0.5),
              "Small, single-responsibility modules - the same feature-extraction and prediction code "
              "path runs offline (training) and online (the live app).",
              size=13, color=GREY_TEXT, italic=True)

    add_picture_fit(slide, os.path.join(ASSETS, "architecture_diagram.png"),
                     Inches(0.6), Inches(2.0), Inches(12.1), Inches(2.9))

    add_bullets(slide, Inches(0.6), Inches(5.15), Inches(12.1), Inches(1.9), [
        "Four tabs in the app: Scan a URL, Batch Scan (CSV upload), Model Performance, and About.",
        "requirements.txt (deployed app) intentionally excludes TensorFlow/matplotlib/seaborn - those "
        "live in requirements-dev.txt - keeping the Streamlit Cloud build fast and light.",
    ], size=13.5, color=DARK_TEXT, space_after=10)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 11)
    return slide


# ---------------------------------------------------------------------------
# Slide 12: Live Demo (divider)
# ---------------------------------------------------------------------------

def slide_demo(prs):
    slide = blank_slide(prs, bg=NAVY)
    add_decorative_circles(slide, dark=True)

    add_circle(slide, Inches(2.1), Inches(3.4), Inches(1.3), RED, text="▶", font_size=36)
    add_text(slide, Inches(0.6), Inches(4.2), Inches(11), Inches(1.0), "Live Demo", size=44,
              color=WHITE, bold=True)
    add_bullets(slide, Inches(0.65), Inches(5.15), Inches(11), Inches(1.8), [
        "Scan a URL - one-click examples, verdict, probability gauge, plain-English risk factors",
        "Batch Scan - upload a CSV, get a scored, downloadable results file",
        "Model Performance - live metrics, confusion matrices, ROC curves, feature importance",
    ], size=15, color=ICE, space_after=10)
    return slide


# ---------------------------------------------------------------------------
# Slide 13: Testing
# ---------------------------------------------------------------------------

def slide_testing(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Testing & Quality")

    add_rect(slide, Inches(0.6), Inches(1.6), Inches(3.4), Inches(2.2), CARD_BG, radius=True)
    add_text(slide, Inches(0.6), Inches(1.95), Inches(3.4), Inches(1.0), "30 / 30", size=42,
              color=GREEN, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, Inches(0.9), Inches(2.9), Inches(2.8), Inches(0.7), "unit tests passing",
              size=14, color=GREY_TEXT, align=PP_ALIGN.CENTER)

    rows = [
        ("Feature extraction (18 tests)", "Edge cases: empty input, IP hosts, shorteners, "
                                            "suspicious TLDs, missing scheme, entropy bounds"),
        ("Explanations (6 tests)", "Risk-factor messages trigger on the right patterns, stay "
                                     "silent on clean URLs"),
        ("Model & prediction (6 tests)", "Well-formed probabilities, clean error on empty input, "
                                           "a regression guard against future accuracy drops"),
    ]
    y = Inches(1.75)
    for header, desc in rows:
        add_text(slide, Inches(4.5), y, Inches(8.2), Inches(0.4), header, size=14.5, color=NAVY, bold=True)
        add_text(slide, Inches(4.5), y + Inches(0.38), Inches(8.2), Inches(0.6), desc, size=12,
                  color=DARK_TEXT, line_spacing=1.15)
        y += Inches(1.05)

    add_text(slide, Inches(0.6), Inches(6.15), Inches(11.8), Inches(0.6),
              "Manually verified end-to-end in-browser too: golden path, empty-input edge case, and "
              "all four tabs render without console errors.",
              size=12.5, color=GREY_TEXT, italic=True)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 13)
    return slide


# ---------------------------------------------------------------------------
# Slide 14: Deployment
# ---------------------------------------------------------------------------

def slide_deployment(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Deployment: Streamlit Community Cloud")

    steps = [
        ("1", "Push to GitHub", "Trained model artefacts + chart PNGs committed alongside the code"),
        ("2", "Connect Streamlit Cloud", "Sign in with GitHub, authorise repo access"),
        ("3", "Configure & Deploy", "Main file path: app/app.py - installs lean requirements.txt"),
        ("4", "Live public URL", "https://<app-name>.streamlit.app, ready within minutes"),
        ("5", "Auto-redeploy", "Every push to main auto-updates the live app - no manual step"),
    ]
    x = Inches(0.6)
    col_w = Inches(2.35)
    for num, header, desc in steps:
        add_circle(slide, x + Inches(1.05), Inches(2.1), Inches(0.85), NAVY, text=num, font_size=26)
        add_text(slide, x, Inches(2.85), col_w, Inches(0.6), header, size=13.5, color=NAVY, bold=True,
                  align=PP_ALIGN.CENTER, line_spacing=1.1)
        add_text(slide, x, Inches(3.45), col_w, Inches(1.4), desc, size=10.5, color=GREY_TEXT,
                  align=PP_ALIGN.CENTER, line_spacing=1.2)
        if num != "5":
            add_text(slide, x + col_w - Inches(0.15), Inches(1.85), Inches(0.5), Inches(0.6), "→",
                      size=22, color=RGBColor(0xC0, 0xC8, 0xD4), align=PP_ALIGN.CENTER)
        x += col_w

    add_rect(slide, Inches(0.6), Inches(5.3), Inches(12.1), Inches(1.5), CARD_BG, radius=True)
    add_text(slide, Inches(1.0), Inches(5.55), Inches(11.3), Inches(1.0),
              "No secrets or API keys required - the app makes zero outbound network calls at "
              "inference time. Refinements after the presentation auto-deploy right up to the "
              "submission deadline, exactly as the assignment brief permits.",
              size=13.5, color=DARK_TEXT, line_spacing=1.25)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 14)
    return slide


# ---------------------------------------------------------------------------
# Slide 15: Findings & Limitations
# ---------------------------------------------------------------------------

def slide_findings(prs):
    slide = blank_slide(prs, bg=LIGHT_BG)
    section_title(slide, "Key Findings & Limitations")

    add_rect(slide, Inches(0.6), Inches(1.5), Inches(5.8), Inches(5.3), CARD_BG, radius=True)
    add_rect(slide, Inches(0.6), Inches(1.5), Inches(5.8), Inches(0.7), GREEN, radius=True)
    add_text(slide, Inches(0.9), Inches(1.66), Inches(5.2), Inches(0.4), "Key Findings", size=17,
              color=WHITE, bold=True)
    add_bullets(slide, Inches(0.9), Inches(2.45), Inches(5.2), Inches(4.1), [
        "Gradient-boosted trees beat a deep-learning MLP on this dataset (87.0% vs 83.6% F1).",
        "A handful of features (keywords, IP host, TLD) drive most of the decision.",
        "Purely lexical, network-call-free features reach 87% accuracy / 93.6% ROC-AUC - "
        "validating the fast, dependency-free design bet.",
    ], size=13, color=DARK_TEXT, space_after=14)

    add_rect(slide, Inches(6.7), Inches(1.5), Inches(5.8), Inches(5.3), CARD_BG, radius=True)
    add_rect(slide, Inches(6.7), Inches(1.5), Inches(5.8), Inches(0.7), RED, radius=True)
    add_text(slide, Inches(7.0), Inches(1.66), Inches(5.2), Inches(0.4), "Limitations", size=17,
              color=WHITE, bold=True)
    add_bullets(slide, Inches(7.0), Inches(2.45), Inches(5.2), Inches(4.1), [
        "3,000 URLs limits generalisation to unrepresented phishing kits and naming conventions.",
        "Cannot detect phishing hosted on a compromised-but-legitimate-looking domain - the URL "
        "itself gives no indication of compromise.",
        "Scheme inconsistency in the source data weakens is_https / starts_with_www as signals.",
    ], size=13, color=DARK_TEXT, space_after=14)
    footer(slide, "EATC Assignment 2 - Phishing URL Detector", 15)
    return slide


# ---------------------------------------------------------------------------
# Slide 16: Future Work + Thank You
# ---------------------------------------------------------------------------

def slide_closing(prs):
    slide = blank_slide(prs, bg=NAVY)
    add_decorative_circles(slide, dark=True)

    add_text(slide, Inches(0.6), Inches(0.6), Inches(11), Inches(0.6), "Where This Goes Next", size=24,
              color=ICE, bold=True)
    add_bullets(slide, Inches(0.65), Inches(1.35), Inches(11.5), Inches(2.4), [
        "Retrain on the full 549K-row corpus or a live feed (PhishTank/OpenPhish) to combat concept drift",
        "Replace hand-written explanations with SHAP-based per-prediction attributions",
        "Trial a character-level/transformer text encoder as a fifth candidate model",
        "Package as a browser extension or email-gateway plug-in for real embedded triage",
    ], size=14, color=WHITE, space_after=10, bullet_char="→")

    add_text(slide, Inches(0.6), Inches(4.3), Inches(11), Inches(1.1), "Thank You", size=44,
              color=WHITE, bold=True)
    add_text(slide, Inches(0.6), Inches(5.25), Inches(11), Inches(0.5), "Questions?", size=20,
              color=ICE, italic=True)

    add_text(slide, Inches(0.6), Inches(6.5), Inches(9), Inches(0.4),
              "Louis Vanhoucke (S10266929F)  |  EATC Assignment 2  |  Phishing URL Detector",
              size=12, color=ICE)
    return slide


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------

SPEAKER_NOTES = [
    "Good morning/afternoon. I'm Louis Vanhoucke and this is my EATC Assignment 2 project: an AI-powered "
    "phishing URL detector, built and deployed as a Streamlit web app. Over the next ~10-12 minutes I'll "
    "walk through the problem, the data, the models, the app, and what I learned - then demo it live.",

    "Six sections: why this problem matters, the dataset and features behind it, how the models compare, "
    "the application itself with a live demo, how it's tested and deployed, and finally what I found and "
    "what I'd do next.",

    "Phishing is delivered almost entirely through malicious links. APWG recorded 3.8 million phishing "
    "attacks in 2025, 853,000 of them in Q4 alone, with Social Media and SaaS/Webmail each taking about a "
    "fifth of all attacks. Because newly registered phishing domains only survive hours to days, detection "
    "has to be automated and has to generalise - which is exactly what a URL-only ML model is good at.",

    "Four reasons I built this as a URL-only, no-network-call classifier: it generalises to domains a "
    "blocklist has never seen; it's instant, no DNS/WHOIS/page-fetch needed; it's deployable anywhere, "
    "even offline or air-gapped; and URL-based triage is genuinely a day-one SOC analyst skill.",

    "3,000 URLs, perfectly balanced, sourced from the well-known Kaggle Phishing Site URLs dataset via a "
    "Hugging Face-hosted subset. Pre-split 2,100/450/450 - and I never touched that 450-URL test set until "
    "final evaluation, so the numbers on the results slide are an honest, unbiased estimate.",

    "A few real findings from EDA before I trained anything: IP-literal hosts and throwaway TLDs are "
    "almost exclusively phishing in this data; phishing URLs are stuffed with credential-harvesting "
    "keywords; and interestingly, scheme-based signals like is_https are weak here because a lot of URLs "
    "in this dataset just omit the http(s):// prefix entirely - a real limitation I'll come back to.",

    "27 features, all computed purely from the URL string - no page fetch, no external lookups - grouped "
    "into length/count stats, structural red flags, known-bad patterns like shorteners and suspicious "
    "TLDs, and statistical measures like hostname entropy. Same function runs in training and in the app.",

    "Four models, trained and evaluated on identical splits: Logistic Regression as an interpretable "
    "baseline, Random Forest, XGBoost, and a Keras deep-learning MLP - included specifically because the "
    "brief calls out comparing classical ML against deep learning.",

    "XGBoost wins on every metric that matters - 87.1% accuracy, 87.0% F1, 93.6% ROC-AUC - and that's the "
    "model shipped in the production app. I'll explain why it beat the neural net on the next slide.",

    "The two features that matter most - keyword count and IP-hosted URLs - map directly to "
    "human-understandable phishing tactics, which is reassuring from an explainability standpoint. And "
    "the deep learning model didn't win: with only ~2,000 training rows, there's not enough data for a "
    "neural net's extra capacity to pay off over gradient-boosted trees - a real, expected ML finding.",

    "The app is split into small modules - feature extraction, prediction, explanation, and the Streamlit "
    "UI - so the exact same code path is used offline during training and online in the live app. And the "
    "deployed app deliberately excludes TensorFlow to keep the Streamlit Cloud build fast and light.",

    "Now let me switch over and show the actual application running - scanning a URL, running a batch "
    "scan, and walking through the model performance dashboard live.",

    "30 unit tests across feature extraction, explanation logic, and the model/prediction pipeline, "
    "including a regression guard that fails the build if a future retrain drops accuracy below 75%. I "
    "also manually verified the golden path and edge cases in-browser.",

    "Deployment is to Streamlit Community Cloud: push to GitHub with the trained model artefacts "
    "committed, connect the repo, point it at app/app.py, and it's live within minutes - with every "
    "future push auto-redeploying, which is how I can keep refining the app right up to the deadline.",

    "To wrap up the technical results: gradient-boosted trees beat deep learning here, a handful of "
    "features drive most of the decision, and purely lexical features reach 87% accuracy with zero "
    "external dependencies. The honest limitations: a modest dataset size, no visibility into page "
    "content or compromised legitimate domains, and weaker scheme-based signals in this particular data.",

    "Where I'd take this next: retrain on the full 549K-row corpus or a live phishing feed, add SHAP-based "
    "explanations instead of hand-written rules, try a transformer-based text model, and eventually "
    "package this as a real browser extension or email-gateway plug-in. Thank you - happy to take questions.",
]


def main():
    prs = new_presentation()
    slides = [
        slide_title(prs),
        slide_agenda(prs),
        slide_problem(prs),
        slide_motivation(prs),
        slide_dataset(prs),
        slide_eda(prs),
        slide_features(prs),
        slide_models(prs),
        slide_results(prs),
        slide_why_xgboost(prs),
        slide_architecture(prs),
        slide_demo(prs),
        slide_testing(prs),
        slide_deployment(prs),
        slide_findings(prs),
        slide_closing(prs),
    ]
    for slide, note in zip(slides, SPEAKER_NOTES):
        slide.notes_slide.notes_text_frame.text = note

    out_dir = os.path.join(ROOT, "slides")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "EATC Assignment2 Demo and Slides_Vanhoucke.pptx")
    prs.save(out_path)
    print(f"Saved {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
