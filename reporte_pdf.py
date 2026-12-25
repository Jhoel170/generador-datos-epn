import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Paleta institucional sobria EPN (FIEE - DETRI)
COLOR_NAVY = colors.HexColor("#0B2D5C")
COLOR_BLUE = colors.HexColor("#1E4E8C")
COLOR_GOLD = colors.HexColor("#B48A1E")
COLOR_DARK = colors.HexColor("#1E293B")
COLOR_MUTED = colors.HexColor("#475569")
COLOR_BORDER = colors.HexColor("#CBD5E1")
COLOR_LIGHT_BG = colors.HexColor("#F8FAFC")
COLOR_ZEBRA = colors.HexColor("#F1F5F9")
COLOR_SOFT_RED = colors.HexColor("#FEF2F2")
COLOR_RED_TXT = colors.HexColor("#991B1B")
COLOR_AMBER_TXT = colors.HexColor("#92400E")
COLOR_SOFT_GREEN = colors.HexColor("#F0FDF4")
COLOR_GREEN_TXT = colors.HexColor("#166534")
COLOR_SQL_BG = colors.HexColor("#F8FAFC")


def _txt(valor: Any) -> str:
    """Escapa texto para Paragraph de ReportLab sin romper etiquetas XML."""
    return escape("" if valor is None else str(valor))


def _estilos() -> Dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "inst_title": ParagraphStyle(
            "inst_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=15,
            textColor=COLOR_NAVY,
            alignment=TA_CENTER,
        ),
        "inst_sub": ParagraphStyle(
            "inst_sub",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.8,
            leading=11.5,
            textColor=COLOR_BLUE,
            alignment=TA_CENTER,
        ),
        "inst_dept": ParagraphStyle(
            "inst_dept",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10,
            textColor=COLOR_MUTED,
            alignment=TA_CENTER,
        ),
        "doc_banner": ParagraphStyle(
            "doc_banner",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.2,
            leading=13,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "badge_epn": ParagraphStyle(
            "badge_epn",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=18,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "badge_sub": ParagraphStyle(
            "badge_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=6.8,
            leading=8.5,
            textColor=colors.HexColor("#CBD5E1"),
            alignment=TA_CENTER,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13.5,
            textColor=COLOR_NAVY,
            spaceBefore=6,
            spaceAfter=2,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.8,
            leading=12,
            textColor=COLOR_DARK,
            spaceAfter=4,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.0,
            leading=10,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
        "th_c": ParagraphStyle(
            "th_c",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.0,
            leading=10,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "td": ParagraphStyle(
            "td",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10.2,
            textColor=COLOR_DARK,
            alignment=TA_LEFT,
        ),
        "td_c": ParagraphStyle(
            "td_c",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10.2,
            textColor=COLOR_DARK,
            alignment=TA_CENTER,
        ),
        "td_b": ParagraphStyle(
            "td_b",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=10.2,
            textColor=COLOR_NAVY,
            alignment=TA_LEFT,
        ),
        "td_code": ParagraphStyle(
            "td_code",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=7.4,
            leading=9.6,
            textColor=COLOR_DARK,
            alignment=TA_LEFT,
        ),
        "sql_code": ParagraphStyle(
            "sql_code",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=7.6,
            leading=10.2,
            textColor=COLOR_DARK,
            alignment=TA_LEFT,
        ),
        "kv_label": ParagraphStyle(
            "kv_label",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.2,
            leading=10.5,
            textColor=COLOR_NAVY,
        ),
        "kv_val": ParagraphStyle(
            "kv_val",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=10.5,
            textColor=COLOR_DARK,
        ),
    }


def _dibujar_pie_pagina(canvas, doc_obj, periodo: str):
    canvas.saveState()
    ancho, _ = A4
    y_linea = 1.25 * cm
    canvas.setStrokeColor(COLOR_BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(1.6 * cm, y_linea, ancho - 1.6 * cm, y_linea)

    canvas.setFont("Helvetica", 7.8)
    canvas.setFillColor(COLOR_MUTED)
    canvas.drawString(
        1.6 * cm,
        0.85 * cm,
        f"EPN · FIEE - DETRI · Almacenamiento y Procesamiento de Datos · Solucionario Docente ({periodo})",
    )
    canvas.drawRightString(ancho - 1.6 * cm, 0.85 * cm, f"Página {canvas.getPageNumber()}")
    canvas.restoreState()


def _bloque_titulo_seccion(texto: str, est: Dict[str, ParagraphStyle]) -> Table:
    tbl = Table([[Paragraph(_txt(texto), est["h1"])]], colWidths=[17.8 * cm])
    tbl.setStyle(
        TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("LINEBELOW", (0, 0), (-1, -1), 1.0, COLOR_BLUE),
        ])
    )
    return tbl


def generar_pdf_solucionario(
    escenario: Dict[str, Any],
    archivos_paquete: Optional[List[str]] = None,
    info_critico: Optional[Dict[str, str]] = None,
    formatos_usados: Optional[Dict[str, str]] = None,
    ruta_logo: Optional[Path] = None,
) -> bytes:
    """Genera en memoria el PDF Solucionario del docente en formato institucional EPN."""
    est = _estilos()
    meta = escenario["metadata"]
    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.7 * cm,
        title=f"Solucionario Docente EPN - {meta['dominio_nombre']} ({meta['periodo']})",
        author="Escuela Politécnica Nacional - FIEE / DETRI",
    )

    story: List[Any] = []
    ancho_util = 17.8 * cm

    # 1. Encabezado institucional EPN
    logo_path = ruta_logo or (Path(__file__).parent / "escudo_epn.png")
    if logo_path.exists():
        celda_izq: Any = RLImage(str(logo_path), width=2.1 * cm, height=2.1 * cm)
        bg_izq = colors.white
    else:
        celda_izq = [
            Paragraph("EPN", est["badge_epn"]),
            Paragraph("FIEE · DETRI<br/>QUITO", est["badge_sub"]),
        ]
        bg_izq = COLOR_NAVY

    celda_centro = [
        Paragraph("ESCUELA POLITÉCNICA NACIONAL", est["inst_title"]),
        Paragraph("FACULTAD DE INGENIERÍA ELÉCTRICA Y ELECTRÓNICA", est["inst_sub"]),
        Paragraph(
            "Carrera de Tecnologías de la Información · Almacenamiento y Procesamiento de Datos",
            est["inst_dept"],
        ),
    ]
    celda_der = [
        Paragraph(
            "PERIODO",
            ParagraphStyle("p_lbl", parent=est["td_c"], fontName="Helvetica-Bold", fontSize=7.2, textColor=COLOR_MUTED),
        ),
        Paragraph(
            _txt(meta["periodo"]),
            ParagraphStyle("p_val", parent=est["td_c"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=COLOR_NAVY),
        ),
        Paragraph(
            "SOLUCIONARIO",
            ParagraphStyle("p_tag", parent=est["td_c"], fontName="Helvetica-Bold", fontSize=7.0, textColor=COLOR_GOLD),
        ),
    ]

    hdr_tbl = Table(
        [
            [celda_izq, celda_centro, celda_der],
            [Paragraph("GUÍA DE CALIFICACIÓN Y MAPA DE ERRORES PARA EL DOCENTE", est["doc_banner"]), "", ""],
        ],
        colWidths=[2.8 * cm, 12.0 * cm, 3.0 * cm],
    )
    hdr_tbl.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 1.0, COLOR_NAVY),
            ("INNERGRID", (0, 0), (-1, 0), 0.5, COLOR_BORDER),
            ("SPAN", (0, 1), (2, 1)),
            ("BACKGROUND", (0, 0), (0, 0), bg_izq),
            ("BACKGROUND", (1, 0), (1, 0), colors.white),
            ("BACKGROUND", (2, 0), (2, 0), COLOR_LIGHT_BG),
            ("BACKGROUND", (0, 1), (2, 1), COLOR_NAVY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (0, 0), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, 0), 7),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
            ("TOPPADDING", (0, 1), (-1, 1), 5),
            ("BOTTOMPADDING", (0, 1), (-1, 1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(hdr_tbl)
    story.append(Spacer(1, 0.25 * cm))

    # 2. Ficha del escenario y reproducibilidad
    story.append(_bloque_titulo_seccion("1. Ficha del escenario y reproducibilidad", est))
    story.append(Spacer(1, 0.12 * cm))

    fecha_gen = datetime.now().strftime("%Y-%m-%d %H:%M")
    fmt_txt = (
        f"Préstamos: {formatos_usados.get('prestamos', 'CSV')} | "
        f"Recursos: {formatos_usados.get('recursos', 'JSON')} | "
        f"Usuarios: {formatos_usados.get('usuarios', 'SQL')}"
        if formatos_usados
        else "Configurable desde la aplicación"
    )
    archivos_txt = ", ".join(archivos_paquete) if archivos_paquete else "Paquete estándar de lotes y catálogos"

    ficha_rows = [
        [
            Paragraph("Laboratorio / Dominio:", est["kv_label"]),
            Paragraph(_txt(meta["dominio_nombre"]), est["kv_val"]),
            Paragraph("Periodo académico:", est["kv_label"]),
            Paragraph(_txt(meta["periodo"]), est["kv_val"]),
        ],
        [
            Paragraph("Semilla reproducible:", est["kv_label"]),
            Paragraph(_txt(meta["semilla"]), est["td_code"]),
            Paragraph("Rango de fechas:", est["kv_label"]),
            Paragraph(_txt(meta["rango_semestre"]), est["kv_val"]),
        ],
        [
            Paragraph("Porcentaje de error:", est["kv_label"]),
            Paragraph(f"{meta['porcentaje_error']}% por lote", est["kv_val"]),
            Paragraph("Fecha de generación:", est["kv_label"]),
            Paragraph(fecha_gen, est["kv_val"]),
        ],
        [
            Paragraph("Formatos exportados:", est["kv_label"]),
            Paragraph(_txt(fmt_txt), est["kv_val"]),
            Paragraph("Catálogos base:", est["kv_label"]),
            Paragraph(f"{meta['total_usuarios']} usuarios · {meta['total_recursos']} recursos", est["kv_val"]),
        ],
        [
            Paragraph("Archivos del paquete:", est["kv_label"]),
            Paragraph(_txt(archivos_txt), est["td_code"]),
            "",
            "",
        ],
    ]
    ficha_tbl = Table(ficha_rows, colWidths=[3.5 * cm, 6.2 * cm, 3.4 * cm, 4.7 * cm])
    ficha_tbl.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.7, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
            ("SPAN", (1, 4), (3, 4)),
            ("BACKGROUND", (0, 0), (0, -1), COLOR_LIGHT_BG),
            ("BACKGROUND", (2, 0), (2, 3), COLOR_LIGHT_BG),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(ficha_tbl)
    story.append(Spacer(1, 0.22 * cm))

    # 3. Totales esperados para calificación rápida
    story.append(_bloque_titulo_seccion("2. Totales esperados para calificación rápida", est))
    story.append(Spacer(1, 0.12 * cm))

    lote_rows = [[
        Paragraph("Lote", est["th_c"]),
        Paragraph("Leídos", est["th_c"]),
        Paragraph("Válidos (Nuevos)", est["th_c"]),
        Paragraph("Actualiz. (UPSERT)", est["th_c"]),
        Paragraph("Errores Rechazables", est["th_c"]),
        Paragraph("Errores Limpiables", est["th_c"]),
        Paragraph("Total Errores", est["th_c"]),
    ]]
    for nombre_lote, res in escenario["resumen_lotes"].items():
        lote_rows.append([
            Paragraph(f"<b>{_txt(nombre_lote)}</b>", est["td_c"]),
            Paragraph(str(res["leidos"]), est["td_c"]),
            Paragraph(str(res["insertados"]), est["td_c"]),
            Paragraph(str(res["actualizados"]), est["td_c"]),
            Paragraph(str(res["rechazables"]), est["td_c"]),
            Paragraph(str(res["limpiables"]), est["td_c"]),
            Paragraph(f"<b>{res['errores_totales']}</b>", est["td_c"]),
        ])

    lotes_tbl = Table(
        lote_rows,
        colWidths=[2.0 * cm, 2.1 * cm, 2.9 * cm, 3.0 * cm, 2.8 * cm, 2.7 * cm, 2.3 * cm],
        repeatRows=1,
    )
    lotes_tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_ZEBRA]),
            ("BOX", (0, 0), (-1, -1), 0.7, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ])
    )
    story.append(lotes_tbl)
    story.append(Spacer(1, 0.18 * cm))

    estado_bd_txt = (
        f"<b>Estado final esperado en PostgreSQL (tabla prestamos, solo filas limpias):</b> "
        f"<b>{meta['total_bd_limpio']}</b> préstamos únicos consolidados "
        f"(<b>{meta['activos_finales']}</b> en estado <i>Activo</i> con fecha_devolucion en NULL "
        f"y <b>{meta['devueltos_finales']}</b> en estado <i>Devuelto</i>)."
    )
    total_limp = sum(r["limpiables"] for r in escenario["resumen_lotes"].values())
    if total_limp > 0:
        estado_bd_txt += (
            f"<br/><i>Nota docente:</i> Si el estudiante normaliza los <b>{total_limp}</b> registros con errores "
            f"<b>Limpiables</b> en lugar de rechazarlos, el total válido en BD aumentará hasta "
            f"<b>{meta['total_bd_limpio'] + total_limp}</b> registros."
        )
    caja_bd = Table([[Paragraph(estado_bd_txt, est["body"])]], colWidths=[ancho_util])
    caja_bd.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), COLOR_SOFT_GREEN),
            ("BOX", (0, 0), (-1, -1), 0.6, COLOR_GREEN_TXT),
            ("LINEBEFORE", (0, 0), (0, -1), 3.0, COLOR_GREEN_TXT),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(caja_bd)
    story.append(Spacer(1, 0.18 * cm))

    if info_critico:
        crit_txt = (
            f"<b>Prueba de error crítico (código de salida 2):</b> Se incluyó el archivo "
            f"<font name='Courier'>{_txt(info_critico['archivo'])}</font> con error tipo "
            f"<b>{_txt(info_critico['tipo'])}</b>. {_txt(info_critico['detalle'])} "
            f"El pipeline del estudiante debe detenerse sin insertar datos y retornar código de salida 2."
        )
        caja_crit = Table([[Paragraph(crit_txt, est["body"])]], colWidths=[ancho_util])
        caja_crit.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_SOFT_RED),
                ("BOX", (0, 0), (-1, -1), 0.6, COLOR_RED_TXT),
                ("LINEBEFORE", (0, 0), (0, -1), 3.0, COLOR_RED_TXT),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ])
        )
        story.append(caja_crit)
        story.append(Spacer(1, 0.18 * cm))

    # 4. Resumen por categoría (<= 2 palabras)
    story.append(_bloque_titulo_seccion("3. Resumen de errores por categoría (cruce con GROUP BY)", est))
    story.append(Spacer(1, 0.12 * cm))

    conteo = escenario["conteo_categorias"]
    if conteo:
        cat_rows = [[
            Paragraph("Categoría (<= 2 palabras)", est["th"]),
            Paragraph("Tipo de manejo", est["th_c"]),
            Paragraph("Cantidad", est["th_c"]),
            Paragraph("Porcentaje", est["th_c"]),
        ]]
        total_err_all = sum(conteo.values())
        grupo_por_cat = {e["categoria"]: e["grupo"] for e in escenario["mapa_errores"]}
        for cat, cant in sorted(conteo.items(), key=lambda x: (-x[1], x[0])):
            pct = (cant / total_err_all) * 100 if total_err_all else 0
            grp = grupo_por_cat.get(cat, "Rechazable")
            cat_rows.append([
                Paragraph(_txt(cat), est["td_b"]),
                Paragraph(_txt(grp), est["td_c"]),
                Paragraph(str(cant), est["td_c"]),
                Paragraph(f"{pct:.1f}%", est["td_c"]),
            ])
        cat_rows.append([
            Paragraph("<b>TOTAL DE ERRORES INYECTADOS</b>", est["td_b"]),
            Paragraph("—", est["td_c"]),
            Paragraph(f"<b>{total_err_all}</b>", est["td_c"]),
            Paragraph("<b>100.0%</b>", est["td_c"]),
        ])

        cat_tbl = Table(cat_rows, colWidths=[6.2 * cm, 4.0 * cm, 3.0 * cm, 4.6 * cm], repeatRows=1)
        cat_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, COLOR_ZEBRA]),
                ("BACKGROUND", (0, -1), (-1, -1), COLOR_LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.7, COLOR_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
                ("LINEABOVE", (0, -1), (-1, -1), 1.0, COLOR_NAVY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(cat_tbl)
    else:
        story.append(Paragraph("No se inyectaron errores en este escenario (porcentaje de error = 0%).", est["body"]))

    story.append(Spacer(1, 0.22 * cm))

    # 5. Mapa exacto de errores
    story.append(KeepTogether([
        _bloque_titulo_seccion("4. Detalle exacto de errores inyectados (ubicación y causa)", est),
        Spacer(1, 0.1 * cm),
        Paragraph(
            "Nota: El número de fila corresponde a la línea del archivo CSV/Excel (la fila 1 es el encabezado y los datos inician en la fila 2).",
            est["body"],
        ),
    ]))

    errores_ordenados = sorted(
        escenario["mapa_errores"],
        key=lambda e: (0 if e["lote"] == "L001" else (1 if e["lote"] == "L002" else 2), int(e["fila"])),
    )

    if errores_ordenados:
        err_rows = [[
            Paragraph("Lote", est["th_c"]),
            Paragraph("Fila", est["th_c"]),
            Paragraph("ID Reg.", est["th_c"]),
            Paragraph("Categoría", est["th"]),
            Paragraph("Grupo", est["th_c"]),
            Paragraph("Valor erróneo", est["th"]),
            Paragraph("Por qué está mal", est["th"]),
        ]]
        for e in errores_ordenados:
            color_grp = COLOR_RED_TXT if e["grupo"] == "Rechazable" else COLOR_AMBER_TXT
            st_grp = ParagraphStyle("grp_cell", parent=est["td_c"], fontName="Helvetica-Bold", textColor=color_grp)
            err_rows.append([
                Paragraph(_txt(e["lote"]), est["td_c"]),
                Paragraph(str(e["fila"]), est["td_c"]),
                Paragraph(_txt(e["id_registro"]), est["td_code"]),
                Paragraph(_txt(e["categoria"]), est["td_b"]),
                Paragraph(_txt(e["grupo"]), st_grp),
                Paragraph(_txt(e["valor_erroneo"]), est["td_code"]),
                Paragraph(_txt(e["explicacion"]), est["td"]),
            ])

        err_tbl = Table(
            err_rows,
            colWidths=[1.5 * cm, 1.0 * cm, 1.7 * cm, 2.7 * cm, 1.9 * cm, 2.8 * cm, 6.2 * cm],
            repeatRows=1,
        )
        err_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_ZEBRA]),
                ("BOX", (0, 0), (-1, -1), 0.7, COLOR_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, COLOR_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(err_tbl)
    else:
        story.append(Paragraph("Sin registros erróneos en este escenario.", est["body"]))

    # 6. Actualizaciones UPSERT esperadas en L002
    updates = escenario.get("actualizaciones_upsert", [])
    sec_sql_num = 5
    if updates:
        sec_sql_num = 6
        story.append(Spacer(1, 0.22 * cm))
        story.append(KeepTogether([
            _bloque_titulo_seccion("5. Actualizaciones UPSERT esperadas en el Lote L002", est),
            Spacer(1, 0.1 * cm),
            Paragraph(
                "Los siguientes préstamos se crearon como 'Activo' en L001 y deben actualizarse a 'Devuelto' al procesar L002 sin duplicar su clave primaria:",
                est["body"],
            ),
        ]))

        upd_rows = [[
            Paragraph("ID Préstamo", est["th_c"]),
            Paragraph("Usuario", est["th_c"]),
            Paragraph("Recurso", est["th_c"]),
            Paragraph("Estado L001", est["th_c"]),
            Paragraph("Estado L002", est["th_c"]),
            Paragraph("Fecha devolución", est["th_c"]),
        ]]
        for u in sorted(updates, key=lambda x: x["id_prestamo"]):
            upd_rows.append([
                Paragraph(f"<b>{_txt(u['id_prestamo'])}</b>", est["td_c"]),
                Paragraph(_txt(u["id_usuario"]), est["td_c"]),
                Paragraph(_txt(u["id_recurso"]), est["td_c"]),
                Paragraph(_txt(u["estado_anterior"]), est["td_c"]),
                Paragraph(f"<b>{_txt(u['estado_nuevo'])}</b>", est["td_c"]),
                Paragraph(_txt(u["fecha_devolucion"]), est["td_c"]),
            ])

        upd_tbl = Table(
            upd_rows,
            colWidths=[2.8 * cm, 2.8 * cm, 2.8 * cm, 3.0 * cm, 3.0 * cm, 3.4 * cm],
            repeatRows=1,
        )
        upd_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_BLUE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_ZEBRA]),
                ("BOX", (0, 0), (-1, -1), 0.7, COLOR_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(upd_tbl)

    # 7. Consultas SQL de calificación rápida en pgAdmin 4
    sql_script = (
        f"-- 1. Verificar total consolidado (esperado: {meta['total_bd_limpio']} registros limpios)\n"
        "SELECT COUNT(*) AS total_prestamos FROM prestamos;\n\n"
        f"-- 2. Verificar distribución por estado (esperado: {meta['activos_finales']} Activo, {meta['devueltos_finales']} Devuelto)\n"
        "SELECT estado, COUNT(*) AS cantidad\n"
        "FROM prestamos\n"
        "GROUP BY estado\n"
        "ORDER BY estado;\n\n"
        "-- 3. Verificar rechazos en cuarentena por categoría (comparar con Tabla 3)\n"
        "SELECT causa_rechazo, COUNT(*) AS cantidad\n"
        "FROM cuarentena\n"
        "GROUP BY causa_rechazo\n"
        "ORDER BY cantidad DESC, causa_rechazo;"
    )
    caja_sql = Table([[Preformatted(sql_script, est["sql_code"])]], colWidths=[ancho_util])
    caja_sql.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), COLOR_SQL_BG),
            ("BOX", (0, 0), (-1, -1), 0.7, COLOR_BORDER),
            ("LINEBEFORE", (0, 0), (0, -1), 3.0, COLOR_NAVY),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(KeepTogether([
        Spacer(1, 0.25 * cm),
        _bloque_titulo_seccion(f"{sec_sql_num}. Consultas SQL de calificación rápida (pgAdmin 4)", est),
        Spacer(1, 0.1 * cm),
        Paragraph(
            "Copie y ejecute estas tres consultas en la base de datos del estudiante para contrastar sus resultados contra las tablas 2 y 3 de este solucionario:",
            est["body"],
        ),
        caja_sql,
    ]))

    doc.build(
        story,
        onFirstPage=lambda c, d: _dibujar_pie_pagina(c, d, meta["periodo"]),
        onLaterPages=lambda c, d: _dibujar_pie_pagina(c, d, meta["periodo"]),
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
    pdf_bytes = generar_pdf_solucionario(
        escenario=esc,
        archivos_paquete=archivos,
        info_critico=info_crit,
        formatos_usados={"prestamos": "CSV", "recursos": "JSON", "usuarios": "SQL"},
    )
    salida = Path("prueba_solucionario.pdf")
    salida.write_bytes(pdf_bytes)
    print(f"[OK] PDF Solucionario actualizado: {salida.resolve()} ({len(pdf_bytes)} bytes)")