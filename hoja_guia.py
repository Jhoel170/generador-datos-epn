import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)

ANCHO_A4, ALTO_A4 = A4
MARGEN_IZQ = 2.5 * cm
MARGEN_DER = 2.5 * cm
ANCHO_UTIL = ANCHO_A4 - MARGEN_IZQ - MARGEN_DER


def _txt(valor: Any) -> str:
    return escape("" if valor is None else str(valor))


def cargar_practicas(ruta: Optional[Path] = None) -> Dict[str, Any]:
    path = ruta or (Path(__file__).parent / "practicas.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class NumberedCanvasDETRI(pdf_canvas.Canvas):
    """Canvas oficial DETRI - FIEE: pie de página 'Período: XXXX   1 / N'."""

    def __init__(self, *args, **kwargs):
        self._periodo = kwargs.pop("periodo", "2026-B")
        self._margen_izq = kwargs.pop("margen_izq", MARGEN_IZQ)
        self._margen_der = kwargs.pop("margen_der", MARGEN_DER)
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_paginas = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._dibujar_pie(total_paginas)
            super().showPage()
        super().save()

    def _dibujar_pie(self, total_paginas: int):
        self.saveState()
        y_linea = 1.95 * cm
        self.setStrokeColor(colors.black)
        self.setLineWidth(0.6)
        self.line(self._margen_izq, y_linea, ANCHO_A4 - self._margen_der, y_linea)

        self.setFont("Times-Roman", 10)
        self.setFillColor(colors.black)
        self.drawString(self._margen_izq, 1.48 * cm, f"Período: {self._periodo}")
        self.drawRightString(ANCHO_A4 - self._margen_der, 1.48 * cm, f"{self._pageNumber} / {total_paginas}")
        self.restoreState()


def dibujar_encabezado_detri_p1(
    canvas,
    doc,
    logo_path: Path,
    margen_izq: float = MARGEN_IZQ,
    margen_der: float = MARGEN_DER,
):
    """Encabezado oficial de la primera página (FIEE - DETRI, EPN)."""
    canvas.saveState()
    y_top = ALTO_A4 - 1.2 * cm

    if logo_path.exists():
        try:
            img = ImageReader(str(logo_path))
            iw, ih = img.getSize()
            ratio = iw / float(ih) if ih else 1.0
            alto_logo = 1.75 * cm
            ancho_logo = alto_logo * ratio
            if ancho_logo > 3.6 * cm:
                ancho_logo = 3.6 * cm
                alto_logo = ancho_logo / ratio
            y_img = y_top - alto_logo + 0.05 * cm
            canvas.drawImage(
                str(logo_path),
                margen_izq,
                y_img,
                width=ancho_logo,
                height=alto_logo,
                mask="auto",
                preserveAspectRatio=True,
            )
            if ratio < 1.35:
                x_sigla = margen_izq + ancho_logo + 0.18 * cm
                canvas.setFont("Times-Roman", 7.5)
                canvas.setFillColor(colors.HexColor("#475569"))
                canvas.drawString(x_sigla, y_img + alto_logo - 0.55 * cm, "ESCUELA")
                canvas.drawString(x_sigla, y_img + alto_logo - 0.85 * cm, "POLITÉCNICA")
                canvas.drawString(x_sigla, y_img + alto_logo - 1.15 * cm, "NACIONAL")
        except Exception:
            pass
    else:
        canvas.setFont("Times-Bold", 11)
        canvas.setFillColor(colors.black)
        canvas.drawString(margen_izq, y_top - 0.65 * cm, "EPN")
        canvas.setFont("Times-Roman", 7.5)
        canvas.drawString(margen_izq, y_top - 1.0 * cm, "ESCUELA POLITÉCNICA")
        canvas.drawString(margen_izq, y_top - 1.28 * cm, "NACIONAL")

    canvas.setFillColor(colors.black)
    canvas.setFont("Times-Bold", 11.5)
    canvas.drawCentredString(ANCHO_A4 / 2.0, y_top - 0.58 * cm, "FACULTAD DE INGENIERÍA")
    canvas.drawCentredString(ANCHO_A4 / 2.0, y_top - 1.05 * cm, "ELÉCTRICA Y ELECTRÓNICA")

    canvas.setFont("Times-Roman", 10.5)
    canvas.drawCentredString(
        ANCHO_A4 / 2.0,
        y_top - 1.98 * cm,
        "Departamento de Electrónica, Telecomunicaciones y Redes de Información",
    )

    canvas.setStrokeColor(colors.black)
    canvas.setLineWidth(0.65)
    canvas.line(margen_izq, y_top - 2.38 * cm, ANCHO_A4 - margen_der, y_top - 2.38 * cm)
    canvas.restoreState()


def dibujar_encabezado_detri_siguiente(
    canvas,
    doc,
    texto_derecho: str = "Laboratorio de Almacenamiento y Procesamiento de Datos",
    margen_izq: float = MARGEN_IZQ,
    margen_der: float = MARGEN_DER,
):
    """Encabezado oficial de la página 2 en adelante (FIEE - DETRI, EPN)."""
    canvas.saveState()
    y_txt = ALTO_A4 - 1.65 * cm
    canvas.setFont("Times-Roman", 10.5)
    canvas.setFillColor(colors.black)
    canvas.drawRightString(ANCHO_A4 - margen_der, y_txt, texto_derecho)
    canvas.setStrokeColor(colors.black)
    canvas.setLineWidth(0.65)
    canvas.line(margen_izq, y_txt - 0.35 * cm, ANCHO_A4 - margen_der, y_txt - 0.35 * cm)
    canvas.restoreState()


def _estilos() -> Dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "lab_title": ParagraphStyle(
            "lab_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=15.5,
            textColor=colors.black,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "practica_title": ParagraphStyle(
            "practica_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=15.5,
            textColor=colors.black,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "sec_h1": ParagraphStyle(
            "sec_h1",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.8,
            leading=13.5,
            textColor=colors.black,
            spaceBefore=9,
            spaceAfter=4,
        ),
        "tema_center": ParagraphStyle(
            "tema_center",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.8,
            leading=13.0,
            textColor=colors.black,
            alignment=TA_CENTER,
            spaceAfter=2.5,
        ),
        "tema_sub": ParagraphStyle(
            "tema_sub",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9.0,
            leading=12.0,
            textColor=colors.HexColor("#334155"),
            alignment=TA_CENTER,
            spaceAfter=5,
        ),
        "num_item": ParagraphStyle(
            "num_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=12.8,
            textColor=colors.black,
            alignment=TA_JUSTIFY,
            leftIndent=0.95 * cm,
            bulletIndent=0.0,
            bulletFontName="Helvetica",
            bulletFontSize=9.5,
            spaceAfter=3.5,
        ),
        "dash_item": ParagraphStyle(
            "dash_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.4,
            leading=12.5,
            textColor=colors.black,
            alignment=TA_JUSTIFY,
            leftIndent=1.6 * cm,
            bulletIndent=1.0 * cm,
            bulletFontName="Helvetica",
            bulletFontSize=9.4,
            spaceAfter=2.8,
        ),
        "mat_item": ParagraphStyle(
            "mat_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.4,
            leading=12.4,
            textColor=colors.black,
            alignment=TA_LEFT,
            leftIndent=1.9 * cm,
            bulletIndent=1.35 * cm,
            bulletFontName="Helvetica",
            bulletFontSize=9.4,
            spaceAfter=2.0,
        ),
        "code_block": ParagraphStyle(
            "code_block",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=8.2,
            leading=10.4,
            textColor=colors.black,
            alignment=TA_LEFT,
        ),
        "ref_item": ParagraphStyle(
            "ref_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=12.2,
            textColor=colors.black,
            alignment=TA_JUSTIFY,
            leftIndent=1.25 * cm,
            bulletIndent=0.75 * cm,
            bulletFontName="Helvetica",
            bulletFontSize=9.2,
            spaceAfter=3.5,
        ),
        "firma_lbl": ParagraphStyle(
            "firma_lbl",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.4,
            leading=12.4,
            textColor=colors.black,
        ),
        "firma_val": ParagraphStyle(
            "firma_val",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.4,
            leading=12.4,
            textColor=colors.black,
        ),
    }


def _detectar_archivo(archivos: List[str], prefijo: str, respaldo: str) -> str:
    for a in archivos:
        if a.startswith(prefijo):
            return a
    return respaldo


class _SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _render_texto(plantilla: str, ctx: _SafeDict) -> str:
    try:
        return plantilla.format_map(ctx)
    except Exception:
        return plantilla


def _caja_codigo(codigo: str, est: Dict[str, ParagraphStyle]) -> Table:
    """Caja sobria monoespaciada alineada bajo los pasos del procedimiento."""
    ancho_caja = ANCHO_UTIL - 1.6 * cm
    tbl = Table(
        [["", Preformatted(codigo, est["code_block"])]],
        colWidths=[1.6 * cm, ancho_caja],
    )
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#F5F6F8")),
            ("BOX", (1, 0), (1, 0), 0.45, colors.HexColor("#BDBDBD")),
            ("TOPPADDING", (1, 0), (1, 0), 4),
            ("BOTTOMPADDING", (1, 0), (1, 0), 4),
            ("LEFTPADDING", (1, 0), (1, 0), 7),
            ("RIGHTPADDING", (1, 0), (1, 0), 6),
            ("LEFTPADDING", (0, 0), (0, 0), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 0),
            ("TOPPADDING", (0, 0), (0, 0), 0),
            ("BOTTOMPADDING", (0, 0), (0, 0), 0),
        ])
    )
    return tbl


def generar_pdf_hoja_guia(
    escenario: Dict[str, Any],
    archivos_paquete: List[str],
    formatos_usados: Dict[str, str],
    practica_key: str = "tic1_practica_1",
    info_critico: Optional[Dict[str, str]] = None,
    elaborado_por: Optional[str] = None,
    revisado_por: Optional[str] = None,
    ruta_practicas: Optional[Path] = None,
    ruta_logo: Optional[Path] = None,
) -> bytes:
    """
    Genera la Hoja Guía en formato oficial DETRI - FIEE leyendo la definición
    desde practicas.json. Soporta tanto pasos en texto simple como pasos con
    bloques de comandos/código (dict con claves 'texto' y 'codigo').
    """
    practicas = cargar_practicas(ruta_practicas)
    if practica_key not in practicas:
        practica_key = next(iter(practicas.keys()))
    practica = practicas[practica_key]

    est = _estilos()
    meta = escenario["metadata"]
    periodo = meta["periodo"]
    logo_path = ruta_logo or (Path(__file__).parent / "escudo_epn.png")

    arch_l1 = _detectar_archivo(archivos_paquete, "prestamos_L001.", "prestamos_L001.csv")
    arch_l2 = _detectar_archivo(archivos_paquete, "prestamos_L002.", "")
    arch_rec = _detectar_archivo(archivos_paquete, "catalogo_recursos.", "catalogo_recursos.json")
    arch_usr = _detectar_archivo(archivos_paquete, "usuarios.", "usuarios.sql")
    arch_crit = info_critico["archivo"] if info_critico else ""
    tiene_l2 = bool(meta.get("incluir_lote2")) and bool(arch_l2)

    fmt_pres = formatos_usados.get("prestamos", "CSV")
    fmt_rec = formatos_usados.get("recursos", "JSON")
    fmt_usr = formatos_usados.get("usuarios", "SQL")

    if tiene_l2:
        paso_l2 = (
            f"Respaldar en <i>raw/L002/</i> y ejecutar el pipeline sobre el segundo lote <b>{_txt(arch_l2)}</b>, "
            "aplicando operaciones <b>UPSERT</b> (<i>INSERT ... ON CONFLICT DO UPDATE</i>) para actualizar los "
            "préstamos que cambiaron de estado <i>Activo</i> a <i>Devuelto</i> con su fecha de devolución, sin duplicar claves primarias."
        )
    else:
        paso_l2 = (
            "Implementar en el script de carga la lógica <b>UPSERT</b> (<i>INSERT ... ON CONFLICT DO UPDATE</i>) "
            "sobre la tabla <b>prestamos</b> para permitir futuras actualizaciones de devolución sin duplicar registros."
        )

    if arch_crit and info_critico:
        paso_crit = (
            f"Ejecutar la prueba de error crítico estructural utilizando el archivo <b>{_txt(arch_crit)}</b> "
            f"({_txt(info_critico['tipo'])}). Comprobar que el pipeline detecta el fallo antes de insertar registros, "
            "registra el incidente en auditoría y finaliza con <b>código de salida 2</b> para indicar al orquestador que no debe reintentar."
        )
    else:
        paso_crit = (
            "Simular un error estructural crítico (eliminando una columna obligatoria en una copia de prueba) "
            "y comprobar que el pipeline se detiene sin insertar registros, retornando <b>código de salida 2</b>."
        )

    ctx = _SafeDict(
        dominio_nombre=_txt(meta["dominio_nombre"]),
        periodo=_txt(periodo),
        rango_semestre=_txt(meta["rango_semestre"]),
        arch_l1=_txt(arch_l1),
        arch_l2=_txt(arch_l2),
        arch_rec=_txt(arch_rec),
        arch_usr=_txt(arch_usr),
        arch_crit=_txt(arch_crit),
        arch_idempotencia=_txt(arch_l2 if tiene_l2 else arch_l1),
        fmt_pres=_txt(fmt_pres),
        fmt_rec=_txt(fmt_rec),
        fmt_usr=_txt(fmt_usr),
        paso_lote2_dinamico=paso_l2,
        paso_critico_dinamico=paso_crit,
    )

    elab_final = elaborado_por if elaborado_por is not None else practica.get("elaborado_por", "Jhoel Beltrán")
    rev_final = revisado_por if revisado_por is not None else practica.get(
        "revisado_por",
        "Ing. J. A. Estrada Jiménez. – Profesor de la Asignatura de Almacenamiento y Procesamiento de Datos.",
    )
    lab_titulo = practica.get("laboratorio_titulo", "LABORATORIO DE ALMACENAMIENTO Y PROCESAMIENTO DE DATOS")
    lab_encab = practica.get("laboratorio_encabezado", "Laboratorio de Almacenamiento y Procesamiento de Datos")
    num_prac = practica.get("numero", "1")

    buf = io.BytesIO()
    doc = BaseDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGEN_IZQ,
        rightMargin=MARGEN_DER,
        topMargin=2.3 * cm,
        bottomMargin=2.35 * cm,
        title=f"Práctica N° {num_prac} - {lab_encab} ({periodo})",
        author="Escuela Politécnica Nacional - FIEE / DETRI",
    )

    frame_p1 = Frame(
        MARGEN_IZQ,
        2.35 * cm,
        ANCHO_UTIL,
        ALTO_A4 - 2.35 * cm - 3.85 * cm,
        id="frame_p1",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    frame_later = Frame(
        MARGEN_IZQ,
        2.35 * cm,
        ANCHO_UTIL,
        ALTO_A4 - 2.35 * cm - 2.35 * cm,
        id="frame_later",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )

    doc.addPageTemplates([
        PageTemplate(
            id="FirstPage",
            frames=[frame_p1],
            onPage=lambda c, d: dibujar_encabezado_detri_p1(c, d, logo_path),
        ),
        PageTemplate(
            id="LaterPages",
            frames=[frame_later],
            onPage=lambda c, d: dibujar_encabezado_detri_siguiente(c, d, lab_encab),
        ),
    ])

    story: List[Any] = [NextPageTemplate("LaterPages")]

    # Títulos principales
    story.append(Paragraph(_txt(lab_titulo), est["lab_title"]))
    story.append(Paragraph(f"<u>PRÁCTICA N° {_txt(num_prac)}</u>", est["practica_title"]))

    # 1. TEMA
    story.append(Paragraph("1&nbsp;&nbsp;&nbsp;&nbsp;TEMA", est["sec_h1"]))
    story.append(Paragraph(_render_texto(practica["tema"], ctx), est["tema_center"]))
    story.append(
        Paragraph(
            f"Escenario asignado: {_txt(meta['dominio_nombre'])} &nbsp;|&nbsp; Período {_txt(periodo)} ({_txt(meta['rango_semestre'])})",
            est["tema_sub"],
        )
    )

    # 2. OBJETIVO
    story.append(Paragraph("2&nbsp;&nbsp;&nbsp;&nbsp;OBJETIVO", est["sec_h1"]))
    for idx, obj in enumerate(practica.get("objetivos", []), start=1):
        story.append(Paragraph(_render_texto(obj, ctx), est["num_item"], bulletText=f"2.{idx}"))

    # 3. EQUIPO Y MATERIALES (sin Preparatorio)
    story.append(Paragraph("3&nbsp;&nbsp;&nbsp;&nbsp;EQUIPO Y MATERIALES", est["sec_h1"]))
    materiales = [_render_texto(m, ctx) for m in practica.get("materiales_base", [])]
    if practica.get("incluir_archivos_paquete_en_materiales", True):
        materiales.append(f"Archivo de préstamos inicial: <b>{_txt(arch_l1)}</b> (formato {_txt(fmt_pres)})")
        if tiene_l2:
            materiales.append(f"Archivo de préstamos incremental: <b>{_txt(arch_l2)}</b> (formato {_txt(fmt_pres)})")
        materiales.append(f"Catálogo de recursos del laboratorio: <b>{_txt(arch_rec)}</b> (formato {_txt(fmt_rec)})")
        materiales.append(f"Fuente maestra de usuarios: <b>{_txt(arch_usr)}</b> (formato {_txt(fmt_usr)})")
        if arch_crit:
            materiales.append(f"Archivo de prueba de fallo crítico: <b>{_txt(arch_crit)}</b>")
        materiales.append("Archivo informativo del escenario: <b>LEEME_ESCENARIO.txt</b>")

    for mat in materiales:
        story.append(Paragraph(mat, est["mat_item"], bulletText="–"))

    # 4. PROCEDIMIENTO
    story.append(Paragraph("4&nbsp;&nbsp;&nbsp;&nbsp;PROCEDIMIENTO", est["sec_h1"]))
    for idx_parte, parte in enumerate(practica.get("procedimiento", []), start=1):
        if idx_parte > 1:
            story.append(Spacer(1, 0.08 * cm))
        story.append(
            Paragraph(_render_texto(parte["titulo"], ctx), est["num_item"], bulletText=f"4.{idx_parte}")
        )
        for paso in parte.get("pasos", []):
            if isinstance(paso, dict):
                texto_p = _render_texto(paso.get("texto", ""), ctx).strip()
                codigo_p = paso.get("codigo", "").rstrip()
                bloque: List[Any] = []
                if texto_p:
                    bloque.append(Paragraph(texto_p, est["dash_item"], bulletText="–"))
                if codigo_p:
                    bloque.append(_caja_codigo(codigo_p, est))
                    bloque.append(Spacer(1, 0.1 * cm))
                if bloque:
                    story.append(KeepTogether(bloque))
            else:
                texto_paso = _render_texto(str(paso), ctx).strip()
                if texto_paso:
                    story.append(Paragraph(texto_paso, est["dash_item"], bulletText="–"))

    # 5. INFORME
    story.append(Paragraph("5&nbsp;&nbsp;&nbsp;&nbsp;INFORME", est["sec_h1"]))
    for idx_inf, item_inf in enumerate(practica.get("informe", []), start=1):
        story.append(Paragraph(_render_texto(item_inf, ctx), est["num_item"], bulletText=f"5.{idx_inf}"))

    # 6. REFERENCIAS + FIRMAS
    bloque_final: List[Any] = [Paragraph("6&nbsp;&nbsp;&nbsp;&nbsp;REFERENCIAS", est["sec_h1"])]
    for ref in practica.get("referencias", []):
        bloque_final.append(Paragraph(_render_texto(ref, ctx), est["ref_item"], bulletText="•"))
    bloque_final.append(Spacer(1, 0.45 * cm))

    firmas_tbl = Table(
        [
            [Paragraph("Elaborado por:", est["firma_lbl"]), Paragraph(_txt(elab_final), est["firma_val"])],
            [Spacer(1, 0.22 * cm), Spacer(1, 0.22 * cm)],
            [Paragraph("Revisado por:", est["firma_lbl"]), Paragraph(_txt(rev_final), est["firma_val"])],
        ],
        colWidths=[3.6 * cm, ANCHO_UTIL - 3.6 * cm],
    )
    firmas_tbl.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ])
    )
    bloque_final.append(firmas_tbl)
    story.append(KeepTogether(bloque_final))

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: NumberedCanvasDETRI(*args, periodo=periodo, **kwargs),
    )
    return buf.getvalue()


if __name__ == "__main__":
    from generador import construir_zip_estudiantes, generar_escenario

    practicas = cargar_practicas()
    print(f"[OK] {len(practicas)} práctica(s) cargada(s) desde practicas.json:")
    for k, p in practicas.items():
        print(f"  - {k}: {p['nombre_selector']} ({p['componente']})")

    esc = generar_escenario(dominio_key="redes_telecom", periodo="2026-B")
    _, archivos, info_crit = construir_zip_estudiantes(
        esc, "CSV", "JSON", "SQL", error_critico="Columna faltante"
    )
    for k in practicas:
        pdf_bytes = generar_pdf_hoja_guia(
            escenario=esc,
            archivos_paquete=archivos,
            formatos_usados={"prestamos": "CSV", "recursos": "JSON", "usuarios": "SQL"},
            practica_key=k,
            info_critico=info_crit,
        )
        print(f"[OK] {k} -> PDF generado ({len(pdf_bytes)} bytes)")
        if k == "tic2_practica_4":
            Path("prueba_practica4.pdf").write_bytes(pdf_bytes)