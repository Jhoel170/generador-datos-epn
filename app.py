import base64
from pathlib import Path

import pandas as pd
import streamlit as st

from generador import (
    CATALOGO_ERRORES,
    ERRORES_CRITICOS_ARCHIVO,
    FORMATOS_SOPORTADOS,
    cargar_dominios,
    construir_zip_estudiantes,
    exportar_tabla,
    generar_escenario,
)
from hoja_guia import generar_pdf_hoja_guia
from reporte_pdf import generar_pdf_solucionario

# ==============================================================================
# CONFIGURACIÓN DE PÁGINA Y ESTILO INSTITUCIONAL EPN (SOBRIO / ACADÉMICO)
# ==============================================================================
st.set_page_config(
    page_title="Generador de Datos de Laboratorio — EPN / DETRI",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS_EPN = """
<style>
    html, body, [class*="css"] {
        font-family: "Segoe UI", "Calibri", Arial, sans-serif;
        color: #1E293B;
    }
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.2rem;
        max-width: 1220px;
    }

    /* Encabezado institucional EPN */
    .epn-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background-color: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 5px solid #0B2D5C;
        border-radius: 4px;
        padding: 16px 22px;
        margin-bottom: 18px;
    }
    .epn-header-left {
        display: flex;
        align-items: center;
        gap: 18px;
    }
    .epn-crest-box {
        width: 64px;
        height: 64px;
        background-color: #0B2D5C;
        color: #FFFFFF;
        border-radius: 4px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        flex-shrink: 0;
        border-bottom: 3px solid #B48A1E;
    }
    .epn-crest-box .epn-sigla {
        font-size: 20px;
        line-height: 1.05;
        letter-spacing: 1px;
    }
    .epn-crest-box .epn-sub {
        font-size: 9px;
        color: #CBD5E1;
        letter-spacing: 0.6px;
        margin-top: 2px;
    }
    .epn-crest-img {
        width: 66px;
        height: 66px;
        object-fit: contain;
        flex-shrink: 0;
    }
    .epn-titles .epn-uni {
        font-size: 18px;
        font-weight: 700;
        color: #0B2D5C;
        letter-spacing: 0.3px;
        margin: 0;
    }
    .epn-titles .epn-fac {
        font-size: 13px;
        font-weight: 600;
        color: #1E4E8C;
        margin: 2px 0 0 0;
    }
    .epn-titles .epn-mat {
        font-size: 12.5px;
        color: #475569;
        margin: 3px 0 0 0;
    }
    .epn-header-right {
        text-align: right;
        border-left: 1px solid #E2E8F0;
        padding-left: 18px;
        min-width: 190px;
    }
    .epn-tag-label {
        font-size: 10.5px;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #64748B;
        font-weight: 600;
    }
    .epn-tag-val {
        font-size: 16px;
        font-weight: 700;
        color: #0B2D5C;
        margin-top: 2px;
    }
    .epn-tag-seed {
        font-size: 11px;
        font-family: Consolas, monospace;
        color: #475569;
        margin-top: 4px;
    }

    /* Tarjetas de métricas sobrias */
    .kpi-card {
        background-color: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-left: 4px solid #0B2D5C;
        border-radius: 4px;
        padding: 12px 14px;
        height: 100%;
    }
    .kpi-card.warn { border-left-color: #B45309; }
    .kpi-card.ok   { border-left-color: #15803D; }
    .kpi-card.info { border-left-color: #1E4E8C; }
    .kpi-label {
        font-size: 11.5px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        color: #475569;
        font-weight: 600;
    }
    .kpi-value {
        font-size: 22px;
        font-weight: 700;
        color: #0F172A;
        margin: 3px 0 2px 0;
    }
    .kpi-detail {
        font-size: 12px;
        color: #64748B;
    }

    /* Paneles de descarga */
    .download-panel {
        background-color: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-radius: 4px;
        padding: 15px 18px;
        margin-bottom: 12px;
    }
    .download-panel h4 {
        color: #0B2D5C;
        margin: 0 0 6px 0;
        font-size: 15px;
    }
    .download-panel p {
        color: #475569;
        font-size: 13px;
        margin: 0 0 6px 0;
    }

    /* Leyenda discreta de colores en vista previa */
    .leyenda-colores {
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
        font-size: 12.5px;
        color: #334155;
        margin: 4px 0 10px 0;
    }
    .leyenda-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    .leyenda-dot {
        width: 12px;
        height: 12px;
        border-radius: 2px;
        border: 1px solid #CBD5E1;
        display: inline-block;
    }

    /* Barra lateral institucional */
    section[data-testid="stSidebar"] {
        background-color: #F8FAFC;
        border-right: 1px solid #CBD5E1;
    }
    section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {
        color: #0B2D5C;
    }

    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
"""
st.markdown(CSS_EPN, unsafe_allow_html=True)

# ==============================================================================
# ESTADO INICIAL DE CONTROLES Y PERFILES RÁPIDOS
# ==============================================================================
RECHAZABLES_KEYS = [k for k, v in CATALOGO_ERRORES.items() if v["grupo"] == "Rechazable"]
LIMPIABLES_KEYS = [k for k, v in CATALOGO_ERRORES.items() if v["grupo"] == "Limpiable"]

BASICOS_SET = {
    "Campo vacío",
    "ID duplicado",
    "Fecha inválida",
    "Recurso inexistente",
    "Usuario inexistente",
    "Estado inválido",
    "Estado incoherente",
    "Fecha incoherente",
}

st.session_state.setdefault("perfil_practica", "Práctica 1 completa (Etapas 1 y 2)")
st.session_state.setdefault("n_lote1", 30)
st.session_state.setdefault("incluir_lote2", True)
st.session_state.setdefault("n_lote2", 20)
st.session_state.setdefault("n_usuarios", 12)
st.session_state.setdefault("porcentaje_error", 20)
st.session_state.setdefault("formato_prestamos", "CSV")
st.session_state.setdefault("formato_recursos", "JSON")
st.session_state.setdefault("formato_usuarios", "SQL")
st.session_state.setdefault("error_critico", "Columna faltante")

for cat in RECHAZABLES_KEYS:
    st.session_state.setdefault(f"err_{cat}", True)
for cat in LIMPIABLES_KEYS:
    st.session_state.setdefault(f"err_{cat}", False)


def _aplicar_perfil_errores(modo: str):
    if modo == "rechazables":
        for c in RECHAZABLES_KEYS:
            st.session_state[f"err_{c}"] = True
        for c in LIMPIABLES_KEYS:
            st.session_state[f"err_{c}"] = False
    elif modo == "todos":
        for c in RECHAZABLES_KEYS + LIMPIABLES_KEYS:
            st.session_state[f"err_{c}"] = True
    elif modo == "basicos":
        for c in RECHAZABLES_KEYS + LIMPIABLES_KEYS:
            st.session_state[f"err_{c}"] = c in BASICOS_SET
    elif modo == "ninguno":
        for c in RECHAZABLES_KEYS + LIMPIABLES_KEYS:
            st.session_state[f"err_{c}"] = False


def _al_cambiar_perfil_practica():
    perfil = st.session_state["perfil_practica"]
    if perfil == "Práctica 1 completa (Etapas 1 y 2)":
        st.session_state["n_lote1"] = 30
        st.session_state["incluir_lote2"] = True
        st.session_state["n_lote2"] = 20
        st.session_state["n_usuarios"] = 12
        st.session_state["porcentaje_error"] = 20
        st.session_state["formato_prestamos"] = "CSV"
        st.session_state["formato_recursos"] = "JSON"
        st.session_state["formato_usuarios"] = "SQL"
        st.session_state["error_critico"] = "Columna faltante"
        _aplicar_perfil_errores("rechazables")
    elif perfil == "Práctica inicial (1 lote, errores básicos)":
        st.session_state["n_lote1"] = 30
        st.session_state["incluir_lote2"] = False
        st.session_state["n_lote2"] = 20
        st.session_state["n_usuarios"] = 10
        st.session_state["porcentaje_error"] = 20
        st.session_state["formato_prestamos"] = "CSV"
        st.session_state["formato_recursos"] = "JSON"
        st.session_state["formato_usuarios"] = "SQL"
        st.session_state["error_critico"] = "Ninguno"
        _aplicar_perfil_errores("basicos")
    elif perfil == "Práctica avanzada (Multiformato + Limpieza)":
        st.session_state["n_lote1"] = 40
        st.session_state["incluir_lote2"] = True
        st.session_state["n_lote2"] = 25
        st.session_state["n_usuarios"] = 15
        st.session_state["porcentaje_error"] = 25
        st.session_state["formato_prestamos"] = "Excel (.xlsx)"
        st.session_state["formato_recursos"] = "JSON"
        st.session_state["formato_usuarios"] = "SQL"
        st.session_state["error_critico"] = "Columna faltante"
        _aplicar_perfil_errores("todos")


def _estilizar_tabla_lote(df: pd.DataFrame, lote_nombre: str, escenario_data: dict):
    """Resalta filas en colores suaves: rojo (Rechazable), amarillo (Limpiable), azul (UPSERT)."""
    mapa_fila_grupo = {
        e["fila"]: e["grupo"]
        for e in escenario_data["mapa_errores"]
        if e["lote"] == lote_nombre
    }
    ids_upsert = (
        {u["id_prestamo"] for u in escenario_data.get("actualizaciones_upsert", [])}
        if lote_nombre == "L002"
        else set()
    )

    def _color_fila(row):
        num_fila = row.name
        grupo = mapa_fila_grupo.get(num_fila)
        if grupo == "Rechazable":
            return ["background-color: #FEE2E2; color: #7F1D1D"] * len(row)
        if grupo == "Limpiable":
            return ["background-color: #FEF3C7; color: #78350F"] * len(row)
        if row.get("id_prestamo") in ids_upsert:
            return ["background-color: #DBEAFE; color: #1E3A8A"] * len(row)
        return [""] * len(row)

    return df.style.apply(_color_fila, axis=1)


def _estilizar_tabla_usuarios(df: pd.DataFrame, escenario_data: dict):
    filas_err = {
        e["fila"] for e in escenario_data["mapa_errores"] if e["lote"] == "USUARIOS"
    }

    def _color_fila(row):
        if row.name in filas_err:
            return ["background-color: #FEF3C7; color: #78350F"] * len(row)
        return [""] * len(row)

    return df.style.apply(_color_fila, axis=1)


# ==============================================================================
# CARGA DE DOMINIOS TI
# ==============================================================================
dominios = cargar_dominios()
claves_dominios = list(dominios.keys())

# ==============================================================================
# BARRA LATERAL: CONFIGURACIÓN DEL ESCENARIO
# ==============================================================================
with st.sidebar:
    st.markdown("### Configuración del Escenario")

    st.selectbox(
        "Perfil rápido de práctica",
        options=[
            "Práctica 1 completa (Etapas 1 y 2)",
            "Práctica inicial (1 lote, errores básicos)",
            "Práctica avanzada (Multiformato + Limpieza)",
            "Personalizado",
        ],
        key="perfil_practica",
        on_change=_al_cambiar_perfil_practica,
        help="Aplica una configuración lista en un clic. Luego puede ajustar cualquier parámetro libremente.",
    )

    periodo = st.text_input(
        "Periodo académico",
        value="2026-B",
        help="Formato recomendado: AAAA-A o AAAA-B (ej. 2026-B, 2027-A). Cambia fechas, usuarios y préstamos.",
    )
    semilla_extra = st.text_input(
        "Paralelo / Variante (opcional)",
        value="",
        placeholder="Ej. GR1, Paralelo A",
        help="Permite generar datasets distintos para diferentes paralelos dentro del mismo semestre.",
    )

    dominio_key = st.selectbox(
        "Ámbito académico (Laboratorio TI)",
        options=claves_dominios,
        format_func=lambda k: dominios[k]["nombre"],
    )
    st.caption(dominios[dominio_key]["descripcion"])

    st.divider()
    st.markdown("### Volumen y Calidad")

    n_lote1 = st.number_input("Registros en Lote L001", min_value=10, max_value=500, step=5, key="n_lote1")
    incluir_lote2 = st.checkbox("Incluir Lote L002 (actualizaciones UPSERT)", key="incluir_lote2")
    n_lote2 = (
        st.number_input("Registros en Lote L002", min_value=5, max_value=300, step=5, key="n_lote2")
        if incluir_lote2
        else 0
    )
    n_usuarios = st.slider("Usuarios en catálogo maestro", min_value=6, max_value=40, key="n_usuarios")
    porcentaje_error = st.slider(
        "Porcentaje de error por lote (%)",
        min_value=0,
        max_value=50,
        step=5,
        key="porcentaje_error",
    )

    st.divider()
    st.markdown("### Formatos y Entrega")

    formato_prestamos = st.selectbox("Formato de Préstamos (L001/L002)", FORMATOS_SOPORTADOS, key="formato_prestamos")
    formato_recursos = st.selectbox("Formato de Catálogo de Recursos", FORMATOS_SOPORTADOS, key="formato_recursos")
    formato_usuarios = st.selectbox("Formato de Usuarios", FORMATOS_SOPORTADOS, key="formato_usuarios")

    delimitador_csv = ","
    if "CSV" in (formato_prestamos, formato_recursos, formato_usuarios):
        delimitador_csv = st.radio(
            "Delimitador para CSV",
            options=[",", ";"],
            format_func=lambda x: "Coma (,)" if x == "," else "Punto y coma (;)",
            horizontal=True,
        )

    error_critico = st.selectbox(
        "Archivo de fallo crítico (código salida 2)",
        options=["Ninguno"] + list(ERRORES_CRITICOS_ARCHIVO.keys()),
        key="error_critico",
        help="Agrega un archivo dañado aparte para evaluar la detención controlada del pipeline.",
    )

    incluir_guia_en_zip = st.checkbox("Incluir Hoja Guía Práctica 1 en el .zip", value=True)
    incluir_leeme_en_zip = st.checkbox("Incluir LEEME_ESCENARIO.txt en el .zip", value=True)

    with st.expander("Firmas de la Hoja Guía (opcional)"):
        elaborado_por = st.text_input("Elaborado por", value="Jhoel Beltrán")
        revisado_por = st.text_input(
            "Revisado por",
            value="Ing. J. A. Estrada Jiménez. – Profesor de la Asignatura de Almacenamiento y Procesamiento de Datos.",
        )

# ==============================================================================
# GENERACIÓN DEL ESCENARIO, HOJA GUÍA, ZIP Y SOLUCIONARIO EN MEMORIA
# ==============================================================================
errores_activos = [
    cat for cat in (RECHAZABLES_KEYS + LIMPIABLES_KEYS) if st.session_state.get(f"err_{cat}", False)
]

escenario = generar_escenario(
    dominio_key=dominio_key,
    periodo=periodo or "2026-B",
    n_lote1=int(n_lote1),
    incluir_lote2=bool(incluir_lote2),
    n_lote2=int(n_lote2) if incluir_lote2 else 0,
    porcentaje_error=int(porcentaje_error),
    errores_activos=errores_activos,
    n_usuarios=int(n_usuarios),
    semilla_extra=semilla_extra,
)

meta = escenario["metadata"]
formatos_usados = {
    "prestamos": formato_prestamos,
    "recursos": formato_recursos,
    "usuarios": formato_usuarios,
}

# Primera pasada rápida para conocer los nombres exactos de los archivos generados
_, archivos_base, info_critico = construir_zip_estudiantes(
    escenario=escenario,
    formato_prestamos=formato_prestamos,
    formato_recursos=formato_recursos,
    formato_usuarios=formato_usuarios,
    delimitador_csv=delimitador_csv,
    error_critico=error_critico,
    incluir_leeme=incluir_leeme_en_zip,
)

nombre_guia_pdf = f"Practica_1_APD_{meta['periodo']}.pdf"
guia_pdf_bytes = generar_pdf_hoja_guia(
    escenario=escenario,
    archivos_paquete=archivos_base,
    formatos_usados=formatos_usados,
    info_critico=info_critico,
    elaborado_por=elaborado_por,
    revisado_por=revisado_por,
)

zip_bytes, archivos_paquete, info_critico = construir_zip_estudiantes(
    escenario=escenario,
    formato_prestamos=formato_prestamos,
    formato_recursos=formato_recursos,
    formato_usuarios=formato_usuarios,
    delimitador_csv=delimitador_csv,
    error_critico=error_critico,
    incluir_leeme=incluir_leeme_en_zip,
    hoja_guia_pdf=(nombre_guia_pdf, guia_pdf_bytes) if incluir_guia_en_zip else None,
)

pdf_solucionario_bytes = generar_pdf_solucionario(
    escenario=escenario,
    archivos_paquete=archivos_paquete,
    info_critico=info_critico,
    formatos_usados=formatos_usados,
)

# ==============================================================================
# ENCABEZADO INSTITUCIONAL EPN
# ==============================================================================
logo_path = Path(__file__).parent / "escudo_epn.png"
if logo_path.exists():
    b64_logo = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    crest_html = f'<img src="data:image/png;base64,{b64_logo}" class="epn-crest-img" alt="Escudo EPN" />'
else:
    crest_html = (
        '<div class="epn-crest-box">'
        '<div class="epn-sigla">EPN</div>'
        '<div class="epn-sub">FIEE · DETRI</div>'
        "</div>"
    )

st.markdown(
    f"""
    <div class="epn-header">
        <div class="epn-header-left">
            {crest_html}
            <div class="epn-titles">
                <p class="epn-uni">ESCUELA POLITÉCNICA NACIONAL</p>
                <p class="epn-fac">Facultad de Ingeniería Eléctrica y Electrónica — DETRI · Carrera de Tecnologías de la Información</p>
                <p class="epn-mat"><strong>Asignatura:</strong> Almacenamiento y Procesamiento de Datos &nbsp;|&nbsp; Generador de Escenarios de Laboratorio</p>
            </div>
        </div>
        <div class="epn-header-right">
            <div class="epn-tag-label">Periodo Académico</div>
            <div class="epn-tag-val">{meta["periodo"]}</div>
            <div class="epn-tag-seed">Semilla: {meta["semilla"]}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# TARJETAS DE RESUMEN EJECUTIVO
# ==============================================================================
total_leidos = sum(r["leidos"] for r in escenario["resumen_lotes"].values())
total_err = len(escenario["mapa_errores"])
total_rech = sum(1 for e in escenario["mapa_errores"] if e["grupo"] == "Rechazable")
total_limp = sum(1 for e in escenario["mapa_errores"] if e["grupo"] == "Limpiable")
total_upsert = len(escenario["actualizaciones_upsert"])

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f"""<div class="kpi-card info">
            <div class="kpi-label">Registros generados</div>
            <div class="kpi-value">{total_leidos}</div>
            <div class="kpi-detail">{len(escenario["lotes"])} lote(s) · {meta["rango_semestre"]}</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f"""<div class="kpi-card ok">
            <div class="kpi-label">Consolidado en PostgreSQL</div>
            <div class="kpi-value">{meta["total_bd_limpio"]}</div>
            <div class="kpi-detail">{meta["activos_finales"]} Activo · {meta["devueltos_finales"]} Devuelto</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f"""<div class="kpi-card warn">
            <div class="kpi-label">Errores inyectados ({meta["porcentaje_error"]}%)</div>
            <div class="kpi-value">{total_err}</div>
            <div class="kpi-detail">{total_rech} rechazables · {total_limp} limpiables</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f"""<div class="kpi-card">
            <div class="kpi-label">Actualizaciones UPSERT</div>
            <div class="kpi-value">{total_upsert}</div>
            <div class="kpi-detail">{meta["total_usuarios"]} usuarios · {meta["total_recursos"]} recursos</div>
        </div>""",
        unsafe_allow_html=True,
    )

st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

# ==============================================================================
# PESTAÑAS PRINCIPALES
# ==============================================================================
tab_descargas, tab_errores, tab_preview = st.tabs([
    "Descargas (Estudiante, Guía y Docente)",
    "Catálogo de Errores (<= 2 palabras)",
    "Vista Previa de Datos y Mapa de Errores",
])

# ------------------------------------------------------------------------------
# PESTAÑA 1: DESCARGAS
# ------------------------------------------------------------------------------
with tab_descargas:
    col_est, col_doc = st.columns(2, gap="large")
    nombre_base = f"EPN_{meta['periodo']}_{meta['dominio_key']}"

    with col_est:
        st.markdown(
            """<div class="download-panel">
                <h4>1. Material para Estudiantes (.zip + Hoja Guía)</h4>
                <p>Incluye únicamente los archivos de datos configurados, el archivo LEEME y la Hoja Guía Práctica N° 1 con los nombres exactos de los archivos actuales (sin pistas de errores).</p>
            </div>""",
            unsafe_allow_html=True,
        )
        st.download_button(
            label="Descargar Paquete de Estudiantes (.zip)",
            data=zip_bytes,
            file_name=f"{nombre_base}_Estudiantes.zip",
            mime="application/zip",
            type="primary",
            use_container_width=True,
        )
        st.download_button(
            label="Descargar Hoja Guía — Práctica N° 1 (.pdf)",
            data=guia_pdf_bytes,
            file_name=nombre_guia_pdf,
            mime="application/pdf",
            use_container_width=True,
        )
        st.markdown("**Archivos incluidos en el paquete `.zip`:**")
        for arch in archivos_paquete:
            st.markdown(f"- `{arch}`")

        with st.expander("Descargar archivos de datos individuales por separado"):
            for nombre_lote, filas in escenario["lotes"].items():
                data_l, ext_l = exportar_tabla(filas, f"prestamos_{nombre_lote}", formato_prestamos, delimitador_csv)
                st.download_button(
                    label=f"prestamos_{nombre_lote}.{ext_l}",
                    data=data_l,
                    file_name=f"prestamos_{nombre_lote}.{ext_l}",
                    key=f"dl_{nombre_lote}",
                    use_container_width=True,
                )
            data_r, ext_r = exportar_tabla(escenario["recursos"], "recursos", formato_recursos, delimitador_csv)
            st.download_button(
                label=f"catalogo_recursos.{ext_r}",
                data=data_r,
                file_name=f"catalogo_recursos.{ext_r}",
                key="dl_rec",
                use_container_width=True,
            )
            data_u, ext_u = exportar_tabla(escenario["usuarios"], "usuarios", formato_usuarios, delimitador_csv)
            st.download_button(
                label=f"usuarios.{ext_u}",
                data=data_u,
                file_name=f"usuarios.{ext_u}",
                key="dl_usr",
                use_container_width=True,
            )

    with col_doc:
        st.markdown(
            """<div class="download-panel">
                <h4>2. Guía Solucionario para el Docente (.pdf)</h4>
                <p>Documento institucional EPN con totales esperados en PostgreSQL, conteo por categoría (GROUP BY), ubicación exacta de cada error, lista UPSERT y las 3 consultas SQL de calificación.</p>
            </div>""",
            unsafe_allow_html=True,
        )
        st.download_button(
            label="Descargar PDF Solucionario Docente (.pdf)",
            data=pdf_solucionario_bytes,
            file_name=f"{nombre_base}_Solucionario_Docente.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
        st.markdown("**Resumen rápido de calificación:**")
        df_res_lotes = pd.DataFrame([
            {
                "Lote": k,
                "Leídos": v["leidos"],
                "Nuevos": v["insertados"],
                "UPSERT": v["actualizados"],
                "Rechazables": v["rechazables"],
                "Limpiables": v["limpiables"],
            }
            for k, v in escenario["resumen_lotes"].items()
        ])
        st.dataframe(df_res_lotes, hide_index=True, use_container_width=True)

        if info_critico:
            st.warning(
                f"Prueba crítica activa: `{info_critico['archivo']}` ({info_critico['tipo']}). "
                "Debe detener el pipeline con código de salida 2."
            )

        with st.expander("Consultas SQL de calificación rápida (pgAdmin 4)"):
            st.code(
                f"-- 1. Total consolidado (esperado: {meta['total_bd_limpio']})\n"
                "SELECT COUNT(*) AS total_prestamos FROM prestamos;\n\n"
                f"-- 2. Distribución por estado (esperado: {meta['activos_finales']} Activo, {meta['devueltos_finales']} Devuelto)\n"
                "SELECT estado, COUNT(*) AS cantidad\n"
                "FROM prestamos\n"
                "GROUP BY estado\n"
                "ORDER BY estado;\n\n"
                "-- 3. Rechazos en cuarentena por categoría\n"
                "SELECT causa_rechazo, COUNT(*) AS cantidad\n"
                "FROM cuarentena\n"
                "GROUP BY causa_rechazo\n"
                "ORDER BY cantidad DESC, causa_rechazo;",
                language="sql",
            )

# ------------------------------------------------------------------------------
# PESTAÑA 2: CATÁLOGO DE ERRORES (<= 2 PALABRAS)
# ------------------------------------------------------------------------------
with tab_errores:
    st.markdown(
        "Seleccione los tipos de error que desea habilitar en el generador. "
        "Todas las categorías cumplen con un máximo de **2 palabras** para facilitar la clasificación en `cuarentena`."
    )

    b1, b2, b3, b4 = st.columns(4)
    b1.button("Solo Rechazables (12)", on_click=_aplicar_perfil_errores, args=("rechazables",), use_container_width=True)
    b2.button("Básicos Etapa 1-2 (8)", on_click=_aplicar_perfil_errores, args=("basicos",), use_container_width=True)
    b3.button("Activar Todos (17)", on_click=_aplicar_perfil_errores, args=("todos",), use_container_width=True)
    b4.button("Desactivar Todos", on_click=_aplicar_perfil_errores, args=("ninguno",), use_container_width=True)

    st.markdown("---")
    col_r, col_l = st.columns(2, gap="large")

    with col_r:
        st.markdown("#### Errores Rechazables (Cuarentena)")
        st.caption("Registros que violan reglas de calidad o negocio y deben aislarse.")
        for cat in RECHAZABLES_KEYS:
            info = CATALOGO_ERRORES[cat]
            st.checkbox(
                f"{cat}  —  ({info['dimension']})",
                key=f"err_{cat}",
                help=info["descripcion"],
            )

    with col_l:
        st.markdown("#### Errores Limpiables (Transformación)")
        st.caption("Suciedad estandarizable durante la etapa de limpieza o normalización.")
        for cat in LIMPIABLES_KEYS:
            info = CATALOGO_ERRORES[cat]
            st.checkbox(
                f"{cat}  —  ({info['dimension']})",
                key=f"err_{cat}",
                help=info["descripcion"],
            )

        st.markdown("#### Referencia de Errores Críticos (Nivel Archivo)")
        for k_crit, desc_crit in ERRORES_CRITICOS_ARCHIVO.items():
            st.markdown(f"- **{k_crit}:** {desc_crit}")

    if not errores_activos and porcentaje_error > 0:
        st.info("No hay categorías seleccionadas; los lotes se generarán sin errores.")

# ------------------------------------------------------------------------------
# PESTAÑA 3: VISTA PREVIA DE DATOS Y MAPA DE ERRORES
# ------------------------------------------------------------------------------
with tab_preview:
    vista = st.radio(
        "Seleccione qué tabla inspeccionar:",
        options=[
            "Mapa exacto de errores (Docente)",
            "Préstamos L001",
            *(["Préstamos L002", "Actualizaciones UPSERT"] if incluir_lote2 else []),
            "Catálogo de Recursos",
            "Tabla de Usuarios",
        ],
        horizontal=True,
    )

    if vista == "Mapa exacto de errores (Docente)":
        if escenario["mapa_errores"]:
            df_err = pd.DataFrame(escenario["mapa_errores"]).sort_values(by=["lote", "fila"])
            st.dataframe(
                df_err[["lote", "fila", "id_registro", "categoria", "grupo", "campo", "valor_erroneo", "explicacion"]],
                hide_index=True,
                use_container_width=True,
            )
            st.markdown("**Conteo por categoría (cruce directo con `GROUP BY`):**")
            df_cnt = pd.DataFrame([
                {"Categoría": k, "Cantidad": v}
                for k, v in sorted(escenario["conteo_categorias"].items(), key=lambda x: (-x[1], x[0]))
            ])
            st.dataframe(df_cnt, hide_index=True, use_container_width=True)
        else:
            st.info("Este escenario no contiene errores inyectados.")

    elif vista == "Préstamos L001":
        st.markdown(
            """<div class="leyenda-colores">
                <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FEE2E2;"></span> Error Rechazable (Cuarentena)</span>
                <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FEF3C7;"></span> Error Limpiable (Transformación)</span>
                <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FFFFFF;"></span> Registro válido</span>
            </div>""",
            unsafe_allow_html=True,
        )
        df_l1 = pd.DataFrame(escenario["lotes"]["L001"])
        df_l1.index = range(2, len(df_l1) + 2)
        df_l1.index.name = "Fila CSV"
        st.dataframe(_estilizar_tabla_lote(df_l1, "L001", escenario), use_container_width=True)

    elif vista == "Préstamos L002":
        st.markdown(
            """<div class="leyenda-colores">
                <span class="leyenda-chip"><span class="leyenda-dot" style="background:#DBEAFE;"></span> Actualización UPSERT (Activo → Devuelto)</span>
                <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FEE2E2;"></span> Error Rechazable (Cuarentena)</span>
                <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FEF3C7;"></span> Error Limpiable (Transformación)</span>
                <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FFFFFF;"></span> Registro válido nuevo</span>
            </div>""",
            unsafe_allow_html=True,
        )
        df_l2 = pd.DataFrame(escenario["lotes"]["L002"])
        df_l2.index = range(2, len(df_l2) + 2)
        df_l2.index.name = "Fila CSV"
        st.dataframe(_estilizar_tabla_lote(df_l2, "L002", escenario), use_container_width=True)

    elif vista == "Actualizaciones UPSERT":
        if escenario["actualizaciones_upsert"]:
            st.dataframe(pd.DataFrame(escenario["actualizaciones_upsert"]), hide_index=True, use_container_width=True)
        else:
            st.info("No se generaron actualizaciones UPSERT en este escenario.")

    elif vista == "Catálogo de Recursos":
        st.dataframe(pd.DataFrame(escenario["recursos"]), hide_index=True, use_container_width=True)

    elif vista == "Tabla de Usuarios":
        df_u = pd.DataFrame(escenario["usuarios"])
        df_u.index = range(2, len(df_u) + 2)
        df_u.index.name = "Fila"
        st.dataframe(_estilizar_tabla_usuarios(df_u, escenario), use_container_width=True)