"""
Generates the EATC Assignment 2 Word report from scratch using python-docx
(Node/docx-js is not available on this machine, so this is the equivalent
Python approach). Produces a report formatted to the brief's requirements:
Arial 12pt body text, 1.5 line spacing, and every required section.

Run in two passes (see bottom of file):
  1. `python scripts/build_report.py probe`  -> writes a probe .docx, then
     the caller converts it to PDF and locates each heading's page number.
  2. `python scripts/build_report.py final <json-of-page-numbers>` -> writes
     the final report with a correctly paginated, hand-built Table of
     Contents (dot leaders + real page numbers, works in every viewer,
     not just Word).
"""

import json
import os
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = os.path.join(os.path.dirname(__file__), "..")
ASSETS = os.path.join(ROOT, "reports_assets")

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BODY_BLACK = RGBColor(0x00, 0x00, 0x00)
GREY = RGBColor(0x59, 0x59, 0x59)

TOC_ENTRIES = [
    (1, "1. Problem Statement"),
    (2, "1.1 Description of the Cybersecurity Issue"),
    (2, "1.2 Motivation and Relevance"),
    (1, "2. Technical Setup and Dataset Description"),
    (2, "2.1 Development Environment"),
    (2, "2.2 Dataset's Source and Structure"),
    (1, "3. Modelling Process"),
    (2, "3.1 Data Preprocessing"),
    (2, "3.2 Data Modelling"),
    (2, "3.3 Model Evaluation"),
    (1, "4. Application Development"),
    (2, "4.1 Application Architecture"),
    (2, "4.2 Application Development (Coding Snippets)"),
    (2, "4.3 Application Testing"),
    (1, "5. Application Deployment"),
    (2, "5.1 Step-by-Step Deployment Process"),
    (1, "6. Summary and Reflection"),
    (2, "6.1 Issues Faced and How They Were Resolved"),
    (2, "6.2 Key Findings, Challenges, and Future Improvements"),
    (1, "References"),
    (1, "Appendix A: Full Feature Reference Table"),
]


# --------------------------------------------------------------------------
# Style setup
# --------------------------------------------------------------------------

def setup_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(12)
    normal.font.color.rgb = BODY_BLACK
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(8)
    rpr = normal.element.get_or_add_rPr()
    rFonts = rpr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rpr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), "Arial")

    heading_sizes = {"Heading 1": 18, "Heading 2": 15, "Heading 3": 13}
    for name, size in heading_sizes.items():
        style = doc.styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = NAVY
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.space_before = Pt(18)
        style.paragraph_format.space_after = Pt(8)
        style.paragraph_format.keep_with_next = True

    if "Code" not in doc.styles:
        code_style = doc.styles.add_style("Code", 1)  # WD_STYLE_TYPE.PARAGRAPH
        code_style.base_style = doc.styles["Normal"]
        code_style.font.name = "Consolas"
        code_style.font.size = Pt(9.5)
        code_style.font.color.rgb = RGBColor(0x1B, 0x1B, 0x1B)
        code_style.paragraph_format.line_spacing = 1.15
        code_style.paragraph_format.space_after = Pt(0)


def shade_paragraph(paragraph, hex_color="F2F2F2"):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    pPr.append(shd)


def shade_cell(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def add_code_block(doc, code_text, label=None):
    if label:
        p = doc.add_paragraph()
        run = p.add_run(label)
        run.italic = True
        run.font.size = Pt(10)
        run.font.color.rgb = GREY
        p.paragraph_format.space_after = Pt(2)

    lines = code_text.strip("\n").split("\n")
    for i, line in enumerate(lines):
        p = doc.add_paragraph(style="Code")
        p.paragraph_format.left_indent = Inches(0.15)
        shade_paragraph(p)
        run = p.add_run(line if line.strip() else " ")
        if i == 0:
            p.paragraph_format.space_before = Pt(4)
        if i == len(lines) - 1:
            p.paragraph_format.space_after = Pt(10)


def add_image(doc, filename, width_inches=6.0, caption=None):
    path = os.path.join(ASSETS, filename)
    doc.add_picture(path, width=Inches(width_inches))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(caption)
        run.italic = True
        run.font.size = Pt(10)
        run.font.color.rgb = GREY
        p.paragraph_format.space_after = Pt(14)


def add_table(doc, headers, rows, widths=None, header_fill="1F3A5F"):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = ""
        p = hdr_cells[i].paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.name = "Arial"
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(2)
        shade_cell(hdr_cells[i], header_fill)
        if widths:
            hdr_cells[i].width = Inches(widths[i])

    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            run = p.add_run(str(val))
            run.font.size = Pt(10.5)
            run.font.name = "Arial"
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(2)
            if widths:
                cells[i].width = Inches(widths[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    return table


def add_page_break(doc):
    doc.add_page_break()


def h1(doc, text):
    doc.add_heading(text, level=1)


def h2(doc, text):
    doc.add_heading(text, level=2)


def para(doc, text, bold=False, italic=False, align=None, space_after=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if align:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    if level:
        p.paragraph_format.left_indent = Inches(0.25 + 0.25 * level)
    p.add_run(text)
    p.paragraph_format.line_spacing = 1.5
    return p


# --------------------------------------------------------------------------
# Front matter
# --------------------------------------------------------------------------

def build_cover_page(doc):
    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("SCHOOL OF INFOCOMM TECHNOLOGY")
    run.bold = True
    run.font.size = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Diploma in Cybersecurity & Digital Forensics")
    run.font.size = Pt(13)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Emerging AI Trends in Cybersecurity")
    run.bold = True
    run.font.size = Pt(20)
    run.font.color.rgb = NAVY

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Year 3 (2026/27), Semester 5")
    run.font.size = Pt(13)

    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("ASSIGNMENT 2 WRITEUP")
    run.bold = True
    run.font.size = Pt(16)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Phishing URL Detector")
    run.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = RGBColor(0xE6, 0x39, 0x46)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("An AI-Powered Web Application for Real-Time Phishing URL Classification")
    run.italic = True
    run.font.size = Pt(13)

    for _ in range(3):
        doc.add_paragraph()

    for label, value in [
        ("Prepared by:", "Louis Vanhoucke"),
        ("Student ID:", "S10266929F"),
        ("Team:", "Solo (Individual submission)"),
        ("Module:", "EATC Assignment 2 (40%)"),
        ("Submission Date:", "2 August 2026"),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"{label} ")
        run.bold = True
        run.font.size = Pt(12)
        run2 = p.add_run(value)
        run2.font.size = Pt(12)

    add_page_break(doc)


def build_team_page(doc):
    h1(doc, "Team Member and Student ID")
    para(doc, "This project was completed as a solo submission (team of one).")
    add_table(
        doc,
        ["Name", "Student ID", "Role"],
        [["Louis Vanhoucke", "S10266929F", "Team Leader / Sole Contributor"]],
        widths=[2.5, 2, 2.5],
    )
    add_page_break(doc)

    h1(doc, "Team Members' Contributions")
    para(doc, "As this is an individual (solo) submission, all areas of work below were completed entirely by Louis Vanhoucke.")
    add_table(
        doc,
        ["Team Member", "Area of Contribution", "Contribution"],
        [[
            "Louis Vanhoucke",
            "Problem research & dataset sourcing; feature engineering; model "
            "development, training & evaluation; Streamlit application "
            "development; unit testing; deployment preparation; report "
            "writing; presentation slides",
            "100%",
        ]],
        widths=[1.6, 4.4, 1.0],
    )
    add_page_break(doc)


def build_toc(doc, page_numbers):
    h1(doc, "Table of Contents")
    for level, title in TOC_ENTRIES:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.3
        p.paragraph_format.space_after = Pt(4)
        tab_stops = p.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Inches(6.3), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if level == 2:
            p.paragraph_format.left_indent = Inches(0.35)

        run = p.add_run(title)
        run.bold = (level == 1)
        run.font.size = Pt(12 if level == 1 else 11.5)

        page = page_numbers.get(title, "")
        tab_run = p.add_run(f"\t{page}")
        tab_run.font.size = Pt(11.5)
    add_page_break(doc)


# --------------------------------------------------------------------------
# Section 1: Problem Statement
# --------------------------------------------------------------------------

def build_section1(doc):
    h1(doc, "1. Problem Statement")

    h2(doc, "1.1 Description of the Cybersecurity Issue")
    para(doc,
        "Phishing is a social-engineering attack in which a threat actor impersonates "
        "a trusted entity - a bank, an email provider, a colleague, a government "
        "agency - to trick a victim into revealing credentials, financial details, or "
        "other sensitive information, or into installing malware. The overwhelming "
        "majority of phishing attacks are delivered through a malicious hyperlink: "
        "the victim receives a message (email, SMS, social media DM, or a link "
        "shared in a compromised document) containing a URL that leads to a fake "
        "login page, a fraudulent payment portal, or a drive-by-download page "
        "designed to look identical to a legitimate service."
    )
    para(doc,
        "According to the Anti-Phishing Working Group (APWG), 3.8 million phishing "
        "attacks were observed globally across 2025, with the fourth quarter alone "
        "recording 853,244 attacks; Social Media and SaaS/Webmail platforms were "
        "the two most targeted sectors in Q4 2025, each accounting for 20.3% of all "
        "observed attacks (APWG, 2026). This scale means that manual, human review "
        "of every suspicious link is infeasible - detection has to be automated, "
        "fast, and able to generalise to phishing domains that did not exist when "
        "the detection system was built, since newly registered phishing domains "
        "typically have a working lifespan of only hours to a few days before being "
        "taken down or blacklisted."
    )
    para(doc,
        "The URL itself is a particularly attractive detection surface because it is "
        "the one artefact present in every phishing attempt, is available before any "
        "page content is even fetched (so a URL-only classifier can act as a first-line "
        "filter with essentially zero latency), and - as this project demonstrates - "
        "carries a surprising amount of discriminative signal on its own. Attackers "
        "who register throwaway domains, stuff credential-harvesting keywords into "
        "the URL path, use raw IP addresses to dodge domain reputation checks, or "
        "hide the real destination behind a link-shortening service leave detectable "
        "fingerprints in the URL string itself, well before any human ever loads the "
        "page (Sahoo, Liu and Hoi, 2017)."
    )

    h2(doc, "1.2 Motivation and Relevance")
    para(doc,
        "Traditional phishing defences rely heavily on blocklists (e.g. Google Safe "
        "Browsing, PhishTank) that are only as good as their last update - a newly "
        "registered phishing domain is, by definition, absent from any blocklist "
        "until someone has already reported it. A machine-learning model trained on "
        "the structural and lexical properties of URLs does not need to have seen a "
        "specific domain before: it generalises from patterns (IP-literal hosts, "
        "abused free top-level domains, brand-impersonation keywords, excessive "
        "subdomain nesting) that recur across many different, never-before-seen "
        "phishing campaigns. This makes an AI-based approach a meaningful complement "
        "to blocklists rather than a replacement for them."
    )
    para(doc,
        "This project is directly aligned with the module's objective of "
        "demonstrating the ability to develop an AI application for cybersecurity. "
        "It was deliberately scoped so that the entire detection pipeline - feature "
        "extraction, inference, and explanation - runs on the URL string alone, with "
        "no DNS lookup, WHOIS query, page fetch, or third-party threat-intelligence "
        "API call. This is a genuine engineering trade-off, not a shortcut: it means "
        "the deployed application has no external dependencies that can be slow, "
        "rate-limited, or unavailable, and can run fully offline or air-gapped - a "
        "property that matters in real security-operations contexts such as an email "
        "gateway plug-in, a browser extension, or an analyst's link-triage tool where "
        "a human should not have to wait several seconds, or trust an outbound network "
        "call, before getting a verdict on a link. Relevance to a Diploma in "
        "Cybersecurity & Digital Forensics is direct: URL-based phishing triage is a "
        "day-one skill in a Security Operations Centre (SOC) analyst or email "
        "security engineer role, and the model-comparison methodology used here "
        "(classical ML vs. deep learning, evaluated on an identical held-out test "
        "split) mirrors how a real detection-engineering team would justify choosing "
        "one model over another for production."
    )
    add_page_break(doc)


# --------------------------------------------------------------------------
# Section 2: Technical Setup and Dataset Description
# --------------------------------------------------------------------------

def build_section2(doc):
    h1(doc, "2. Technical Setup and Dataset Description")

    h2(doc, "2.1 Development Environment")
    para(doc,
        "The project was developed entirely in Python 3.12 (Anaconda distribution) "
        "on Windows. The codebase is organised into independently runnable stages - "
        "data preparation, training, testing, and the Streamlit application - each "
        "with a single, clearly scoped responsibility (see Section 4.1 for the full "
        "architecture). Table 1 lists the key libraries, their pinned versions, and "
        "what each one is used for."
    )
    add_table(
        doc,
        ["Library", "Version", "Purpose"],
        [
            ["pandas", "2.2.2", "Dataset loading, feature dataframes, CSV I/O"],
            ["numpy", "1.26.4", "Numerical operations"],
            ["scikit-learn", "1.5.1", "Logistic Regression, Random Forest, metrics, scaling"],
            ["xgboost", "3.0.2", "Gradient-boosted tree classifier (production model)"],
            ["tensorflow / keras", "2.21.0", "Deep learning MLP baseline (training only)"],
            ["streamlit", "1.37.1", "Web application framework"],
            ["plotly", "5.24.1", "Interactive probability gauge in the app"],
            ["matplotlib / seaborn", "3.9.2 / 0.13.2", "EDA and evaluation charts (training only)"],
            ["pytest", "7.4.4", "Unit test framework"],
            ["joblib", "1.4.2", "Model/scaler serialisation"],
        ],
        widths=[1.7, 1.1, 3.7],
    )
    para(doc,
        "Installation and configuration followed a standard, reproducible workflow: "
        "a virtual environment was created, dependencies were installed from a "
        "requirements file, and the project was organised so that every script can "
        "be re-run from the repository root:"
    )
    add_code_block(doc, """python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements-dev.txt

python src/data_prep.py    # builds engineered feature dataset + EDA charts
python src/train.py        # trains & evaluates all 4 models, saves best model
pytest tests/ -v            # 30 unit tests
streamlit run app/app.py   # launches the web app locally""", label="Setup commands (also documented in README.md)")
    para(doc,
        "A deliberate split exists between requirements.txt (lean runtime "
        "dependencies needed only by the deployed app) and requirements-dev.txt "
        "(adds TensorFlow, matplotlib, seaborn and pytest for local development). "
        "The reasoning behind this split is discussed in Section 4.1."
    )

    h2(doc, "2.2 Dataset's Source and Structure")
    para(doc,
        "The dataset used is shawhin/phishing-site-classification, distributed on "
        "Hugging Face (Talebi, 2024), itself a curated, pre-split subset of the "
        "well-known Kaggle dataset \"Phishing Site URLs\" (Tiwari, n.d.), which "
        "aggregates URLs verified as phishing from PhishTank alongside legitimate "
        "URLs sourced from general web directories. It was selected over several "
        "alternatives considered during scoping (the UCI PhiUSIIL Phishing URL "
        "dataset and the raw 549,346-row Kaggle corpus) because it ships as "
        "ready-to-use, licensed (ODbL), pre-split parquet files behind a fast CDN, "
        "and - critically for this project's design - it provides the raw URL "
        "string rather than only pre-computed features, which is what makes it "
        "possible to build one feature-extraction function that is shared, "
        "unmodified, between model training and the live web application "
        "(see Section 3.1)."
    )
    add_table(
        doc,
        ["Property", "Value"],
        [
            ["Total records", "3,000 URLs"],
            ["Class balance", "1,500 legitimate (50%) / 1,500 phishing (50%)"],
            ["Raw columns", "text (raw URL string), labels (0 = legitimate, 1 = phishing)"],
            ["Train / Validation / Test split", "2,100 / 450 / 450 (provided by the dataset publisher)"],
            ["License", "Open Database License (ODbL)"],
            ["Source", "huggingface.co/datasets/shawhin/phishing-site-classification"],
        ],
        widths=[2.3, 4.2],
    )
    para(doc,
        "The test split (450 URLs) was never used for training or for model "
        "selection; it was reserved exclusively for the final evaluation reported "
        "in Section 3.3, to give an honest, unbiased estimate of real-world "
        "performance. Figure 1 confirms the class balance is preserved consistently "
        "across all three splits, which means accuracy is a meaningful metric here "
        "(no majority-class inflation) - though precision, recall, F1 and ROC-AUC "
        "are still reported in full for a complete picture."
    )
    add_image(doc, "class_balance.png", width_inches=5.5,
               caption="Figure 1. Class balance is preserved across the train/validation/test splits.")
    add_page_break(doc)


# --------------------------------------------------------------------------
# Section 3: Modelling Process
# --------------------------------------------------------------------------

def build_section3(doc):
    h1(doc, "3. Modelling Process")

    h2(doc, "3.1 Data Preprocessing")
    para(doc,
        "Rather than relying on the dataset publisher's pre-computed features (which "
        "do not exist for this raw-URL dataset) or on features that require live "
        "network calls (WHOIS age, DNS resolution, page content, PageRank - all used "
        "in some published phishing-detection studies), this project implements a "
        "dedicated feature-extraction module, src/features.py, that derives 27 "
        "features purely from the URL string using Python's built-in urllib.parse "
        "and regular expressions. This design choice is what allows the identical "
        "function to run during offline training and inside the live web app with "
        "zero risk of train/inference skew, and with no external dependency that "
        "could fail or add latency at prediction time. The engineered features fall "
        "into four groups, summarised in Table 3 (the complete list of all 27, with "
        "descriptions, is in Appendix A)."
    )
    add_table(
        doc,
        ["Group", "Examples", "Rationale"],
        [
            ["Length & count statistics", "url_length, hostname_length, num_dots_url, num_hyphens, num_digits, digit_ratio",
             "Phishing URLs are often longer/noisier to bury suspicious tokens"],
            ["Structural red flags", "has_ip_host, has_at_symbol, has_https_token_in_path, has_double_slash_redirect, num_subdomains",
             "Encode well-documented URL-obfuscation tricks"],
            ["Known-bad patterns", "uses_url_shortener, suspicious_tld, suspicious_keyword_count",
             "Directly match attacker infrastructure choices and social-engineering bait words"],
            ["Statistical", "hostname_entropy, digit_letter_ratio_hostname, longest_word_length",
             "Randomly generated domains (DGA-style) have measurably higher character entropy"],
        ],
        widths=[1.7, 2.6, 2.2],
    )
    add_code_block(doc, """def extract_url_features(url: str) -> dict:
    \"\"\"Return an ordered dict of engineered features for a single URL string.\"\"\"
    raw = (url or "").strip()
    had_scheme = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+\\-.]*://", raw))
    parsed = urlparse(_ensure_scheme(raw))
    hostname = parsed.hostname or ""
    ...
    features = {
        "url_length": len(raw),
        "has_ip_host": int(bool(IPV4_RE.match(hostname))),
        "uses_url_shortener": int(hostname.lower() in SHORTENING_SERVICES),
        "suspicious_tld": int(tld in SUSPICIOUS_TLDS),
        "suspicious_keyword_count": sum(1 for kw in KEYWORDS if kw in raw.lower()),
        "hostname_entropy": round(_shannon_entropy(hostname), 4),
        ...
    }
    return {name: features[name] for name in FEATURE_NAMES}""", label="Excerpt - src/features.py")
    para(doc,
        "No missing-value imputation was required (the raw URL column has no nulls "
        "and every feature is deterministically computable, defaulting safely to 0 "
        "for an empty string). Because the dataset is already perfectly balanced "
        "(50/50), no class-rebalancing technique (e.g. SMOTE) was needed. Feature "
        "scaling (scikit-learn's StandardScaler, fitted on the training split only "
        "to avoid data leakage) was applied for the two models sensitive to feature "
        "magnitude - Logistic Regression and the Keras MLP - while the two "
        "tree-based models (Random Forest, XGBoost) were trained on raw feature "
        "values, since split-based tree models are scale-invariant."
    )
    para(doc,
        "Exploratory data analysis surfaced several genuinely useful, human-verifiable "
        "signals before any model was trained. Figure 2 shows phishing URLs skew "
        "noticeably longer than legitimate ones; Figure 3 shows phishing URLs "
        "contain far more credential-harvesting keywords; and Figure 4 confirms that "
        "IP-literal hosts and high-risk free TLDs are almost exclusively a phishing "
        "pattern in this dataset, while - counter-intuitively - the presence of a "
        "scheme (is_https) turned out to be a weak signal, because a large share of "
        "URLs in this dataset (both classes) simply omit the http(s):// prefix "
        "altogether. This is flagged again as a limitation in Section 6.1."
    )
    add_image(doc, "url_length_distribution.png", width_inches=5.3,
               caption="Figure 2. Phishing URLs are, on average, longer than legitimate URLs.")
    add_image(doc, "suspicious_keywords_by_class.png", width_inches=5.0,
               caption="Figure 3. Credential-harvesting keyword count is markedly higher for phishing URLs.")
    add_image(doc, "indicator_prevalence.png", width_inches=5.5,
               caption="Figure 4. IP-literal hosting and high-risk TLDs are almost exclusively phishing patterns; "
                        "scheme-related features (is_https) show weak separation in this dataset.")
    add_image(doc, "feature_correlation.png", width_inches=6.0,
               caption="Figure 5. Correlation matrix across all 27 engineered features - most features carry "
                        "largely independent signal, with expected clusters around length-related counts.")

    h2(doc, "3.2 Data Modelling")
    para(doc,
        "Four models were trained on identical data splits so that their results are "
        "directly comparable. Two are classical machine-learning baselines, one is a "
        "boosted-tree ensemble representing the current state of the art for "
        "structured/tabular data, and one is a deep-learning artificial neural "
        "network, included specifically because the assignment brief permits and "
        "encourages comparing classical ML against deep learning techniques."
    )
    bullet(doc, "Logistic Regression - a linear, highly interpretable baseline. max_iter=1000, trained on scaled features.")
    bullet(doc, "Random Forest - a bagged ensemble of 300 decision trees (max_depth=12, min_samples_leaf=2), chosen as a "
                 "robust, low-variance baseline resistant to overfitting on a modestly sized dataset.")
    bullet(doc, "XGBoost - a gradient-boosted tree ensemble (Chen and Guestrin, 2016), 300 estimators, max_depth=5, "
                 "learning_rate=0.08, subsample=0.9, colsample_bytree=0.9. Selected as a third candidate because "
                 "boosted trees are the de facto standard for tabular classification competitions and, unlike bagging, "
                 "each new tree explicitly corrects the previous ensemble's errors.")
    bullet(doc, "Keras MLP (deep learning) - a feed-forward artificial neural network: Dense(32, relu) -> Dropout(0.3) "
                 "-> Dense(16, relu) -> Dropout(0.2) -> Dense(1, sigmoid), trained with the Adam optimiser and binary "
                 "cross-entropy loss, with early stopping (patience=10, monitoring validation loss, restoring best "
                 "weights) to prevent overfitting given the relatively small training set.")
    add_code_block(doc, """model = keras.Sequential([
    layers.Input(shape=(input_dim,)),
    layers.Dense(32, activation="relu"),
    layers.Dropout(0.3),
    layers.Dense(16, activation="relu"),
    layers.Dropout(0.2),
    layers.Dense(1, activation="sigmoid"),
])
model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])
early_stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=10, restore_best_weights=True)
history = model.fit(X_train, y_train, validation_data=(X_val, y_val),
                     epochs=100, batch_size=32, callbacks=[early_stop], verbose=0)""",
               label="Excerpt - src/train.py (Keras MLP architecture)")
    add_image(doc, "mlp_training_history.png", width_inches=6.0,
               caption="Figure 6. Keras MLP training curves - early stopping triggered before overfitting set in, "
                        "with training and validation loss/accuracy tracking closely together.")
    para(doc,
        "The validation split (450 URLs) was used exclusively for the MLP's early "
        "stopping criterion; it played no role in training the three classical "
        "models beyond being available (unused) for consistency, and none of the "
        "four models were tuned against the test split at any point."
    )

    h2(doc, "3.3 Model Evaluation")
    para(doc,
        "All four trained models were scored on the same 450-URL held-out test set, "
        "using five complementary metrics: accuracy (overall correctness), precision "
        "(of URLs flagged as phishing, how many truly are - controls false-alarm "
        "rate), recall (of all actual phishing URLs, how many were caught - controls "
        "missed-detection rate), F1 score (harmonic mean of precision and recall, "
        "used as the primary model-selection criterion because both false positives "
        "and false negatives carry real cost in this application), and ROC-AUC "
        "(threshold-independent ranking quality)."
    )
    add_table(
        doc,
        ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"],
        [
            ["Logistic Regression", "73.1%", "79.0%", "64.2%", "70.8%", "81.6%"],
            ["Random Forest", "84.4%", "88.8%", "79.5%", "83.9%", "92.7%"],
            ["XGBoost (production)", "87.1%", "89.4%", "84.7%", "87.0%", "93.6%"],
            ["Keras MLP (deep learning)", "83.3%", "83.8%", "83.4%", "83.6%", "91.8%"],
        ],
        widths=[2.1, 1.0, 1.1, 1.0, 0.9, 1.1],
    )
    add_image(doc, "model_comparison.png", width_inches=5.8,
               caption="Figure 7. All five metrics, compared across all four models, on the identical held-out test set.")
    add_image(doc, "roc_curves.png", width_inches=4.6,
               caption="Figure 8. ROC curves - XGBoost dominates across nearly the entire false-positive-rate range.")
    add_image(doc, "confusion_matrices.png", width_inches=6.3,
               caption="Figure 9. Confusion matrices (test set, n=450: 221 legitimate, 229 phishing).")
    para(doc,
        "XGBoost was selected as the production model, achieving the best F1 (87.0%) "
        "and ROC-AUC (93.6%) of the four candidates. Its confusion matrix shows 198 "
        "of 221 legitimate URLs correctly passed through (23 false positives) and "
        "194 of 229 phishing URLs correctly caught (35 false negatives). In a "
        "real deployment this recall/precision balance is tunable: the default "
        "decision threshold of 0.5 can be lowered to catch more phishing at the cost "
        "of more false alarms, which may be the right trade-off for a "
        "high-security-posture organisation, or raised for a consumer product where "
        "false positives (blocking a legitimate site) create more user friction than "
        "an occasional missed phishing link."
    )
    para(doc,
        "Notably, the deep-learning MLP did not outperform gradient-boosted trees "
        "(83.6% F1 vs. XGBoost's 87.0%). This is a genuine, expected finding rather "
        "than a tuning failure: with only 2,100 training rows and 27 tabular "
        "features, there is not enough data for a neural network's extra "
        "representational capacity to pay off, which is consistent with the broader "
        "machine-learning literature showing gradient-boosted trees generally "
        "outperform deep learning on small-to-medium structured/tabular datasets. "
        "This comparison - not just the final number - is itself one of the "
        "project's findings; see Section 6.2."
    )
    add_image(doc, "feature_importance_xgb.png", width_inches=5.5,
               caption="Figure 10. XGBoost feature importances - suspicious_keyword_count and has_ip_host "
                        "dominate the model's decisions.")
    para(doc,
        "Feature importance analysis of the production XGBoost model (Figure 10) "
        "shows suspicious_keyword_count (23.4% of total importance) and has_ip_host "
        "(14.3%) are by far the two most influential features, followed by "
        "suspicious_tld (5.9%), num_underscores (4.1%) and num_hyphens (3.7%). This "
        "is a reassuring result from an explainability standpoint: the model's "
        "highest-weighted features correspond directly to well-documented, "
        "human-understandable phishing tactics, rather than to opaque statistical "
        "artefacts - which is also what motivated building the plain-English "
        "\"why this verdict\" panel in the application (Section 4.2)."
    )
    add_page_break(doc)


# --------------------------------------------------------------------------
# Section 4: Application Development
# --------------------------------------------------------------------------

def build_section4(doc):
    h1(doc, "4. Application Development")

    h2(doc, "4.1 Application Architecture")
    para(doc,
        "The application is deliberately split into small, single-responsibility "
        "modules rather than one monolithic Streamlit script, so that the model "
        "logic can be unit tested independently of the UI framework (Section 4.3), "
        "and so the exact same feature-extraction and prediction code path is used "
        "both offline (training/evaluation) and online (the live app) - eliminating "
        "any risk of the two silently drifting apart. Figure 11 shows the request "
        "flow for a single URL scan."
    )
    add_image(doc, "architecture_diagram.png", width_inches=6.3,
               caption="Figure 11. End-to-end request flow, from user input to rendered verdict.")
    add_table(
        doc,
        ["Module", "Responsibility"],
        [
            ["src/features.py", "Pure-function URL -> 27 engineered features (no I/O, fully unit-testable)"],
            ["src/predict.py", "Loads the trained model/scaler once, scores a URL, returns label + probability"],
            ["src/explain.py", "Turns feature values into plain-English risk-factor explanations"],
            ["src/data_prep.py", "One-off script: builds the processed dataset and EDA charts"],
            ["src/train.py", "One-off script: trains, evaluates and selects the production model"],
            ["app/app.py", "Streamlit UI: four tabs (Scan, Batch Scan, Model Performance, About)"],
        ],
        widths=[2.0, 4.7],
    )
    para(doc,
        "A second architectural decision worth documenting is the split between "
        "requirements.txt and requirements-dev.txt. TensorFlow, matplotlib and "
        "seaborn are needed only to train models and generate charts offline; the "
        "deployed Streamlit app only ever loads an already-trained scikit-learn/"
        "XGBoost model and displays pre-generated PNG charts, so shipping "
        "TensorFlow to production would roughly double the Streamlit Cloud build "
        "time and memory footprint for zero runtime benefit. This is also why the "
        "app defaults to the XGBoost model rather than the Keras MLP - it is both "
        "the stronger performer (Section 3.3) and the lighter dependency."
    )

    h2(doc, "4.2 Application Development (Coding Snippets)")
    para(doc,
        "The application has four tabs, described below with the reasoning behind "
        "each design choice, followed by representative code excerpts."
    )
    bullet(doc, "Scan a URL - the primary workflow. A user pastes a URL (or clicks one of four pre-loaded example "
                 "buttons, included specifically so a live 20-minute demo never depends on finding a working, "
                 "still-live phishing URL on the internet in real time) and receives a verdict, a Plotly probability "
                 "gauge, and a \"why this verdict\" panel.")
    bullet(doc, "Batch Scan - uploads a CSV of URLs and returns a scored, downloadable CSV; built for an analyst "
                 "triage workflow where dozens of links need to be screened at once (e.g. extracted from an email or "
                 "browser history export).")
    bullet(doc, "Model Performance - surfaces the full model-comparison table and every evaluation chart from "
                 "Section 3.3 directly inside the app, so the model's behaviour is transparent rather than a black box.")
    bullet(doc, "About - documents the problem, dataset, methodology and limitations for anyone opening the app "
                 "without having read the report.")
    add_code_block(doc, '''def predict_url(url: str, model, scaler, model_info: dict) -> dict:
    # Score a single URL and return the label, probability, and features.
    if not url or not url.strip():
        raise ValueError("URL must not be empty")

    features = extract_url_features(url)
    feature_df = pd.DataFrame([features], columns=FEATURE_NAMES)
    X = scaler.transform(feature_df) if model_info.get("uses_scaled_features") else feature_df

    proba_phishing = float(model.predict_proba(X)[0, 1])
    label = "Phishing" if proba_phishing >= 0.5 else "Legitimate"
    return {"url": url.strip(), "label": label,
            "phishing_probability": proba_phishing,
            "legitimate_probability": 1.0 - proba_phishing,
            "features": features}''', label="src/predict.py - shared inference logic (used by both app.py and the test suite)")
    add_code_block(doc, """fig = go.Figure(go.Indicator(
    mode="gauge+number", value=proba * 100, number={"suffix": "%"},
    title={"text": "Phishing Probability"},
    gauge={"axis": {"range": [0, 100]},
           "bar": {"color": "#E63946" if proba >= 0.5 else "#2E86AB"},
           "steps": [{"range": [0, 40], "color": "#d4edda"},
                     {"range": [40, 60], "color": "#fff3cd"},
                     {"range": [60, 100], "color": "#f8d7da"}],
           "threshold": {"line": {"color": "black", "width": 3}, "thickness": 0.8, "value": 50}}))""",
               label="app/app.py - Plotly risk gauge (render_verdict)")
    para(doc,
        "Two further implementation details are worth calling out. First, the "
        "trained model, scaler and metadata are loaded once via Streamlit's "
        "@st.cache_resource decorator rather than on every interaction, so repeated "
        "scans within a session are effectively instant. Second, empty/whitespace "
        "input raises a ValueError inside predict_url() (rather than the UI layer "
        "silently guessing), which the Streamlit layer catches and turns into a "
        "clean st.warning() - keeping validation logic testable and out of the UI code."
    )

    h2(doc, "4.3 Application Testing")
    para(doc,
        "The project has a 30-test pytest suite, split across three files, run "
        "independently of Streamlit so the core logic can be verified in "
        "milliseconds without launching a browser."
    )
    add_table(
        doc,
        ["Test file", "Tests", "Coverage"],
        [
            ["tests/test_features.py", "18", "Feature-extraction edge cases: empty/whitespace input, IP hosts, "
             "shorteners, suspicious TLDs, missing scheme, subdomain counting, entropy bounds, output shape"],
            ["tests/test_explain.py", "6", "Risk-factor explanations trigger on the intended patterns and stay "
             "silent on clean URLs"],
            ["tests/test_model.py", "6", "Trained artefacts load correctly; predictions are well-formed "
             "probabilities; empty input raises cleanly; a regression guard fails the build if a future retrain "
             "drops test accuracy below 75%"],
        ],
        widths=[2.3, 0.8, 3.6],
    )
    add_code_block(doc, '''def test_detects_ip_host():
    result = extract_url_features("http://192.168.1.1/login")
    assert result["has_ip_host"] == 1

def test_predict_raises_on_empty_url(artifacts):
    model, scaler, model_info = artifacts
    with pytest.raises(ValueError):
        predict_url("", model, scaler, model_info)

def test_model_achieves_reasonable_accuracy_on_held_out_test_split(artifacts):
    # Regression guard: fail loudly if a future retrain tanks test accuracy.
    ...
    assert accuracy > 0.75, f"Test accuracy dropped to {accuracy:.3f}"''',
               label="Representative tests from tests/test_features.py and tests/test_model.py")
    add_code_block(doc, """============================= test session starts =============================
platform win32 -- Python 3.12.7, pytest-7.4.4
collected 30 items

tests/test_explain.py ......                                           [ 20%]
tests/test_features.py ..................                              [ 80%]
tests/test_model.py ......                                             [100%]

============================== 30 passed in 2.38s ==============================""",
               label="Actual test run output")
    para(doc,
        "Beyond unit tests, the application was manually verified end-to-end in a "
        "browser: the golden path (scanning both an obviously suspicious example URL "
        "and a known-legitimate URL) produced correct verdicts with sensible "
        "explanations; the empty-input edge case produced a clean warning instead of "
        "a crash; and the Model Performance and About tabs rendered correctly with "
        "no console errors."
    )
    add_page_break(doc)


# --------------------------------------------------------------------------
# Section 5: Application Deployment
# --------------------------------------------------------------------------

def build_section5(doc):
    h1(doc, "5. Application Deployment")

    h2(doc, "5.1 Step-by-Step Deployment Process")
    para(doc,
        "The application is deployed to Streamlit Community Cloud, the hosting "
        "platform suggested in the assignment brief. The process below is the exact "
        "sequence of steps required to take this repository from local code to a "
        "public URL; the repository is already fully prepared for it (lean "
        "requirements.txt at the root, trained model artefacts committed rather "
        "than retrained on every server start, and app/app.py as a clean entry "
        "point)."
    )

    bullet(doc, "Step 1 - Push the repository to GitHub. Create a new GitHub repository, then, from the project root:")
    add_code_block(doc, """git init
git add .
git commit -m "Initial commit: phishing URL detector"
git branch -M main
git remote add origin https://github.com/<your-username>/eatc-phishing-url-detector.git
git push -u origin main""")

    bullet(doc, "Step 2 - Verify the required generated files are committed (not just present locally). The app "
                 "reads pre-trained artefacts at runtime rather than retraining on every server start, so these "
                 "must be tracked in git even though they are build outputs:")
    bullet(doc, "models/best_model.joblib, models/scaler.joblib, models/model_info.json, models/model_comparison.csv", level=1)
    bullet(doc, "reports_assets/*.png (the EDA and evaluation charts shown in the Model Performance tab)", level=1)

    bullet(doc, "Step 3 - Sign in to Streamlit Community Cloud at share.streamlit.io using the GitHub account that "
                 "owns the repository, and authorise the Streamlit GitHub App with access to the repository.")
    bullet(doc, "Step 4 - Click \"New app\", then select the repository and branch (main), and set the Main file "
                 "path to app/app.py.")
    bullet(doc, "Step 5 - Click \"Deploy\". Streamlit Cloud provisions a container, installs everything listed in "
                 "the root requirements.txt (only the lean runtime dependencies - TensorFlow is intentionally "
                 "excluded, see Section 4.1), and runs streamlit run app/app.py. The first build typically takes "
                 "2-5 minutes.")
    bullet(doc, "Step 6 - Once live, the app is reachable at a public URL of the form "
                 "https://<app-name>.streamlit.app. The golden-path and edge-case checks from Section 4.3 should "
                 "be repeated against the live URL to confirm the hosted environment behaves identically to local.")
    bullet(doc, "Step 7 - Ongoing updates: because the app is connected directly to the GitHub repository, every "
                 "subsequent push to the main branch automatically triggers a redeploy, which is what allows "
                 "refinements to the code after the presentation (as permitted by the assignment brief) right up "
                 "until the submission deadline, without any manual redeployment step.")

    para(doc,
        "No secrets or API keys are required for this application, since it makes "
        "no outbound network calls at inference time (Section 1.2); if a future "
        "extension added a live reputation lookup, Streamlit's built-in "
        "st.secrets / secrets.toml mechanism would be the appropriate place to "
        "store the credential rather than hard-coding it."
    )
    add_page_break(doc)


# --------------------------------------------------------------------------
# Section 6: Summary and Reflection
# --------------------------------------------------------------------------

def build_section6(doc):
    h1(doc, "6. Summary and Reflection")

    h2(doc, "6.1 Issues Faced and How They Were Resolved")
    bullet(doc, "Slow dataset source: the initial choice of dataset, the UCI PhiUSIIL Phishing URL Dataset, was "
                 "reachable but extremely slow to download from archive.ics.uci.edu (under 500KB transferred in "
                 "roughly 5 minutes before the connection stalled). Rather than losing further time retrying an "
                 "unreliable host, the dataset was switched to a Hugging Face-hosted, equally well-licensed subset "
                 "of the Kaggle \"Phishing Site URLs\" corpus, served from a fast CDN - resolving the issue "
                 "completely and, as a side benefit, providing a dataset already pre-split into train/validation/"
                 "test.")
    bullet(doc, "Silent redirect instead of data: the first attempt to download the Hugging Face parquet files "
                 "returned tiny ~1KB files instead of the expected data. Inspecting the file contents revealed the "
                 "download had captured an HTTP redirect notice rather than following it. Adding the -L (follow "
                 "redirects) flag to the download command resolved this immediately.")
    bullet(doc, "Streamlit API version mismatch: the app initially crashed with "
                 "TypeError: ImageMixin.image() got an unexpected keyword argument 'use_container_width' when "
                 "rendering the Model Performance tab. The installed Streamlit version (1.37.1) predates that "
                 "parameter's introduction for st.image(); it was replaced with the version-compatible "
                 "use_column_width=True, and the app was re-verified in the browser afterwards.")
    bullet(doc, "Weak scheme-based signal: exploratory data analysis revealed that a large share of URLs in the "
                 "source dataset omit the http(s):// prefix entirely, which weakened the is_https and "
                 "starts_with_www features more than initially expected. This was not \"fixed\" by discarding the "
                 "features (they still carry some signal and cost nothing to compute), but was documented as a "
                 "known dataset limitation in Section 3.1 rather than silently ignored.")
    bullet(doc, "Choosing what to ship to production: with four trained models, a decision was needed on which one "
                 "the deployed app actually uses. This was resolved by a concrete engineering rule: pick the best "
                 "test-set F1 among the classical (non-deep-learning) models specifically, so the deployed app's "
                 "dependency footprint stays light for fast Streamlit Cloud builds - which also happened to be the "
                 "best model overall (XGBoost). The Keras model remains trained, evaluated, and fully documented in "
                 "Section 3 for comparison purposes, but is not loaded by the live app.")

    h2(doc, "6.2 Key Findings, Challenges, and Future Improvements")
    para(doc, "Key findings:")
    bullet(doc, "Gradient-boosted trees (XGBoost) outperformed a small deep-learning MLP on this dataset (87.0% vs. "
                 "83.6% F1), reinforcing the general rule that deep learning needs substantially more data than "
                 "~2,000 training rows before its extra capacity becomes an advantage over boosted trees on "
                 "structured/tabular problems.")
    bullet(doc, "A small number of features drive most of the production model's decisions: "
                 "suspicious_keyword_count and has_ip_host alone account for roughly 38% of total feature "
                 "importance in the XGBoost model, and both correspond to well-documented, human-understandable "
                 "phishing tactics rather than opaque statistical artefacts.")
    bullet(doc, "A purely lexical, network-call-free feature set is sufficient to reach 87% accuracy and 93.6% "
                 "ROC-AUC on this benchmark, validating the project's core design bet that a fast, dependency-free "
                 "URL classifier is a viable first-line triage tool.")

    para(doc, "Challenges:")
    bullet(doc, "Dataset scale (3,000 URLs) limits how confidently the model generalises to phishing kits and "
                 "domain-naming conventions not represented in this particular sample.")
    bullet(doc, "A purely URL-based classifier fundamentally cannot detect a phishing page hosted on a "
                 "compromised-but-legitimate-looking domain, since the URL itself gives no indication that the "
                 "underlying site has been compromised.")
    bullet(doc, "The 20-minute presentation and demo time limit required careful curation of what to show live "
                 "(hence the one-click example URLs described in Section 4.2) rather than relying on finding a "
                 "still-active real phishing URL during the demo itself.")

    para(doc, "Future improvements:")
    bullet(doc, "Retrain on the full 549,346-row parent Kaggle corpus, or on a continuously updated feed such as "
                 "PhishTank or OpenPhish, to improve generalisation and combat concept drift as phishing tactics "
                 "evolve.")
    bullet(doc, "Replace the hand-written heuristic explanations in Section 4.2 with SHAP-based per-prediction "
                 "explanations, giving an exact, mathematically grounded breakdown of each feature's contribution "
                 "to a specific verdict rather than a fixed set of rule-based messages.")
    bullet(doc, "Add a fifth candidate model - a character-level or small transformer-based text encoder - to test "
                 "whether learned sub-word representations can beat hand-engineered lexical features on a larger "
                 "dataset.")
    bullet(doc, "Package the model as a lightweight browser extension or email-gateway plug-in, moving beyond the "
                 "current standalone web-app demonstration towards the kind of embedded, real-time triage tool "
                 "described as the motivation in Section 1.2.")
    add_page_break(doc)


# --------------------------------------------------------------------------
# References
# --------------------------------------------------------------------------

def build_references(doc):
    h1(doc, "References")
    refs = [
        "Abadi, M. et al., 2016. TensorFlow: A System for Large-Scale Machine Learning. In: 12th USENIX Symposium "
        "on Operating Systems Design and Implementation (OSDI 16), pp.265-283.",
        "APWG (Anti-Phishing Working Group), 2026. Phishing Activity Trends Report, 4th Quarter 2025. [online] "
        "Available at: https://docs.apwg.org/reports/apwg_trends_report_q4_2025.pdf [Accessed 7 Aug. 2026].",
        "Chen, T. and Guestrin, C., 2016. XGBoost: A Scalable Tree Boosting System. In: Proceedings of the 22nd "
        "ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, pp.785-794.",
        "Pedregosa, F. et al., 2011. Scikit-learn: Machine Learning in Python. Journal of Machine Learning "
        "Research, 12, pp.2825-2830.",
        "Sahoo, D., Liu, C. and Hoi, S.C.H., 2017. Malicious URL Detection using Machine Learning: A Survey. "
        "arXiv:1701.07179.",
        "Streamlit Inc., 2026. Streamlit Documentation. [online] Available at: https://docs.streamlit.io "
        "[Accessed 7 Aug. 2026].",
        "Talebi, S., 2024. phishing-site-classification. [Hugging Face dataset] Available at: "
        "https://huggingface.co/datasets/shawhin/phishing-site-classification [Accessed 7 Aug. 2026].",
        "Tiwari, T., n.d. Phishing Site URLs. [Kaggle dataset] Available at: "
        "https://www.kaggle.com/datasets/taruntiwarihp/phishing-site-urls [Accessed 7 Aug. 2026].",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.space_after = Pt(8)
        run = p.add_run(r)
        run.font.size = Pt(11.5)
    add_page_break(doc)


# --------------------------------------------------------------------------
# Appendix A
# --------------------------------------------------------------------------

FEATURE_DESCRIPTIONS = [
    ("url_length", "Total character length of the raw URL string"),
    ("hostname_length", "Character length of the hostname component"),
    ("path_length", "Character length of the URL path component"),
    ("num_dots_url", "Count of '.' characters in the full URL"),
    ("num_dots_hostname", "Count of '.' characters in the hostname only"),
    ("num_hyphens", "Count of '-' characters in the full URL"),
    ("num_underscores", "Count of '_' characters in the full URL"),
    ("num_slashes", "Count of '/' characters in the full URL"),
    ("num_digits", "Count of digit characters in the full URL"),
    ("digit_ratio", "Proportion of the URL that is digit characters"),
    ("num_special_chars", "Count of characters from a defined special-character set (@,%,=,&, etc.)"),
    ("has_at_symbol", "1 if the URL contains '@' (classic host-spoofing trick), else 0"),
    ("has_ip_host", "1 if the hostname is a raw IPv4 address, else 0"),
    ("num_subdomains", "Number of subdomain labels before the registrable domain"),
    ("is_https", "1 if the URL explicitly uses the https:// scheme, else 0"),
    ("has_https_token_in_path", "1 if the literal text 'https' appears outside the real scheme, else 0"),
    ("uses_url_shortener", "1 if the hostname matches a known URL-shortening service, else 0"),
    ("suspicious_tld", "1 if the top-level domain is in a curated high-risk/free TLD list, else 0"),
    ("suspicious_keyword_count", "Count of credential-harvesting keywords found (login, verify, secure, etc.)"),
    ("num_query_params", "Number of query-string parameters"),
    ("has_port", "1 if the URL explicitly specifies a non-default port, else 0"),
    ("hostname_entropy", "Shannon entropy of the hostname string (flags randomly generated domains)"),
    ("longest_word_length", "Length of the longest alphanumeric token in the URL"),
    ("starts_with_www", "1 if the hostname starts with 'www.', else 0"),
    ("path_depth", "Number of non-empty path segments"),
    ("has_double_slash_redirect", "1 if '//' appears after the scheme (possible redirect trick), else 0"),
    ("digit_letter_ratio_hostname", "Ratio of digit characters to letter characters within the hostname"),
]


def build_appendix(doc):
    h1(doc, "Appendix A: Full Feature Reference Table")
    para(doc, "The complete set of 27 engineered features computed by src/features.py for every URL, in the "
               "fixed order used throughout training and inference.")
    add_table(
        doc,
        ["#", "Feature name", "Description"],
        [[i + 1, name, desc] for i, (name, desc) in enumerate(FEATURE_DESCRIPTIONS)],
        widths=[0.4, 2.0, 4.3],
    )


# --------------------------------------------------------------------------
# Document assembly & page setup
# --------------------------------------------------------------------------

def add_page_numbers(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    for margin in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(section, margin, Inches(1))

    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)


def build_document(page_numbers):
    doc = Document()
    setup_styles(doc)
    add_page_numbers(doc)

    build_cover_page(doc)
    build_team_page(doc)
    build_toc(doc, page_numbers)
    build_section1(doc)
    build_section2(doc)
    build_section3(doc)
    build_section4(doc)
    build_section5(doc)
    build_section6(doc)
    build_references(doc)
    build_appendix(doc)

    return doc


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "probe"

    if mode == "probe":
        doc = build_document(page_numbers={})
        out_path = os.path.join(ROOT, "scripts", "_probe_report.docx")
        doc.save(out_path)
        print(f"Probe report saved to {out_path}")

    elif mode == "final":
        if len(sys.argv) > 2:
            arg = sys.argv[2]
            raw = open(arg[1:]).read() if arg.startswith("@") else arg
            page_numbers = json.loads(raw)
        else:
            page_numbers = {}
        doc = build_document(page_numbers=page_numbers)
        out_dir = os.path.join(ROOT, "report")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "EATC Assignment2 Report_Vanhoucke.docx")
        doc.save(out_path)
        print(f"Final report saved to {out_path}")

    else:
        print("Usage: python build_report.py [probe|final '<json-page-numbers>']")
        sys.exit(1)


if __name__ == "__main__":
    main()
