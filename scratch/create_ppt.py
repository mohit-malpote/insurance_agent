from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import copy

# ── Color Palette ──────────────────────────────────────────────────────────────
DARK_BG      = RGBColor(0x0D, 0x1B, 0x2A)   # Deep navy
ACCENT_BLUE  = RGBColor(0x00, 0xB4, 0xD8)   # Electric cyan
ACCENT_PURP  = RGBColor(0x8B, 0x5C, 0xF6)   # Violet
GOLD         = RGBColor(0xF5, 0xA6, 0x23)   # Amber/gold
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY   = RGBColor(0xC8, 0xD6, 0xE5)
GREEN        = RGBColor(0x22, 0xC5, 0x5E)
RED_SOFT     = RGBColor(0xF8, 0x71, 0x71)

# Slide dimensions – widescreen 16:9
SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width  = SLIDE_W
prs.slide_height = SLIDE_H

BLANK_LAYOUT = prs.slide_layouts[6]   # completely blank

# ── Helper utilities ───────────────────────────────────────────────────────────

def add_rect(slide, l, t, w, h, fill_color=None, fill_alpha=None, line_color=None, line_w=0):
    shape = slide.shapes.add_shape(1, Inches(l), Inches(t), Inches(w), Inches(h))
    shape.line.width = Pt(line_w)
    if fill_color:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    if line_color:
        shape.line.color.rgb = line_color
    else:
        shape.line.fill.background()
    return shape


def add_textbox(slide, text, l, t, w, h,
                font_size=18, bold=False, color=WHITE,
                align=PP_ALIGN.LEFT, italic=False, wrap=True):
    txBox = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    txBox.word_wrap = wrap
    tf = txBox.text_frame
    tf.word_wrap = wrap
    p  = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(font_size)
    run.font.bold  = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name  = "Calibri"
    return txBox


def add_multiline_textbox(slide, lines, l, t, w, h,
                          font_size=14, bold_first=False, color=WHITE,
                          align=PP_ALIGN.LEFT, line_spacing=1.2):
    """lines: list of (text, bold, color_override) tuples."""
    txBox = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    txBox.word_wrap = True
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, entry in enumerate(lines):
        if isinstance(entry, str):
            text, bold, col = entry, False, color
        else:
            text = entry[0]
            bold = entry[1] if len(entry) > 1 else False
            col  = entry[2] if len(entry) > 2 else color
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(4)
        run = p.add_run()
        run.text = text
        run.font.size  = Pt(font_size)
        run.font.bold  = bold
        run.font.color.rgb = col
        run.font.name  = "Calibri"
    return txBox


def dark_bg(slide):
    """Fill slide background with dark navy."""
    add_rect(slide, 0, 0, 13.33, 7.5, fill_color=DARK_BG)


def accent_line(slide, y=1.0, color=ACCENT_BLUE):
    """Thin horizontal separator line."""
    add_rect(slide, 0.4, y, 12.53, 0.03, fill_color=color)


def slide_number(slide, num):
    add_textbox(slide, str(num), 12.8, 7.1, 0.4, 0.3,
                font_size=10, color=LIGHT_GRAY, align=PP_ALIGN.RIGHT)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 – Title / Cover
# ═══════════════════════════════════════════════════════════════════════════════
def slide_title(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)

    # Left accent bar
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_BLUE)

    # Gradient decorative block top-right
    add_rect(slide, 9.5, 0, 3.83, 3.0, fill_color=RGBColor(0x1A, 0x2E, 0x44))
    add_rect(slide, 10.5, 0.2, 2.5, 2.5, fill_color=ACCENT_PURP)
    add_rect(slide, 11.3, 0.6, 1.6, 1.6, fill_color=ACCENT_BLUE)

    # Shield icon text
    add_textbox(slide, "🛡️", 10.8, 0.7, 1.5, 1.5, font_size=60,
                align=PP_ALIGN.CENTER, color=WHITE)

    # Main title
    add_textbox(slide, "Enterprise Insurance Copilot",
                0.5, 1.8, 9.0, 1.0,
                font_size=44, bold=True, color=WHITE)

    # Subtitle
    add_textbox(slide, "RAG System & AI Recommendation Engine",
                0.5, 2.75, 9.5, 0.6,
                font_size=24, color=ACCENT_BLUE)

    # Description
    add_textbox(slide,
                "An enterprise-grade Retrieval-Augmented Generation (RAG) copilot\n"
                "for health & general insurance — policy Q&A, comparison & personalized recommendations.",
                0.5, 3.45, 10.0, 1.2,
                font_size=16, color=LIGHT_GRAY)

    # Bottom bar with tech tags
    add_rect(slide, 0, 6.5, 13.33, 1.0, fill_color=RGBColor(0x08, 0x10, 0x1A))
    tags = ["Gemini 1.5 Flash", "pgvector", "Redis", "LangSmith", "Streamlit", "Docker", "BGE Reranker"]
    for i, tag in enumerate(tags):
        x = 0.35 + i * 1.85
        add_rect(slide, x, 6.65, 1.6, 0.5,
                 fill_color=RGBColor(0x1A, 0x2E, 0x44), line_color=ACCENT_BLUE, line_w=1)
        add_textbox(slide, tag, x + 0.05, 6.7, 1.5, 0.4,
                    font_size=11, color=ACCENT_BLUE, align=PP_ALIGN.CENTER)

    slide_number(slide, 1)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 – Problem Statement
# ═══════════════════════════════════════════════════════════════════════════════
def slide_problem(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=GOLD)

    add_textbox(slide, "🚨  Problem Statement", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=GOLD)
    accent_line(slide, y=1.05, color=GOLD)

    problems = [
        ("❌  Information Overload",
         "Insurance policies span hundreds of pages of dense legal jargon — buyers struggle to extract key clauses."),
        ("❌  Zero Personalization",
         "Existing portals show the same policies to everyone; demographic factors (age, budget, ailments) are ignored."),
        ("❌  No Side-by-Side Intelligence",
         "Manual comparison across 10+ policies is time-consuming and error-prone for both advisors & end-users."),
        ("❌  High Hallucination Risk in Generic AI",
         "Off-the-shelf LLMs fabricate policy details — a critical risk in financial/insurance contexts."),
        ("❌  Poor Observability",
         "RAG pipelines lack evaluation harnesses, making it impossible to measure accuracy or improve grounding."),
    ]

    for i, (title, desc) in enumerate(problems):
        y = 1.2 + i * 1.07
        add_rect(slide, 0.4, y, 12.4, 0.95,
                 fill_color=RGBColor(0x1A, 0x0D, 0x0D), line_color=RED_SOFT, line_w=1)
        add_textbox(slide, title, 0.55, y + 0.05, 12.0, 0.35,
                    font_size=15, bold=True, color=RED_SOFT)
        add_textbox(slide, desc, 0.55, y + 0.38, 11.8, 0.5,
                    font_size=13, color=LIGHT_GRAY)

    slide_number(slide, 2)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 – Solution Overview
# ═══════════════════════════════════════════════════════════════════════════════
def slide_solution(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=GREEN)

    add_textbox(slide, "✅  Our Solution", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=GREEN)
    accent_line(slide, y=1.05, color=GREEN)

    add_textbox(slide,
                "A 3-tab Streamlit AI copilot that combines Retrieval-Augmented Generation (RAG)\n"
                "with hybrid search, reranking, caching and full observability.",
                0.4, 1.12, 12.5, 0.7, font_size=15, color=LIGHT_GRAY)

    solutions = [
        ("📚", "Policy Q&A + ELI5",
         "Chat with any insurance document. Get plain-English explanations with grounded page-level citations."),
        ("⚖️", "Dual-Policy Comparison",
         "Generate a side-by-side feature matrix comparing Room Rent, PED waiting, co-pay, and more."),
        ("💡", "AI Recommender",
         "Input age, family size, budget & conditions → receive compatibility scores (%) with pros/cons."),
        ("⚡", "Speed & Observability",
         "Redis rate-limiting + semantic caching; LangSmith RAG evaluation benchmarks for quality assurance."),
    ]

    for i, (icon, title, desc) in enumerate(solutions):
        col = i % 2
        row = i // 2
        x = 0.4 + col * 6.47
        y = 1.95 + row * 2.35
        add_rect(slide, x, y, 6.1, 2.1,
                 fill_color=RGBColor(0x0A, 0x2A, 0x1A), line_color=GREEN, line_w=1)
        add_textbox(slide, icon, x + 0.15, y + 0.2, 0.8, 0.7, font_size=32, color=WHITE)
        add_textbox(slide, title, x + 1.0, y + 0.2, 4.8, 0.45,
                    font_size=17, bold=True, color=GREEN)
        add_textbox(slide, desc, x + 1.0, y + 0.72, 4.9, 1.1,
                    font_size=13, color=LIGHT_GRAY)

    slide_number(slide, 3)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 – Tech Stack
# ═══════════════════════════════════════════════════════════════════════════════
def slide_tech_stack(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_PURP)

    add_textbox(slide, "🛠️  Technology Stack", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=ACCENT_PURP)
    accent_line(slide, y=1.05, color=ACCENT_PURP)

    categories = [
        ("Frontend UI",       ACCENT_BLUE,  ["Streamlit 3-Tab Application", "WhatsApp-style floating chat bubble", "Streaming token rendering"]),
        ("AI / LLM",          ACCENT_PURP,  ["Google Gemini 1.5 Flash (Chat)", "Gemini gemini-embedding-001 (768-dim)", "BAAI/bge-reranker-large (Cross-Encoder)"]),
        ("Vector Database",   GREEN,        ["Neon PostgreSQL + pgvector", "HNSW Index (cosine similarity)", "GIN Index (BM25 full-text search)", "SQLite fallback mode"]),
        ("Caching & Rate Limit", GOLD,      ["Redis sliding-window rate limiter", "Redis prompt response cache", "RedisChatMessageHistory (sessions)"]),
        ("Observability",     RED_SOFT,     ["LangSmith full trace telemetry", "RAGAS evaluation metrics", "QA Correctness / Faithfulness benchmarks"]),
        ("DevOps",            LIGHT_GRAY,   ["Docker + Docker Compose", "python:3.11-slim container", "python-dotenv environment config"]),
    ]

    cols = 3
    for i, (cat, color, items) in enumerate(categories):
        col = i % cols
        row = i // cols
        x = 0.4 + col * 4.3
        y = 1.2 + row * 2.85
        add_rect(slide, x, y, 4.0, 2.6,
                 fill_color=RGBColor(0x10, 0x18, 0x28), line_color=color, line_w=1.5)
        # Category header strip
        add_rect(slide, x, y, 4.0, 0.4, fill_color=color)
        add_textbox(slide, cat, x + 0.1, y + 0.04, 3.8, 0.35,
                    font_size=13, bold=True, color=DARK_BG, align=PP_ALIGN.LEFT)
        bullet_lines = []
        for item in items:
            bullet_lines.append(("  • " + item, False, WHITE))
        add_multiline_textbox(slide, bullet_lines, x + 0.1, y + 0.48, 3.8, 2.0,
                              font_size=12, color=LIGHT_GRAY)

    slide_number(slide, 4)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 – System Architecture
# ═══════════════════════════════════════════════════════════════════════════════
def slide_architecture(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_BLUE)

    add_textbox(slide, "🏗️  System Architecture", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=ACCENT_BLUE)
    accent_line(slide, y=1.05, color=ACCENT_BLUE)

    # Layers (bottom-up visual)
    layers = [
        (ACCENT_BLUE,  "UI Layer",           "Streamlit 3-Tab App  (Tab 1: QA / Tab 2: Compare / Tab 3: Recommend)"),
        (GOLD,         "Cache & Rate Limit", "Redis  →  Sliding-window IP rate limiter  |  Prompt cache  |  Chat history"),
        (ACCENT_PURP,  "RAG Orchestration",  "Condense Question Chain  →  Hybrid Retrieval  →  BGE Reranker  →  Gemini Generator"),
        (GREEN,        "Database Layer",     "Neon PostgreSQL + pgvector (HNSW)  |  GIN tsvector index  |  SQLite fallback"),
        (RED_SOFT,     "Observability",      "LangSmith Tracing  |  RAGAS Eval  |  QA Correctness & Faithfulness metrics"),
    ]

    arrow = "▼"
    for i, (color, layer, desc) in enumerate(layers):
        y = 1.2 + i * 1.08
        add_rect(slide, 0.4, y, 12.4, 0.85, fill_color=RGBColor(0x10, 0x18, 0x28), line_color=color, line_w=1.5)
        add_rect(slide, 0.4, y, 2.5, 0.85, fill_color=color)
        add_textbox(slide, layer, 0.5, y + 0.2, 2.3, 0.45,
                    font_size=14, bold=True, color=DARK_BG)
        add_textbox(slide, desc, 3.1, y + 0.2, 9.5, 0.45,
                    font_size=13, color=WHITE)
        if i < len(layers) - 1:
            add_textbox(slide, arrow, 6.4, y + 0.85, 0.5, 0.22,
                        font_size=12, color=LIGHT_GRAY, align=PP_ALIGN.CENTER)

    # Data flow note
    add_textbox(slide,
                "🔄  Data Flow: User Query → Rate Limiter → Question Condenser (Redis History) → "
                "Hybrid Search (Dense + BM25) → Cross-Encoder Reranker → Gemini LLM → Streaming Response → LangSmith Trace",
                0.4, 6.55, 12.5, 0.75, font_size=12, color=LIGHT_GRAY)

    slide_number(slide, 5)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 – RAG Pipeline Deep-Dive
# ═══════════════════════════════════════════════════════════════════════════════
def slide_rag_pipeline(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_PURP)

    add_textbox(slide, "🔍  RAG Pipeline – Deep Dive", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=ACCENT_PURP)
    accent_line(slide, y=1.05, color=ACCENT_PURP)

    # Ingestion column
    add_rect(slide, 0.4, 1.15, 5.8, 5.8,
             fill_color=RGBColor(0x0A, 0x10, 0x20), line_color=ACCENT_BLUE, line_w=1)
    add_rect(slide, 0.4, 1.15, 5.8, 0.4, fill_color=ACCENT_BLUE)
    add_textbox(slide, "📥  INGESTION PIPELINE", 0.55, 1.19, 5.5, 0.35,
                font_size=14, bold=True, color=DARK_BG)

    ing_steps = [
        ("1.", "Upload PDF / Pre-loaded Document"),
        ("2.", "document_loader.py  →  Parse pages + metadata"),
        ("3.", "chunker.py  →  RecursiveCharacterTextSplitter"),
        ("4.", "Gemini gemini-embedding-001  →  768-dim vectors"),
        ("5.", "DB Router → Neon PostgreSQL (pgvector + GIN)"),
        ("   ", "Fallback: SQLite local database"),
    ]
    for i, (num, step) in enumerate(ing_steps):
        y = 1.65 + i * 0.8
        add_textbox(slide, num, 0.6, y, 0.5, 0.4, font_size=14, bold=True, color=ACCENT_BLUE)
        add_textbox(slide, step, 1.1, y, 5.0, 0.45, font_size=13, color=WHITE)

    # Retrieval column
    add_rect(slide, 6.9, 1.15, 6.0, 5.8,
             fill_color=RGBColor(0x0A, 0x10, 0x20), line_color=ACCENT_PURP, line_w=1)
    add_rect(slide, 6.9, 1.15, 6.0, 0.4, fill_color=ACCENT_PURP)
    add_textbox(slide, "🔄  RETRIEVAL & GENERATION", 7.05, 1.19, 5.7, 0.35,
                font_size=14, bold=True, color=WHITE)

    ret_steps = [
        ("1.", "Rate Limit check (Redis – 15 req/min)"),
        ("2.", "Condense question with chat history"),
        ("3.", "Hybrid Search: Dense (cosine) + BM25 → Top 10"),
        ("4.", "BGE Cross-Encoder → Rerank → Top 3 chunks"),
        ("5.", "Cache check (Redis prompt cache)"),
        ("6.", "Gemini 1.5 Flash → Streaming response"),
        ("7.", "LangSmith trace log + Redis history update"),
    ]
    for i, (num, step) in enumerate(ret_steps):
        y = 1.65 + i * 0.76
        add_textbox(slide, num, 7.1, y, 0.5, 0.4, font_size=14, bold=True, color=ACCENT_PURP)
        add_textbox(slide, step, 7.6, y, 5.2, 0.45, font_size=13, color=WHITE)

    slide_number(slide, 6)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 – Key Features
# ═══════════════════════════════════════════════════════════════════════════════
def slide_features(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=GOLD)

    add_textbox(slide, "⚡  Key Features", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=GOLD)
    accent_line(slide, y=1.05, color=GOLD)

    features = [
        (ACCENT_BLUE, "📚", "Policy Q&A + ELI5 Explainer",
         ["Interactive chat powered by Gemini 1.5 Flash with streaming tokens",
          "Grounded citations: [Policy: Star Health, Page 14, Section 3.2]",
          "ELI5 mode: translates dense legal text into plain English",
          "Real-time custom PDF upload & ingestion"]),
        (GREEN, "⚖️", "Dual-Policy Comparison Engine",
         ["Side-by-side feature matrix for any 2 insurance policies",
          "Compares: Room Rent Cap, Pre/Post Hospitalization, PED Waiting Periods, Co-Payment",
          "Markdown matrix rendered directly in UI",
          "Comparison results cached in Redis to avoid redundant LLM calls"]),
        (ACCENT_PURP, "💡", "AI Policy Recommender",
         ["Inputs: Age, Family Size, Budget, Pre-existing Conditions",
          "Compatibility score (%) for each candidate policy",
          "Highlights pros, cons & tailored suggestions",
          "Retrieves candidates via hybrid search before scoring"]),
        (RED_SOFT, "🔒", "Rate Limiting & Caching",
         ["Sliding-window IP rate limiter: 15 requests/minute",
          "Prompt response caching for exact-match queries",
          "Chat history stored per session in Redis",
          "Graceful degradation if Redis is offline"]),
    ]

    for i, (color, icon, title, bullets) in enumerate(features):
        col = i % 2
        row = i // 2
        x = 0.4 + col * 6.47
        y = 1.2 + row * 2.85
        add_rect(slide, x, y, 6.1, 2.7,
                 fill_color=RGBColor(0x10, 0x18, 0x28), line_color=color, line_w=1.5)
        add_textbox(slide, icon + "  " + title, x + 0.15, y + 0.1, 5.8, 0.42,
                    font_size=15, bold=True, color=color)
        for j, bullet in enumerate(bullets):
            add_textbox(slide, "  ▸  " + bullet, x + 0.1, y + 0.6 + j * 0.48, 5.9, 0.42,
                        font_size=12, color=LIGHT_GRAY)

    slide_number(slide, 7)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 8 – Database Design
# ═══════════════════════════════════════════════════════════════════════════════
def slide_database(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=GREEN)

    add_textbox(slide, "🗄️  Database Design", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=GREEN)
    accent_line(slide, y=1.05, color=GREEN)

    # Table: insurance_docs
    add_rect(slide, 0.4, 1.15, 7.8, 5.6,
             fill_color=RGBColor(0x08, 0x18, 0x10), line_color=GREEN, line_w=1)
    add_rect(slide, 0.4, 1.15, 7.8, 0.45, fill_color=GREEN)
    add_textbox(slide, "Table: insurance_docs", 0.6, 1.19, 7.5, 0.38,
                font_size=15, bold=True, color=DARK_BG)

    columns = [
        ("id",              "UUID PRIMARY KEY"),
        ("policy_id",       "VARCHAR(100), INDEXED"),
        ("policy_name",     "VARCHAR(255)"),
        ("is_preloaded",    "BOOLEAN DEFAULT FALSE"),
        ("user_session_id", "VARCHAR(100), INDEXED"),
        ("content",         "TEXT NOT NULL"),
        ("metadata",        "JSONB (page, source, doc_name)"),
        ("embedding",       "VECTOR(768) — cosine similarity"),
        ("tsv",             "tsvector GENERATED (BM25 search)"),
    ]

    # Header row
    add_rect(slide, 0.4, 1.6, 7.8, 0.38, fill_color=RGBColor(0x12, 0x2A, 0x1A))
    add_textbox(slide, "Column", 0.55, 1.63, 3.0, 0.32, font_size=13, bold=True, color=GREEN)
    add_textbox(slide, "Type / Notes", 3.55, 1.63, 4.5, 0.32, font_size=13, bold=True, color=GREEN)

    for i, (col, typ) in enumerate(columns):
        y = 1.98 + i * 0.48
        bg = RGBColor(0x0A, 0x1E, 0x12) if i % 2 == 0 else RGBColor(0x08, 0x14, 0x0C)
        add_rect(slide, 0.4, y, 7.8, 0.48, fill_color=bg)
        add_textbox(slide, col, 0.55, y + 0.08, 2.9, 0.35, font_size=12, color=ACCENT_BLUE)
        add_textbox(slide, typ, 3.55, y + 0.08, 4.5, 0.35, font_size=12, color=WHITE)

    # Indexes panel
    add_rect(slide, 8.7, 1.15, 4.2, 5.6,
             fill_color=RGBColor(0x08, 0x18, 0x10), line_color=ACCENT_BLUE, line_w=1)
    add_rect(slide, 8.7, 1.15, 4.2, 0.45, fill_color=ACCENT_BLUE)
    add_textbox(slide, "Indexes & Extensions", 8.85, 1.19, 4.0, 0.38,
                font_size=14, bold=True, color=DARK_BG)

    indexes = [
        ("Extension", "pgvector", ACCENT_BLUE),
        ("Extension", "uuid-ossp", ACCENT_BLUE),
        ("HNSW Index", "embedding (vector_cosine_ops)", GREEN),
        ("B-Tree", "policy_id", GOLD),
        ("B-Tree", "user_session_id", GOLD),
        ("B-Tree", "is_preloaded", GOLD),
        ("GIN Index", "tsv  (full-text BM25)", ACCENT_PURP),
        ("GIN Index", "metadata JSONB", ACCENT_PURP),
        ("Table", "users  (login & profile)", RED_SOFT),
    ]

    for i, (itype, iname, col) in enumerate(indexes):
        y = 1.75 + i * 0.55
        add_textbox(slide, itype, 8.85, y, 1.5, 0.4, font_size=11, bold=True, color=col)
        add_textbox(slide, iname, 10.4, y, 2.4, 0.4, font_size=11, color=WHITE)

    slide_number(slide, 8)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 9 – Pre-loaded Policies
# ═══════════════════════════════════════════════════════════════════════════════
def slide_policies(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_BLUE)

    add_textbox(slide, "📋  Pre-loaded Insurance Policies", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=ACCENT_BLUE)
    accent_line(slide, y=1.05, color=ACCENT_BLUE)

    add_textbox(slide, "10 major Indian health & general insurance policies pre-ingested into the vector database:",
                0.4, 1.12, 12.5, 0.4, font_size=15, color=LIGHT_GRAY)

    policies = [
        ("1", "Star Health Insurance",   "Star Health & Allied Insurance Co."),
        ("2", "HDFC ERGO Health",        "HDFC ERGO General Insurance"),
        ("3", "Niva Bupa",               "Niva Bupa Health Insurance"),
        ("4", "Care Health",             "Care Health Insurance Ltd."),
        ("5", "Aditya Birla Health",     "Aditya Birla Capital"),
        ("6", "ICICI Lombard",           "ICICI Lombard General Insurance"),
        ("7", "Bajaj Allianz",           "Bajaj Allianz General Insurance"),
        ("8", "ManipalCigna",            "ManipalCigna Health Insurance"),
        ("9", "TATA AIG",                "Tata AIG General Insurance"),
        ("10","SBI General",             "SBI General Insurance Co."),
    ]

    # Two columns of 5
    for i, (num, name, company) in enumerate(policies):
        col = i // 5
        row = i % 5
        x = 0.4 + col * 6.47
        y = 1.65 + row * 1.05
        add_rect(slide, x, y, 6.1, 0.88,
                 fill_color=RGBColor(0x0A, 0x18, 0x30), line_color=ACCENT_BLUE, line_w=1)
        add_rect(slide, x, y, 0.5, 0.88, fill_color=ACCENT_BLUE)
        add_textbox(slide, num, x + 0.06, y + 0.22, 0.4, 0.4,
                    font_size=14, bold=True, color=DARK_BG, align=PP_ALIGN.CENTER)
        add_textbox(slide, name, x + 0.65, y + 0.08, 5.3, 0.38,
                    font_size=15, bold=True, color=WHITE)
        add_textbox(slide, company, x + 0.65, y + 0.48, 5.3, 0.3,
                    font_size=12, color=LIGHT_GRAY)

    slide_number(slide, 9)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 10 – Observability & Evaluation
# ═══════════════════════════════════════════════════════════════════════════════
def slide_observability(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_PURP)

    add_textbox(slide, "📈  Observability & Evaluation", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=ACCENT_PURP)
    accent_line(slide, y=1.05, color=ACCENT_PURP)

    # LangSmith box
    add_rect(slide, 0.4, 1.15, 5.9, 5.6,
             fill_color=RGBColor(0x12, 0x0A, 0x28), line_color=ACCENT_PURP, line_w=1.5)
    add_rect(slide, 0.4, 1.15, 5.9, 0.5, fill_color=ACCENT_PURP)
    add_textbox(slide, "🔬  LangSmith Tracing & Evaluation", 0.55, 1.19, 5.6, 0.4,
                font_size=14, bold=True, color=WHITE)

    langsmith_items = [
        "Full distributed trace telemetry per request",
        "Dataset: Insurance_Copilot_Eval_Set",
        "Custom evaluators: QA Correctness, Faithfulness, Context Precision",
        "RAGAS metric integration (ragas library)",
        "Baseline vs Advanced Model comparison experiments",
        "Visual trace reports on LangSmith Dashboard",
        "Latency profiling per chain step",
    ]
    for i, item in enumerate(langsmith_items):
        add_textbox(slide, "  ▸  " + item, 0.55, 1.8 + i * 0.67, 5.7, 0.55,
                    font_size=13, color=LIGHT_GRAY)

    # Redis monitoring box
    add_rect(slide, 7.0, 1.15, 5.9, 2.65,
             fill_color=RGBColor(0x1A, 0x08, 0x08), line_color=RED_SOFT, line_w=1.5)
    add_rect(slide, 7.0, 1.15, 5.9, 0.5, fill_color=RED_SOFT)
    add_textbox(slide, "⚡  Redis Performance Layer", 7.15, 1.19, 5.6, 0.4,
                font_size=14, bold=True, color=DARK_BG)

    redis_items = [
        "Sliding-window rate limit: 15 req/60s",
        "Prompt cache: exact-match query deduplication",
        "Comparison & ELI5 summary caching",
        "Session-based chat history (RedisChatMessageHistory)",
        "Auto-fallback to in-memory if Redis offline",
    ]
    for i, item in enumerate(redis_items):
        add_textbox(slide, "  ▸  " + item, 7.15, 1.78 + i * 0.48, 5.7, 0.42,
                    font_size=12, color=LIGHT_GRAY)

    # Metrics box
    add_rect(slide, 7.0, 3.95, 5.9, 2.8,
             fill_color=RGBColor(0x0A, 0x12, 0x28), line_color=ACCENT_BLUE, line_w=1.5)
    add_rect(slide, 7.0, 3.95, 5.9, 0.5, fill_color=ACCENT_BLUE)
    add_textbox(slide, "📊  Key Eval Metrics Tracked", 7.15, 3.99, 5.6, 0.4,
                font_size=14, bold=True, color=DARK_BG)

    metrics = [
        ("RAG Faithfulness",    "Answers grounded in retrieved context"),
        ("Context Precision",   "Relevant chunks in top-k results"),
        ("QA Correctness",      "Answer matches ground truth"),
        ("Latency per step",    "Chain-level timing breakdown"),
        ("Cache hit ratio",     "Prompt & comparison cache efficiency"),
    ]
    for i, (metric, desc) in enumerate(metrics):
        y = 4.58 + i * 0.42
        add_textbox(slide, metric + ":", 7.15, y, 2.3, 0.38,
                    font_size=12, bold=True, color=ACCENT_BLUE)
        add_textbox(slide, desc, 9.5, y, 3.3, 0.38,
                    font_size=12, color=WHITE)

    slide_number(slide, 10)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 11 – Deployment Architecture
# ═══════════════════════════════════════════════════════════════════════════════
def slide_deployment(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=GOLD)

    add_textbox(slide, "🐳  Deployment Architecture", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=GOLD)
    accent_line(slide, y=1.05, color=GOLD)

    # Docker section
    add_rect(slide, 0.4, 1.15, 12.4, 3.2,
             fill_color=RGBColor(0x10, 0x1A, 0x28), line_color=GOLD, line_w=1)
    add_textbox(slide, "🐳  Docker & Docker Compose Stack", 0.6, 1.22, 10.0, 0.45,
                font_size=17, bold=True, color=GOLD)

    containers = [
        ("app",     ACCENT_BLUE,  "Streamlit App Container",
         ["python:3.11-slim base image",
          "Exposes port 8501",
          "Mounts .env for credentials",
          "CMD: streamlit run app.py"]),
        ("redis",   RED_SOFT,     "Redis Container",
         ["redis:7-alpine image",
          "Binds port 6379",
          "In-memory cache & rate store",
          "Linked to app container"]),
        ("external",GREEN,        "External Services (Cloud)",
         ["Neon PostgreSQL (pgvector)",
          "Google Gemini API",
          "LangSmith Platform",
          "BAAI model (HuggingFace)"]),
    ]

    for i, (name, color, title, items) in enumerate(containers):
        x = 0.6 + i * 4.1
        y = 1.75
        add_rect(slide, x, y, 3.8, 2.35, fill_color=RGBColor(0x08, 0x10, 0x20), line_color=color, line_w=1.5)
        add_rect(slide, x, y, 3.8, 0.38, fill_color=color)
        add_textbox(slide, title, x + 0.1, y + 0.05, 3.6, 0.3,
                    font_size=13, bold=True, color=DARK_BG)
        for j, item in enumerate(items):
            add_textbox(slide, "  • " + item, x + 0.1, y + 0.5 + j * 0.44, 3.6, 0.38,
                        font_size=12, color=WHITE)

    # Quick Start
    add_rect(slide, 0.4, 4.5, 12.4, 2.65,
             fill_color=RGBColor(0x10, 0x1A, 0x28), line_color=ACCENT_BLUE, line_w=1)
    add_textbox(slide, "🚀  Quick Start Commands", 0.6, 4.57, 10.0, 0.4,
                font_size=17, bold=True, color=ACCENT_BLUE)

    cmds = [
        ("Native Run:",    "streamlit run app.py                             →  http://localhost:8501"),
        ("Docker Run:",    "docker-compose up --build -d                     →  containerized stack"),
        ("Schema Init:",   "python -c \"from src.db.neon_client import NeonClient; NeonClient().init_schema()\""),
        ("Policy Ingest:", "python data/policies/ingest.py                   →  10 preloaded policies"),
        ("LangSmith Eval:","python src/evaluation/langsmith_eval.py          →  RAG benchmarks"),
    ]

    for i, (label, cmd) in enumerate(cmds):
        y = 5.05 + i * 0.4
        add_textbox(slide, label, 0.6, y, 2.0, 0.35, font_size=12, bold=True, color=GOLD)
        add_textbox(slide, cmd, 2.65, y, 10.0, 0.35, font_size=11, color=WHITE)

    slide_number(slide, 11)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 12 – Project Structure
# ═══════════════════════════════════════════════════════════════════════════════
def slide_structure(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)
    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_BLUE)

    add_textbox(slide, "📁  Repository Structure", 0.4, 0.25, 12.0, 0.7,
                font_size=30, bold=True, color=ACCENT_BLUE)
    accent_line(slide, y=1.05, color=ACCENT_BLUE)

    structure = [
        ("insurance_agent/",              0, GOLD),
        ("├── app.py",                    1, ACCENT_BLUE),
        ("├── schema.sql",                1, ACCENT_BLUE),
        ("├── Dockerfile + docker-compose.yml", 1, ACCENT_BLUE),
        ("├── requirements.txt",          1, ACCENT_BLUE),
        ("├── src/",                      1, ACCENT_PURP),
        ("│   ├── db/",                   2, GREEN),
        ("│   │   ├── neon_client.py",    3, WHITE),
        ("│   │   └── redis_client.py",   3, WHITE),
        ("│   ├── ingestion/",            2, GREEN),
        ("│   │   ├── document_loader.py",3, WHITE),
        ("│   │   └── chunker.py",        3, WHITE),
        ("│   ├── chains/",               2, GREEN),
        ("│   │   ├── retriever.py",      3, WHITE),
        ("│   │   ├── generator.py",      3, WHITE),
        ("│   │   ├── prompts.py",        3, WHITE),
        ("│   │   ├── eli5_summarizer.py",3, WHITE),
        ("│   │   ├── comparison_chain.py",3,WHITE),
        ("│   │   └── recommender_chain.py",3,WHITE),
        ("│   └── evaluation/",           2, GREEN),
        ("│       └── langsmith_eval.py", 3, WHITE),
        ("└── data/policies/",            1, ACCENT_PURP),
    ]

    # Two columns
    half = len(structure) // 2 + 1
    for i, (line, indent, color) in enumerate(structure):
        col = 0 if i < half else 1
        row = i if i < half else i - half
        x = 0.5 + col * 6.5 + indent * 0.18
        y = 1.2 + row * 0.26
        add_textbox(slide, line, x, y, 6.2, 0.25,
                    font_size=12, color=color)

    slide_number(slide, 12)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 13 – Conclusion / Thank You
# ═══════════════════════════════════════════════════════════════════════════════
def slide_conclusion(prs):
    slide = prs.slides.add_slide(BLANK_LAYOUT)
    dark_bg(slide)

    # Decorative top right
    add_rect(slide, 9.5, 0, 3.83, 3.5, fill_color=RGBColor(0x1A, 0x2E, 0x44))
    add_rect(slide, 10.5, 0.3, 2.5, 2.5, fill_color=RGBColor(0x0A, 0x38, 0x5A))
    add_rect(slide, 11.2, 0.8, 1.8, 1.8, fill_color=ACCENT_BLUE)
    add_textbox(slide, "🛡️", 10.95, 0.9, 1.5, 1.5, font_size=60,
                align=PP_ALIGN.CENTER, color=WHITE)

    add_rect(slide, 0, 0, 0.15, 7.5, fill_color=ACCENT_BLUE)

    add_textbox(slide, "Key Takeaways", 0.5, 0.8, 9.0, 0.65,
                font_size=32, bold=True, color=WHITE)
    accent_line(slide, y=1.55, color=ACCENT_BLUE)

    takeaways = [
        (ACCENT_BLUE, "🔍",  "Hybrid RAG",
         "Combines dense vector (cosine) + BM25 keyword search for superior retrieval accuracy."),
        (ACCENT_PURP, "🤖",  "Gemini-Powered",
         "Gemini 1.5 Flash for streaming chat; gemini-embedding-001 for 768-dim policy embeddings."),
        (GREEN,       "⚡",  "Production-Ready",
         "Redis caching, rate limiting, Docker deployment & LangSmith evaluation harness included."),
        (GOLD,        "💡",  "Personalized AI",
         "AI recommender matches policies to user demographics with compatibility scores & explanations."),
        (RED_SOFT,    "📊",  "Observable",
         "End-to-end LangSmith tracing with RAGAS metrics ensuring measurable, trustworthy AI."),
    ]

    for i, (color, icon, title, desc) in enumerate(takeaways):
        y = 1.7 + i * 0.95
        add_rect(slide, 0.5, y, 12.0, 0.82,
                 fill_color=RGBColor(0x0A, 0x14, 0x24), line_color=color, line_w=1)
        add_textbox(slide, icon, 0.65, y + 0.18, 0.55, 0.45, font_size=24, color=color)
        add_textbox(slide, title + ":", 1.3, y + 0.2, 1.8, 0.4,
                    font_size=15, bold=True, color=color)
        add_textbox(slide, desc, 3.15, y + 0.2, 9.2, 0.4,
                    font_size=14, color=WHITE)

    # Bottom bar
    add_rect(slide, 0, 6.5, 13.33, 1.0, fill_color=RGBColor(0x08, 0x10, 0x1A))
    add_textbox(slide, "🛡️  Enterprise Insurance Copilot  |  RAG + Gemini + pgvector + Redis + LangSmith",
                0.5, 6.65, 12.0, 0.5, font_size=14, color=ACCENT_BLUE, align=PP_ALIGN.CENTER)

    slide_number(slide, 13)


# ── Build all slides ───────────────────────────────────────────────────────────
slide_title(prs)
slide_problem(prs)
slide_solution(prs)
slide_tech_stack(prs)
slide_architecture(prs)
slide_rag_pipeline(prs)
slide_features(prs)
slide_database(prs)
slide_policies(prs)
slide_observability(prs)
slide_deployment(prs)
slide_structure(prs)
slide_conclusion(prs)

OUTPUT = r"c:\Users\Mohit.Malpote\Documents\insurance_agent\Insurance_Copilot_Presentation.pptx"
prs.save(OUTPUT)
print(f"[OK] Saved: {OUTPUT}  ({len(prs.slides)} slides)")
