import io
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


class _NumberedCanvas(pdf_canvas.Canvas):
    """Canvas personalizado para imprimir el pie oficial 'Período: XXXX   1 / N'."""

    def __init__(self, *args, **kwargs):
        self._periodo = kwargs.pop("periodo", "2026-B")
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
        self.line(MARGEN_IZQ, y_linea, ANCHO_A4 - MARGEN_DER, y_linea)

        self.setFont("Times-Roman", 10)
        self.setFillColor(colors.black)
        self.drawString(MARGEN_IZQ, 1.48 * cm, f"Período: {self._periodo}")
        self.drawRightString(ANCHO_A4 - MARGEN_DER, 1.48 * cm, f"{self._pageNumber} / {total_paginas}")
        self.restoreState()


def _encabezado_primera_pagina(canvas, doc, logo_path: Path):
    canvas.saveState()
    y_top = ALTO_A4 - 1.2 * cm

    # Escudo EPN a la izquierda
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
                MARGEN_IZQ,
                y_img,
                width=ancho_logo,
                height=alto_logo,
                mask="auto",
                preserveAspectRatio=True,
            )
            if ratio < 1.35:
                x_sigla = MARGEN_IZQ + ancho_logo + 0.18 * cm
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
        canvas.drawString(MARGEN_IZQ, y_top - 0.65 * cm, "EPN")
        canvas.setFont("Times-Roman", 7.5)
        canvas.drawString(MARGEN_IZQ, y_top - 1.0 * cm, "ESCUELA POLITÉCNICA")
        canvas.drawString(MARGEN_IZQ, y_top - 1.28 * cm, "NACIONAL")

    # Facultad centrada
    canvas.setFillColor(colors.black)
    canvas.setFont("Times-Bold", 11.5)
    canvas.drawCentredString(ANCHO_A4 / 2.0, y_top - 0.58 * cm, "FACULTAD DE INGENIERÍA")
    canvas.drawCentredString(ANCHO_A4 / 2.0, y_top - 1.05 * cm, "ELÉCTRICA Y ELECTRÓNICA")

    # Departamento centrado
    canvas.setFont("Times-Roman", 10.5)
    canvas.drawCentredString(
        ANCHO_A4 / 2.0,
        y_top - 1.98 * cm,
        "Departamento de Electrónica, Telecomunicaciones y Redes de Información",
    )

    # Línea horizontal divisoria
    canvas.setStrokeColor(colors.black)
    canvas.setLineWidth(0.65)
    canvas.line(MARGEN_IZQ, y_top - 2.38 * cm, ANCHO_A4 - MARGEN_DER, y_top - 2.38 * cm)
    canvas.restoreState()


def _encabezado_paginas_siguientes(canvas, doc):
    canvas.saveState()
    y_txt = ALTO_A4 - 1.65 * cm
    canvas.setFont("Times-Roman", 10.5)
    canvas.setFillColor(colors.black)
    canvas.drawRightString(
        ANCHO_A4 - MARGEN_DER,
        y_txt,
        "Laboratorio de Almacenamiento y Procesamiento de Datos",
    )
    canvas.setStrokeColor(colors.black)
    canvas.setLineWidth(0.65)
    canvas.line(MARGEN_IZQ, y_txt - 0.35 * cm, ANCHO_A4 - MARGEN_DER, y_txt - 0.35 * cm)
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
            spaceAfter=10,
        ),
        "practica_title": ParagraphStyle(
            "practica_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=15.5,
            textColor=colors.black,
            alignment=TA_CENTER,
            spaceAfter=14,
        ),
        "sec_h1": ParagraphStyle(
            "sec_h1",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11.0,
            leading=14,
            textColor=colors.black,
            spaceBefore=10,
            spaceAfter=5,
        ),
        "tema_center": ParagraphStyle(
            "tema_center",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.0,
            leading=13.5,
            textColor=colors.black,
            alignment=TA_CENTER,
            spaceAfter=3,
        ),
        "tema_sub": ParagraphStyle(
            "tema_sub",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9.2,
            leading=12.5,
            textColor=colors.HexColor("#334155"),
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "num_item": ParagraphStyle(
            "num_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.8,
            leading=13.2,
            textColor=colors.black,
            alignment=TA_JUSTIFY,
            leftIndent=0.95 * cm,
            bulletIndent=0.0,
            bulletFontName="Helvetica",
            bulletFontSize=9.8,
            spaceAfter=4,
        ),
        "dash_item": ParagraphStyle(
            "dash_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=13.0,
            textColor=colors.black,
            alignment=TA_JUSTIFY,
            leftIndent=1.65 * cm,
            bulletIndent=1.05 * cm,
            bulletFontName="Helvetica",
            bulletFontSize=9.6,
            spaceAfter=3.2,
        ),
        "mat_item": ParagraphStyle(
            "mat_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=12.8,
            textColor=colors.black,
            alignment=TA_LEFT,
            leftIndent=2.1 * cm,
            bulletIndent=1.5 * cm,
            bulletFontName="Helvetica",
            bulletFontSize=9.6,
            spaceAfter=2.2,
        ),
        "ref_item": ParagraphStyle(
            "ref_item",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.4,
            leading=12.6,
            textColor=colors.black,
            alignment=TA_JUSTIFY,
            leftIndent=1.25 * cm,
            bulletIndent=0.75 * cm,
            bulletFontName="Helvetica",
            bulletFontSize=9.4,
            spaceAfter=4,
        ),
        "firma_lbl": ParagraphStyle(
            "firma_lbl",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.6,
            leading=12.8,
            textColor=colors.black,
        ),
        "firma_val": ParagraphStyle(
            "firma_val",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=12.8,
            textColor=colors.black,
        ),
    }


def _detectar_archivo(archivos: List[str], prefijo: str, respaldo: str) -> str:
    for a in archivos:
        if a.startswith(prefijo):
            return a
    return respaldo


def generar_pdf_hoja_guia(
    escenario: Dict[str, Any],
    archivos_paquete: List[str],
    formatos_usados: Dict[str, str],
    info_critico: Optional[Dict[str, str]] = None,
    elaborado_por: str = "Jhoel Beltrán",
    revisado_por: str = "Ing. J. A. Estrada Jiménez. – Profesor de la Asignatura de Almacenamiento y Procesamiento de Datos.",
    ruta_logo: Optional[Path] = None,
) -> bytes:
    """
    Genera la Hoja Guía de la Práctica N° 1 (Etapas 1 y 2 integradas) siguiendo
    el formato institucional oficial del DETRI - FIEE (EPN), sin sección Preparatorio
    y enlazando dinámicamente los nombres reales de los archivos generados.
    """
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

    buf = io.BytesIO()
    doc = BaseDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGEN_IZQ,
        rightMargin=MARGEN_DER,
        topMargin=2.3 * cm,
        bottomMargin=2.35 * cm,
        title=f"Práctica N° 1 - Laboratorio de Almacenamiento y Procesamiento de Datos ({periodo})",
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
            onPage=lambda c, d: _encabezado_primera_pagina(c, d, logo_path),
        ),
        PageTemplate(
            id="LaterPages",
            frames=[frame_later],
            onPage=_encabezado_paginas_siguientes,
        ),
    ])

    story: List[Any] = [NextPageTemplate("LaterPages")]

    # Títulos principales
    story.append(Paragraph("LABORATORIO DE ALMACENAMIENTO Y PROCESAMIENTO DE DATOS", est["lab_title"]))
    story.append(Paragraph("<u>PRÁCTICA N° 1</u>", est["practica_title"]))

    # 1. TEMA
    story.append(Paragraph("1&nbsp;&nbsp;&nbsp;&nbsp;TEMA", est["sec_h1"]))
    story.append(
        Paragraph(
            "INGESTA, VALIDACIÓN DE CALIDAD, TRAZABILIDAD E INTEGRACIÓN MULTIFUENTE DE DATOS EN POSTGRESQL (Parte 1 y 2)",
            est["tema_center"],
        )
    )
    story.append(
        Paragraph(
            f"Escenario asignado: {_txt(meta['dominio_nombre'])} &nbsp;|&nbsp; Período {_txt(periodo)} ({_txt(meta['rango_semestre'])})",
            est["tema_sub"],
        )
    )

    # 2. OBJETIVO
    story.append(Paragraph("2&nbsp;&nbsp;&nbsp;&nbsp;OBJETIVO", est["sec_h1"]))
    story.append(
        Paragraph(
            "Configurar el esquema relacional en PostgreSQL y estructurar la zona de respaldo inmutable (<i>raw</i>), la tabla operativa de préstamos, el registro de auditoría y la tabla de cuarentena.",
            est["num_item"],
            bulletText="2.1",
        )
    )
    story.append(
        Paragraph(
            "Implementar un flujo de ingesta y validación en Python que integre múltiples fuentes de datos, haga cumplir las reglas de negocio y clasifique los registros rechazados mediante categorías de máximo dos palabras.",
            est["num_item"],
            bulletText="2.2",
        )
    )
    story.append(
        Paragraph(
            "Aplicar cargas incrementales mediante operaciones <i>UPSERT</i>, verificar la idempotencia ante reejecuciones y controlar la detención del proceso mediante códigos de salida estándar.",
            est["num_item"],
            bulletText="2.3",
        )
    )

    # 3. EQUIPO Y MATERIALES (sin sección Preparatorio)
    story.append(Paragraph("3&nbsp;&nbsp;&nbsp;&nbsp;EQUIPO Y MATERIALES", est["sec_h1"]))
    materiales = [
        "Computador con al menos 8 GB de RAM y Python 3.10 o superior",
        "PostgreSQL 15+ y herramienta cliente pgAdmin 4",
        "Librerías de Python para lectura de datos y conexión SQL (pandas, psycopg2/psycopg, openpyxl)",
        f"Archivo de préstamos inicial: <b>{_txt(arch_l1)}</b> (formato {_txt(fmt_pres)})",
    ]
    if tiene_l2:
        materiales.append(f"Archivo de préstamos incremental: <b>{_txt(arch_l2)}</b> (formato {_txt(fmt_pres)})")
    materiales.append(f"Catálogo de recursos del laboratorio: <b>{_txt(arch_rec)}</b> (formato {_txt(fmt_rec)})")
    materiales.append(f"Fuente maestra de usuarios: <b>{_txt(arch_usr)}</b> (formato {_txt(fmt_usr)})")
    if arch_crit:
        materiales.append(f"Archivo de prueba de fallo crítico: <b>{_txt(arch_crit)}</b>")
    materiales.append("Archivo informativo del escenario: <b>LEEME_ESCENARIO.txt</b>")

    for mat in materiales:
        story.append(Paragraph(mat, est["mat_item"], bulletText="–"))

    # 4. PROCEDIMIENTO (Parte 1 = Etapa 1, Parte 2 = Etapa 2)
    story.append(Paragraph("4&nbsp;&nbsp;&nbsp;&nbsp;PROCEDIMIENTO", est["sec_h1"]))

    story.append(
        Paragraph(
            "Procedimiento parte 1 (Preparación, respaldo inmutable e ingesta inicial):",
            est["num_item"],
            bulletText="4.1",
        )
    )
    pasos_p1 = [
        f"Descomprimir el paquete del escenario correspondiente al <b>{_txt(meta['dominio_nombre'])}</b> (período {_txt(periodo)}) y revisar las reglas de negocio detalladas en <b>LEEME_ESCENARIO.txt</b>.",
        "Crear la base de datos en PostgreSQL y definir las tablas necesarias para el flujo: <b>usuarios</b>, <b>prestamos</b> (con clave primaria en <i>id_prestamo</i>), <b>cuarentena</b> (incluyendo lote, registro original y <i>causa_rechazo</i>) y <b>auditoria_cargas</b>.",
        f"Cargar la fuente maestra de usuarios desde el archivo <b>{_txt(arch_usr)}</b> en PostgreSQL y leer el catálogo oficial de recursos desde <b>{_txt(arch_rec)}</b>, identificando los equipos en estado <i>Disponible</i> frente a los de <i>Mantenimiento</i> o <i>Baja</i>.",
        f"Implementar un script en Python parametrizable por consola que, antes de cualquier transformación, respalde una copia intacta de <b>{_txt(arch_l1)}</b> dentro de la carpeta <i>raw/L001/</i> para garantizar trazabilidad.",
        f"Procesar el lote inicial <b>{_txt(arch_l1)}</b> validando la estructura obligatoria del archivo y aplicando las reglas de calidad sobre cada fila: completitud de campos obligatorios, unicidad de <i>id_prestamo</i>, fechas válidas dentro del período ({_txt(meta['rango_semestre'])}), coherencia temporal y de estado (<i>Activo</i> sin fecha de devolución; <i>Devuelto</i> con fecha de devolución), integridad referencial contra usuarios y catálogo, y la <b>regla de disponibilidad</b> (un equipo que figura como <i>Activo</i> no puede volver a prestarse hasta ser devuelto).",
        "Insertar únicamente los registros válidos en la tabla <b>prestamos</b>, aislar los registros inválidos en <b>cuarentena</b> etiquetando la causa en máximo dos palabras (ej. <i>Campo vacío</i>, <i>Fecha inválida</i>, <i>Recurso inexistente</i>, <i>Doble préstamo</i>) y registrar el resumen de la ejecución en <b>auditoria_cargas</b> retornando código de salida <b>0</b>.",
    ]
    for paso in pasos_p1:
        story.append(Paragraph(paso, est["dash_item"], bulletText="–"))

    story.append(Spacer(1, 0.1 * cm))
    story.append(
        Paragraph(
            "Procedimiento parte 2 (Carga incremental UPSERT, idempotencia y manejo de fallos):",
            est["num_item"],
            bulletText="4.2",
        )
    )
    pasos_p2 = []
    if tiene_l2:
        pasos_p2.append(
            f"Respaldar en <i>raw/L002/</i> y ejecutar el pipeline sobre el segundo lote <b>{_txt(arch_l2)}</b>, aplicando operaciones <b>UPSERT</b> (<i>INSERT ... ON CONFLICT DO UPDATE</i>) para actualizar los préstamos que cambiaron de estado <i>Activo</i> a <i>Devuelto</i> con su fecha de devolución, sin duplicar claves primarias."
        )
    else:
        pasos_p2.append(
            "Implementar en el script de carga la lógica <b>UPSERT</b> (<i>INSERT ... ON CONFLICT DO UPDATE</i>) sobre la tabla <b>prestamos</b> para permitir futuras actualizaciones de devolución sin duplicar registros."
        )
    pasos_p2.append(
        f"Verificar la <b>idempotencia</b> del proceso volviendo a ejecutar el script con el mismo lote (<b>{_txt(arch_l2 if tiene_l2 else arch_l1)}</b>) y comprobando que el lote repetido sea omitido de forma controlada (estado <i>OMITIDO</i>, código de salida <b>0</b>), manteniendo exactamente cero duplicados tanto en <b>prestamos</b> como en <b>cuarentena</b>."
    )
    if arch_crit:
        pasos_p2.append(
            f"Ejecutar la prueba de error crítico estructural utilizando el archivo <b>{_txt(arch_crit)}</b> ({_txt(info_critico['tipo'])}). Comprobar que el pipeline detecta el fallo antes de insertar registros, registra el incidente en auditoría y finaliza con <b>código de salida 2</b> para indicar al orquestador que no debe reintentar."
        )
    else:
        pasos_p2.append(
            "Simular un error estructural crítico (eliminando una columna obligatoria en una copia de prueba) y comprobar que el pipeline se detiene sin insertar registros, retornando <b>código de salida 2</b>."
        )
    pasos_p2.append(
        "Comprobar los resultados finales en pgAdmin 4 ejecutando consultas SQL de verificación: conteo total de registros consolidados en <b>prestamos</b>, distribución por estado (<i>Activo</i> vs. <i>Devuelto</i>), historial en <b>auditoria_cargas</b> y agrupación en <b>cuarentena</b> por <i>causa_rechazo</i>."
    )

    for paso in pasos_p2:
        story.append(Paragraph(paso, est["dash_item"], bulletText="–"))

    # 5. INFORME
    story.append(Paragraph("5&nbsp;&nbsp;&nbsp;&nbsp;INFORME", est["sec_h1"]))
    story.append(
        Paragraph(
            "Presentar la arquitectura del flujo implementado (zona <i>raw</i>, validación, cuarentena, carga y auditoría) junto con las evidencias de ejecución en consola para cada lote procesado y la prueba de idempotencia.",
            est["num_item"],
            bulletText="5.1",
        )
    )
    story.append(
        Paragraph(
            "Incluir capturas y tablas de resultados obtenidas en pgAdmin 4: total de préstamos válidos consolidados, distribución por estado, resumen de errores en <b>cuarentena</b> agrupados por categoría (máximo dos palabras), detalle de las actualizaciones <i>UPSERT</i> aplicadas y evidencia del código de salida <b>2</b> ante el fallo crítico.",
            est["num_item"],
            bulletText="5.2",
        )
    )
    story.append(
        Paragraph(
            "Conclusiones y recomendaciones.",
            est["num_item"],
            bulletText="5.3",
        )
    )

    # 6. REFERENCIAS + FIRMAS
    bloque_final = [
        Paragraph("6&nbsp;&nbsp;&nbsp;&nbsp;REFERENCIAS", est["sec_h1"]),
        Paragraph(
            "J. Reis y M. Housley, <i>Fundamentals of Data Engineering: Plan and Build Robust Data Systems</i>, 1.ª ed. Sebastopol, CA: O'Reilly Media, 2022.",
            est["ref_item"],
            bulletText="•",
        ),
        Paragraph(
            '"PostgreSQL Documentation – INSERT (ON CONFLICT / UPSERT)". The PostgreSQL Global Development Group. [En línea]. Disponible: https://www.postgresql.org/docs/current/sql-insert.html',
            est["ref_item"],
            bulletText="•",
        ),
        Spacer(1, 0.55 * cm),
    ]

    firmas_tbl = Table(
        [
            [Paragraph("Elaborado por:", est["firma_lbl"]), Paragraph(_txt(elaborado_por), est["firma_val"])],
            [Spacer(1, 0.28 * cm), Spacer(1, 0.28 * cm)],
            [Paragraph("Revisado por:", est["firma_lbl"]), Paragraph(_txt(revisado_por), est["firma_val"])],
        ],
        colWidths=[3.8 * cm, ANCHO_UTIL - 3.8 * cm],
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
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(*args, periodo=periodo, **kwargs),
    )
    return buf.getvalue()


if __name__ == "__main__":
    from generador import construir_zip_estudiantes, generar_escenario

    esc = generar_escenario(
        dominio_key="redes_telecom",
        periodo="2026-B",
        n_lote1=30,
        incluir_lote2=True,
        n_lote2=20,
        porcentaje_error=20,
    )
    _, archivos, info_crit = construir_zip_estudiantes(
        esc,
        formato_prestamos="CSV",
        formato_recursos="JSON",
        formato_usuarios="SQL",
        error_critico="Columna faltante",
    )
    pdf_bytes = generar_pdf_hoja_guia(
        escenario=esc,
        archivos_paquete=archivos,
        formatos_usados={"prestamos": "CSV", "recursos": "JSON", "usuarios": "SQL"},
        info_critico=info_crit,
    )
    salida = Path("prueba_hoja_guia.pdf")
    salida.write_bytes(pdf_bytes)
    print(f"[OK] Hoja Guía generada: {salida.resolve()} ({len(pdf_bytes)} bytes)")