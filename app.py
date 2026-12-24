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
        padding: 16px 18px;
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
        margin: 0 0 10px 0;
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
# ESTADO INICIAL DE ERRORES (SIN RETRASO DE ACTUALIZACIÓN)
# ==============================================================================
RECHAZABLES_KEYS = [k for k, v in CATALOGO_ERRORES.items() if v["grupo"] == "Rechazable"]
LIMPIABLES_KEYS = [k for k, v in CATALOGO_ERRORES.items() if v["grupo"] == "Limpiable"]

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
        basicos = {
            "Campo vacío",
            "ID duplicado",
            "Fecha inválida",
            "Recurso inexistente",
            "Usuario inexistente",
            "Estado inválido",
            "Estado incoherente",
            "Fecha incoherente",
        }
        for c in RECHAZABLES_KEYS + LIMPIABLES_KEYS:
            st.session_state[f"err_{c}"] = c in basicos
    elif modo == "ninguno":
        for c in RECHAZABLES_KEYS + LIMPIABLES_KEYS:
            st.session_state[f"err_{c}"] = False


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
    st.caption("Cada periodo y laboratorio genera un conjunto reproducible distinto.")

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

    n_lote1 = st.number_input("Registros en Lote L001", min_value=10, max_value=500, value=30, step=5)
    incluir_lote2 = st.checkbox("Incluir Lote L002 (actualizaciones UPSERT)", value=True)
    n_lote2 = (
        st.number_input("Registros en Lote L002", min_value=5, max_value=300, value=20, step=5)
        if incluir_lote2
        else 0
    )
    n_usuarios = st.slider("Usuarios en catálogo maestro", min_value=6, max_value=40, value=12)
    porcentaje_error = st.slider(
        "Porcentaje de error por lote (%)",
        min_value=0,
        max_value=50,
        value=20,
        step=5,
    )

    st.divider()
    st.markdown("### Formatos de Descarga")

    formato_prestamos = st.selectbox("Formato de Préstamos (L001/L002)", FORMATOS_SOPORTADOS, index=0)
    formato_recursos = st.selectbox("Formato de Catálogo de Recursos", FORMATOS_SOPORTADOS, index=2)
    formato_usuarios = st.selectbox("Formato de Usuarios", FORMATOS_SOPORTADOS, index=5)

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
        index=1,
        help="Agrega un archivo dañado aparte para evaluar la detención controlada del pipeline.",
    )

# ==============================================================================
# GENERACIÓN DEL ESCENARIO EN MEMORIA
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

zip_bytes, archivos_paquete, info_critico = construir_zip_estudiantes(
    escenario=escenario,
    formato_prestamos=formato_prestamos,
    formato_recursos=formato_recursos,
    formato_usuarios=formato_usuarios,
    delimitador_csv=delimitador_csv,
    error_critico=error_critico,
)

pdf_bytes = generar_pdf_solucionario(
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
    "Descargas (Estudiante y Docente)",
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
                <h4>1. Paquete de Datos para Estudiantes (.zip)</h4>
                <p>Contiene únicamente las fuentes de entrada configuradas, sin pistas ni etiquetas de error, listo para subir al aula virtual o ejecutar en el pipeline.</p>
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
        st.markdown("**Archivos incluidos en el paquete:**")
        for arch in archivos_paquete:
            st.markdown(f"- `{arch}`")

        with st.expander("Descargar archivos individuales por separado"):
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
                <p>Documento institucional EPN con totales esperados en PostgreSQL, conteo por categoría (GROUP BY), ubicación exacta de cada error (lote, fila, valor y causa) y lista de actualizaciones UPSERT.</p>
            </div>""",
            unsafe_allow_html=True,
        )
        st.download_button(
            label="Descargar PDF Solucionario Docente (.pdf)",
            data=pdf_bytes,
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
        df_l1 = pd.DataFrame(escenario["lotes"]["L001"])
        df_l1.index = range(2, len(df_l1) + 2)
        df_l1.index.name = "Fila CSV"
        st.dataframe(df_l1, use_container_width=True)

    elif vista == "Préstamos L002":
        df_l2 = pd.DataFrame(escenario["lotes"]["L002"])
        df_l2.index = range(2, len(df_l2) + 2)
        df_l2.index.name = "Fila CSV"
        st.dataframe(df_l2, use_container_width=True)

    elif vista == "Actualizaciones UPSERT":
        if escenario["actualizaciones_upsert"]:
            st.dataframe(pd.DataFrame(escenario["actualizaciones_upsert"]), hide_index=True, use_container_width=True)
        else:
            st.info("No se generaron actualizaciones UPSERT en este escenario.")

    elif vista == "Catálogo de Recursos":
        st.dataframe(pd.DataFrame(escenario["recursos"]), hide_index=True, use_container_width=True)

    elif vista == "Tabla de Usuarios":
        st.dataframe(pd.DataFrame(escenario["usuarios"]), hide_index=True, use_container_width=True)