"""Genera el PDF del documento de entrega a partir del Markdown.

Uso:
    python scripts/generar_documento_entrega.py

Entrada : docs/Documento_Entrega_AgroIA.md
Salida  : docs/Documento_Entrega_AgroIA.pdf

No requiere LaTeX ni programas externos: usa reportlab.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape as escapar_xml

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as canvas_mod
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    ListFlowable,
    ListItem,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    XPreformatted,
    Flowable,
)
from reportlab.platypus.tableofcontents import TableOfContents

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "docs" / "Documento_Entrega_AgroIA.md"
SALIDA = RAIZ / "docs" / "Documento_Entrega_AgroIA.pdf"

# --------------------------------------------------------------------------
# Paleta y fuentes
# --------------------------------------------------------------------------
VERDE_OSCURO = colors.HexColor("#1B4332")
VERDE = colors.HexColor("#2D6A4F")
VERDE_MEDIO = colors.HexColor("#40916C")
VERDE_CLARO = colors.HexColor("#D8F3DC")
VERDE_FONDO = colors.HexColor("#F1F8F4")
GRIS = colors.HexColor("#495057")
GRIS_TEXTO = colors.HexColor("#343A40")
GRIS_LINEA = colors.HexColor("#DEE2E6")
GRIS_FONDO = colors.HexColor("#F8F9FA")

FUENTE = "Arial"
FUENTE_N = "Arial"
FUENTE_B = "Arial-Bold"
FUENTE_I = "Arial-Italic"
FUENTE_BI = "Arial-BoldItalic"
FUENTE_COD = "Courier"


def registrar_fuentes() -> None:
    carpeta = Path(r"C:\Windows\Fonts")
    pares = {
        FUENTE_N: "arial.ttf",
        FUENTE_B: "arialbd.ttf",
        FUENTE_I: "ariali.ttf",
        FUENTE_BI: "arialbi.ttf",
        FUENTE_COD: "cour.ttf",
    }
    for nombre, archivo in pares.items():
        ruta = carpeta / archivo
        if ruta.is_file():
            pdfmetrics.registerFont(TTFont(nombre, str(ruta)))
    pdfmetrics.registerFontFamily(
        "Arial",
        normal=FUENTE_N,
        bold=FUENTE_B,
        italic=FUENTE_I,
        boldItalic=FUENTE_BI,
    )


# --------------------------------------------------------------------------
# Estilos
# --------------------------------------------------------------------------
def crear_estilos() -> dict[str, ParagraphStyle]:
    base = dict(fontName=FUENTE_N, fontSize=10.4, leading=15.2,
                textColor=GRIS_TEXTO, alignment=TA_JUSTIFY)
    estilos = {
        "Cuerpo": ParagraphStyle("Cuerpo", spaceAfter=6, **base),
        "CuerpoIzq": ParagraphStyle(
            "CuerpoIzq", spaceAfter=6, fontName=FUENTE_N, fontSize=10.4,
            leading=15.2, textColor=GRIS_TEXTO, alignment=TA_LEFT,
        ),
        "H1": ParagraphStyle(
            "H1", fontName=FUENTE_B, fontSize=19, leading=24,
            textColor=VERDE_OSCURO, spaceBefore=0, spaceAfter=12,
            alignment=TA_LEFT, pageBreakBefore=False, keepWithNext=True,
        ),
        "H1Indice": ParagraphStyle(
            "H1Indice", fontName=FUENTE_B, fontSize=19, leading=24,
            textColor=VERDE_OSCURO, spaceBefore=0, spaceAfter=14,
            alignment=TA_LEFT, pageBreakBefore=False,
        ),
        "H2": ParagraphStyle(
            "H2", fontName=FUENTE_B, fontSize=13.2, leading=18,
            textColor=VERDE, spaceBefore=15, spaceAfter=7,
            alignment=TA_LEFT, keepWithNext=True,
        ),
        "H3": ParagraphStyle(
            "H3", fontName=FUENTE_B, fontSize=11.3, leading=16,
            textColor=GRIS_TEXTO, spaceBefore=11, spaceAfter=5,
            alignment=TA_LEFT, keepWithNext=True,
        ),
        "H4": ParagraphStyle(
            "H4", fontName=FUENTE_BI, fontSize=10.6, leading=15,
            textColor=VERDE_OSCURO, spaceBefore=9, spaceAfter=4,
            alignment=TA_LEFT, keepWithNext=True,
        ),
        "Bala": ParagraphStyle(
            "Bala", spaceAfter=3, leftIndent=16, bulletIndent=4,
            fontName=FUENTE_N, fontSize=10.4, leading=15.2,
            textColor=GRIS_TEXTO, alignment=TA_LEFT,
        ),
        "Num": ParagraphStyle(
            "Num", spaceAfter=3, leftIndent=18, bulletIndent=2, **base
        ),
        "Cita": ParagraphStyle(
            "Cita", fontName=FUENTE_I, fontSize=9.6, leading=14,
            textColor=GRIS, alignment=TA_JUSTIFY,
        ),
        "Ecuacion": ParagraphStyle(
            "Ecuacion", fontName=FUENTE_I, fontSize=11, leading=16,
            textColor=VERDE_OSCURO, alignment=TA_CENTER,
            spaceBefore=8, spaceAfter=12,
        ),
        "Celda": ParagraphStyle(
            "Celda", fontName=FUENTE_N, fontSize=8.6, leading=11,
            textColor=GRIS_TEXTO, alignment=TA_LEFT,
        ),
        "CeldaCab": ParagraphStyle(
            "CeldaCab", fontName=FUENTE_B, fontSize=8.6, leading=11,
            textColor=colors.white, alignment=TA_LEFT,
        ),
        "Codigo": ParagraphStyle(
            "Codigo", fontName=FUENTE_COD, fontSize=7.9, leading=10.4,
            textColor=colors.HexColor("#212529"), alignment=TA_LEFT,
        ),
        "Pie": ParagraphStyle(
            "Pie", fontName=FUENTE_I, fontSize=8.6, leading=11,
            textColor=GRIS, alignment=TA_CENTER, spaceBefore=4,
        ),
        # Portada
        "PortadaTitulo": ParagraphStyle(
            "PortadaTitulo", fontName=FUENTE_B, fontSize=54, leading=60,
            textColor=VERDE_OSCURO, alignment=TA_LEFT,
        ),
        "PortadaSubtitulo": ParagraphStyle(
            "PortadaSubtitulo", fontName=FUENTE_N, fontSize=15, leading=22,
            textColor=GRIS_TEXTO, alignment=TA_LEFT,
        ),
        "PortadaTipo": ParagraphStyle(
            "PortadaTipo", fontName=FUENTE_B, fontSize=11.5, leading=15,
            textColor=VERDE, alignment=TA_LEFT,
        ),
        "PortadaMeta": ParagraphStyle(
            "PortadaMeta", fontName=FUENTE_N, fontSize=9.8, leading=15,
            textColor=GRIS, alignment=TA_LEFT,
        ),
    }
    return estilos


# --------------------------------------------------------------------------
# Conversión de Markdown a flowables
# --------------------------------------------------------------------------
def convertir_mate(texto: str) -> str:
    """Convierte el subconjunto de LaTeX usado en el documento."""
    t = texto
    t = t.replace(r"\text{tabaco}", "tabaco")
    t = re.sub(r"\\text\{([^}]*)\}", r"\1", t)
    t = t.replace(r"\mid", "|")
    t = t.replace(r"\cdot", "·")
    t = t.replace(r"\geq", "≥")
    t = t.replace(r"\leq", "≤")
    t = t.replace(r"\in", "∈")
    # fracciones simples
    t = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1 / \2", t)
    # subindices de una letra: w_i -> w<sub>i</sub>
    t = re.sub(r"_([a-zA-Z0-9])", r"<sub>\1</sub>", t)
    return f"<i>{t}</i>"


def en_linea(texto: str) -> str:
    """Markdown en línea -> minúsculo subconjunto de HTML de reportlab."""
    maths: list[str] = []

    def guardar_math(m: re.Match) -> str:
        maths.append(convertir_mate(m.group(1)))
        return f"\x00MATH{len(maths) - 1}\x00"

    texto = re.sub(r"\\\((.*?)\\\)", guardar_math, texto)

    t = escapar_xml(texto)

    # Superíndices frecuentes
    t = t.replace("10⁻³", "10<super>−3</super>")
    t = t.replace("10⁻⁵", "10<super>−5</super>")
    t = t.replace("10⁻⁷", "10<super>−7</super>")
    t = t.replace("10⁻⁶", "10<super>−6</super>")

    # Código en línea
    t = re.sub(r"`([^`]+)`", r'<font name="Courier" size="8.8">\1</font>', t)
    # Enlaces
    t = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<link href="\2" color="#1B4332"><u>\1</u></link>',
        t,
    )
    # Negrita e itálica
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", t)

    for i, h in enumerate(maths):
        t = t.replace(f"\x00MATH{i}\x00", h)
    return t


def es_inicio_bloque(linea: str) -> bool:
    s = linea.strip()
    return bool(
        s.startswith("#")
        or s.startswith("```")
        or s.startswith("|")
        or s.startswith(">")
        or re.match(r"^[-*]\s+", s)
        or re.match(r"^\d+\.\s+", s)
        or s in {"[[DIAGRAMA_CASCADA]]", "[[FIGURA_MATRIZ]]"}
        or s == "---"
    )


def _largo_visible(texto: str) -> int:
    limpio = re.sub(r"[`*_]", "", texto)
    limpio = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", limpio)
    return len(limpio.strip())


def _palabra_mas_ancha(texto: str) -> float:
    limpio = re.sub(r"[`*_]", "", texto)
    limpio = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", limpio)
    palabras = re.split(r"\s+", limpio.strip())
    return max(
        (pdfmetrics.stringWidth(p, FUENTE_B, 8.6) for p in palabras if p),
        default=0.0,
    )


def anchos_tabla(filas: list[list[str]], total: float) -> list[float]:
    n = len(filas[0])
    pesos = []
    for j in range(n):
        largo = max(_largo_visible(fila[j]) for fila in filas)
        pesos.append(max(7, min(largo, 70)))
    suma = sum(pesos)
    fracciones = [p / suma for p in pesos]
    fracciones = [min(max(f, 0.09), 0.62) for f in fracciones]
    suma = sum(fracciones)
    fracciones = [f / suma for f in fracciones]
    return [total * f for f in fracciones]


def tabla(filas: list[list[str]], estilos: dict, ancho: float) -> Table:
    cabecera = [Paragraph(en_linea(c), estilos["CeldaCab"]) for c in filas[0]]
    cuerpo = [
        [Paragraph(en_linea(c), estilos["Celda"]) for c in fila]
        for fila in filas[1:]
    ]
    datos = [cabecera] + cuerpo

    # Ancho mínimo por columna: la palabra más larga del encabezado no debe
    # partirse en dos líneas. El espacio restante se reparte según el contenido.
    deseado = anchos_tabla(filas, ancho)
    minimo = [_palabra_mas_ancha(c) + 11.5 for c in filas[0]]
    suma_min = sum(minimo)
    if suma_min < ancho:
        extra = ancho - suma_min
        suma_deseo = sum(deseado)
        anchos = [m + extra * (d / suma_deseo) for m, d in zip(minimo, deseado)]
    else:
        anchos = minimo

    t = Table(datos, colWidths=anchos, repeatRows=1)
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), VERDE_OSCURO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, GRIS_LINEA),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    for i in range(1, len(datos)):
        if i % 2 == 0:
            estilo.append(("BACKGROUND", (0, i), (-1, i), GRIS_FONDO))
    t.setStyle(TableStyle(estilo))
    return t


def bloque_codigo(texto: str, estilos: dict, ancho: float, max_lineas: int = 30) -> list:
    """Devuelve una lista de tablas; los bloques largos se parten entre páginas
    respetando los grupos separados por líneas en blanco (por ejemplo, cada
    entrada BibTeX)."""
    lineas = texto.rstrip("\n").split("\n")

    # Agrupar por párrafos separados por líneas vacías.
    grupos: list[list[str]] = []
    actual: list[str] = []
    for linea in lineas:
        if not linea.strip() and actual:
            grupos.append(actual)
            actual = []
        else:
            actual.append(linea)
    if actual:
        grupos.append(actual)

    # Un grupo demasiado largo se subdivide por conteo de líneas.
    piezas: list[list[str]] = []
    for grupo in grupos:
        for i in range(0, len(grupo), max_lineas):
            piezas.append(grupo[i:i + max_lineas])

    # Acumular piezas sin superar max_lineas por página.
    partes: list[list[str]] = []
    parte: list[str] = []
    for pieza in piezas:
        if parte and len(parte) + 1 + len(pieza) > max_lineas:
            partes.append(parte)
            parte = [""]
        elif parte:
            parte.append("")
        parte.extend(pieza)
    if parte:
        partes.append(parte)

    tablas = []
    for indice, parte in enumerate(partes):
        p = XPreformatted("\n".join(parte), estilos["Codigo"])
        t = Table([[p]], colWidths=[ancho])
        estilo = [
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F6F5")),
            ("LINEBEFORE", (0, 0), (0, -1), 2.5, VERDE_MEDIO),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7 if indice == 0 else 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1),
             7 if indice == len(partes) - 1 else 0),
        ]
        if indice == 0:
            estilo.append(("LINEABOVE", (0, 0), (-1, 0), 0.5, GRIS_LINEA))
        if indice == len(partes) - 1:
            estilo.append(("LINEBELOW", (0, -1), (-1, -1), 0.5, GRIS_LINEA))
        t.setStyle(TableStyle(estilo))
        tablas.append(t)
    return tablas


def bloque_cita(texto: str, estilos: dict, ancho: float) -> Table:
    p = Paragraph(en_linea(texto), estilos["Cita"])
    t = Table([[p]], colWidths=[ancho])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), VERDE_FONDO),
        ("LINEBEFORE", (0, 0), (0, -1), 3, VERDE),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


class DiagramaCascada(Flowable):
    """Diagrama vectorial del flujo foto -> compuerta -> clasificador."""

    def __init__(self, ancho: float, alto: float = 180):
        super().__init__()
        self.width = ancho
        self.height = alto

    def _caja(self, c, x, y, w, h, titulo, subtitulo, relleno, borde, color_texto):
        c.setFillColor(relleno)
        c.setStrokeColor(borde)
        c.setLineWidth(1)
        c.roundRect(x, y, w, h, 5, stroke=1, fill=1)
        c.setFillColor(color_texto)
        if subtitulo:
            c.setFont(FUENTE_B, 8.6)
            c.drawCentredString(x + w / 2, y + h / 2 + 4, titulo)
            c.setFont(FUENTE_N, 7.4)
            c.drawCentredString(x + w / 2, y + h / 2 - 7, subtitulo)
        else:
            c.setFont(FUENTE_B, 8.6)
            c.drawCentredString(x + w / 2, y + h / 2 - 3, titulo)

    def _flecha(self, c, x1, y1, x2, y2, color, discontinuo=False, etiqueta=None):
        c.setStrokeColor(color)
        c.setFillColor(color)
        c.setLineWidth(1.2)
        if discontinuo:
            c.setDash(3, 2)
        c.line(x1, y1, x2, y2)
        c.setDash()
        # punta
        import math
        ang = math.atan2(y2 - y1, x2 - x1)
        r = 4.5
        p1 = (x2, y2)
        p2 = (x2 - r * math.cos(ang - 0.45), y2 - r * math.sin(ang - 0.45))
        p3 = (x2 - r * math.cos(ang + 0.45), y2 - r * math.sin(ang + 0.45))
        c.setFillColor(color)
        camino = c.beginPath()
        camino.moveTo(*p1)
        camino.lineTo(*p2)
        camino.lineTo(*p3)
        camino.close()
        c.drawPath(camino, stroke=0, fill=1)
        if etiqueta:
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2 + 4
            c.setFont(FUENTE_I, 6.8)
            ancho_texto = c.stringWidth(etiqueta, FUENTE_I, 6.8)
            c.setFillColor(colors.white)
            c.rect(cx - ancho_texto / 2 - 1.5, cy - 2.2,
                   ancho_texto + 3, 9, stroke=0, fill=1)
            c.setFillColor(GRIS)
            c.drawCentredString(cx, cy, etiqueta)

    def draw(self):
        c = self.canv
        ancho = self.width
        alto = self.height
        y_fila = 92
        h_caja = 40
        # Distribución horizontal
        x0 = 0
        w0 = ancho * 0.145
        w1 = ancho * 0.215
        w2 = ancho * 0.215
        w3 = ancho * 0.155
        hueco = (ancho - (w0 + w1 + w2 + w3)) / 3

        x1 = x0 + w0 + hueco
        x2 = x1 + w1 + hueco
        x3 = x2 + w2 + hueco

        self._caja(c, x0, y_fila, w0, h_caja, "Foto", "224×224", VERDE_CLARO, VERDE, VERDE_OSCURO)
        self._caja(c, x1, y_fila, w1, h_caja, "Compuerta", "MobileNetV3Small", colors.white, VERDE, VERDE_OSCURO)
        self._caja(c, x2, y_fila, w2, h_caja, "Clasificador", "EfficientNetB0", colors.white, VERDE, VERDE_OSCURO)
        self._caja(c, x3, y_fila, w3, h_caja, "Top-3", "confianza", VERDE_CLARO, VERDE, VERDE_OSCURO)

        self._flecha(c, x0 + w0, y_fila + h_caja / 2, x1, y_fila + h_caja / 2, VERDE_MEDIO)
        self._flecha(c, x1 + w1, y_fila + h_caja / 2, x2, y_fila + h_caja / 2, VERDE_MEDIO, etiqueta="acepta")
        self._flecha(c, x2 + w2, y_fila + h_caja / 2, x3, y_fila + h_caja / 2, VERDE_MEDIO)

        # Rama de rechazo
        xr = x1 + w1 * 0.5
        self._caja(c, x1, 18, w1, 34, "Imagen no", "recomendada", colors.HexColor("#FDF0EF"),
                   colors.HexColor("#C0392B"), colors.HexColor("#922B21"))
        self._flecha(c, xr, y_fila, xr, 52, colors.HexColor("#C0392B"),
                     discontinuo=True, etiqueta="p < 0,59")

        # Etiqueta de resultado
        c.setFillColor(GRIS)
        c.setFont(FUENTE_I, 7)
        c.drawCentredString(x3 + w3 / 2, y_fila - 14, "resultado + historial")


def figura_matriz(ancho: float, estilos: dict) -> list:
    ruta = RAIZ / "resultados" / "metricas" / "matriz_confusion.png"
    if not ruta.is_file():
        return []
    lector = ImageReader(str(ruta))
    iw, ih = lector.getSize()
    w = min(ancho * 0.82, 13.5 * cm)
    h = w * ih / iw
    if h > 15 * cm:
        h = 15 * cm
        w = h * iw / ih
    return [
        RLImage(str(ruta), width=w, height=h),
        Paragraph(
            "Figura 2. Matriz de confusión del clasificador sobre las 155 imágenes "
            "de prueba.",
            estilos["Pie"],
        ),
        Spacer(1, 6),
    ]


def parsear_markdown(texto: str, estilos: dict, ancho: float):
    lineas = texto.splitlines()
    historia: list = []
    i = 0
    n = len(lineas)
    primer_h1 = True

    while i < n:
        linea = lineas[i]
        s = linea.strip()

        if not s:
            i += 1
            continue

        # Encabezados
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            nivel = len(m.group(1))
            titulo = en_linea(m.group(2).strip())
            estilo = estilos[{1: "H1", 2: "H2", 3: "H3", 4: "H4"}[nivel]]
            if nivel == 1:
                if not primer_h1:
                    historia.append(PageBreak())
                primer_h1 = False
            historia.append(Paragraph(titulo, estilo))
            i += 1
            continue

        # Código
        if s.startswith("```"):
            i += 1
            bloque: list[str] = []
            while i < n and not lineas[i].strip().startswith("```"):
                bloque.append(lineas[i])
                i += 1
            i += 1
            for indice, t in enumerate(bloque_codigo("\n".join(bloque), estilos, ancho)):
                if indice:
                    historia.append(Spacer(1, 5))
                historia.append(t)
            historia.append(Spacer(1, 6))
            continue

        # Marcadores especiales
        if s == "[[DIAGRAMA_CASCADA]]":
            historia.append(Spacer(1, 4))
            historia.append(DiagramaCascada(ancho))
            historia.append(Paragraph(
                "Figura 1. Flujo de inferencia en cascada dentro del teléfono.",
                estilos["Pie"],
            ))
            historia.append(Spacer(1, 8))
            i += 1
            continue

        if s == "[[FIGURA_MATRIZ]]":
            historia.extend(figura_matriz(ancho, estilos))
            i += 1
            continue

        # Tabla
        if s.startswith("|"):
            filas: list[list[str]] = []
            while i < n and lineas[i].strip().startswith("|"):
                fila = lineas[i].strip()
                celdas = [c.strip() for c in fila.strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in celdas):
                    filas.append(celdas)
                i += 1
            if filas:
                t = tabla(filas, estilos, ancho)
                if len(filas) <= 6:
                    historia.append(KeepTogether([t, Spacer(1, 9)]))
                else:
                    historia.append(t)
                    historia.append(Spacer(1, 9))
            continue

        # Cita
        if s.startswith(">"):
            bloque = []
            while i < n and lineas[i].strip().startswith(">"):
                bloque.append(lineas[i].strip().lstrip(">").strip())
                i += 1
            historia.append(bloque_cita(" ".join(bloque), estilos, ancho))
            historia.append(Spacer(1, 8))
            continue

        # Lista desordenada
        if re.match(r"^[-*]\s+", s):
            items: list[list[str]] = []
            while i < n:
                actual = lineas[i]
                if re.match(r"^\s*[-*]\s+", actual):
                    items.append([re.sub(r"^\s*[-*]\s+", "", actual).strip()])
                    i += 1
                elif items and actual.strip() and (actual.startswith("  ") or actual.startswith("\t")):
                    items[-1][0] += " " + actual.strip()
                    i += 1
                else:
                    break
            for contenido in items:
                p = Paragraph(en_linea(contenido[0]), estilos["Bala"])
                p.bulletText = "•"
                historia.append(p)
            historia.append(Spacer(1, 6))
            continue

        # Lista ordenada
        if re.match(r"^\d+\.\s+", s):
            items_num: list[list[str]] = []
            while i < n:
                actual = lineas[i]
                if re.match(r"^\s*\d+\.\s+", actual):
                    items_num.append([re.sub(r"^\s*\d+\.\s+", "", actual).strip()])
                    i += 1
                elif items_num and actual.strip() and (actual.startswith("  ") or actual.startswith("\t")):
                    items_num[-1][0] += " " + actual.strip()
                    i += 1
                else:
                    break
            for numero, contenido in enumerate(items_num, 1):
                p = Paragraph(en_linea(contenido[0]), estilos["Num"])
                p.bulletText = f"{numero}."
                historia.append(p)
            historia.append(Spacer(1, 6))
            continue

        # Regla horizontal
        if s == "---":
            historia.append(HRFlowable(width="100%", thickness=0.6,
                                       color=GRIS_LINEA, spaceBefore=6, spaceAfter=8))
            i += 1
            continue

        # Párrafo
        parrafo = []
        while i < n and lineas[i].strip() and not es_inicio_bloque(lineas[i]):
            parrafo.append(lineas[i].strip())
            i += 1
        if parrafo:
            unido = " ".join(parrafo)
            ecuacion = re.fullmatch(r"\\\[(.+)\\\]", unido.strip())
            if ecuacion:
                historia.append(
                    Paragraph(convertir_mate(ecuacion.group(1)), estilos["Ecuacion"])
                )
            elif unido.startswith("[[IZQUIERDA]]"):
                historia.append(
                    Paragraph(en_linea(unido.replace("[[IZQUIERDA]]", "", 1).strip()),
                              estilos["CuerpoIzq"])
                )
            else:
                historia.append(Paragraph(en_linea(unido), estilos["Cuerpo"]))

    return historia


# --------------------------------------------------------------------------
# Plantilla del documento
# --------------------------------------------------------------------------
class Documento(BaseDocTemplate):
    def __init__(self, ruta: str, **kw):
        super().__init__(ruta, **kw)
        self._clave = 0
        marco_portada = Frame(
            2.2 * cm, 2.2 * cm, A4[0] - 4.4 * cm, A4[1] - 3.6 * cm,
            id="portada", showBoundary=0,
        )
        marco_cuerpo = Frame(
            2.2 * cm, 2.3 * cm, A4[0] - 4.4 * cm, A4[1] - 4.6 * cm,
            id="cuerpo", showBoundary=0,
        )
        self.addPageTemplates([
            PageTemplate(id="portada", frames=[marco_portada], onPage=dibujar_portada),
            PageTemplate(id="cuerpo", frames=[marco_cuerpo]),
        ])

    def beforeDocument(self):
        # Claves deterministas: se reinician en cada pasada para que el índice
        # pueda converger.
        self._clave = 0

    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        estilo = flowable.style.name
        if estilo not in {"H1", "H2"}:
            return
        texto = flowable.getPlainText()
        nivel = 0 if estilo == "H1" else 1
        self._clave += 1
        clave = f"sec{self._clave}"
        self.canv.bookmarkPage(clave)
        self.canv.addOutlineEntry(texto, clave, level=nivel, closed=nivel != 0)
        self.notify("TOCEntry", (nivel, texto, self.page, clave))


def dibujar_portada(c: canvas_mod.Canvas, doc):
    w, h = A4
    c.saveState()
    # Banda superior
    c.setFillColor(VERDE_OSCURO)
    c.rect(0, h - 14 * mm, w, 14 * mm, stroke=0, fill=1)
    c.setFillColor(VERDE_MEDIO)
    c.rect(0, h - 17 * mm, w, 3 * mm, stroke=0, fill=1)
    # Banda inferior
    c.setFillColor(VERDE_CLARO)
    c.rect(0, 0, w, 9 * mm, stroke=0, fill=1)
    c.setFillColor(VERDE)
    c.rect(0, 9 * mm, w, 1.4 * mm, stroke=0, fill=1)
    # Marca discreta
    c.setFillColor(VERDE)
    c.setFont(FUENTE_B, 8.5)
    c.drawString(22 * mm, h - 10.5 * mm, "AGROIA  ·  VISIÓN ARTIFICIAL  ·  TABACO")
    c.restoreState()


class LienzoNumerado(canvas_mod.Canvas):
    """Dibuja encabezado y pie con el total real de páginas."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._estados: list[dict] = []

    def showPage(self):
        self._estados.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._estados)
        for estado in self._estados:
            self.__dict__.update(estado)
            if self._pageNumber > 1:
                self._decorar(total)
            super().showPage()
        super().save()

    def _decorar(self, total: int):
        w, h = A4
        self.saveState()
        self.setStrokeColor(VERDE_CLARO)
        self.setLineWidth(0.7)
        self.line(2.2 * cm, h - 1.75 * cm, w - 2.2 * cm, h - 1.75 * cm)
        self.setFont(FUENTE_N, 8)
        self.setFillColor(GRIS)
        self.drawString(2.2 * cm, h - 1.45 * cm, "AgroIA · Documento de entrega")
        self.drawRightString(w - 2.2 * cm, h - 1.45 * cm,
                             "Sistema móvil offline para el diagnóstico del tabaco")
        self.setStrokeColor(VERDE_CLARO)
        self.line(2.2 * cm, 1.62 * cm, w - 2.2 * cm, 1.62 * cm)
        self.setFont(FUENTE_N, 8.2)
        self.setFillColor(GRIS)
        self.drawCentredString(w / 2, 1.05 * cm, f"Página {self._pageNumber} de {total}")
        self.restoreState()


# --------------------------------------------------------------------------
# Portada (flowables)
# --------------------------------------------------------------------------
def flowables_portada(meta: dict, estilos: dict) -> list:
    return [
        NextPageTemplate("cuerpo"),
        Spacer(1, 44 * mm),
        Paragraph(meta.get("titulo", "AgroIA"), estilos["PortadaTitulo"]),
        Spacer(1, 5 * mm),
        Paragraph(meta.get("subtitulo", ""), estilos["PortadaSubtitulo"]),
        Spacer(1, 9 * mm),
        HRFlowable(width="62%", thickness=2.2, color=VERDE, hAlign="LEFT",
                   spaceBefore=0, spaceAfter=0),
        Spacer(1, 5 * mm),
        Paragraph(meta.get("tipo", "Documento de entrega"), estilos["PortadaTipo"]),
        Spacer(1, 106 * mm),
        Paragraph(f"<b>Autor:</b> {meta.get('autor', '')}", estilos["PortadaMeta"]),
        Paragraph(f"<b>Institución:</b> {meta.get('institucion', '')}", estilos["PortadaMeta"]),
        Paragraph(f"<b>Fecha:</b> {meta.get('fecha', '')}", estilos["PortadaMeta"]),
        Paragraph(f"<b>Versión:</b> {meta.get('version', '')}", estilos["PortadaMeta"]),
        PageBreak(),
    ]


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def leer_documento(texto: str):
    if not texto.startswith("---"):
        return {}, texto
    partes = texto.split("---", 2)
    if len(partes) < 3:
        return {}, texto
    meta = {}
    for linea in partes[1].splitlines():
        if ":" in linea:
            clave, valor = linea.split(":", 1)
            meta[clave.strip()] = valor.strip()
    return meta, partes[2].lstrip("\n")


def main() -> int:
    if not ENTRADA.is_file():
        print(f"ERROR: no existe {ENTRADA}", file=sys.stderr)
        return 1

    registrar_fuentes()
    estilos = crear_estilos()
    crudo = ENTRADA.read_text(encoding="utf-8")
    meta, cuerpo = leer_documento(crudo)

    ancho_disponible = A4[0] - 4.4 * cm

    historia = flowables_portada(meta, estilos)
    historia.append(Paragraph("Índice", estilos["H1Indice"]))

    indice = TableOfContents(tableStyle=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    indice.levelStyles = [
        ParagraphStyle("TOC1", fontName=FUENTE_B, fontSize=10.2, leading=14,
                       textColor=VERDE_OSCURO, spaceBefore=4),
        ParagraphStyle("TOC2", fontName=FUENTE_N, fontSize=9.2, leading=12,
                       leftIndent=15, textColor=GRIS),
    ]
    indice.dotsMinLevel = 0
    historia.append(indice)
    historia.append(PageBreak())

    historia.extend(parsear_markdown(cuerpo, estilos, ancho_disponible))

    doc = Documento(
        str(SALIDA),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2.3 * cm,
        bottomMargin=2.3 * cm,
        title="AgroIA — Documento de entrega",
        author=meta.get("autor", ""),
        subject="Sistema móvil offline para la identificación de enfermedades del tabaco",
        creator="AgroIA",
    )
    doc.multiBuild(historia, canvasmaker=LienzoNumerado)

    print(f"PDF generado: {SALIDA}")
    print(f"Tamaño      : {SALIDA.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
