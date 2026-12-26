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
from hoja_guia import cargar_practicas, generar_pdf_hoja_guia
from reporte_pdf import generar_pdf_solucionario, generar_pdf_solucionario_externo

# ==============================================================================
# CONFIGURACIÓN DE PÁGINA — DISEÑO FORMAL INSTITUCIONAL (EPN / FIEE / DETRI)
# ==============================================================================
st.set_page_config(
    page_title="Sistema de Generación de Escenarios de Laboratorio — EPN / DETRI",
    layout="wide",
    initial_sidebar_state="auto",
)

CSS_FORMAL_EPN = """
<style>
    html, body, [class*="css"] {
        font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
        color: #1F2937;
    }
    .block-container {
        padding-top: 3.6rem;
        padding-bottom: 2.2rem;
        max-width: 1180px;
    }

    /* Membrete universitario sobrio (coherente con documentos oficiales DETRI) */
    .epn-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background-color: #FFFFFF;
        border-bottom: 2px solid #0B2D5C;
        padding: 8px 4px 14px 4px;
        margin-bottom: 16px;
    }
    .epn-banner-left {
        display: flex;
        align-items: center;
        gap: 16px;
    }
    .epn-logo-img {
        width: 62px;
        height: 62px;
        object-fit: contain;
        flex-shrink: 0;
    }
    .epn-logo-fallback {
        width: 58px;
        height: 58px;
        border: 1.5px solid #0B2D5C;
        color: #0B2D5C;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        font-family: Georgia, "Times New Roman", serif;
        font-weight: 700;
        flex-shrink: 0;
    }
    .epn-inst-name {
        font-family: Georgia, "Times New Roman", serif;
        font-size: 18px;
        font-weight: 700;
        color: #0B2D5C;
        letter-spacing: 0.4px;
        margin: 0;
        line-height: 1.2;
    }
    .epn-fac-name {
        font-size: 13px;
        font-weight: 600;
        color: #334155;
        margin: 2px 0 0 0;
    }
    .epn-course-name {
        font-size: 12.5px;
        color: #475569;
        margin: 2px 0 0 0;
    }
    .epn-banner-right {
        text-align: right;
        padding-left: 18px;
        border-left: 1px solid #CBD5E1;
        min-width: 210px;
    }
    .epn-meta-row {
        font-size: 12px;
        color: #475569;
        line-height: 1.55;
    }
    .epn-meta-row strong {
        color: #0F172A;
    }
    .epn-meta-mono {
        font-family: Consolas, "Courier New", monospace;
        font-size: 11.5px;
        color: #334155;
    }

    /* Franja de resumen técnico (uniforme, sin colores llamativos) */
    .summary-strip {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        border: 1px solid #CBD5E1;
        background-color: #F8FAFC;
        margin-bottom: 18px;
    }
    .summary-cell {
        padding: 11px 14px;
        border-right: 1px solid #CBD5E1;
    }
    .summary-cell:last-child {
        border-right: none;
    }
    .summary-label {
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #475569;
        font-weight: 600;
    }
    .summary-value {
        font-size: 20px;
        font-weight: 700;
        color: #0B2D5C;
        margin: 2px 0;
    }
    .summary-sub {
        font-size: 12px;
        color: #64748B;
    }

    /* Secciones de descarga sobrias */
    .section-box {
        background-color: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 3px solid #0B2D5C;
        padding: 14px 16px;
        margin-bottom: 12px;
    }
    .section-box h4 {
        color: #0B2D5C;
        font-size: 14.5px;
        font-weight: 700;
        margin: 0 0 5px 0;
        text-transform: uppercase;
        letter-spacing: 0.3px;
    }
    .section-box p {
        color: #475569;
        font-size: 13px;
        margin: 0;
        line-height: 1.45;
    }

    /* Leyenda discreta de vista previa */
    .leyenda-colores {
        display: flex;
        flex-wrap: wrap;
        gap: 16px;
        font-size: 12px;
        color: #334155;
        margin: 4px 0 8px 0;
    }
    .leyenda-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    .leyenda-dot {
        width: 11px;
        height: 11px;
        border: 1px solid #94A3B8;
        display: inline-block;
    }

    /* Barra lateral limpia */
    section[data-testid="stSidebar"] {
        background-color: #F8FAFC;
        border-right: 1px solid #CBD5E1;
    }
    section[data-testid="stSidebar"] h3 {
        color: #0B2D5C;
        font-size: 13.5px;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        border-bottom: 1px solid #E2E8F0;
        padding-bottom: 4px;
        margin-top: 8px;
    }

    /* Botones con bordes rectos más formales */
    .stButton > button, .stDownloadButton > button, .stLinkButton > a {
        border-radius: 3px !important;
        font-weight: 600 !important;
    }

    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }

    /* Adaptación solo para celular y tablet pequeña (en PC no cambia nada) */
    @media (max-width: 768px) {
        .block-container {
            padding-top: 3.2rem;
            padding-left: 0.85rem;
            padding-right: 0.85rem;
            padding-bottom: 2rem;
        }
        .epn-banner {
            flex-direction: column;
            align-items: stretch;
            gap: 10px;
            padding: 6px 2px 12px 2px;
            margin-bottom: 12px;
        }
        .epn-banner-left {
            align-items: flex-start;
            gap: 12px;
        }
        .epn-logo-img {
            width: 46px;
            height: 46px;
        }
        .epn-logo-fallback {
            width: 44px;
            height: 44px;
            font-size: 13px;
        }
        .epn-inst-name {
            font-size: 14.5px;
            line-height: 1.25;
        }
        .epn-fac-name {
            font-size: 11.5px;
            line-height: 1.3;
        }
        .epn-course-name {
            font-size: 11px;
            line-height: 1.3;
        }
        .epn-banner-right {
            text-align: left;
            border-left: none;
            border-top: 1px solid #E2E8F0;
            padding-left: 0;
            padding-top: 8px;
            min-width: 0;
            width: 100%;
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            gap: 4px 12px;
        }
        .epn-meta-row {
            font-size: 11.5px;
            line-height: 1.35;
        }
        .summary-strip {
            grid-template-columns: repeat(2, 1fr);
            margin-bottom: 14px;
        }
        .summary-cell {
            padding: 9px 10px;
            border-right: 1px solid #CBD5E1;
            border-bottom: 1px solid #CBD5E1;
        }
        .summary-cell:nth-child(2n) {
            border-right: none;
        }
        .summary-cell:nth-child(3),
        .summary-cell:nth-child(4) {
            border-bottom: none;
        }
        .summary-label {
            font-size: 10px;
            letter-spacing: 0.3px;
        }
        .summary-value {
            font-size: 17px;
        }
        .summary-sub {
            font-size: 10.8px;
            line-height: 1.3;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            overflow-x: auto;
            overflow-y: hidden;
            flex-wrap: nowrap;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
        }
        .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
            display: none;
        }
        .stTabs [data-baseweb="tab"] {
            white-space: nowrap;
            font-size: 12.5px;
            padding: 8px 10px;
        }
        .section-box {
            padding: 12px 13px;
            margin-top: 6px;
        }
        .section-box h4 {
            font-size: 13.5px;
        }
        .section-box p {
            font-size: 12.2px;
        }
        .stButton > button, .stDownloadButton > button, .stLinkButton > a {
            white-space: normal !important;
            height: auto !important;
            min-height: 2.6rem;
            line-height: 1.25 !important;
            padding: 0.5rem 0.75rem !important;
            font-size: 13px !important;
        }
        .leyenda-colores {
            gap: 8px 12px;
            font-size: 11.5px;
        }
        div[role="radiogroup"] {
            flex-wrap: wrap !important;
            gap: 6px 10px !important;
        }
    }

    @media (max-width: 400px) {
        .summary-strip {
            grid-template-columns: 1fr;
        }
        .summary-cell {
            border-right: none;
            border-bottom: 1px solid #CBD5E1;
        }
        .summary-cell:nth-child(3) {
            border-bottom: 1px solid #CBD5E1;
        }
        .summary-cell:last-child {
            border-bottom: none;
        }
    }
</style>
"""
st.markdown(CSS_FORMAL_EPN, unsafe_allow_html=True)

# ==============================================================================
# CARGA DE CATÁLOGOS EXTERNOS (DOMINIOS TI Y PRÁCTICAS MODULARES)
# ==============================================================================
dominios = cargar_dominios()
claves_dominios = list(dominios.keys())

practicas = cargar_practicas()
claves_practicas = list(practicas.keys())

componentes_disponibles = []
for p in practicas.values():
    comp = p.get("componente", "Componente 1 (TIC 1)")
    if comp not in componentes_disponibles:
        componentes_disponibles.append(comp)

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


def _aplicar_configuracion_practica(practica_key: str):
    prac = practicas[practica_key]
    cfg = prac.get("perfil_defecto", {})
    st.session_state["n_lote1"] = int(cfg.get("n_lote1", 30))
    st.session_state["incluir_lote2"] = bool(cfg.get("incluir_lote2", True))
    st.session_state["n_lote2"] = int(cfg.get("n_lote2", 20))
    st.session_state["n_usuarios"] = int(cfg.get("n_usuarios", 12))
    st.session_state["porcentaje_error"] = int(cfg.get("porcentaje_error", 20))
    st.session_state["formato_prestamos"] = cfg.get("formato_prestamos", "CSV")
    st.session_state["formato_recursos"] = cfg.get("formato_recursos", "JSON")
    st.session_state["formato_usuarios"] = cfg.get("formato_usuarios", "SQL")
    st.session_state["error_critico"] = cfg.get("error_critico", "Columna faltante")
    st.session_state["elaborado_por"] = prac.get("elaborado_por", "Jhoel Beltrán")
    st.session_state["revisado_por"] = prac.get(
        "revisado_por",
        "Ing. J. A. Estrada Jiménez. – Profesor de la Asignatura de Almacenamiento y Procesamiento de Datos.",
    )
    st.session_state["modo_config"] = "Estándar de la práctica"
    _aplicar_perfil_errores(cfg.get("modo_errores", "rechazables"))


def _al_cambiar_modo_rapido():
    modo = st.session_state["modo_config"]
    if modo == "Estándar de la práctica":
        _aplicar_configuracion_practica(st.session_state["practica_key"])
    elif modo == "Solo lote inicial (básico)":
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
    elif modo == "Avanzado (multiformato y limpieza)":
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


# Inicializar estado una sola vez al arrancar la sesión
if "inicializado" not in st.session_state:
    primera_clave = claves_practicas[0]
    st.session_state["componente_sel"] = componentes_disponibles[0]
    st.session_state["practica_key"] = primera_clave
    _aplicar_configuracion_practica(primera_clave)
    st.session_state["inicializado"] = True


def _estilizar_tabla_lote(df: pd.DataFrame, lote_nombre: str, escenario_data: dict):
    """Resalta filas con tonos pastel sobrios: rojo (Rechazable), amarillo (Limpiable), azul (UPSERT)."""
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
        grupo = mapa_fila_grupo.get(row.name)
        if grupo == "Rechazable":
            return ["background-color: #FDF2F2; color: #7F1D1D"] * len(row)
        if grupo == "Limpiable":
            return ["background-color: #FEFCE8; color: #713F12"] * len(row)
        if row.get("id_prestamo") in ids_upsert:
            return ["background-color: #EFF6FF; color: #1E3A8A"] * len(row)
        return [""] * len(row)

    return df.style.apply(_color_fila, axis=1)


def _estilizar_tabla_usuarios(df: pd.DataFrame, escenario_data: dict):
    filas_err = {
        e["fila"] for e in escenario_data["mapa_errores"] if e["lote"] == "USUARIOS"
    }

    def _color_fila(row):
        if row.name in filas_err:
            return ["background-color: #FEFCE8; color: #713F12"] * len(row)
        return [""] * len(row)

    return df.style.apply(_color_fila, axis=1)


def _estilizar_catalogo_fallos(df: pd.DataFrame):
    """Resalta suavemente según resultado esperado de la serie de fallos (TIC 2)."""
    def _color_fila(row):
        res = str(row.get("Resultado", ""))
        if res == "Se recuperó":
            return ["background-color: #F0FDF4; color: #14532D"] * len(row)
        if res == "Agotó reintento":
            return ["background-color: #FEFCE8; color: #713F12"] * len(row)
        if res == "Se detuvo":
            return ["background-color: #FDF2F2; color: #7F1D1D"] * len(row)
        if res == "Continuó":
            return ["background-color: #EFF6FF; color: #1E3A8A"] * len(row)
        return [""] * len(row)

    return df.style.apply(_color_fila, axis=1)


# ==============================================================================
# BARRA LATERAL ADAPTATIVA SEGÚN LA PRÁCTICA SELECCIONADA
# ==============================================================================
with st.sidebar:
    st.markdown("### 1. Práctica y Escenario")

    if len(componentes_disponibles) > 1:
        comp_sel = st.selectbox("Componente académico", options=componentes_disponibles, key="componente_sel")
        practicas_filtradas = [k for k, v in practicas.items() if v.get("componente") == comp_sel]
    else:
        st.caption(componentes_disponibles[0])
        practicas_filtradas = claves_practicas

    if st.session_state["practica_key"] not in practicas_filtradas:
        st.session_state["practica_key"] = practicas_filtradas[0]
        _aplicar_configuracion_practica(practicas_filtradas[0])

    practica_key = st.selectbox(
        "Guía de práctica",
        options=practicas_filtradas,
        format_func=lambda k: practicas[k]["nombre_selector"],
        key="practica_key",
        on_change=lambda: _aplicar_configuracion_practica(st.session_state["practica_key"]),
    )
    practica_actual = practicas[practica_key]
    modo_practica = practica_actual.get("modo_practica", "generador_datos")

    if modo_practica == "generador_datos":
        st.selectbox(
            "Perfil de dificultad",
            options=[
                "Estándar de la práctica",
                "Solo lote inicial (básico)",
                "Avanzado (multiformato y limpieza)",
                "Personalizado",
            ],
            key="modo_config",
            on_change=_al_cambiar_modo_rapido,
        )

    periodo = st.text_input(
        "Período académico",
        value="2026-B",
        help="Formato AAAA-A o AAAA-B (ej. 2026-B, 2027-A). Actualiza el encabezado, el pie de página y el calendario lectivo.",
    )

    semilla_extra = ""
    if modo_practica == "generador_datos":
        semilla_extra = st.text_input(
            "Paralelo / Variante (opcional)",
            value="",
            placeholder="Ej. GR1, Paralelo A",
            help="Permite generar conjuntos distintos por paralelo dentro del mismo período.",
        )

    dominio_key = st.selectbox(
        "Laboratorio / Ámbito TI",
        options=claves_dominios,
        format_func=lambda k: dominios[k]["nombre"],
    )
    st.caption(dominios[dominio_key]["descripcion"])

    # Controles específicos SOLO para prácticas con generador de datos (TIC 1)
    if modo_practica == "generador_datos":
        st.markdown("### 2. Volumen y Calidad")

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

        st.markdown("### 3. Formatos y Entregables")

        formato_prestamos = st.selectbox("Préstamos (L001 / L002)", FORMATOS_SOPORTADOS, key="formato_prestamos")
        formato_recursos = st.selectbox("Catálogo de recursos", FORMATOS_SOPORTADOS, key="formato_recursos")
        formato_usuarios = st.selectbox("Tabla maestra de usuarios", FORMATOS_SOPORTADOS, key="formato_usuarios")

        delimitador_csv = ","
        if "CSV" in (formato_prestamos, formato_recursos, formato_usuarios):
            delimitador_csv = st.radio(
                "Delimitador CSV",
                options=[",", ";"],
                format_func=lambda x: "Coma (,)" if x == "," else "Punto y coma (;)",
                horizontal=True,
            )

        error_critico = st.selectbox(
            "Archivo de fallo crítico (código 2)",
            options=["Ninguno"] + list(ERRORES_CRITICOS_ARCHIVO.keys()),
            key="error_critico",
        )

        incluir_guia_en_zip = st.checkbox("Adjuntar Hoja Guía en el paquete .zip", value=True)
        incluir_leeme_en_zip = st.checkbox("Adjuntar LEEME_ESCENARIO.txt en el .zip", value=True)
    else:
        st.markdown("### 2. Entorno de la Práctica")
        st.caption(
            "Esta práctica utiliza su propio repositorio reproducible en Docker Compose, Dagster y PostgreSQL "
            "(no requiere generar lotes sintéticos)."
        )

    with st.expander("Responsables de la Hoja Guía"):
        elaborado_por = st.text_input("Elaborado por", key="elaborado_por")
        revisado_por = st.text_input("Revisado por", key="revisado_por")

# ==============================================================================
# CÁLCULO DEL ESCENARIO / DOCUMENTOS SEGÚN EL MODO DE PRÁCTICA
# ==============================================================================
num_prac = str(practica_actual.get("numero", "1"))
periodo_limpio = (periodo or "2026-B").strip()

if modo_practica == "generador_datos":
    errores_activos = [
        cat for cat in (RECHAZABLES_KEYS + LIMPIABLES_KEYS) if st.session_state.get(f"err_{cat}", False)
    ]
    escenario = generar_escenario(
        dominio_key=dominio_key,
        periodo=periodo_limpio,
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
    _, archivos_base, info_critico = construir_zip_estudiantes(
        escenario=escenario,
        formato_prestamos=formato_prestamos,
        formato_recursos=formato_recursos,
        formato_usuarios=formato_usuarios,
        delimitador_csv=delimitador_csv,
        error_critico=error_critico,
        incluir_leeme=incluir_leeme_en_zip,
    )
    nombre_guia_pdf = f"Practica_{num_prac}_APD_{meta['periodo']}.pdf"
    guia_pdf_bytes = generar_pdf_hoja_guia(
        escenario=escenario,
        archivos_paquete=archivos_base,
        formatos_usados=formatos_usados,
        practica_key=practica_key,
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
        practica_numero=num_prac,
        practica_nombre=practica_actual["nombre_selector"],
    )
    meta_tercera_linea = f"Semilla: {meta['semilla']}"
else:
    escenario_meta = generar_escenario(
        dominio_key=dominio_key,
        periodo=periodo_limpio,
        n_lote1=10,
        incluir_lote2=False,
        n_lote2=0,
        porcentaje_error=0,
        errores_activos=[],
        n_usuarios=6,
    )
    meta = escenario_meta["metadata"]
    entorno_info = practica_actual.get("entorno", {})
    nombre_guia_pdf = f"Practica_{num_prac}_APD_{meta['periodo']}.pdf"
    guia_pdf_bytes = generar_pdf_hoja_guia(
        escenario=escenario_meta,
        archivos_paquete=[],
        formatos_usados={"prestamos": "CSV", "recursos": "JSON", "usuarios": "SQL"},
        practica_key=practica_key,
        info_critico=None,
        elaborado_por=elaborado_por,
        revisado_por=revisado_por,
    )
    pdf_docente_ext_bytes = generar_pdf_solucionario_externo(
        practica=practica_actual,
        periodo=meta["periodo"],
        dominio_nombre=meta["dominio_nombre"],
        rango_semestre=meta["rango_semestre"],
    )
    meta_tercera_linea = entorno_info.get("etiqueta_header", "Entorno externo")

# ==============================================================================
# MEMBRETE INSTITUCIONAL EPN — FIEE / DETRI
# ==============================================================================
logo_path = Path(__file__).parent / "escudo_epn.png"
if logo_path.exists():
    b64_logo = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    logo_html = f'<img src="data:image/png;base64,{b64_logo}" class="epn-logo-img" alt="Escudo EPN" />'
else:
    logo_html = '<div class="epn-logo-fallback"><div>EPN</div></div>'

st.markdown(
    f"""
    <div class="epn-banner">
        <div class="epn-banner-left">
            {logo_html}
            <div>
                <p class="epn-inst-name">ESCUELA POLITÉCNICA NACIONAL</p>
                <p class="epn-fac-name">Facultad de Ingeniería Eléctrica y Electrónica — Departamento de Electrónica, Telecomunicaciones y Redes de Información (DETRI)</p>
                <p class="epn-course-name">Carrera de Tecnologías de la Información &nbsp;|&nbsp; <strong>Laboratorio de Almacenamiento y Procesamiento de Datos</strong></p>
            </div>
        </div>
        <div class="epn-banner-right">
            <div class="epn-meta-row"><strong>Período:</strong> {meta["periodo"]}</div>
            <div class="epn-meta-row"><strong>Práctica:</strong> N° {num_prac}</div>
            <div class="epn-meta-row epn-meta-mono">{meta_tercera_linea}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# RAMA A: PRÁCTICAS CON GENERADOR REPRODUCIBLE DE DATOS (TIC 1)
# ==============================================================================
if modo_practica == "generador_datos":
    total_leidos = sum(r["leidos"] for r in escenario["resumen_lotes"].values())
    total_err = len(escenario["mapa_errores"])
    total_rech = sum(1 for e in escenario["mapa_errores"] if e["grupo"] == "Rechazable")
    total_limp = sum(1 for e in escenario["mapa_errores"] if e["grupo"] == "Limpiable")
    total_upsert = len(escenario["actualizaciones_upsert"])

    st.markdown(
        f"""
        <div class="summary-strip">
            <div class="summary-cell">
                <div class="summary-label">Registros generados</div>
                <div class="summary-value">{total_leidos}</div>
                <div class="summary-sub">{len(escenario["lotes"])} lote(s) · {meta["rango_semestre"]}</div>
            </div>
            <div class="summary-cell">
                <div class="summary-label">Consolidado esperado (BD)</div>
                <div class="summary-value">{meta["total_bd_limpio"]}</div>
                <div class="summary-sub">{meta["activos_finales"]} Activo · {meta["devueltos_finales"]} Devuelto</div>
            </div>
            <div class="summary-cell">
                <div class="summary-label">Errores inyectados ({meta["porcentaje_error"]}%)</div>
                <div class="summary-value">{total_err}</div>
                <div class="summary-sub">{total_rech} rechazables · {total_limp} limpiables</div>
            </div>
            <div class="summary-cell">
                <div class="summary-label">Actualizaciones UPSERT</div>
                <div class="summary-value">{total_upsert}</div>
                <div class="summary-sub">{meta["total_usuarios"]} usuarios · {meta["total_recursos"]} recursos</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_descargas, tab_errores, tab_preview = st.tabs([
        "Generación y Descargas",
        "Catálogo de Errores (máx. 2 palabras)",
        "Inspección de Datos y Mapa de Errores",
    ])

    with tab_descargas:
        col_est, col_doc = st.columns(2, gap="large")
        nombre_base = f"EPN_{meta['periodo']}_P{num_prac}_{meta['dominio_key']}"

        with col_est:
            st.markdown(
                f"""<div class="section-box">
                    <h4>1. Material para Estudiantes</h4>
                    <p>Paquete reproducible para <strong>{meta['dominio_nombre']}</strong> sin etiquetas de error, junto con la Hoja Guía oficial en formato DETRI vinculada a los archivos actuales.</p>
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
                label=f"Descargar Hoja Guía — Práctica N° {num_prac} (.pdf)",
                data=guia_pdf_bytes,
                file_name=nombre_guia_pdf,
                mime="application/pdf",
                use_container_width=True,
            )

            st.markdown("**Contenido del archivo comprimido:**")
            for arch in archivos_paquete:
                st.markdown(f"- `{arch}`")

            with st.expander("Descargar fuentes de datos individuales"):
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
                """<div class="section-box">
                    <h4>2. Documentación para el Docente</h4>
                    <p>Guía de calificación en formato DETRI con totales por lote, estado esperado en PostgreSQL, resumen por categoría, detalle exacto fila por fila, lista UPSERT y consultas SQL.</p>
                </div>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                label=f"Descargar Guía de Calificación Docente — Práctica N° {num_prac} (.pdf)",
                data=pdf_solucionario_bytes,
                file_name=f"{nombre_base}_Solucionario_Docente.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )

            st.markdown("**Resumen de totales esperados por lote:**")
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
                st.info(
                    f"Prueba de fallo crítico activa: `{info_critico['archivo']}` ({info_critico['tipo']}). "
                    "El flujo debe detenerse sin insertar datos y retornar código de salida 2."
                )

            with st.expander("Consultas SQL de verificación rápida (pgAdmin 4)"):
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

    with tab_errores:
        st.markdown(
            "Seleccione las categorías de error habilitadas para el escenario actual. "
            "Todas las etiquetas utilizan un máximo de **dos palabras** para estandarizar el registro en la tabla `cuarentena`."
        )

        b1, b2, b3, b4 = st.columns(4)
        b1.button("Solo Rechazables (12)", on_click=_aplicar_perfil_errores, args=("rechazables",), use_container_width=True)
        b2.button("Básicos Etapa 1-2 (8)", on_click=_aplicar_perfil_errores, args=("basicos",), use_container_width=True)
        b3.button("Activar Todos (17)", on_click=_aplicar_perfil_errores, args=("todos",), use_container_width=True)
        b4.button("Desactivar Todos", on_click=_aplicar_perfil_errores, args=("ninguno",), use_container_width=True)

        st.divider()
        col_r, col_l = st.columns(2, gap="large")

        with col_r:
            st.markdown("#### Errores Rechazables (Cuarentena)")
            st.caption("Registros que incumplen reglas de calidad, integridad o disponibilidad.")
            for cat in RECHAZABLES_KEYS:
                info = CATALOGO_ERRORES[cat]
                st.checkbox(
                    f"{cat}  —  ({info['dimension']})",
                    key=f"err_{cat}",
                    help=info["descripcion"],
                )

        with col_l:
            st.markdown("#### Errores Limpiables (Transformación)")
            st.caption("Inconsistencias de formato o escritura susceptibles de normalización.")
            for cat in LIMPIABLES_KEYS:
                info = CATALOGO_ERRORES[cat]
                st.checkbox(
                    f"{cat}  —  ({info['dimension']})",
                    key=f"err_{cat}",
                    help=info["descripcion"],
                )

            st.markdown("#### Errores Críticos de Archivo (Código de salida 2)")
            for k_crit, desc_crit in ERRORES_CRITICOS_ARCHIVO.items():
                st.markdown(f"- **{k_crit}:** {desc_crit}")

        if not errores_activos and porcentaje_error > 0:
            st.info("No hay categorías seleccionadas; los lotes se generarán sin errores.")

    with tab_preview:
        vista = st.radio(
            "Tabla a inspeccionar:",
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
                st.markdown("**Conteo por categoría (referencia para `GROUP BY causa_rechazo`):**")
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
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FDF2F2;"></span> Error Rechazable (Cuarentena)</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FEFCE8;"></span> Error Limpiable (Transformación)</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FFFFFF;"></span> Registro válido</span>
                </div>""",
                unsafe_allow_html=True,
            )
            df_l1 = pd.DataFrame(escenario["lotes"]["L001"])
            df_l1.index = range(2, len(df_l1) + 2)
            df_l1.index.name = "Fila"
            st.dataframe(_estilizar_tabla_lote(df_l1, "L001", escenario), use_container_width=True)

        elif vista == "Préstamos L002":
            st.markdown(
                """<div class="leyenda-colores">
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#EFF6FF;"></span> Actualización UPSERT (Activo → Devuelto)</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FDF2F2;"></span> Error Rechazable (Cuarentena)</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FEFCE8;"></span> Error Limpiable (Transformación)</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FFFFFF;"></span> Registro válido nuevo</span>
                </div>""",
                unsafe_allow_html=True,
            )
            df_l2 = pd.DataFrame(escenario["lotes"]["L002"])
            df_l2.index = range(2, len(df_l2) + 2)
            df_l2.index.name = "Fila"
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

# ==============================================================================
# RAMA B: PRÁCTICAS DE ENTORNO PROPIO / ORQUESTACIÓN (EJ. TIC 2 — PRÁCTICA 4)
# ==============================================================================
else:
    tarjetas = entorno_info.get("resumen_tarjetas", [])
    if tarjetas:
        celdas_html = "".join(
            f"""<div class="summary-cell">
                <div class="summary-label">{t['label']}</div>
                <div class="summary-value">{t['value']}</div>
                <div class="summary-sub">{t['sub']}</div>
            </div>"""
            for t in tarjetas[:4]
        )
        st.markdown(f'<div class="summary-strip">{celdas_html}</div>', unsafe_allow_html=True)

    tab_entregables, tab_fallos, tab_ref = st.tabs([
        "Entregables y Descargas",
        "Catálogo de Escenarios de Fallo",
        "Referencia, Launchpad y Comandos",
    ])

    with tab_entregables:
        col_est, col_doc = st.columns(2, gap="large")
        nombre_base_ext = f"EPN_{meta['periodo']}_P{num_prac}"

        with col_est:
            st.markdown(
                f"""<div class="section-box">
                    <h4>1. Material para Estudiantes</h4>
                    <p>{entorno_info.get('descripcion_estudiantes', '')}</p>
                </div>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                label=f"Descargar Hoja Guía — Práctica N° {num_prac} (.pdf)",
                data=guia_pdf_bytes,
                file_name=nombre_guia_pdf,
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )
            ruta_zip_rel = entorno_info.get("archivo_zip_local", "")
            ruta_zip_abs = (Path(__file__).parent / ruta_zip_rel) if ruta_zip_rel else None
            if ruta_zip_abs and ruta_zip_abs.exists():
                st.download_button(
                    label=entorno_info.get("etiqueta_zip_local", "Descargar Paquete Base del Proyecto (.zip)"),
                    data=ruta_zip_abs.read_bytes(),
                    file_name=ruta_zip_abs.name,
                    mime="application/zip",
                    use_container_width=True,
                )
            elif entorno_info.get("nota_entrega_paquete"):
                st.info(entorno_info["nota_entrega_paquete"])

            archivos_proy = entorno_info.get("archivos_proyecto", [])
            if archivos_proy:
                st.markdown("**Componentes incluidos en el proyecto:**")
                for item in archivos_proy:
                    st.markdown(f"- {item}")

        with col_doc:
            st.markdown(
                f"""<div class="section-box">
                    <h4>2. Documentación para el Docente</h4>
                    <p>{entorno_info.get('descripcion_docente', '')}</p>
                </div>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                label=f"Descargar Guía de Calificación Docente — Práctica N° {num_prac} (.pdf)",
                data=pdf_docente_ext_bytes,
                file_name=f"{nombre_base_ext}_Guia_Docente.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )
            if entorno_info.get("url_evidencias_csv"):
                st.link_button(
                    label="Ver CSV de evidencias de las 33 ejecuciones (GitHub)",
                    url=entorno_info["url_evidencias_csv"],
                    use_container_width=True,
                )

            pruebas_ref = entorno_info.get("pruebas_referencia", [])
            if pruebas_ref:
                st.markdown("**Resultados esperados en las pruebas de la guía:**")
                st.dataframe(pd.DataFrame(pruebas_ref), hide_index=True, use_container_width=True)

            comandos_verif = entorno_info.get("comandos_verificacion", "")
            if comandos_verif:
                with st.expander("Comandos de verificación rápida (PowerShell / Docker)"):
                    st.code(comandos_verif, language="bash")

    with tab_fallos:
        catalogo_fallos = entorno_info.get("catalogo_fallos", [])
        res33 = entorno_info.get("resumen_serie_33", {})
        if res33:
            st.markdown(
                f"Catálogo implementado en `laboratorio_fallos` (`simulador_errores.py`). "
                f"En la serie completa de **{res33.get('total', 33)} ejecuciones** "
                f"(control + 28 fallos operacionales + 4 casos de datos): "
                f"**{res33.get('exito_primer_intento', 2)}** exitosas al primer intento, "
                f"**{res33.get('recuperados', 9)}** recuperadas con 1 reintento de 5 s, "
                f"**{res33.get('detenidos_sin_reintento', 20)}** detenidas sin reintentar y "
                f"**{res33.get('agotaron_reintento', 2)}** que agotaron el reintento."
            )

        if catalogo_fallos:
            df_fallos = pd.DataFrame(catalogo_fallos).rename(columns={
                "codigo": "Código",
                "tipo_error": "tipo_error (Launchpad)",
                "etapa": "Etapa",
                "problema": "Problema",
                "resultado": "Resultado",
                "accion": "Acción recomendada",
            })
            f1, f2 = st.columns(2)
            with f1:
                etapa_sel = st.selectbox(
                    "Filtrar por etapa",
                    options=["Todas"] + list(df_fallos["Etapa"].unique()),
                )
            with f2:
                res_sel = st.selectbox(
                    "Filtrar por resultado esperado",
                    options=["Todos"] + list(df_fallos["Resultado"].unique()),
                )

            df_filtrado = df_fallos.copy()
            if etapa_sel != "Todas":
                df_filtrado = df_filtrado[df_filtrado["Etapa"] == etapa_sel]
            if res_sel != "Todos":
                df_filtrado = df_filtrado[df_filtrado["Resultado"] == res_sel]

            st.markdown(
                """<div class="leyenda-colores">
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#F0FDF4;"></span> Se recuperó (1 reintento / 5 s)</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FDF2F2;"></span> Se detuvo sin reintentar</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#FEFCE8;"></span> Agotó reintento (persistente)</span>
                    <span class="leyenda-chip"><span class="leyenda-dot" style="background:#EFF6FF;"></span> Continuó (idempotencia)</span>
                </div>""",
                unsafe_allow_html=True,
            )
            st.dataframe(_estilizar_catalogo_fallos(df_filtrado), hide_index=True, use_container_width=True)
        else:
            st.info("Esta práctica no define un catálogo de escenarios de fallo.")

    with tab_ref:
        c_izq, c_der = st.columns(2, gap="large")
        with c_izq:
            st.markdown("#### Registros esperados en PostgreSQL (`REF_001`)")
            datos_ref = entorno_info.get("datos_referencia", [])
            if datos_ref:
                st.dataframe(pd.DataFrame(datos_ref), hide_index=True, use_container_width=True)

            st.markdown("#### Volúmenes y persistencia (Docker Compose)")
            vols = entorno_info.get("volumenes", [])
            if vols:
                st.dataframe(pd.DataFrame(vols), hide_index=True, use_container_width=True)

        with c_der:
            st.markdown("#### Configuración para Dagster Launchpad")
            bloques = entorno_info.get("bloques_launchpad", {})
            if "referencia_etapa2" in bloques:
                st.caption("Job `referencia_etapa2` (prueba base de la guía):")
                st.code(bloques["referencia_etapa2"], language="yaml")
            if "laboratorio_fallos" in bloques:
                st.caption("Job `laboratorio_fallos` (sustituir `tipo_error` con el catálogo):")
                st.code(bloques["laboratorio_fallos"], language="yaml")

        if entorno_info.get("comandos_verificacion"):
            st.markdown("#### Comandos de verificación (PowerShell / Docker)")
            st.code(entorno_info["comandos_verificacion"], language="bash")