"""Build the AEB validation defence deck (French, 16:9).

Follows the 6-point plan:
  1 Cas etudie
  2 Les 9 exigences testees
  3 Analyse de risques et niveaux ASIL
  4 Tracabilite et jeu de tests
  5 Resultats de simulation
  6 Conclusion et limites

Usage:  python scripts/build_aeb_presentation.py
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "presentation" / "AEB_Soutenance.pptx"
OUT.parent.mkdir(parents=True, exist_ok=True)

# ---- palette -------------------------------------------------------------
NAVY = RGBColor(0x0B, 0x2A, 0x4A)
NAVY2 = RGBColor(0x14, 0x3E, 0x63)
STEEL = RGBColor(0x6C, 0x93, 0xB5)
STEEL_L = RGBColor(0xA9, 0xC2, 0xD6)
BG = RGBColor(0xEE, 0xF4, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT = RGBColor(0x1B, 0x2B, 0x3A)
MUTED = RGBColor(0x5A, 0x6B, 0x7B)
GREEN = RGBColor(0x1E, 0x8E, 0x3E)
RED = RGBColor(0xC0, 0x39, 0x2B)
ROW = RGBColor(0xE2, 0xEC, 0xF3)

W, H = 13.333, 7.5
FONT = "Calibri"
TOTAL = 9


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def rect(slide, x, y, w, h, color, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.5)
    s.shadow.inherit = False
    return s


def text(slide, x, y, w, h, s, size, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False, spacing=1.0):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = s
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = FONT
    r.font.color.rgb = color
    return tb


def bullets(slide, x, y, w, h, items, size=17, color=TEXT, spacing=8):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    first = True
    for item in items:
        if isinstance(item, tuple):
            txt, lvl = item
        else:
            txt, lvl = item, 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(spacing)
        p.level = lvl
        mark = "•  " if lvl == 0 else "–  "
        r = p.add_run()
        r.text = mark + txt
        r.font.size = Pt(size - (2 if lvl else 0))
        r.font.name = FONT
        r.font.color.rgb = color if lvl == 0 else MUTED
        if lvl == 0:
            r.font.bold = False
    return tb


def footer(slide, n, section=""):
    rect(slide, 0.5, 7.02, 12.33, 0.02, STEEL_L)
    text(slide, 0.5, 7.08, 8, 0.3, "Soutenance AEB — Validation des tests de développement",
         10, MUTED)
    text(slide, 11.3, 7.08, 1.5, 0.3, f"{n} / {TOTAL}", 10, MUTED, align=PP_ALIGN.RIGHT)


def section(prs, n, title, page):
    slide = blank(prs)
    bg(slide, BG)
    rect(slide, 0.0, 0.0, 0.16, H, NAVY)
    # corner bracket
    rect(slide, 0.55, 0.42, 3.6, 0.06, NAVY)
    rect(slide, 0.55, 0.42, 0.06, 0.55, NAVY)
    text(slide, 0.8, 0.55, 9.5, 0.8, title, 30, NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 10.6, 0.55, 2.2, 0.8, f"{n:02d}", 34, STEEL, bold=True,
         align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, 0.8, 1.38, 2.0, 0.05, STEEL)
    footer(slide, page)
    return slide


def set_cell(cell, s, size, color=TEXT, bold=False, fill=None, align=PP_ALIGN.LEFT):
    cell.text = ""
    tf = cell.text_frame
    tf.word_wrap = True
    cell.margin_left = Inches(0.07)
    cell.margin_right = Inches(0.07)
    cell.margin_top = Inches(0.02)
    cell.margin_bottom = Inches(0.02)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = s
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = FONT
    r.font.color.rgb = color
    if fill is None:
        cell.fill.background()
    else:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill


def table(slide, headers, rows, x, y, w, col_w, row_h=0.46, fs=11, header_fs=11):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y),
                                   Inches(w), Inches(row_h * (len(rows) + 1)))
    tbl = shape.table
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Inches(cw)
    for i in range(len(rows) + 1):
        tbl.rows[i].height = Inches(row_h)
    for j, hd in enumerate(headers):
        set_cell(tbl.cell(0, j), hd, header_fs, WHITE, bold=True, fill=NAVY,
                 align=PP_ALIGN.CENTER if j not in (1,) else PP_ALIGN.LEFT)
    for i, row in enumerate(rows, start=1):
        fill = ROW if i % 2 else WHITE
        for j, val in enumerate(row):
            set_cell(tbl.cell(i, j), str(val), fs, TEXT,
                     fill=fill,
                     align=PP_ALIGN.CENTER if j in (0, 2, 3, 4, 5, 6) and len(str(val)) < 12 else PP_ALIGN.LEFT)
    return tbl


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    # ---------------- slide 1 : title ----------------
    s = blank(prs)
    bg(s, NAVY)
    rect(s, 0.0, 0.0, W, 0.14, STEEL)
    rect(s, 0.0, H - 0.14, W, 0.14, STEEL)
    text(s, 1.0, 1.15, 11.3, 0.4, "SOUTENANCE  ·  NOVEMBRE 2026", 15, STEEL_L, bold=True)
    text(s, 1.0, 1.75, 11.3, 2.1,
         "Validation des tests de développement\nlogiciel d'un calculateur AEB",
         40, WHITE, bold=True, spacing=0.95)
    rect(s, 1.0, 3.95, 3.2, 0.06, STEEL)
    text(s, 1.0, 4.2, 11.3, 0.5, "ISO 26262 (Safety)   ·   ISO/SAE 21434 (Cybersécurité)",
         19, STEEL_L)
    text(s, 1.0, 4.75, 11.3, 0.5, "Simulateur Python d'un calculateur d'urgence autonome (AEB)",
         16, RGBColor(0xC7, 0xD8, 0xE6))
    text(s, 1.0, 5.85, 11.3, 0.4, "Eya Elloumi, Chaima Eltaief, Chayma Hajlaoui",
         15, WHITE, bold=True)
    footer(s, 1)

    # ---------------- slide 2 : PLAN ----------------
    s = blank(prs)
    bg(s, BG)
    # decorative brackets
    rect(s, 0.55, 0.5, 4.6, 0.07, NAVY)
    rect(s, 0.55, 0.5, 0.07, 1.0, NAVY)
    rect(s, 0.55, 0.5, 0.07, 0.07, NAVY)
    rect(s, 7.9, 6.35, 4.6, 0.07, NAVY)
    rect(s, 12.43, 5.35, 0.07, 1.07, NAVY)
    text(s, 0.95, 0.62, 6.0, 0.9, "PLAN", 44, NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)

    items = [
        ("1", "CAS ÉTUDIÉ"),
        ("2", "LES 9 EXIGENCES\nTESTÉES"),
        ("3", "ANALYSE DE RISQUES\nET NIVEAUX ASIL"),
        ("4", "TRAÇABILITÉ ET\nJEU DE TESTS"),
        ("5", "RÉSULTATS DE\nSIMULATION"),
        ("6", "CONCLUSION ET\nLIMITES"),
    ]
    start_x, y, dw, dh, gap = 0.55, 2.25, 1.95, 2.55, 0.13
    for i, (num, label) in enumerate(items):
        x = start_x + i * (dw + gap)
        color = STEEL if i % 2 == 0 else NAVY
        shape_type = getattr(MSO_SHAPE, "HOME_PLATE", MSO_SHAPE.PENTAGON) if i == 5 else MSO_SHAPE.DIAMOND
        sh = s.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(dw), Inches(dh))
        sh.fill.solid()
        sh.fill.fore_color.rgb = color
        sh.line.color.rgb = WHITE
        sh.line.width = Pt(2)
        sh.shadow.inherit = False
        tf = sh.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, m, Inches(0.03))
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = num
        r.font.size = Pt(20); r.font.bold = True; r.font.name = FONT; r.font.color.rgb = WHITE
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = label
        r2.font.size = Pt(8.5); r2.font.bold = True; r2.font.name = FONT; r2.font.color.rgb = WHITE
    footer(s, 2)

    # ---------------- slide 3 : 1 Cas étudié ----------------
    s = section(prs, 1, "Cas étudié", 3)
    # flow
    labels = [("CAPTEUR", "distance · vitesse", STEEL),
              ("DÉCISION", "aeb_decision()", NAVY),
              ("ACTIONNEUR", "ordre de freinage", STEEL)]
    x = 0.9
    for i, (t1, t2, col) in enumerate(labels):
        bx = rect(s, x, 1.75, 2.55, 1.05, col, line=WHITE,
                  shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        tf = bx.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = t1; r.font.size = Pt(14); r.font.bold = True
        r.font.color.rgb = WHITE; r.font.name = FONT
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = t2; r2.font.size = Pt(11)
        r2.font.color.rgb = WHITE; r2.font.name = FONT
        if i < 2:
            text(s, x + 2.58, 2.02, 0.7, 0.5, "→", 26, NAVY, bold=True)
        x += 3.4

    # outputs chips
    outputs = [("FREINER", GREEN), ("REJETER", RED), ("MODE_DEGRADE", RGBColor(0xB9, 0x6A, 0x00)), ("RAS", MUTED)]
    text(s, 0.9, 3.05, 6, 0.35, "Sorties possibles du calculateur", 13, MUTED, bold=True)
    x = 0.9
    for name, col in outputs:
        chip = rect(s, x, 3.42, 1.75, 0.42, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        tf = chip.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = name; r.font.size = Pt(11); r.font.bold = True
        r.font.color.rgb = WHITE; r.font.name = FONT
        x += 1.95

    bullets(s, 0.9, 4.25, 5.9, 2.4, [
        "La fonction AEB reçoit la distance et la vitesse, décide s'il faut freiner, puis envoie un ordre de freinage.",
        "Simulée en Python par aeb_decision(), qui renvoie FREINER, REJETER, MODE_DEGRADE ou RAS.",
        "Seuils (hypothèses) : TTC 1,5 s · distance max 300 m · vitesse max 80 m/s.",
    ], size=15)
    panel = rect(s, 7.1, 4.2, 5.3, 2.35, WHITE, line=STEEL_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 7.35, 4.35, 4.8, 0.4, "PÉRIMÈTRE", 14, NAVY, bold=True)
    bullets(s, 7.35, 4.8, 4.85, 1.6, [
        "Logiciel de décision uniquement.",
        "BMW : constructeur de référence, aucune donnée interne.",
        "Hors périmètre : matériel, capteurs réels, certification.",
    ], size=13)

    # ---------------- slide 4 : 2 Exigences ----------------
    s = section(prs, 2, "Les 9 exigences testées", 4)
    headers = ["ID", "Type", "Exigence", "Tests"]
    rows = [
        ("SAF-01", "Safety", "Freiner si le TTC est ≤ 1,5 s (collision imminente)", "DEV-01, 09, 10"),
        ("SAF-02", "Safety", "Distance absente, négative ou invalide → MODE_DEGRADE", "DEV-02, 03"),
        ("SAF-03", "Safety", "Panne capteur détectée → MODE_DEGRADE", "DEV-04"),
        ("SAF-04", "Safety", "Vitesse nulle → aucune action (RAS)", "DEV-07"),
        ("SAF-05", "Safety", "Calcul ASIL valide (S, E, C) et rejet des valeurs hors domaine", "DEV-11 à 14"),
        ("SAF-06", "Safety", "Calcul des paramètres : TTC, décélération, distance d'arrêt, collision évitable", "DEV-15 à 17"),
        ("SEC-01", "Security", "Commande non authentifiée → REJETER", "DEV-05"),
        ("SEC-02", "Security", "Distance hors limites (> 300 m) → REJETER", "DEV-06"),
        ("SEC-03", "Security", "Vitesse hors limites (< 0 ou > 80 m/s) → REJETER", "DEV-08"),
    ]
    table(s, headers, rows, 0.9, 1.6, 11.6, [1.25, 1.25, 7.0, 2.1], row_h=0.44, fs=11,
          header_fs=11.5)
    text(s, 0.9, 6.5, 11.6, 0.4,
         "6 exigences de sûreté (SAF) et 3 exigences de cybersécurité (SEC) — chacune est couverte par au moins un test.",
         11.5, MUTED, italic=True)

    # ---------------- slide 5 : 3 ASIL ----------------
    s = section(prs, 3, "Analyse de risques et niveaux ASIL", 5)
    headers = ["Événement", "Description", "S", "E", "C", "ASIL", "Exigences"]
    rows = [
        ("HE-01", "Absence de freinage alors qu'une collision est imminente", "3", "2", "3", "B", "SAF-01"),
        ("HE-02", "Freinage d'urgence non voulu (fausse activation)", "3", "4", "2", "C", "SAF-02, 03, 04"),
        ("HE-03", "Freinage déclenché par une commande non authentifiée", "3", "3", "2", "B", "SEC-01, 02, 03"),
    ]
    tbl = table(s, headers, rows, 0.9, 1.6, 11.6, [1.1, 6.1, 0.6, 0.6, 0.6, 0.9, 1.7],
                row_h=0.62, fs=11.5, header_fs=12)
    for i, asil in enumerate(["B", "C", "B"], start=1):
        set_cell(tbl.cell(i, 5), asil, 14, WHITE, bold=True,
                 fill=NAVY2 if asil == "C" else STEEL, align=PP_ALIGN.CENTER)
    bullets(s, 0.9, 4.15, 6.1, 2.5, [
        "Détermination selon ISO 26262-3 : gravité S, exposition E, contrôlabilité C.",
        ("S3 · E4 · C3 = D ; S1 · E1 · C1 = QM ; S2 · E4 · C2 = B.", 1),
        "6 exigences Safety (SAF-01 → 06) et 3 exigences Security (SEC-01 → 03).",
    ], size=14)
    panel = rect(s, 7.2, 4.05, 5.2, 2.5, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 7.45, 4.2, 4.7, 0.4, "OBJECTIFS DE SÉCURITÉ", 13, STEEL_L, bold=True)
    text(s, 7.45, 4.62, 4.75, 0.55, "SG-01  Éviter tout freinage non voulu", 15, WHITE, bold=True)
    text(s, 8.35, 5.12, 3.9, 0.35, "niveau ASIL C", 13, STEEL_L)
    text(s, 7.45, 5.5, 4.75, 0.55, "SG-02  Freiner si collision imminente", 15, WHITE, bold=True)
    text(s, 8.35, 6.0, 3.9, 0.35, "niveau ASIL B", 13, STEEL_L)

    # ---------------- slide 6 : 4 Traçabilité ----------------
    s = section(prs, 4, "Traçabilité et jeu de tests", 6)
    stats = [("9", "exigences"), ("17", "tests DEV-01 → DEV-17"), ("0", "trou de couverture")]
    x = 0.9
    for val, lab, in stats:
        c = rect(s, x, 1.65, 3.55, 1.15, STEEL if val != "0" else GREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        tf = c.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = val; r.font.size = Pt(30); r.font.bold = True
        r.font.color.rgb = WHITE; r.font.name = FONT
        r2 = p.add_run(); r2.text = "   " + lab; r2.font.size = Pt(13); r2.font.bold = True
        r2.font.color.rgb = WHITE; r2.font.name = FONT
        x += 3.75

    left = [
        "SAF-01  →  DEV-01, 09, 10",
        "SAF-02  →  DEV-02, 03",
        "SAF-03  →  DEV-04",
        "SAF-04  →  DEV-07",
        "SAF-05  →  DEV-11 à 14",
    ]
    right = [
        "SAF-06  →  DEV-15 à 17",
        "SEC-01  →  DEV-05",
        "SEC-02  →  DEV-06",
        "SEC-03  →  DEV-08",
    ]
    text(s, 0.9, 3.15, 5, 0.4, "MATRICE DE TRAÇABILITÉ", 13, NAVY, bold=True)
    bullets(s, 0.9, 3.55, 5.6, 2.6, left, size=15, spacing=7)
    bullets(s, 6.7, 3.55, 5.6, 2.6, right, size=15, spacing=7)
    panel = rect(s, 0.9, 6.05, 11.6, 0.75, WHITE, line=STEEL_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 1.15, 6.2, 11.1, 0.5,
         "Aucune exigence sans test, aucun test sans exigence.  Deux scripts : test_aeb.py (DEV-01→10) et test_hara.py (DEV-11→17).",
         13, TEXT)

    # ---------------- slide 7 : 5 Résultats ----------------
    s = section(prs, 5, "Résultats de simulation", 7)
    circle = rect(s, 0.95, 1.7, 2.6, 2.6, GREEN, shape=MSO_SHAPE.OVAL)
    tf = circle.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "17/17"; r.font.size = Pt(34); r.font.bold = True
    r.font.color.rgb = WHITE; r.font.name = FONT
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run(); r2.text = "tests PASS"; r2.font.size = Pt(14); r2.font.bold = True
    r2.font.color.rgb = WHITE; r2.font.name = FONT

    headers = ["Script", "Périmètre", "Tests", "Résultat"]
    rows = [
        ("test_aeb.py", "Décision AEB (SAF-01→04, SEC-01→03)", "DEV-01 → 10", "10 / 10 PASS"),
        ("test_hara.py", "ASIL et paramètres (SAF-05, SAF-06)", "DEV-11 → 17", "7 / 7 PASS"),
    ]
    table(s, headers, rows, 4.0, 1.8, 8.4, [1.8, 4.1, 1.4, 1.1], row_h=0.6, fs=12, header_fs=12)
    bullets(s, 4.0, 3.7, 8.4, 2.3, [
        "Tous les verdicts recopiés de la sortie du terminal, y compris le cas d'échec provoqué.",
        "HARA calculée : HE-01 → ASIL B, HE-02 → ASIL C, HE-03 → ASIL B.",
        "Paramètres vérifiés : d = 30 m, v = 20 m/s → TTC 1,5 s, décélération 6,67 m/s².",
    ], size=13.5)
    panel = rect(s, 0.95, 4.95, 11.45, 1.35, WHITE, line=STEEL_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 1.2, 5.1, 11.0, 0.4, "COUVERTURE FONCTIONNELLE", 12, NAVY, bold=True)
    text(s, 1.2, 5.45, 11.0, 0.7,
         "Décision (freinage, rejet, mode dégradé, RAS) · calcul ASIL · paramètres cinématiques — 100 % des exigences validées.",
         13, TEXT)

    # ---------------- slide 8 : 5bis FAIL analysis ----------------
    s = section(prs, 5, "Preuve d'efficacité : analyse du FAIL DEV-05", 8)
    panels = [
        ("CONSTAT", "Une commande non authentifiée donne FREINER au lieu de REJETER.", STEEL),
        ("CAUSE", "Contrôle d'authentification retiré (défaut volontaire) : la commande atteint la règle de freinage.", RGBColor(0xB9, 0x6A, 0x00)),
        ("CORRECTION", "Contrôle rétabli en première position. 10 tests relancés : 10 PASS.", GREEN),
    ]
    y = 1.65
    for title_, body, col in panels:
        rect(s, 0.9, y, 0.12, 1.15, col)
        rect(s, 0.9, y, 11.55, 1.15, WHITE, line=STEEL_L)
        text(s, 1.15, y + 0.13, 4, 0.35, title_, 14, col, bold=True)
        text(s, 1.15, y + 0.5, 11.0, 0.55, body, 14, TEXT)
        y += 1.35
    panel = rect(s, 0.9, 5.85, 11.55, 0.8, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 1.2, 6.02, 11.0, 0.5,
         "Enseignement : chaque exigence de sécurité a besoin de son propre test, et l'ordre des contrôles compte.",
         15, WHITE, bold=True)

    # ---------------- slide 9 : 6 Conclusion ----------------
    s = section(prs, 6, "Conclusion et limites", 9)
    panel = rect(s, 0.9, 1.65, 5.85, 3.55, WHITE, line=STEEL_L, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 1.15, 1.8, 5.3, 0.4, "LES TESTS SONT", 13, NAVY, bold=True)
    bullets(s, 1.15, 2.25, 5.35, 2.8, [
        "Appropriés : chacun vérifie une exigence.",
        "Exécutables : une commande par script.",
        "Traçables : matrice complète.",
        "Efficaces : le défaut injecté est détecté.",
    ], size=16, spacing=16)
    panel = rect(s, 7.05, 1.65, 5.35, 3.55, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 7.3, 1.8, 4.8, 0.4, "LIMITES ET SUITES", 13, STEEL_L, bold=True)
    bullets(s, 7.3, 2.25, 4.85, 2.8, [
        "Simulateur : pas de matériel réel.",
        "HARA simplifiée ; TARA et CAL non faits.",
        "Tests aux limites 300 m / 80 m/s à compléter.",
        "Journal des événements de sécurité.",
    ], size=15, color=WHITE, spacing=16)
    panel = rect(s, 0.9, 5.45, 11.5, 1.05, STEEL, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, 1.2, 5.65, 10.9, 0.65,
         "17 tests sur 9 exigences, 0 trou de couverture : la démarche est vérifiable, répétable et directement transposable au calculateur réel.",
         15, WHITE, bold=True)

    prs.save(OUT)
    print("wrote", OUT, "slides:", len(prs.slides))


if __name__ == "__main__":
    build()
