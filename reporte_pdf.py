import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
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

from hoja_guia import (
    NumberedCanvasDETRI,
    dibujar_encabezado_detri_p1,
    dibujar_encabezado_detri_siguiente,
)

ANCHO_A4, ALTO_A4 = A4
MARGEN_IZQ = 2.0 * cm
MARGEN_DER = 2.0 * cm
ANCHO_UTIL = ANCHO_A4 - MARGEN_IZQ - MARGEN_DER  # ~17.0 cm

# Paleta sobria de documento universitario formal (escala de grises y negro)
COLOR_TEXTO = colors.black
COLOR_GRIS_OSCURO = colors.HexColor("#333333")
COLOR_BORDE = colors.HexColor("#555555")
COLOR_BORDE_SUAVE = colors.HexColor("#BDBDBD")
COLOR_HDR_BG = colors.HexColor("#EAECEF")
COLOR_ZEBRA = colors.HexColor("#F8F9FA")
COLOR_CAJA_BG = colors.HexColor("#F7F7F7")


def _txt(valor: Any) -> str:
    """Escapa texto para Paragraph de ReportLab sin romper etiquetas XML."""
    return escape("" if valor is None else str(valor))


def _estilos() -> Dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "lab_title": ParagraphStyle(
            "lab_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12.0,
            leading=15.0,
            textColor=COLOR_TEXTO,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "doc_title": ParagraphStyle(
            "doc_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=14.5,
            textColor=COLOR_TEXTO,
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "doc_sub": ParagraphStyle(
            "doc_sub",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9.0,
            leading=12.0,
            textColor=COLOR_GRIS_OSCURO,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "sec_h1": ParagraphStyle(
            "sec_h1",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13.5,
            textColor=COLOR_TEXTO,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.8,
            leading=12.0,
            textColor=COLOR_TEXTO,
            alignment=TA_JUSTIFY,
            spaceAfter=4,
        ),
        "nota": ParagraphStyle(
            "nota",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11.5,
            textColor=COLOR_GRIS_OSCURO,
            alignment=TA_JUSTIFY,
            spaceAfter=4,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.0,
            leading=10.0,
            textColor=COLOR_TEXTO,
            alignment=TA_LEFT,
        ),
        "th_c": ParagraphStyle(
            "th_c",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.0,
            leading=10.0,
            textColor=COLOR_TEXTO,
            alignment=TA_CENTER,
        ),
        "td": ParagraphStyle(
            "td",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.9,
            leading=10.3,
            textColor=COLOR_TEXTO,
            alignment=TA_LEFT,
        ),
        "td_c": ParagraphStyle(
            "td_c",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.9,
            leading=10.3,
            textColor=COLOR_TEXTO,
            alignment=TA_CENTER,
        ),
        "td_b": ParagraphStyle(
            "td_b",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.9,
            leading=10.3,
            textColor=COLOR_TEXTO,
            alignment=TA_LEFT,
        ),
        "td_code": ParagraphStyle(
            "td_code",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=7.3,
            leading=9.5,
            textColor=COLOR_TEXTO,
            alignment=TA_LEFT,
        ),
        "sql_code": ParagraphStyle(
            "sql_code",
            parent=base["Normal"],
            fontName="Courier",
            fontSize=7.4,
            leading=10.0,
            textColor=COLOR_TEXTO,
            alignment=TA_LEFT,
        ),
        "kv_label": ParagraphStyle(
            "kv_label",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.2,
            leading=10.5,
            textColor=COLOR_TEXTO,
        ),
        "kv_val": ParagraphStyle(
            "kv_val",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=10.5,
            textColor=COLOR_TEXTO,
        ),
    }


def _estilo_tabla_academica(con_fila_total: bool = False) -> TableStyle:
    comandos = [
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_HDR_BG),
        ("LINEABOVE", (0, 0), (-1, 0), 0.9, COLOR_TEXTO),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, COLOR_TEXTO),
        ("LINEBELOW", (0, -1), (-1, -1), 0.9, COLOR_TEXTO),
        ("INNERGRID", (0, 1), (-1, -1), 0.35, COLOR_BORDE_SUAVE),
        ("BOX", (0, 0), (-1, -1), 0.6, COLOR_BORDE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4.0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.0),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
    ]
    if con_fila_total:
        comandos.append(("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, COLOR_ZEBRA]))
        comandos.append(("BACKGROUND", (0, -1), (-1, -1), COLOR_HDR_BG))
        comandos.append(("LINEABOVE", (0, -1), (-1, -1), 0.8, COLOR_TEXTO))
    else:
        comandos.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_ZEBRA]))
    return TableStyle(comandos)


def _crear_doc_detri(buf: io.BytesIO, titulo: str, encabezado_sec: str, logo_path: Path) -> BaseDocTemplate:
    doc = BaseDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGEN_IZQ,
        rightMargin=MARGEN_DER,
        topMargin=2.3 * cm,
        bottomMargin=2.35 * cm,
        title=titulo,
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
            onPage=lambda c, d: dibujar_encabezado_detri_p1(
                c, d, logo_path, margen_izq=MARGEN_IZQ, margen_der=MARGEN_DER
            ),
        ),
        PageTemplate(
            id="LaterPages",
            frames=[frame_later],
            onPage=lambda c, d: dibujar_encabezado_detri_siguiente(
                c, d, encabezado_sec, margen_izq=MARGEN_IZQ, margen_der=MARGEN_DER
            ),
        ),
    ])
    return doc


def generar_pdf_solucionario(
    escenario: Dict[str, Any],
    archivos_paquete: Optional[List[str]] = None,
    info_critico: Optional[Dict[str, str]] = None,
    formatos_usados: Optional[Dict[str, str]] = None,
    practica_numero: str = "1",
    practica_nombre: str = "Práctica N° 1",
    ruta_logo: Optional[Path] = None,
) -> bytes:
    """
    Genera en memoria el Solucionario Docente en formato DETRI - FIEE (EPN)
    para prácticas basadas en el generador reproducible de datos (TIC 1).
    """
    est = _estilos()
    meta = escenario["metadata"]
    periodo = meta["periodo"]
    logo_path = ruta_logo or (Path(__file__).parent / "escudo_epn.png")

    buf = io.BytesIO()
    encabezado_sec = f"Solucionario Docente — Práctica N° {practica_numero} (Almacenamiento y Procesamiento de Datos)"
    doc = _crear_doc_detri(
        buf,
        titulo=f"Solucionario Docente - Practica {practica_numero} ({periodo})",
        encabezado_sec=encabezado_sec,
        logo_path=logo_path,
    )

    story: List[Any] = [NextPageTemplate("LaterPages")]

    story.append(Paragraph("LABORATORIO DE ALMACENAMIENTO Y PROCESAMIENTO DE DATOS", est["lab_title"]))
    story.append(Paragraph(f"<u>GUÍA DE CALIFICACIÓN DOCENTE — PRÁCTICA N° {_txt(practica_numero)}</u>", est["doc_title"]))
    story.append(
        Paragraph(
            f"Documento confidencial de evaluación · {_txt(practica_nombre)}",
            est["doc_sub"],
        )
    )

    # 1. FICHA DEL ESCENARIO Y REPRODUCIBILIDAD
    story.append(Paragraph("1&nbsp;&nbsp;&nbsp;&nbsp;FICHA DEL ESCENARIO Y REPRODUCIBILIDAD", est["sec_h1"]))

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
            Paragraph("Laboratorio / Ámbito:", est["kv_label"]),
            Paragraph(_txt(meta["dominio_nombre"]), est["kv_val"]),
            Paragraph("Período académico:", est["kv_label"]),
            Paragraph(_txt(periodo), est["kv_val"]),
        ],
        [
            Paragraph("Semilla reproducible:", est["kv_label"]),
            Paragraph(_txt(meta["semilla"]), est["td_code"]),
            Paragraph("Rango lectivo:", est["kv_label"]),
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
            Paragraph("Archivos entregados:", est["kv_label"]),
            Paragraph(_txt(archivos_txt), est["td_code"]),
            "",
            "",
        ],
    ]
    ficha_tbl = Table(ficha_rows, colWidths=[3.4 * cm, 5.9 * cm, 3.2 * cm, 4.5 * cm])
    ficha_tbl.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.65, COLOR_BORDE),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, COLOR_BORDE_SUAVE),
            ("SPAN", (1, 4), (3, 4)),
            ("BACKGROUND", (0, 0), (0, -1), COLOR_HDR_BG),
            ("BACKGROUND", (2, 0), (2, 3), COLOR_HDR_BG),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.8),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(ficha_tbl)

    # 2. TOTALES ESPERADOS PARA CALIFICACIÓN
    story.append(Paragraph("2&nbsp;&nbsp;&nbsp;&nbsp;TOTALES ESPERADOS PARA CALIFICACIÓN", est["sec_h1"]))

    lote_rows = [[
        Paragraph("Lote", est["th_c"]),
        Paragraph("Leídos", est["th_c"]),
        Paragraph("Válidos (Nuevos)", est["th_c"]),
        Paragraph("Actualiz. (UPSERT)", est["th_c"]),
        Paragraph("Rechazables", est["th_c"]),
        Paragraph("Limpiables", est["th_c"]),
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
        colWidths=[1.9 * cm, 2.0 * cm, 2.8 * cm, 2.9 * cm, 2.5 * cm, 2.4 * cm, 2.5 * cm],
        repeatRows=1,
    )
    lotes_tbl.setStyle(_estilo_tabla_academica(con_fila_total=False))
    story.append(lotes_tbl)
    story.append(Spacer(1, 0.18 * cm))

    estado_bd_txt = (
        f"<b>Resultado esperado en PostgreSQL (tabla prestamos, solo registros limpios):</b> "
        f"<b>{meta['total_bd_limpio']}</b> préstamos únicos consolidados "
        f"(<b>{meta['activos_finales']}</b> en estado <i>Activo</i> con <i>fecha_devolucion</i> en NULL "
        f"y <b>{meta['devueltos_finales']}</b> en estado <i>Devuelto</i>)."
    )
    total_limp = sum(r["limpiables"] for r in escenario["resumen_lotes"].values())
    if total_limp > 0:
        estado_bd_txt += (
            f" <i>Nota:</i> Si el estudiante normaliza los <b>{total_limp}</b> registros con errores "
            f"<b>Limpiables</b> en lugar de aislarlos, el total consolidado será de "
            f"<b>{meta['total_bd_limpio'] + total_limp}</b> registros."
        )
    story.append(Paragraph(estado_bd_txt, est["body"]))

    if info_critico:
        crit_txt = (
            f"<b>Prueba de error crítico (código de salida 2):</b> Archivo "
            f"<font name='Courier'>{_txt(info_critico['archivo'])}</font> ({_txt(info_critico['tipo'])}). "
            f"{_txt(info_critico['detalle'])} El flujo del estudiante debe detenerse antes de insertar registros "
            "y finalizar con código de salida <b>2</b>."
        )
        story.append(Paragraph(crit_txt, est["body"]))

    # 3. RESUMEN DE ERRORES POR CATEGORÍA (GROUP BY)
    story.append(Paragraph("3&nbsp;&nbsp;&nbsp;&nbsp;RESUMEN DE ERRORES POR CATEGORÍA (CRUCE CON GROUP BY)", est["sec_h1"]))

    conteo = escenario["conteo_categorias"]
    if conteo:
        cat_rows = [[
            Paragraph("Categoría (máx. 2 palabras)", est["th"]),
            Paragraph("Clasificación", est["th_c"]),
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

        cat_tbl = Table(cat_rows, colWidths=[6.4 * cm, 3.8 * cm, 3.0 * cm, 3.8 * cm], repeatRows=1)
        cat_tbl.setStyle(_estilo_tabla_academica(con_fila_total=True))
        story.append(cat_tbl)
    else:
        story.append(Paragraph("No se inyectaron errores en este escenario (porcentaje de error = 0%).", est["body"]))

    # 4. DETALLE EXACTO DE ERRORES INYECTADOS
    story.append(KeepTogether([
        Paragraph("4&nbsp;&nbsp;&nbsp;&nbsp;DETALLE EXACTO DE ERRORES INYECTADOS (UBICACIÓN Y CAUSA)", est["sec_h1"]),
        Paragraph(
            "Nota: La columna <i>Fila</i> corresponde al número de línea en CSV/Excel (la fila 1 corresponde al encabezado y los registros inician en la fila 2).",
            est["nota"],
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
            Paragraph("Tipo", est["th_c"]),
            Paragraph("Valor erróneo", est["th"]),
            Paragraph("Motivo del error", est["th"]),
        ]]
        for e in errores_ordenados:
            err_rows.append([
                Paragraph(_txt(e["lote"]), est["td_c"]),
                Paragraph(str(e["fila"]), est["td_c"]),
                Paragraph(_txt(e["id_registro"]), est["td_code"]),
                Paragraph(_txt(e["categoria"]), est["td_b"]),
                Paragraph(_txt(e["grupo"]), est["td_c"]),
                Paragraph(_txt(e["valor_erroneo"]), est["td_code"]),
                Paragraph(_txt(e["explicacion"]), est["td"]),
            ])

        err_tbl = Table(
            err_rows,
            colWidths=[1.4 * cm, 1.0 * cm, 1.6 * cm, 2.7 * cm, 1.9 * cm, 2.6 * cm, 5.8 * cm],
            repeatRows=1,
        )
        estilo_err = _estilo_tabla_academica(con_fila_total=False)
        estilo_err.add("VALIGN", (0, 1), (-1, -1), "TOP")
        estilo_err.add("TOPPADDING", (0, 0), (-1, -1), 3.4)
        estilo_err.add("BOTTOMPADDING", (0, 0), (-1, -1), 3.4)
        err_tbl.setStyle(estilo_err)
        story.append(err_tbl)
    else:
        story.append(Paragraph("Sin registros erróneos en este escenario.", est["body"]))

    # 5. ACTUALIZACIONES UPSERT ESPERADAS EN L002
    updates = escenario.get("actualizaciones_upsert", [])
    sec_sql_num = 5
    if updates:
        sec_sql_num = 6
        story.append(KeepTogether([
            Paragraph("5&nbsp;&nbsp;&nbsp;&nbsp;ACTUALIZACIONES UPSERT ESPERADAS (LOTE L002)", est["sec_h1"]),
            Paragraph(
                "Los siguientes préstamos iniciaron como <i>Activo</i> en L001 y deben actualizarse a <i>Devuelto</i> al procesar L002 sin duplicar su clave primaria:",
                est["nota"],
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
            colWidths=[2.7 * cm, 2.7 * cm, 2.7 * cm, 2.8 * cm, 2.8 * cm, 3.3 * cm],
            repeatRows=1,
        )
        upd_tbl.setStyle(_estilo_tabla_academica(con_fila_total=False))
        story.append(upd_tbl)

    # 6. CONSULTAS SQL DE VERIFICACIÓN (pgAdmin 4)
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
    caja_sql = Table([[Preformatted(sql_script, est["sql_code"])]], colWidths=[ANCHO_UTIL])
    caja_sql.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), COLOR_CAJA_BG),
            ("BOX", (0, 0), (-1, -1), 0.6, COLOR_BORDE),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(KeepTogether([
        Paragraph(f"{sec_sql_num}&nbsp;&nbsp;&nbsp;&nbsp;CONSULTAS SQL DE VERIFICACIÓN RÁPIDA (pgAdmin 4)", est["sec_h1"]),
        Paragraph(
            "Ejecute estas tres consultas en la base de datos del estudiante para contrastar sus resultados frente a las secciones 2 y 3:",
            est["nota"],
        ),
        caja_sql,
    ]))

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: NumberedCanvasDETRI(
            *args, periodo=periodo, margen_izq=MARGEN_IZQ, margen_der=MARGEN_DER, **kwargs
        ),
    )
    return buf.getvalue()


def generar_pdf_solucionario_externo(
    practica: Dict[str, Any],
    periodo: str,
    dominio_nombre: str,
    rango_semestre: str,
    ruta_logo: Optional[Path] = None,
) -> bytes:
    """
    Genera en memoria la Guía de Calificación Docente en formato DETRI - FIEE
    para prácticas de entorno propio / orquestación (ej. Práctica N° 4 — TIC 2).
    """
    est = _estilos()
    ent = practica.get("entorno", {})
    num_prac = str(practica.get("numero", "4"))
    nombre_prac = practica.get("nombre_selector", f"Práctica N° {num_prac}")
    logo_path = ruta_logo or (Path(__file__).parent / "escudo_epn.png")

    buf = io.BytesIO()
    encabezado_sec = f"Guía Docente — Práctica N° {num_prac} (Almacenamiento y Procesamiento de Datos)"
    doc = _crear_doc_detri(
        buf,
        titulo=f"Guia Calificacion Docente - Practica {num_prac} ({periodo})",
        encabezado_sec=encabezado_sec,
        logo_path=logo_path,
    )

    story: List[Any] = [NextPageTemplate("LaterPages")]

    story.append(Paragraph("LABORATORIO DE ALMACENAMIENTO Y PROCESAMIENTO DE DATOS", est["lab_title"]))
    story.append(Paragraph(f"<u>GUÍA DE CALIFICACIÓN DOCENTE — PRÁCTICA N° {_txt(num_prac)}</u>", est["doc_title"]))
    story.append(Paragraph(f"Documento de referencia para evaluación · {_txt(nombre_prac)}", est["doc_sub"]))

    # 1. FICHA DE LA PRÁCTICA Y ENTORNO
    story.append(Paragraph("1&nbsp;&nbsp;&nbsp;&nbsp;FICHA DE LA PRÁCTICA Y ENTORNO DE EJECUCIÓN", est["sec_h1"]))
    fecha_gen = datetime.now().strftime("%Y-%m-%d %H:%M")
    ficha_rows = [
        [
            Paragraph("Componente:", est["kv_label"]),
            Paragraph(_txt(practica.get("componente", "")), est["kv_val"]),
            Paragraph("Período académico:", est["kv_label"]),
            Paragraph(_txt(periodo), est["kv_val"]),
        ],
        [
            Paragraph("Escenario / Ámbito:", est["kv_label"]),
            Paragraph(_txt(dominio_nombre), est["kv_val"]),
            Paragraph("Rango lectivo:", est["kv_label"]),
            Paragraph(_txt(rango_semestre), est["kv_val"]),
        ],
        [
            Paragraph("Responsable técnico:", est["kv_label"]),
            Paragraph(_txt(practica.get("elaborado_por", "")), est["kv_val"]),
            Paragraph("Fecha de emisión:", est["kv_label"]),
            Paragraph(fecha_gen, est["kv_val"]),
        ],
        [
            Paragraph("Distribución:", est["kv_label"]),
            Paragraph(
                _txt(ent.get("nota_entrega_paquete", "Distribuido mediante el aula virtual de la asignatura.")),
                est["kv_val"],
            ),
            "",
            "",
        ],
    ]
    ficha_tbl = Table(ficha_rows, colWidths=[3.3 * cm, 6.2 * cm, 3.1 * cm, 4.4 * cm])
    ficha_tbl.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.65, COLOR_BORDE),
            ("INNERGRID", (0, 0), (-1, -1), 0.35, COLOR_BORDE_SUAVE),
            ("SPAN", (1, 3), (3, 3)),
            ("BACKGROUND", (0, 0), (0, -1), COLOR_HDR_BG),
            ("BACKGROUND", (2, 0), (2, 2), COLOR_HDR_BG),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.8),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(ficha_tbl)

    # 2. RESULTADOS ESPERADOS EN LAS PRUEBAS DE LA GUÍA
    pruebas_ref = ent.get("pruebas_referencia", [])
    if pruebas_ref:
        story.append(Paragraph("2&nbsp;&nbsp;&nbsp;&nbsp;RESULTADOS ESPERADOS EN LAS PRUEBAS DE LA GUÍA", est["sec_h1"]))
        pr_rows = [[
            Paragraph("Prueba evaluada", est["th"]),
            Paragraph("Estado", est["th_c"]),
            Paragraph("Reintentos", est["th_c"]),
            Paragraph("Evidencia esperada", est["th"]),
        ]]
        for p in pruebas_ref:
            pr_rows.append([
                Paragraph(_txt(p["Prueba"]), est["td_b"]),
                Paragraph(_txt(p["Estado esperado"]), est["td_c"]),
                Paragraph(_txt(p["Reintentos"]), est["td_c"]),
                Paragraph(_txt(p["Resultado esperado"]), est["td"]),
            ])
        pr_tbl = Table(pr_rows, colWidths=[4.7 * cm, 2.0 * cm, 1.9 * cm, 8.4 * cm], repeatRows=1)
        pr_tbl.setStyle(_estilo_tabla_academica(con_fila_total=False))
        story.append(pr_tbl)

    # 3. REGISTROS ESPERADOS EN POSTGRESQL (LOTE REF_001)
    datos_ref = ent.get("datos_referencia", [])
    if datos_ref:
        story.append(Paragraph("3&nbsp;&nbsp;&nbsp;&nbsp;REGISTROS ESPERADOS EN POSTGRESQL (LOTE REF_001)", est["sec_h1"]))
        dr_rows = [[
            Paragraph("id_prestamo", est["th_c"]),
            Paragraph("id_equipo", est["th_c"]),
            Paragraph("fecha_prestamo", est["th_c"]),
            Paragraph("estado", est["th_c"]),
        ]]
        for r in datos_ref:
            dr_rows.append([
                Paragraph(f"<b>{_txt(r['id_prestamo'])}</b>", est["td_c"]),
                Paragraph(_txt(r["id_equipo"]), est["td_c"]),
                Paragraph(_txt(r["fecha_prestamo"]), est["td_c"]),
                Paragraph(_txt(r["estado"]), est["td_c"]),
            ])
        dr_tbl = Table(dr_rows, colWidths=[4.2 * cm, 4.2 * cm, 4.3 * cm, 4.3 * cm], repeatRows=1)
        dr_tbl.setStyle(_estilo_tabla_academica(con_fila_total=False))
        story.append(dr_tbl)
        res33 = ent.get("resumen_serie_33", {})
        if res33.get("nota_lote30"):
            story.append(Spacer(1, 0.14 * cm))
            story.append(Paragraph(f"<b>Verificación de persistencia e idempotencia:</b> {_txt(res33['nota_lote30'])}", est["body"]))

    # 4. COMANDOS DE VERIFICACIÓN AUTOMÁTICA PARA EL DOCENTE
    comandos = ent.get("comandos_verificacion", "")
    if comandos:
        caja_cmd = Table([[Preformatted(comandos, est["sql_code"])]], colWidths=[ANCHO_UTIL])
        caja_cmd.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_CAJA_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, COLOR_BORDE),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ])
        )
        story.append(KeepTogether([
            Paragraph("4&nbsp;&nbsp;&nbsp;&nbsp;COMANDOS DE VERIFICACIÓN AUTOMÁTICA (POWERSHELL / DOCKER)", est["sec_h1"]),
            Paragraph("Ejecute los siguientes comandos dentro de la carpeta del proyecto para validar el entorno del estudiante:", est["nota"]),
            caja_cmd,
        ]))

    # 5. RESUMEN Y CATÁLOGO DE ESCENARIOS DE FALLO (SERIE DE 33 EJECUCIONES)
    catalogo = ent.get("catalogo_fallos", [])
    res33 = ent.get("resumen_serie_33", {})
    if catalogo:
        story.append(KeepTogether([
            Paragraph("5&nbsp;&nbsp;&nbsp;&nbsp;CATÁLOGO DE ESCENARIOS DE FALLO (laboratorio_fallos)", est["sec_h1"]),
            Paragraph(
                f"Serie ampliada de <b>{res33.get('total', 33)} ejecuciones</b> ({res33.get('total_success', 11)} SUCCESS y {res33.get('total_failure', 22)} FAILURE): "
                f"<b>{res33.get('exito_primer_intento', 2)}</b> exitosas al primer intento (control + duplicados), "
                f"<b>{res33.get('recuperados', 9)}</b> recuperadas tras 1 reintento de 5 s, "
                f"<b>{res33.get('detenidos_sin_reintento', 20)}</b> detenidas inmediatamente sin reintentar y "
                f"<b>{res33.get('agotaron_reintento', 2)}</b> que agotaron el reintento (fallos persistentes). "
                f"Se complementa con <b>{res33.get('pruebas_pytest', 37)} pruebas unitarias</b> en pytest.",
                est["body"],
            ),
        ]))

        cat_rows = [[
            Paragraph("Código", est["th_c"]),
            Paragraph("tipo_error (Launchpad)", est["th"]),
            Paragraph("Etapa", est["th"]),
            Paragraph("Problema", est["th"]),
            Paragraph("Resultado", est["th_c"]),
        ]]
        for item in catalogo:
            cat_rows.append([
                Paragraph(_txt(item["codigo"]), est["td_c"]),
                Paragraph(_txt(item["tipo_error"]), est["td_code"]),
                Paragraph(_txt(item["etapa"]), est["td"]),
                Paragraph(_txt(item["problema"]), est["td"]),
                Paragraph(_txt(item["resultado"]), est["td_c"]),
            ])
        cat_tbl = Table(cat_rows, colWidths=[1.6 * cm, 4.1 * cm, 3.2 * cm, 5.4 * cm, 2.7 * cm], repeatRows=1)
        est_cat = _estilo_tabla_academica(con_fila_total=False)
        est_cat.add("TOPPADDING", (0, 0), (-1, -1), 2.8)
        est_cat.add("BOTTOMPADDING", (0, 0), (-1, -1), 2.8)
        cat_tbl.setStyle(est_cat)
        story.append(cat_tbl)

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: NumberedCanvasDETRI(
            *args, periodo=periodo, margen_izq=MARGEN_IZQ, margen_der=MARGEN_DER, **kwargs
        ),
    )
    return buf.getvalue()


if __name__ == "__main__":
    from hoja_guia import cargar_practicas

    practicas = cargar_practicas()
    p4 = practicas["tic2_practica_4"]
    pdf_p4 = generar_pdf_solucionario_externo(
        practica=p4,
        periodo="2026-B",
        dominio_nombre="Laboratorio de Redes y Telecomunicaciones",
        rango_semestre="2026-10-05 a 2027-02-12",
    )
    Path("prueba_docente_p4.pdf").write_bytes(pdf_p4)
    print(f"[OK] Guía Docente Práctica 4 generada ({len(pdf_p4)} bytes)")