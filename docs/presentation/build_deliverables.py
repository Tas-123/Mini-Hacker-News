# Generates Mini_Hacker_News_Technical_Presentation.pptx and
# Mini_Hacker_News_Architecture_and_Flow_Guide.docx in this directory.
# Run:  ..\\..\\.venv\\Scripts\\python.exe build_deliverables.py   (from docs/presentation)
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------- palette ----------
NAVY = RGBColor(0x1B, 0x2A, 0x4A)
BLUE = RGBColor(0x2E, 0x6F, 0xC2)
LBLUE = RGBColor(0xDE, 0xEA, 0xF6)
GREEN = RGBColor(0x2E, 0x8B, 0x57)
LGREEN = RGBColor(0xE3, 0xF2, 0xE8)
ORANGE = RGBColor(0xC7, 0x6A, 0x1E)
LORANGE = RGBColor(0xFB, 0xEE, 0xDC)
PURPLE = RGBColor(0x6B, 0x4F, 0xBB)
LPURPLE = RGBColor(0xEF, 0xEA, 0xF7)
GREY = RGBColor(0x55, 0x5F, 0x6E)
LGREY = RGBColor(0xEE, 0xF0, 0xF3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x22, 0x28, 0x33)
RED = RGBColor(0xB0, 0x3A, 0x2E)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def _set_text(tf, lines, size=14, color=DARK, bold=False, align=PP_ALIGN.LEFT,
              anchor=MSO_ANCHOR.TOP):
    """lines: str or list of (text, size, color, bold) tuples or plain strs."""
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(2)
    if isinstance(lines, str):
        lines = [lines]
    first = True
    for item in lines:
        if isinstance(item, str):
            text, sz, col, b = item, size, color, bold
        elif len(item) == 3:
            text, sz, col = item
            b = bold
        else:
            text, sz, col, b = item
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        r = p.add_run()
        r.text = text
        r.font.size = Pt(sz)
        r.font.bold = b
        r.font.color.rgb = col
        r.font.name = "Calibri"


def box(slide, x, y, w, h, text, fill=WHITE, line=NAVY, size=12, bold=False,
        color=DARK, shape=MSO_SHAPE.ROUNDED_RECTANGLE, align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = fill
    sp.line.color.rgb = line
    sp.line.width = Pt(1.25)
    sp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sp.adjustments[0] = 0.08
        except Exception:
            pass
    _set_text(sp.text_frame, text, size=size, color=color, bold=bold,
              align=align, anchor=anchor)
    return sp


def textbox(slide, x, y, w, h, text, size=12, color=DARK, bold=False,
            align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    _set_text(tb.text_frame, text, size=size, color=color, bold=bold, align=align)
    return tb


def hline(slide, x1, y1, x2, y2, color=GREY, width=1.5, arrow=False, dash=None):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    ln = conn.line._get_or_add_ln()
    if arrow:
        tail = ln.makeelement(qn('a:tailEnd'),
                              {'type': 'arrow', 'w': 'med', 'len': 'med'})
        ln.append(tail)
    if dash:
        d = ln.makeelement(qn('a:prstDash'), {'val': dash})
        ln.insert(0, d)
    return conn


def vline(slide, x, y1, y2, color=GREY, width=1.0, dash='dash'):
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y1), Inches(x), Inches(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    ln = conn.line._get_or_add_ln()
    d = ln.makeelement(qn('a:prstDash'), {'val': dash})
    ln.insert(0, d)
    return conn


def label(slide, x, y, w, text, size=8, color=GREY, bold=False,
          align=PP_ALIGN.CENTER):
    return textbox(slide, x, y, w, 0.32, text, size=size, color=color,
                   bold=bold, align=align)


def blank(prs, title=None, subtitle=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    if title:
        box(s, 0.45, 0.28, 12.45, 0.62, title, fill=NAVY, line=NAVY,
            color=WHITE, size=24, bold=True)
        if subtitle:
            textbox(s, 0.5, 0.98, 12.3, 0.4, subtitle, size=12, color=GREY)
    return s


# =====================================================================
# SLIDE 1 — Introduction
# =====================================================================
def slide_intro(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    box(s, 0, 0, 13.333, 7.5, "", fill=NAVY, line=NAVY, shape=MSO_SHAPE.RECTANGLE)
    textbox(s, 0.9, 1.0, 11.5, 0.5, "MINI HACKER NEWS",
            size=16, color=RGBColor(0x9D, 0xC3, 0xF0), bold=True)
    textbox(s, 0.9, 1.5, 11.5, 1.4,
            [("A full-stack cybersecurity news platform", 34, WHITE, True),
             ("public reading experience + admin editorial CMS", 20,
              RGBColor(0xC9, 0xD6, 0xEA), False)], size=20)
    box(s, 0.9, 3.3, 11.5, 0.05, "", fill=RGBColor(0x3A, 0x50, 0x7A),
        line=RGBColor(0x3A, 0x50, 0x7A), shape=MSO_SHAPE.RECTANGLE)
    textbox(s, 0.9, 3.6, 11.5, 0.4, "What this project demonstrates",
            size=15, color=WHITE, bold=True)
    items = [
        ("End-to-end data flow", "PostgreSQL → SQLAlchemy → FastAPI → Nginx → React → Browser"),
        ("Real engineering", "32 automated backend tests, lint + production build, Docker health checks"),
        ("Security by design", "Argon2 hashing, HttpOnly JWT cookies, CSRF Origin checks, login rate limiting, SSRF guards"),
    ]
    y = 4.1
    for t, d in items:
        box(s, 0.9, y, 11.5, 0.85, "", fill=RGBColor(0x24, 0x35, 0x5C),
            line=RGBColor(0x3A, 0x50, 0x7A), shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        textbox(s, 1.15, y + 0.08, 5.2, 0.7, t, size=13, color=WHITE, bold=True)
        textbox(s, 6.3, y + 0.08, 5.9, 0.7, d, size=11.5,
                color=RGBColor(0xC9, 0xD6, 0xEA))
        y += 1.0
    textbox(s, 0.9, 7.0, 11.5, 0.4,
            "React 19 · TypeScript · Vite  |  FastAPI · SQLAlchemy 2 · Alembic  |  "
            "PostgreSQL 16  |  Nginx · Docker Compose",
            size=12, color=RGBColor(0x9D, 0xC3, 0xF0), align=PP_ALIGN.CENTER)


# =====================================================================
# SLIDE 2 — Architecture diagram (swim lanes, request down / response up)
# =====================================================================
def slide_architecture(prs):
    s = blank(prs, "Complete System Architecture",
              "Request flows downward through each layer; responses return upward. "
              "The backend container has no published host port — the API is "
              "reachable only through Nginx.")

    # Four horizontal swim lanes, compressed to fit 7.5in slide height.
    lanes = [
        ("CLIENT — BROWSER / REACT SPA", LBLUE, BLUE, 1.45, 2.00),
        ("EDGE — NGINX REVERSE PROXY", LGREEN, GREEN, 3.57, 0.95),
        ("BACKEND — FASTAPI", LORANGE, ORANGE, 4.64, 1.15),
        ("DATA — ORM + DATABASE", LPURPLE, PURPLE, 5.91, 0.95),
    ]
    for name, fill, line, y, h in lanes:
        box(s, 0.45, y, 12.45, h, "", fill=fill, line=line,
            shape=MSO_SHAPE.RECTANGLE)
        textbox(s, 0.6, y + 0.04, 6.5, 0.28, name, size=10, color=line, bold=True)

    # Lane 1 — client internals
    box(s, 0.7, 1.85, 2.5, 1.45,
        [("Visitor / Browser", 12, DARK, True),
         ("http://localhost:8080", 9, GREY, False),
         ("", 3, DARK, False),
         ("React SPA (Vite build)", 11, BLUE, True),
         ("static assets + SPA fallback", 9, GREY, False)],
        fill=WHITE, line=BLUE)
    box(s, 3.5, 1.85, 4.3, 0.68,
        [("Pages & components", 11, DARK, True),
         ("HomePage · ArticlePage · SearchPage · ArticleCard · MarkdownContent",
          8.5, GREY, False)], fill=WHITE, line=BLUE)
    box(s, 3.5, 2.68, 4.3, 0.68,
        [("Hooks", 11, DARK, True),
         ("useApiResource (fetch+abort) · useSeoMeta (title/OG)", 8.5, GREY, False)],
        fill=WHITE, line=BLUE)
    box(s, 8.15, 1.85, 4.55, 1.45,
        [("Frontend API layer", 11, DARK, True),
         ("api/client.ts — apiRequest<T>: fetch, JSON, ApiError, AbortSignal",
          9, GREY, False),
         ("api/news.ts — fetchArticles · fetchArticleBySlug · fetchCategories",
          9, GREY, False),
         ("React Router — /article/:slug · /search?q= · /category/:slug",
          9, GREY, False)], fill=WHITE, line=BLUE)

    # intra-client arrows
    hline(s, 3.2, 2.55, 3.5, 2.55, color=GREY, width=1.5, arrow=True)
    hline(s, 7.8, 2.55, 8.15, 2.55, color=GREY, width=1.5, arrow=True)
    # client -> nginx
    hline(s, 10.4, 3.32, 10.4, 3.55, color=GREY, width=1.75, arrow=True)
    label(s, 10.55, 3.36, 2.2, "GET /api/v1/*", size=8, color=GREY)

    # Lane 2 — nginx
    box(s, 4.6, 3.78, 4.1, 0.55,
        [("Nginx :80 → host :8080", 12, WHITE, True),
         ("SPA + /api proxy · headers · login limit_req", 8.5,
          RGBColor(0xDD, 0xEE, 0xDD))],
        fill=GREEN, line=GREEN)
    hline(s, 6.65, 4.35, 6.65, 4.64, color=GREY, width=1.75, arrow=True)
    label(s, 6.8, 4.4, 2.0, "proxy_pass :8000", size=8, color=GREY)

    # Lane 3 — fastapi
    box(s, 0.7, 4.95, 3.7, 0.72,
        [("FastAPI app (main.py)", 11, DARK, True),
         ("CORS · routers · docs gated in prod", 8.5, GREY, False)],
        fill=WHITE, line=ORANGE)
    box(s, 4.7, 4.95, 3.5, 0.72,
        [("Route handlers", 11, DARK, True),
         ("articles.py get_article/list_articles · auth · admin_*", 8.5, GREY, False)],
        fill=WHITE, line=ORANGE)
    box(s, 8.5, 4.95, 4.2, 0.72,
        [("Deps & schemas", 11, DARK, True),
         ("get_db session · auth/CSRF deps · Pydantic ArticleDetail", 8.5, GREY, False)],
        fill=WHITE, line=ORANGE)
    hline(s, 4.4, 5.31, 4.7, 5.31, color=GREY, width=1.5, arrow=True)
    hline(s, 8.2, 5.31, 8.5, 5.31, color=GREY, width=1.5, arrow=True)
    # backend -> data
    hline(s, 2.5, 5.69, 2.5, 5.91, color=GREY, width=1.75, arrow=True)
    label(s, 2.65, 5.72, 1.6, "SQL", size=8, color=GREY)

    # Lane 4 — data
    box(s, 0.7, 6.15, 5.6, 0.62,
        [("SQLAlchemy ORM", 11, DARK, True),
         ("models/article.py · get_db session · select + joinedload(category)", 8.5, GREY, False)],
        fill=WHITE, line=PURPLE)
    box(s, 6.8, 6.15, 6.0, 0.62,
        [("PostgreSQL 16 — postgres_data volume", 11, DARK, True),
         ("articles · categories · users · rss_sources · rss_items", 8.5, GREY, False)],
        fill=WHITE, line=PURPLE)
    hline(s, 6.45, 6.46, 6.8, 6.46, color=GREY, width=1.5, arrow=True)

    # request arrows (down) right edge / response arrows (up) left edge
    for y1, y2, ly in [(3.45, 3.57, 3.40), (4.52, 4.64, 4.55), (5.79, 5.91, 5.78)]:
        hline(s, 12.6, y1, 12.6, y2, color=BLUE, width=2.5, arrow=True)
        label(s, 12.0, ly, 0.9, "req", size=7.5, color=BLUE, bold=True)
        hline(s, 0.8, y2, 0.8, y1, color=RED, width=2.5, arrow=True)
        label(s, 0.85, ly + 0.12, 0.9, "resp", size=7.5, color=RED, bold=True)

    textbox(s, 0.45, 7.02, 12.4, 0.35,
            "Blue = request (down) · Red = response (up) · Grey = internal call · "
            "Compose order: postgres → migrate → backend → frontend",
            size=10, color=GREY, align=PP_ALIGN.CENTER)


# =====================================================================
# Sequence-diagram helpers
# =====================================================================
def sequence_slide(prs, title, subtitle, participants, messages, footer):
    """participants: list of (name, color). messages: list of
    (from_idx, to_idx, label, kind) kind in {'req','resp','note'}"""
    s = blank(prs, title, subtitle)
    n = len(participants)
    margin = 0.45
    top = 1.5
    avail = 12.45
    cw = avail / n
    cx = [margin + cw * i + cw / 2 for i in range(n)]

    # participant headers
    for i, (name, color) in enumerate(participants):
        w = min(cw - 0.08, 1.7)
        box(s, cx[i] - w / 2, 1.35, w, 0.62, name, fill=color, line=color,
            color=WHITE, size=8.5, bold=True)
        vline(s, cx[i], 1.97, 7.05, color=RGBColor(0xBB, 0xC4, 0xD0), width=1.0,
              dash='sysDot')

    # messages
    y0, y1 = 2.15, 6.95
    step = (y1 - y0) / max(len(messages) - 1, 1)
    for idx, (a, b, text, kind) in enumerate(messages):
        y = y0 + step * idx
        col = BLUE if kind == 'req' else (RED if kind == 'resp' else GREY)
        x1, x2 = cx[a], cx[b]
        if a == b:
            hline(s, x1, y, x1 + 0.35, y, color=col, width=1.5, arrow=True)
            textbox(s, x1 + 0.05, y - 0.22, 2.2, 0.3, text, size=7,
                    color=col, bold=True)
            continue
        # self-loop not needed; draw horizontal arrow
        direction = 1 if x2 > x1 else -1
        hline(s, x1, y, x2 - direction * 0.12, y, color=col, width=1.75,
              arrow=True)
        mx = (x1 + x2) / 2
        mw = min(abs(x2 - x1) - 0.1, 2.6)
        textbox(s, mx - mw / 2, y - 0.17, mw, 0.34, text, size=6.8,
                color=col, bold=True, align=PP_ALIGN.CENTER)

    if footer:
        box(s, 0.45, 7.1, 12.45, 0.38, footer, fill=LGREY, line=GREY,
            color=DARK, size=9.5, bold=False)


# =====================================================================
# SLIDE 3 — Article click sequence
# =====================================================================
def slide_article(prs):
    parts = [
        ("User", NAVY), ("ArticleCard", BLUE), ("React Router", BLUE),
        ("ArticlePage", BLUE), ("useApiResource", PURPLE),
        ("apiRequest\n(client.ts/news.ts)", PURPLE), ("Nginx", GREEN),
        ("FastAPI\nget_article", ORANGE), ("SQLAlchemy\n+ get_db", PURPLE),
        ("PostgreSQL", RED),
    ]
    msgs = [
        (0, 1, "1 click card → Link /article/:slug", 'req'),
        (1, 2, "2 navigate", 'req'),
        (2, 3, "3 render; useParams(slug)", 'req'),
        (3, 4, "4 fetchArticleBySlug(slug, signal)", 'req'),
        (4, 5, "5 GET /api/v1/articles/{slug}", 'req'),
        (5, 6, "6 fetch → nginx /api proxy", 'req'),
        (6, 7, "7 proxy_pass + X-Real-IP/XFF", 'req'),
        (7, 8, "8 select joinedload(category) WHERE slug,status='published'", 'req'),
        (8, 9, "9 SELECT articles JOIN categories", 'req'),
        (9, 8, "10 row id + category", 'resp'),
        (8, 7, "11 Article ORM → ArticleDetail.model_validate", 'resp'),
        (7, 6, "12 200 JSON (404 if draft/missing)", 'resp'),
        (6, 5, "13 JSON response", 'resp'),
        (5, 4, "14 typed ArticleDetail", 'resp'),
        (4, 3, "15 setResult → rerender", 'resp'),
        (3, 0, "16 title · Markdown/excerpt · meta · author", 'resp'),
    ]
    sequence_slide(
        prs,
        "Scenario 1 — Article Click: Complete Sequence",
        "Actual implementation: apps/frontend → nginx → apps/backend/app/api/v1/articles.py::get_article → PostgreSQL",
        parts, msgs,
        "Fallbacks: content=NULL → excerpt shown; 404 → 'Article not found' EmptyState; "
        "useSeoMeta updates title/OG tags. Blue = request · Red = response")


# =====================================================================
# SLIDE 3b — Article click: end-to-end connected-block architecture
# =====================================================================
def slide_article_arch(prs):
    s = blank(prs, "Scenario 1 — Article Click: End-to-End Data Flow",
              "Connected-block view of the same flow. Blue = request path (top row, "
              "left→right) · Red = response path (bottom row, right→left). "
              "Every block is a real component/function from the codebase.")

    X0, X1 = 0.45, 12.88
    AVAIL = X1 - X0
    SMALL_G, BIG_G = 0.10, 0.55

    # ---- REQUEST row: 12 blocks, flow left -> right ----
    # groups: [User] | React x6 | [Nginx] | FastAPI x2 | DB x2
    req = [
        ("User", NAVY, WHITE, "clicks article card", 9, True),
        ("ArticleCard", BLUE, LBLUE, "Link → /article/:slug", 8.5, True),
        ("React Router", BLUE, LBLUE, "client-side navigate", 8, False),
        ("ArticlePage", BLUE, LBLUE, "useParams() → slug", 8, False),
        ("useApiResource", PURPLE, LPURPLE, "AbortController + deps", 8, False),
        ("fetchArticleBySlug", PURPLE, LPURPLE, "api/news.ts · encode slug", 8, False),
        ("apiRequest", PURPLE, LPURPLE, "client.ts · fetch GET", 8, False),
        ("Nginx", GREEN, LGREEN, "proxy_pass → backend:8000", 8.5, True),
        ("get_article", ORANGE, LORANGE, "articles.py L74-90", 8.5, True),
        ("get_db", ORANGE, LORANGE, "yields DB Session", 8, False),
        ("SQLAlchemy ORM", PURPLE, LPURPLE, "joinedload(category)", 8, False),
        ("PostgreSQL", RED, RGBColor(0xF7, 0xE3, 0xE0), "articles ⋈ categories", 8.5, True),
    ]
    # big gap AFTER these indices
    req_big_after = {0, 6, 7, 9}
    n = len(req)
    w = (AVAIL - (n - 1 - len(req_big_after)) * SMALL_G
         - len(req_big_after) * BIG_G) / n
    xs, cx = [], X0
    for i in range(n):
        xs.append(cx)
        cx += w + (BIG_G if i in req_big_after else SMALL_G)

    # group tags above request row
    groups_req = [("USER / BROWSER", 0, 0), ("REACT FRONTEND", 1, 6),
                  ("NGINX", 7, 7), ("FASTAPI BACKEND", 8, 9),
                  ("DATABASE", 10, 11)]
    for name, a, b in groups_req:
        gx0, gx1 = xs[a], xs[b] + w
        textbox(s, gx0, 1.62, gx1 - gx0, 0.26, name, size=8.5,
                color=GREY, bold=True, align=PP_ALIGN.CENTER)

    ry = 1.98
    rh = 1.32
    for i, (name, col, fill, sub, sz, bold) in enumerate(req):
        box(s, xs[i], ry, w, rh,
            [(name, sz, col if fill != WHITE else DARK, bold),
             (sub, 7, GREY, False)],
            fill=fill, line=col)
        if i < n - 1:
            x1 = xs[i] + w
            x2 = xs[i + 1]
            hline(s, x1 + 0.01, ry + rh / 2, x2 - 0.01, ry + rh / 2,
                  color=BLUE, width=2.0, arrow=True)

    # arrow labels on the big inter-layer gaps — rotated vertical so they fit
    def vlabel(x, y, h, txt, col):
        tb = textbox(s, x - 0.28, y, 0.56, h, "", size=7.5, color=col,
                     bold=True, align=PP_ALIGN.CENTER)
        tf = tb.text_frame
        tf.word_wrap = False
        tf._txBody.bodyPr.set('vert', 'vert270')
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = txt
        r.font.size = Pt(7.5)
        r.font.bold = True
        r.font.color.rgb = col
        r.font.name = "Calibri"
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    edge_labels = [
        (6, "GET /api/v1/articles/{slug}", BLUE),
        (7, "proxy + X-Real-IP/XFF", BLUE),
        (9, "WHERE slug=? AND status='published'", BLUE),
    ]
    for i, txt, col in edge_labels:
        gx = xs[i] + w + BIG_G / 2
        vlabel(gx, ry + 0.28, rh - 0.56, txt, col)

    # ---- vertical link: request end (PostgreSQL) -> response start ----
    pgx = xs[11] + w / 2
    hline(s, pgx, ry + rh, pgx, ry + rh + 0.28, color=GREY, width=2.0,
          arrow=True)
    label(s, pgx - 0.85, ry + rh + 0.02, 1.7, "query ⇄ rows", size=7.5,
          color=GREY, bold=True)

    # ---- RESPONSE row: 8 blocks, flow right -> left ----
    # slide left->right order: UI, ArticlePage, useApiResource, apiRequest |
    # Nginx | FastAPI | SQLAlchemy, PostgreSQL
    resp = [
        ("Rendered Article UI", BLUE, LBLUE,
         "title · Markdown/excerpt · author · SEO meta", 8.5, True),
        ("ArticlePage", BLUE, LBLUE, "rerender article markup", 8, False),
        ("useApiResource", PURPLE, LPURPLE, "setResult → data/loading", 8, False),
        ("apiRequest", PURPLE, LPURPLE, "JSON → typed ArticleDetail", 8, False),
        ("Nginx", GREEN, LGREEN, "passes HTTP response through", 8, False),
        ("get_article → ArticleDetail", ORANGE, LORANGE,
         "model_validate → 200 JSON (or 404)", 8, False),
        ("SQLAlchemy ORM", PURPLE, LPURPLE, "hydrates Article ORM object", 8, False),
        ("PostgreSQL", RED, RGBColor(0xF7, 0xE3, 0xE0),
         "returns article row + category", 8, False),
    ]
    # big gaps AFTER these left->right indices: 3|4 (React|Nginx), 4|5, 5|6
    resp_big_after = {3, 4, 5}
    m = len(resp)
    wr = (AVAIL - (m - 1 - len(resp_big_after)) * SMALL_G
          - len(resp_big_after) * BIG_G) / m
    xr, cx = [], X0
    for i in range(m):
        xr.append(cx)
        cx += wr + (BIG_G if i in resp_big_after else SMALL_G)

    groups_resp = [("REACT UI", 0, 3), ("NGINX", 4, 4), ("FASTAPI", 5, 5),
                   ("DATABASE", 6, 7)]
    for name, a, b in groups_resp:
        gx0, gx1 = xr[a], xr[b] + wr
        textbox(s, gx0, 3.52, gx1 - gx0, 0.26, name, size=8.5,
                color=GREY, bold=True, align=PP_ALIGN.CENTER)

    # "RESPONSE ←" direction tag
    textbox(s, X0, 3.30, 2.0, 0.26, "◄── RESPONSE PATH", size=10,
            color=RED, bold=True)

    ry2 = 3.92
    rh2 = 1.25
    for i, (name, col, fill, sub, sz, bold) in enumerate(resp):
        box(s, xr[i], ry2, wr, rh2,
            [(name, sz, col if fill != WHITE else DARK, bold),
             (sub, 7, GREY, False)],
            fill=fill, line=col)
        # flow is right -> left: arrow from box i+1's left edge to box i's right edge
        if i < m - 1:
            xa = xr[i] + wr          # right edge of left box
            xb = xr[i + 1]           # left edge of right box
            hline(s, xb + 0.01, ry2 + rh2 / 2, xa - 0.01, ry2 + rh2 / 2,
                  color=RED, width=2.0, arrow=True)

    resp_edge_labels = [
        (3, "200 JSON response", RED),   # gap apiRequest|Nginx (idx3|4)
        (4, "proxied response", RED),    # gap Nginx|FastAPI (idx4|5)
        (5, "Article ORM object", RED),  # gap FastAPI|DB (idx5|6)
    ]
    for i, txt, col in resp_edge_labels:
        gx = xr[i] + wr + BIG_G / 2
        vlabel(gx, ry2 + 0.24, rh2 - 0.48, txt, col)

    # ---- footer: return-step explanations + legend ----
    box(s, 0.45, 5.45, 12.45, 1.55, "", fill=LGREY, line=GREY,
        shape=MSO_SHAPE.RECTANGLE)
    _set_text(box(s, 0.6, 5.55, 12.1, 1.4, "").text_frame, [
        ("What happens on the way back", 11, DARK, True),
        ("PostgreSQL returns the matching articles row (joined to its category) → "
         "SQLAlchemy hydrates an Article ORM object → FastAPI serializes it as "
         "ArticleDetail JSON (404 if missing/draft) → Nginx relays the HTTP "
         "response → apiRequest parses typed JSON (ApiError on failure) → "
         "useApiResource updates {data, loading, error} with stale-request "
         "protection → ArticlePage re-renders title, Markdown/excerpt body, "
         "category, author and read time (useSeoMeta refreshes page metadata).",
         9.5, GREY, False),
        ("", 4, DARK, False),
        ("Layer colors:  ", 9, DARK, True),
        ("■ User/Browser   ■ React Frontend   ■ Nginx   ■ FastAPI   ■ Database/ORM",
         9, GREY, False),
    ], align=PP_ALIGN.LEFT)


# =====================================================================
# SLIDE 4 — Search sequence
# =====================================================================
def slide_search(prs):
    parts = [
        ("User", NAVY), ("HomePage\nsearch input", BLUE), ("debounce\n350 ms", PURPLE),
        ("useApiResource", PURPLE), ("fetchArticles\n(apiRequest)", PURPLE),
        ("Nginx", GREEN), ("FastAPI\nlist_articles", ORANGE),
        ("SQLAlchemy\n+ get_db", PURPLE), ("PostgreSQL", RED),
        ("Render\n(SearchPage/Home)", BLUE),
    ]
    msgs = [
        (0, 1, "1 type query", 'req'),
        (1, 2, "2 onChange → setSearch", 'req'),
        (2, 3, "3 350 ms → debouncedSearch; abort stale", 'req'),
        (3, 4, "4 fetchArticles({q,pageSize})", 'req'),
        (4, 5, "5 GET /api/v1/articles?q=…", 'req'),
        (5, 6, "6 proxy /api/v1/articles", 'req'),
        (6, 7, "7 validate params; filters status='published' + ILIKE", 'req'),
        (7, 8, "8 count + select joinedload(category)", 'req'),
        (8, 9, "9 SELECT … WHERE title/excerpt ILIKE '%q%'", 'req'),
        (9, 8, "10 matching rows (drafts excluded)", 'resp'),
        (8, 7, "11 Article list", 'resp'),
        (7, 6, "12 ArticleListResponse {items,total,…}", 'resp'),
        (6, 5, "13 JSON", 'resp'),
        (5, 4, "14 typed response", 'resp'),
        (4, 3, "15 setResult → rerender", 'resp'),
        (3, 9, "16 results → ArticleCard[]  |  none → EmptyState", 'resp'),
    ]
    sequence_slide(
        prs,
        "Scenario 2 — Search: Complete Sequence",
        "Two entry points share GET /api/v1/articles: homepage debounced input and /search?q= page",
        parts, msgs,
        "Outcomes: matches → ArticleCard list; zero matches → 'No stories found' EmptyState; "
        "error → 'Search failed' EmptyState. Blue = request · Red = response")


# =====================================================================
# SLIDE 5 — Layer responsibilities
# =====================================================================
def slide_layers(prs):
    s = blank(prs, "Responsibilities of Each Layer",
              "What each layer does, what it receives, what it sends — and what it must NOT do.")
    rows = [
        ("React pages/components", BLUE,
         "Render UI from typed JSON; own view state only.",
         "Typed data via hooks", "JSX/DOM, user events",
         "Direct fetch() or API URLs"),
        ("React Router", BLUE,
         "Maps URLs (/article/:slug, /search?q=) to components.",
         "Location changes", "Navigation (Link, useNavigate)",
         "Fetch data or hold state"),
        ("API client (client.ts, news.ts)", PURPLE,
         "Single place for HTTP: URL building, headers, ApiError normalization.",
         "Typed params + AbortSignal", "fetch promise of typed JSON",
         "React state or rendering"),
        ("Custom hooks", PURPLE,
         "Reusable async-state (useApiResource) and head-tag (useSeoMeta) logic.",
         "Request fn + deps", "{data,error,loading,reload}",
         "Endpoint specifics"),
        ("Nginx", GREEN,
         "Edge: static assets, SPA fallback, /api proxy, security headers, login rate limit.",
         "Browser HTTP", "Static files / proxied requests",
         "Business logic"),
        ("FastAPI", ORANGE,
         "Routing, query validation, auth/CSRF deps, status codes, Pydantic serialization.",
         "HTTP requests", "JSON responses, 4xx/5xx",
         "Complex business rules"),
        ("SQLAlchemy", PURPLE,
         "Session per request, SQL generation, joinedload eager loading.",
         "select()/scalar() calls", "ORM objects",
         "HTTP/JSON awareness"),
        ("PostgreSQL", RED,
         "Durable storage, constraints (unique slug, FK), indexes, named volume.",
         "SQL", "Rows",
         "Anything above SQL"),
    ]
    x0, y0 = 0.45, 1.5
    colw = [2.5, 1.9, 3.0, 1.7, 1.9, 1.85]
    headers = ["Layer", "Responsibility", "Receives", "Sends", "Must NOT"]
    xs = [x0]
    for w in colw[:-1]:
        xs.append(xs[-1] + w)
    widths = colw

    for i, h in enumerate(headers):
        box(s, xs[i], y0, widths[i] - 0.08, 0.4, h, fill=NAVY, line=NAVY,
            color=WHITE, size=11, bold=True)
    y = y0 + 0.45
    rh = 0.62
    for name, color, resp, recv, send, notdo in rows:
        vals = [name, resp, recv, send, notdo]
        for i, v in enumerate(vals):
            fill = LGREY if i == 0 else WHITE
            sp = box(s, xs[i], y, widths[i] - 0.08, rh, "", fill=fill,
                     line=RGBColor(0xD5, 0xDA, 0xE2), shape=MSO_SHAPE.RECTANGLE)
            _set_text(sp.text_frame,
                      [(v, 9 if i == 0 else 8.5, color if i == 0 else DARK,
                        i == 0)],
                      align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE)
        y += rh + 0.02


# =====================================================================
# SLIDE 6 — Testing & verification
# =====================================================================
def slide_testing(prs):
    s = blank(prs, "Testing & Verification Evidence",
              "All results below were actually executed — not assumed.")
    cards = [
        ("Backend tests", "32 / 32 PASS", GREEN,
         "python -m unittest discover -s tests (apps/backend, .venv)\n"
         "Includes: article detail, draft→404, nullable content, search "
         "filtering, empty results, auth/CSRF/rate-limit, RSS SSRF guards"),
        ("Frontend lint", "0 warnings · 0 errors", GREEN,
         "npm run lint (oxlint)\nnpm run build → tsc -b && vite build — "
         "production bundle builds cleanly"),
        ("Docker", "config valid · healthy", GREEN,
         "docker compose config --quiet → OK\n"
         "mini-hacker-news-{frontend,backend,postgres} all 'healthy'"),
        ("Live API", "verified via curl", BLUE,
         "GET /api/v1/health → ok\n"
         "GET /api/v1/articles/<slug> → 200 ArticleDetail JSON\n"
         "?q=malware → 1 result · ?q=zzzznomatch → 0 results"),
        ("Browser", "verified interactively", BLUE,
         "Homepage renders 8 articles\n"
         "Article click → title/category/excerpt/author render\n"
         "Search 'malware' → result · 'zzzznomatch' → EmptyState\n"
         "Homepage debounced search filters live"),
        ("Security", "Phase 10C audited", PURPLE,
         "Independent audit: APPROVE WITH MINOR NOTES\n"
         "Trusted-proxy IP keying, nginx limit_req, prod docs gating,\n"
         "login Origin check, tightened CORS"),
    ]
    x, y, w, h = 0.45, 1.55, 6.0, 1.75
    for i, (t, res, col, det) in enumerate(cards):
        cx = x + (i % 2) * (w + 0.35)
        cy = y + (i // 2) * (h + 0.3)
        box(s, cx, cy, w, h, "", fill=WHITE, line=col)
        box(s, cx, cy, 0.14, h, "", fill=col, line=col,
            shape=MSO_SHAPE.RECTANGLE)
        textbox(s, cx + 0.3, cy + 0.12, w - 0.45, 0.35, t, size=13,
                color=DARK, bold=True)
        textbox(s, cx + 0.3, cy + 0.48, w - 0.45, 0.3, res, size=12,
                color=col, bold=True)
        textbox(s, cx + 0.3, cy + 0.82, w - 0.45, h - 0.95, det,
                size=9, color=GREY)


# =====================================================================
# SLIDE 7 — Live demo
# =====================================================================
def slide_demo(prs):
    s = blank(prs, "Live Demo — Exact URLs & Script",
              "Docker Compose stack at http://localhost:8080 (all containers healthy)")
    urls = [
        ("Homepage", "http://localhost:8080/", "8 published articles, categories, search"),
        ("Article detail", "http://localhost:8080/article/critical-security-vulnerability-puts-enterprise-systems-at-risk",
         "title · VULNERABILITIES · excerpt · Editorial Team · 5 min read"),
        ("Search — match", "http://localhost:8080/search?q=malware",
         "'1 ARTICLES' → malware distribution technique card"),
        ("Search — empty", "http://localhost:8080/search?q=zzzznomatch",
         "'No stories found' EmptyState"),
        ("Health API", "http://localhost:8080/api/v1/health",
         "{\"status\":\"ok\",\"database\":\"connected\"}"),
    ]
    y = 1.55
    for name, url, note in urls:
        box(s, 0.45, y, 12.45, 0.85, "", fill=WHITE, line=BLUE)
        textbox(s, 0.65, y + 0.08, 2.3, 0.7, name, size=12, color=NAVY, bold=True)
        textbox(s, 3.0, y + 0.08, 6.4, 0.7, url, size=10.5, color=BLUE)
        textbox(s, 9.5, y + 0.08, 3.3, 0.7, note, size=9.5, color=GREY)
        y += 0.98
    box(s, 0.45, 6.75, 12.45, 0.6,
        "Demo script: homepage → click first card (article flow) → type 'malware' in "
        "search box (debounce) → /search?q=zzzznomatch (empty state). "
        "Full runbook: docs/PRESENTATION_DEMO_GUIDE.md",
        fill=LGREEN, line=GREEN, color=DARK, size=10.5)


# =====================================================================
# SLIDE 8 — Conclusion
# =====================================================================
def slide_conclusion(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    box(s, 0, 0, 13.333, 7.5, "", fill=NAVY, line=NAVY, shape=MSO_SHAPE.RECTANGLE)
    textbox(s, 0.9, 0.9, 11.5, 0.6, "CONCLUSION", size=15,
            color=RGBColor(0x9D, 0xC3, 0xF0), bold=True)
    textbox(s, 0.9, 1.4, 11.5, 0.9,
            "A real full-stack application — verified end to end",
            size=30, color=WHITE, bold=True)
    pts = [
        ("The data path is real and short",
         "A click or keystroke travels Browser → Nginx → FastAPI → SQLAlchemy → "
         "PostgreSQL, and the response retraces it as typed JSON."),
        ("Correctness is enforced in layers",
         "SQL filters drafts (status='published'), Pydantic validates the "
         "response shape, the API client normalizes errors, React keys prevent "
         "stale renders."),
        ("Quality is demonstrated, not claimed",
         "32/32 backend tests, clean lint + production build, healthy Docker "
         "stack, and an independent security audit (APPROVE WITH MINOR NOTES)."),
        ("The architecture scales in understanding",
         "Every layer has one job — React renders, the API client owns HTTP, "
         "FastAPI owns the protocol, SQLAlchemy owns SQL, PostgreSQL owns data."),
    ]
    y = 2.7
    for t, d in pts:
        box(s, 0.9, y, 11.5, 0.95, "", fill=RGBColor(0x24, 0x35, 0x5C),
            line=RGBColor(0x3A, 0x50, 0x7A), shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        textbox(s, 1.15, y + 0.1, 11.0, 0.8,
                [(t + "  —  ", 13, WHITE, True), (d, 11, RGBColor(0xC9, 0xD6, 0xEA), False)])
        y += 1.08
    textbox(s, 0.9, 7.0, 11.5, 0.4,
            "Mini Hacker News · docs/CORE_ARTICLE_FLOW.md · docs/PRESENTATION_DEMO_GUIDE.md",
            size=11, color=RGBColor(0x9D, 0xC3, 0xF0), align=PP_ALIGN.CENTER)


def build_pptx(path):
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    slide_intro(prs)
    slide_architecture(prs)
    slide_article(prs)
    slide_article_arch(prs)
    slide_search(prs)
    slide_layers(prs)
    slide_testing(prs)
    slide_demo(prs)
    slide_conclusion(prs)
    prs.save(path)
    print("wrote", path)


# =====================================================================
# DOCX generation
# =====================================================================
def build_docx(path):
    from docx import Document
    from docx.shared import Pt as DPt, Inches as DInches, RGBColor as DRGB
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT

    doc = Document()
    st = doc.styles['Normal']
    st.font.name = 'Calibri'
    st.font.size = DPt(10.5)

    def h(text, level=1):
        doc.add_heading(text, level=level)

    def p(text, bold=False, italic=False):
        par = doc.add_paragraph()
        r = par.add_run(text)
        r.bold = bold
        r.italic = italic
        return par

    def code(text):
        par = doc.add_paragraph()
        r = par.add_run(text)
        r.font.name = 'Consolas'
        r.font.size = DPt(8.5)
        par.paragraph_format.left_indent = DInches(0.3)
        return par

    def table(headers, rows, widths=None):
        t = doc.add_table(rows=1, cols=len(headers))
        t.style = 'Light Grid Accent 1'
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, hd in enumerate(headers):
            cell = t.rows[0].cells[i]
            cell.text = hd
            for r in cell.paragraphs[0].runs:
                r.bold = True
                r.font.size = DPt(9.5)
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = str(v)
                for r in cells[i].paragraphs[0].runs:
                    r.font.size = DPt(9.5)
        return t

    # ---------- Title ----------
    title = doc.add_heading('Mini Hacker News — Technical Architecture & Flow Guide', 0)
    p('Detailed internal documentation of the Article Click and Search user '
      'flows, the system architecture, layer responsibilities, and verification '
      'evidence. Companion to docs/CORE_ARTICLE_FLOW.md and '
      'docs/PRESENTATION_DEMO_GUIDE.md.')
    p('Prepared for a senior-level technical presentation. All function names, '
      'endpoints, file paths, and test results were verified against the actual '
      'repository — nothing below is invented.', italic=True)

    # ---------- 1. Overview ----------
    h('1. Project Overview')
    p('Mini Hacker News is an independent cybersecurity news MVP: a public '
      'reading experience (homepage, article pages, categories, search) backed '
      'by an admin CMS (articles, categories, RSS ingestion). It demonstrates a '
      'complete full-stack request path from browser to PostgreSQL and back.')
    table(['Layer', 'Technology'], [
        ['Frontend', 'React 19, TypeScript, Vite 8, React Router 7, react-markdown 10, oxlint'],
        ['Edge / proxy', 'Nginx (serves SPA, proxies /api, security headers, login rate limit)'],
        ['API', 'FastAPI (Python 3.14), Pydantic v2, Uvicorn'],
        ['ORM / migrations', 'SQLAlchemy 2.1, Alembic, psycopg 3'],
        ['Database', 'PostgreSQL 16 (Docker, named volume postgres_data)'],
        ['Auth', 'Argon2 (pwdlib), HS256 JWT in HttpOnly cookie, CSRF Origin checks'],
        ['Tests', 'Python unittest (in-process ASGI), oxlint + tsc build'],
    ])

    # ---------- 2. Architecture ----------
    h('2. Complete Architecture')
    p('Request flows downward through each layer; responses return upward. The '
      'backend container has NO published host port — the API is reachable '
      'only through Nginx (or the Vite dev proxy in local development).')
    code('''Browser/Visitor
   │  GET /  or  GET /api/v1/*
   ▼
React SPA (static build)  ◄── served by ──  Nginx :80 → host :8080
   │  fetch('/api/v1/...')                     │ proxy_pass + X-Real-IP/XFF
   ▼                                          ▼
apiRequest (client.ts) ─────────────────► FastAPI :8000 (internal)
                                              │ get_db → Session
                                              ▼
                                        SQLAlchemy ORM ──► PostgreSQL 16
                                              ▲
                                        migrate (one-shot alembic upgrade head)

Response path reverses: PostgreSQL → SQLAlchemy → FastAPI (Pydantic JSON)
→ Nginx → apiRequest → useApiResource → React render.''')
    p('Mermaid source (render with any Mermaid viewer):', bold=True)
    code('''flowchart LR
    Browser([Visitor]) -->|"/ static + SPA fallback"| Nginx["frontend container<br/>nginx :80 → host :8080"]
    Browser -->|"/api/v1/*"| Nginx
    Nginx -->|"proxy_pass + X-Real-IP/XFF"| FastAPI["backend container<br/>FastAPI/Uvicorn :8000 (internal)"]
    FastAPI -->|"select/joinedload"| SA[SQLAlchemy ORM]
    SA --> PG[("postgres:16-alpine<br/>named volume postgres_data")]
    PG --> SA --> FastAPI -->|"ArticleDetail JSON"| Nginx --> Browser
    Migrate["migrate (one-shot)<br/>alembic upgrade head"] --> PG''')

    # ---------- 3-5. Article click ----------
    h('3. Scenario 1 — Article Click: Sequence')
    p('User clicks an article card on the homepage and lands on a fully '
      'rendered article page.')
    table(['#', 'From → To', 'Message'], [
        ['1', 'User → ArticleCard', 'click card → <Link to="/article/:slug">'],
        ['2', 'ArticleCard → React Router', 'client-side navigation'],
        ['3', 'Router → ArticlePage', 'render; useParams() extracts slug'],
        ['4', 'ArticlePage → useApiResource', 'fetchArticleBySlug(slug, signal)'],
        ['5', 'useApiResource → apiRequest', 'AbortController + dep key [slug]'],
        ['6', 'apiRequest → Nginx', "fetch GET /api/v1/articles/{slug}"],
        ['7', 'Nginx → FastAPI', 'proxy_pass http://backend:8000 + X-Real-IP/XFF/Host'],
        ['8', 'FastAPI → SQLAlchemy', "get_article: select(Article).options(joinedload(category)).where(slug=…, status='published')"],
        ['9', 'SQLAlchemy → PostgreSQL', 'SELECT articles JOIN categories WHERE slug=? AND status=?'],
        ['10', 'PostgreSQL → SQLAlchemy', 'article row + category row (or none)'],
        ['11', 'SQLAlchemy → FastAPI', 'Article ORM instance'],
        ['12', 'FastAPI → Nginx', '200 ArticleDetail JSON — or 404 "Article not found"'],
        ['13', 'Nginx → apiRequest', 'JSON response body'],
        ['14', 'apiRequest → useApiResource', 'typed ArticleDetail (or ApiError)'],
        ['15', 'useApiResource → ArticlePage', 'setResult → re-render'],
        ['16', 'ArticlePage → User', 'title, MarkdownContent/excerpt, category, author, read time'],
    ])
    p('Mermaid sequence source:', bold=True)
    code('''sequenceDiagram
    actor U as User
    participant C as ArticleCard
    participant R as React Router
    participant P as ArticlePage
    participant H as useApiResource
    participant A as apiRequest
    participant N as Nginx
    participant F as FastAPI get_article
    participant S as SQLAlchemy
    participant D as PostgreSQL
    U->>C: click article card
    C->>R: navigate /article/:slug
    R->>P: render with useParams slug
    P->>H: fetchArticleBySlug(slug, signal)
    H->>A: GET /api/v1/articles/:slug
    A->>N: fetch (same-origin)
    N->>F: proxy_pass + X-Real-IP/XFF/Host
    F->>S: select Article joinedload category WHERE slug,status=published
    S->>D: SELECT ... FROM articles JOIN categories
    D-->>S: row(s)
    S-->>F: Article ORM object
    F-->>N: 200 ArticleDetail JSON (or 404)
    N-->>A: JSON
    A-->>H: typed ArticleDetail
    H->>P: setResult → rerender
    P->>U: title, MarkdownContent/excerpt, meta, footer''')

    h('4. Article Click — Request Flow Explained')
    p('1. HomePage renders article cards from GET /api/v1/articles '
      '(list_articles, apps/backend/app/api/v1/articles.py:16). Each card is an '
      'ArticleCard (apps/frontend/src/components/ui/ArticleCard.tsx) whose root '
      'is a React Router <Link to={`/article/${article.slug}`}> (line 11-12).')
    p('2. Clicking navigates client-side — no full page reload. React Router '
      '(App.tsx:20, <Route path="/article/:slug">) mounts ArticlePage; the '
      'browser URL changes to /article/<slug>. Nginx is not involved in '
      'navigation — its SPA fallback (nginx.conf:56-59, try_files … '
      '/index.html) only matters on hard refresh/first load.')
    p('3. ArticlePage (pages/ArticlePage.tsx:14) reads the slug via '
      'useParams() and calls useApiResource((signal) => '
      'fetchArticleBySlug(slug, signal), [slug]) (lines 17-26).')
    p('4. fetchArticleBySlug (api/news.ts:37-45) URL-encodes the slug and calls '
      'apiRequest<ArticleDetail>(`/api/v1/articles/${slug}`, {signal}). '
      'apiRequest (api/client.ts:19-56) issues fetch() with Accept/Content-Type '
      'JSON headers, maps non-2xx responses to ApiError(status, detail), and '
      'returns parsed JSON.')
    p('5. Because the URL is relative, the request is same-origin: in the Docker '
      'deployment it hits nginx location /api/ (nginx.conf:38-46), which '
      'proxy_passes to http://backend:8000 and sets X-Real-IP, '
      'X-Forwarded-For, Host. In local dev it hits the Vite proxy '
      '(vite.config.ts → VITE_API_PROXY_TARGET, default 127.0.0.1:8001).')
    p('6. FastAPI routes GET /api/v1/articles/{slug} to get_article '
      '(articles.py:74-90). It runs ONE query: select(Article).options('
      'joinedload(Article.category)).where(Article.slug == slug, '
      'Article.status == "published") through the get_db session '
      '(core/database.py:26). Drafts and unknown slugs are excluded by the '
      'WHERE clause itself.')
    p('7. PostgreSQL returns the articles row joined to categories. SQLAlchemy '
      'hydrates an Article ORM object (models/article.py); the endpoint '
      'returns ArticleDetail.model_validate(article) — Pydantic '
      '(schemas/article.py:25-28, from_attributes) produces the JSON shape. '
      'Missing/draft → HTTPException 404 "Article not found".')

    h('5. Article Click — Response Flow Explained')
    p('1. FastAPI serializes ArticleDetail → JSON and returns 200 through '
      'Uvicorn → nginx → browser. Example verified live: {"id":1,"title":"'
      'Critical security vulnerability…","slug":"…","excerpt":"…",'
      '"category":{"id":2,"name":"Vulnerabilities","slug":"vulnerabilities"},'
      '"content":null,…}')
    p('2. apiRequest returns the typed object; useApiResource stores '
      '{key, nonce, data, error} and guards against stale responses via the '
      'depsKey+nonce check (useApiResource.ts:69-73), so a slow earlier '
      'request can never overwrite newer state.')
    p('3. ArticlePage re-renders: loading → LoadingState; error → EmptyState '
      '(404 is intentionally swallowed by onError returning true → "Article '
      'not found"); success → article markup: theme/icon art, category name, '
      'formatRelativeTime(published_at), <h1> title, MarkdownContent for '
      'content with excerpt fallback when content is NULL (lines 115-119), '
      'author + read_time footer.')
    p('4. Side effects: useSeoMeta (ArticlePage.tsx:32-40) sets document.title '
      'to "<title> — Mini Hacker News", meta description, OG/Twitter tags, and '
      'canonical URL; ErrorBoundary (App.tsx:17, keyed by pathname) catches '
      'render errors with a recovery UI.')

    # ---------- 6-8. Search ----------
    h('6. Scenario 2 — Search: Sequence')
    p('Search has TWO entry points sharing ONE endpoint '
      '(GET /api/v1/articles with ?q=): the homepage live-filter input '
      '(HomePage.tsx:184-208, 350 ms debounce at lines 54-57) and the dedicated '
      '/search?q= page (SearchPage.tsx).')
    table(['#', 'From → To', 'Message'], [
        ['1', 'User → HomePage input', 'type query (or visit /search?q=…)'],
        ['2', 'input → debounce', 'onChange → setSearch; 350 ms timer → debouncedSearch'],
        ['3', 'debounce → useApiResource', 'deps [page, debouncedSearch] change → abort previous request'],
        ['4', 'useApiResource → fetchArticles', 'GET /api/v1/articles?page=1&page_size=4&q=…'],
        ['5', 'fetchArticles → Nginx → FastAPI', 'list_articles (articles.py:16) validates Query params'],
        ['6', 'FastAPI → SQLAlchemy', "filters: status='published' AND (title ILIKE '%q%' OR excerpt ILIKE '%q%')"],
        ['7', 'SQLAlchemy → PostgreSQL', 'COUNT + SELECT … ORDER BY published_at DESC, id DESC LIMIT/OFFSET'],
        ['8', 'PostgreSQL → FastAPI', 'matching published rows only — drafts never match'],
        ['9', 'FastAPI → apiRequest → hook → page', 'ArticleListResponse {items,total,page,page_size,total_pages,featured}'],
        ['10', 'Page → User', 'results → ArticleCard[]  |  zero → EmptyState "No stories found"'],
    ])
    p('Mermaid sequence source:', bold=True)
    code('''sequenceDiagram
    actor U as Visitor
    participant I as Search input (HomePage)
    participant D as debounce (350ms)
    participant H as useApiResource
    participant A as fetchArticles/apiRequest
    participant N as Nginx / Vite proxy
    participant F as FastAPI list_articles
    participant S as SQLAlchemy
    participant DB as PostgreSQL
    participant P as SearchPage / HomePage
    U->>I: type "malware"
    I->>D: onChange → setSearch
    Note over D: 350ms timer (cancelled on each keystroke)
    D->>H: deps change → abort previous, refetch
    H->>A: GET /api/v1/articles?page=1&page_size=4&q=malware
    A->>N: fetch
    N->>F: proxy /api/v1/articles?q=...
    F->>S: count + select published WHERE title/excerpt ILIKE
    S->>DB: SELECT ... FROM articles LEFT JOIN categories
    DB-->>S: matching rows
    S-->>F: Article list
    F-->>N: 200 ArticleListResponse {items,total,...}
    N-->>A: JSON
    A-->>H: data
    H->>P: rerender
    P->>U: ArticleCard list or EmptyState''')

    h('7. Search — Request Flow Explained')
    p('Typing fires onChange → changeSearch sets search and resets '
      'page=1 (HomePage.tsx:75-78). A 350 ms setTimeout copies search to '
      'debouncedSearch (lines 54-57) — rapid keystrokes cancel the pending '
      'timer, so N keystrokes produce ONE request. The articles '
      'useApiResource depends on [page, debouncedSearch.trim()], so its effect '
      're-runs: it aborts any in-flight fetch via AbortController '
      '(useApiResource.ts:39,64) and calls fetchArticles({q: …, pageSize:4}). '
      'On /search?q=, SearchPage reads the query from useSearchParams '
      '(SearchPage.tsx:12-13) and fetches with pageSize:50 — no debounce '
      'needed because the URL already carries the final term.')
    h('8. Search — Response Flow Explained')
    p('Backend: list_articles (articles.py:16-71) validates page>=1, '
      '1<=page_size<=50, q 1–200 chars; builds filters = [status==published] '
      'plus or_(title.ilike, excerpt.ilike) when q is non-blank (whitespace-only '
      'q is ignored — verified by test). It runs a COUNT query for total/'
      'total_pages, then a joinedload(category) SELECT ordered '
      'published_at DESC, id DESC with LIMIT/OFFSET. The featured article is '
      'only fetched on unfiltered page 1 (lines 49-60).')
    p('Response: ArticleListResponse JSON travels back through nginx to '
      'apiRequest, which returns typed data; the hook stores it and the page '
      're-renders. Outcomes: matches → ArticleCard list (SearchPage.tsx:64-69); '
      'zero matches → EmptyState "No stories found" (lines 70-81); fetch '
      'failure → "Search failed" EmptyState (lines 56-63); homepage additionally '
      'dedupes the featured article from the visible list (HomePage.tsx:43-48) '
      'and shows Pagination when total_pages > 1.')

    # ---------- 9. Layers ----------
    h('9. Layer Responsibilities')
    table(['Layer', 'Responsibility', 'Receives → Sends', 'Must NOT'], [
        ['React pages/components', 'Render UI from typed JSON; own view state',
         'JSON via hooks → JSX/DOM + events', 'fetch() or API URLs'],
        ['React Router', 'URL ↔ component mapping', 'location → navigation',
         'data fetching or state'],
        ['API client (client.ts, news.ts)', 'All HTTP: URLs, headers, ApiError',
         'params+signal → typed JSON', 'React state/rendering'],
        ['Custom hooks', 'useApiResource fetch-state; useSeoMeta head tags',
         'request fn+deps → {data,error,loading}', 'endpoint specifics'],
        ['Nginx', 'Static assets, SPA fallback, /api proxy, headers, login limit',
         'browser HTTP → files/proxied req', 'business logic'],
        ['FastAPI', 'Routing, validation, auth/CSRF deps, status codes, serialization',
         'HTTP → JSON/4xx/5xx', 'complex business rules'],
        ['SQLAlchemy', 'Session lifecycle, SQL generation, eager loading',
         'select() → ORM objects', 'HTTP/JSON awareness'],
        ['PostgreSQL', 'Durable rows, constraints, indexes, named volume',
         'SQL → rows', 'anything above SQL'],
    ])

    # ---------- 10. Source references ----------
    h('10. Source References')
    table(['Concern', 'File', 'Key lines'], [
        ['Article detail endpoint', 'apps/backend/app/api/v1/articles.py', 'get_article L74-90; list_articles L16-71'],
        ['Article ORM model', 'apps/backend/app/models/article.py', 'Article L14-45; category rel L44'],
        ['Response schemas', 'apps/backend/app/schemas/article.py', 'ArticleDetail L25-28'],
        ['DB session', 'apps/backend/app/core/database.py', 'get_db L26-32'],
        ['Nginx proxy + fallback', 'apps/frontend/nginx.conf', '/api/ L38-46; SPA L56-59; login limit L25-35'],
        ['Frontend article page', 'apps/frontend/src/pages/ArticlePage.tsx', 'useApiResource L17-26; render L97-130'],
        ['Search page', 'apps/frontend/src/pages/SearchPage.tsx', 'useSearchParams L12; fetch L15-22'],
        ['Homepage + debounce', 'apps/frontend/src/pages/HomePage.tsx', 'debounce L54-57; fetch L29-39'],
        ['API client', 'apps/frontend/src/api/client.ts', 'apiRequest L19-56'],
        ['Article API module', 'apps/frontend/src/api/news.ts', 'fetchArticleBySlug L37-45; fetchArticles L9-35'],
        ['Fetch hook', 'apps/frontend/src/hooks/useApiResource.ts', 'abort/stale guard L34-77'],
        ['Routing', 'apps/frontend/src/App.tsx', '/article/:slug L20; /search L22'],
        ['Card link', 'apps/frontend/src/components/ui/ArticleCard.tsx', 'Link L11-12'],
        ['Vite dev proxy', 'apps/frontend/vite.config.ts', 'VITE_API_PROXY_TARGET'],
    ])

    # ---------- 11. Testing ----------
    h('11. Testing & Verification Evidence')
    p('Executed during Phase 11B (all actually run, not assumed):', bold=True)
    table(['Check', 'Command', 'Result'], [
        ['Backend tests', r'cd apps\backend; ..\..\.venv\Scripts\python.exe -m unittest discover -s tests',
         '32/32 PASS (incl. article detail, draft→404, nullable content, search, empty results, auth/CSRF, RSS SSRF)'],
        ['Frontend lint', 'cd apps\\frontend; npm run lint', '0 warnings, 0 errors (oxlint)'],
        ['Frontend build', 'npm run build', 'tsc -b && vite build — success, 0 errors'],
        ['Compose validation', 'docker compose config --quiet', 'valid'],
        ['Container health', 'docker compose ps', 'frontend/backend/postgres all healthy'],
        ['Live API', 'curl http://localhost:8080/api/v1/...', 'health ok; article 200; q=malware →1; q=zzzznomatch →0'],
        ['Browser', 'interactive check via browser tabs', 'homepage, article page, search results, empty state, debounced filter — all verified'],
    ])
    p('Not verified: the VITE_API_PROXY_TARGET dev-proxy path is documented but '
      'was not exercised live; no frontend automated test framework exists.')

    # ---------- 12. Limitations ----------
    h('12. Known Limitations & Fallback Behavior')
    for t in [
        'SPA SEO: meta tags are client-side only; non-JS crawlers see generic HTML. No sitemap.',
        'Article content may be NULL → excerpt fallback (ArticlePage.tsx:115-119).',
        'Drafts are invisible by SQL filter, not by post-processing — intentional.',
        'Slug renames break old links (no redirect table).',
        'In-memory login rate limiter resets on restart (single-instance OK).',
        'RSS ingestion is manual; no scheduler. HTTPS/domain not configured.',
        'No frontend automated tests — lint + build + manual/API verification only.',
    ]:
        doc.add_paragraph(t, style='List Bullet')

    # ---------- 13. Talking points ----------
    h('13. Presentation Talking Points')
    for t in [
        '"Every pixel is backed by a real row: one SQL query with joinedload returns article + category in a single round trip."',
        '"Drafts never reach the UI — the WHERE clause excludes them before serialization."',
        '"The API client is the only place that knows URLs; ApiError normalizes every failure."',
        '"useApiResource aborts stale requests, so fast typing can never show outdated results."',
        '"Nginx is a pure edge: static files, SPA fallback, /api proxy, headers, login rate limit — zero business logic."',
        '"Security is layered: Argon2, HttpOnly JWT, CSRF Origin checks, per-IP rate limits, SSRF guards on RSS."',
        '"Verified, not claimed: 32 backend tests, clean build, healthy containers, live browser demo."',
    ]:
        doc.add_paragraph(t, style='List Bullet')

    doc.save(path)
    print('wrote', path)


if __name__ == '__main__':
    build_pptx(os.path.join(HERE, 'Mini_Hacker_News_Technical_Presentation.pptx'))
    build_docx(os.path.join(HERE, 'Mini_Hacker_News_Architecture_and_Flow_Guide.docx'))
