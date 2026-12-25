import argparse
import hashlib
import io
import json
import random
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

# ==============================================================================
# CATÁLOGO OFICIAL DE ERRORES (MÁXIMO 2 PALABRAS)
# ==============================================================================
CATALOGO_ERRORES = {
    # Grupo 1: Rechazables (Cuarentena)
    "Campo vacío": {
        "grupo": "Rechazable",
        "dimension": "Completitud",
        "descripcion": "Falta un dato obligatorio (id_prestamo, id_usuario, id_recurso o fecha_prestamo).",
    },
    "ID duplicado": {
        "grupo": "Rechazable",
        "dimension": "Unicidad",
        "descripcion": "El mismo id_prestamo aparece repetido dentro del mismo lote.",
    },
    "Fecha inválida": {
        "grupo": "Rechazable",
        "dimension": "Validez",
        "descripcion": "Fecha inexistente en el calendario (ej. 2026-02-30 o 9999-99-99).",
    },
    "Fecha incoherente": {
        "grupo": "Rechazable",
        "dimension": "Consistencia",
        "descripcion": "La fecha_devolucion es anterior a la fecha_prestamo.",
    },
    "Fuera rango": {
        "grupo": "Rechazable",
        "dimension": "Validez",
        "descripcion": "Fecha válida en calendario, pero fuera del periodo académico configurado.",
    },
    "Tipo incorrecto": {
        "grupo": "Rechazable",
        "dimension": "Validez",
        "descripcion": "Texto no estructurado en un campo de fecha (ej. 'ayer' o 'pendiente').",
    },
    "Recurso inexistente": {
        "grupo": "Rechazable",
        "dimension": "Integridad referencial",
        "descripcion": "El código de recurso no existe en el catálogo del laboratorio.",
    },
    "Usuario inexistente": {
        "grupo": "Rechazable",
        "dimension": "Integridad referencial",
        "descripcion": "El id_usuario no existe en la tabla maestra de usuarios.",
    },
    "Estado inválido": {
        "grupo": "Rechazable",
        "dimension": "Consistencia",
        "descripcion": "Valor fuera del dominio permitido ('Activo' o 'Devuelto').",
    },
    "Estado incoherente": {
        "grupo": "Rechazable",
        "dimension": "Consistencia",
        "descripcion": "Préstamo 'Activo' con fecha_devolucion llena, o 'Devuelto' sin fecha_devolucion.",
    },
    "Recurso inactivo": {
        "grupo": "Rechazable",
        "dimension": "Regla de negocio",
        "descripcion": "El recurso existe en el catálogo, pero figura en estado 'Mantenimiento' o 'Baja'.",
    },
    "Doble préstamo": {
        "grupo": "Rechazable",
        "dimension": "Regla de negocio",
        "descripcion": "Un equipo aún prestado ('Activo' sin devolución) es solicitado nuevamente por otro usuario.",
    },
    # Grupo 2: Limpiables (Transformación / Normalización)
    "Espacios extra": {
        "grupo": "Limpiable",
        "dimension": "Estandarización",
        "descripcion": "Espacios en blanco sobrantes al inicio o final de códigos o estados.",
    },
    "Mayúsculas mixtas": {
        "grupo": "Limpiable",
        "dimension": "Estandarización",
        "descripcion": "Inconsistencia de mayúsculas/minúsculas (ej. 'devuelto', 'ACTIVO' o 'rtr-01').",
    },
    "Formato erróneo": {
        "grupo": "Limpiable",
        "dimension": "Formato",
        "descripcion": "Fecha en DD/MM/YYYY en lugar de YYYY-MM-DD, o código sin guion.",
    },
    "Caracteres raros": {
        "grupo": "Limpiable",
        "dimension": "Codificación",
        "descripcion": "Símbolos basura o caracteres corruptos incrustados en códigos o estados.",
    },
    "Correo inválido": {
        "grupo": "Limpiable",
        "dimension": "Formato (Usuarios)",
        "descripcion": "Correo institucional sin '@' o con dominio incompleto en la fuente de usuarios.",
    },
}

ERRORES_CRITICOS_ARCHIVO = {
    "Columna faltante": "Se elimina la columna obligatoria 'estado' del archivo de prueba crítica.",
    "Delimitador erróneo": "Cambia el separador estándar ',' por ';' (aplica a formato CSV).",
    "Estructura rota": "Corrompe la sintaxis del archivo (JSON/XML truncado o pestaña renombrada en Excel).",
}

FORMATOS_SOPORTADOS = ["CSV", "Excel (.xlsx)", "JSON", "JSONL", "Parquet", "SQL", "XML"]

NOMBRES_BASE = [
    "Ana", "Carlos", "Lucía", "Mateo", "Sofía", "Diego", "Valeria", "Andrés",
    "Camila", "Sebastián", "Daniela", "Gabriel", "Paula", "Nicolás", "Fernanda",
    "Emilio", "Esteban", "Martina", "David", "Doménica", "Roberto", "Patricia",
    "Jorge", "Verónica", "Fernando", "Mónica",
]

APELLIDOS_BASE = [
    "Morales", "Paredes", "Herrera", "Torres", "Castro", "Vargas", "Mendoza",
    "Salas", "León", "Andrade", "Benítez", "Cárdenas", "Chávez", "Espinoza",
    "Guerrero", "Jaramillo", "López", "Núñez", "Ortega", "Quintero", "Ramos",
    "Sánchez", "Tapia", "Valencia", "Zambrano", "Beltrán",
]


def cargar_dominios(ruta: Optional[Path] = None) -> Dict[str, Any]:
    path = ruta or (Path(__file__).parent / "dominios.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def crear_semilla(periodo: str, dominio_key: str, extra: str = "") -> int:
    texto = f"{periodo.strip().upper()}|{dominio_key.strip()}|{extra.strip()}"
    digest = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def rango_fechas_semestre(periodo: str) -> Tuple[date, date]:
    """Convierte '2026-B' o '2027-A' en el calendario lectivo real de la EPN."""
    partes = periodo.strip().upper().replace(" ", "").split("-")
    try:
        anio = int(partes[0])
    except (ValueError, IndexError):
        anio = 2026
    sem = partes[1] if len(partes) > 1 else "B"
    if sem == "A":
        return date(anio, 4, 6), date(anio, 8, 14)
    return date(anio, 10, 5), date(anio + 1, 2, 12)


def dias_habiles_en_rango(inicio: date, fin: date) -> List[date]:
    dias: List[date] = []
    actual = inicio
    while actual <= fin:
        if actual.weekday() < 5:
            dias.append(actual)
        actual += timedelta(days=1)
    return dias or [inicio]


def fecha_habil_aleatoria(rng: random.Random, inicio: date, fin: date) -> date:
    if fin < inicio:
        return inicio
    total_dias = max(1, (fin - inicio).days)
    for _ in range(40):
        candidata = inicio + timedelta(days=rng.randint(0, total_dias))
        if candidata.weekday() < 5:
            return candidata
    return inicio


def sumar_dias_habiles(fecha_base: date, dias: int) -> date:
    actual = fecha_base
    restantes = max(1, dias)
    while restantes > 0:
        actual += timedelta(days=1)
        if actual.weekday() < 5:
            restantes -= 1
    return actual


def normalizar_correo(nombre: str, apellido: str) -> str:
    reemplazos = str.maketrans("áéíóúñÁÉÍÓÚÑ", "aeiounAEIOUN")
    n = nombre.translate(reemplazos).lower().replace(" ", "")
    a = apellido.translate(reemplazos).lower().replace(" ", "")
    return f"{n}.{a}@epn.edu.ec"


def generar_usuarios(
    rng: random.Random,
    areas: List[str],
    cantidad: int = 12,
    inyectar_correo_invalido: bool = False,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    usuarios: List[Dict[str, Any]] = []
    errores_usuarios: List[Dict[str, Any]] = []
    usados = set()

    n_docentes = max(2, cantidad // 4)
    n_estudiantes = cantidad - n_docentes

    for i in range(1, cantidad + 1):
        for _ in range(30):
            nom = rng.choice(NOMBRES_BASE)
            ape = rng.choice(APELLIDOS_BASE)
            if (nom, ape) not in usados:
                usados.add((nom, ape))
                break

        es_docente = i > n_estudiantes
        rol = "Docente" if es_docente else "Estudiante"
        prefijo_doc = rng.choice(["Ing. ", "MSc. "]) if es_docente else ""
        correo = normalizar_correo(nom, ape)

        usuarios.append({
            "id_usuario": f"USR-{i:03d}",
            "nombre": f"{prefijo_doc}{nom} {ape}",
            "rol": rol,
            "carrera_area": rng.choice(areas),
            "correo": correo,
        })

    if inyectar_correo_invalido and usuarios:
        idx_malo = rng.randrange(len(usuarios))
        original = usuarios[idx_malo]["correo"]
        malo = original.replace("@", ".")
        usuarios[idx_malo]["correo"] = malo
        errores_usuarios.append({
            "lote": "USUARIOS",
            "fila": idx_malo + 2,
            "id_registro": usuarios[idx_malo]["id_usuario"],
            "categoria": "Correo inválido",
            "grupo": "Limpiable",
            "campo": "correo",
            "valor_erroneo": malo,
            "explicacion": f"El correo carece del símbolo '@' (original esperado: {original}).",
        })

    return usuarios, errores_usuarios


def _inyectar_error_en_fila(
    fila: Dict[str, Any],
    categoria: str,
    rng: random.Random,
    dominio: Dict[str, Any],
    recursos_inactivos: List[Dict[str, Any]],
    ids_validos_previos: List[str],
    prestamos_activos_vigentes: List[Dict[str, Any]],
    rango_inicio: date,
    fin_sem: date,
) -> Tuple[str, str, str, Optional[str]]:
    """Modifica la fila in-place y devuelve (campo, valor_erroneo, explicacion, id_referencia_previa)."""
    pref = dominio.get("prefijo_invalido", "EQP")

    if categoria == "Campo vacío":
        campo = rng.choice(["id_recurso", "id_usuario", "id_prestamo", "fecha_prestamo"])
        anterior = fila[campo]
        fila[campo] = ""
        return campo, "(vacío)", f"El campo obligatorio '{campo}' está vacío (tenía '{anterior}').", None

    if categoria == "ID duplicado" and ids_validos_previos:
        id_dup = rng.choice(ids_validos_previos)
        fila["id_prestamo"] = id_dup
        return (
            "id_prestamo",
            id_dup,
            f"El identificador '{id_dup}' ya existe en una fila previa del mismo lote.",
            id_dup,
        )

    if categoria == "Fecha inválida":
        mala = rng.choice(["2026-02-30", "2026-13-15", "9999-99-99", "2026-04-31"])
        fila["fecha_prestamo"] = mala
        return "fecha_prestamo", mala, f"'{mala}' no corresponde a una fecha real del calendario.", None

    if categoria == "Fecha incoherente":
        f_pres = date.fromisoformat(fila["fecha_prestamo"])
        f_dev_mala = (f_pres - timedelta(days=rng.randint(2, 10))).isoformat()
        fila["estado"] = "Devuelto"
        fila["fecha_devolucion"] = f_dev_mala
        return (
            "fecha_devolucion",
            f_dev_mala,
            f"La fecha de devolución ({f_dev_mala}) es anterior a la fecha de préstamo ({fila['fecha_prestamo']}).",
            None,
        )

    if categoria == "Fuera rango":
        mala = rng.choice(["2005-06-15", "2035-11-20", f"{rango_inicio.year - 6}-01-12"])
        fila["fecha_prestamo"] = mala
        if fila["estado"] == "Devuelto":
            fila["fecha_devolucion"] = (date.fromisoformat(mala) + timedelta(days=2)).isoformat()
        return "fecha_prestamo", mala, f"Fecha '{mala}' fuera del rango del periodo académico vigente.", None

    if categoria == "Tipo incorrecto":
        malo = rng.choice(["ayer", "sin_fecha", "N/A", "pendiente"])
        fila["fecha_prestamo"] = malo
        return "fecha_prestamo", malo, f"Se registró texto no estructurado ('{malo}') en una columna tipo DATE.", None

    if categoria == "Recurso inexistente":
        malo = f"{pref}-{rng.randint(90, 99)}"
        fila["id_recurso"] = malo
        return "id_recurso", malo, f"El código '{malo}' no figura en el catálogo de recursos del laboratorio.", None

    if categoria == "Usuario inexistente":
        malo = f"USR-{rng.randint(900, 999)}"
        fila["id_usuario"] = malo
        return "id_usuario", malo, f"El usuario '{malo}' no existe en la tabla maestra de usuarios.", None

    if categoria == "Estado inválido":
        malo = rng.choice(["Perdido", "Dañado", "Reservado", "En revisión"])
        fila["estado"] = malo
        return "estado", malo, f"El estado '{malo}' no pertenece a los valores permitidos ('Activo' o 'Devuelto').", None

    if categoria == "Estado incoherente":
        if rng.random() < 0.5:
            f_pres = date.fromisoformat(fila["fecha_prestamo"])
            f_dev = sumar_dias_habiles(f_pres, 2).isoformat()
            fila["estado"] = "Activo"
            fila["fecha_devolucion"] = f_dev
            return "estado / fecha_devolucion", f"Activo con {f_dev}", "Un préstamo 'Activo' no puede tener fecha_devolucion.", None
        else:
            fila["estado"] = "Devuelto"
            fila["fecha_devolucion"] = ""
            return "estado / fecha_devolucion", "Devuelto con NULL", "Un préstamo 'Devuelto' debe registrar fecha_devolucion.", None

    if categoria == "Recurso inactivo" and recursos_inactivos:
        rec = rng.choice(recursos_inactivos)
        fila["id_recurso"] = rec["id_recurso"]
        return (
            "id_recurso",
            rec["id_recurso"],
            f"El recurso '{rec['id_recurso']}' ({rec['nombre']}) tiene estado '{rec['estado_recurso']}' en el catálogo.",
            None,
        )

    if categoria == "Doble préstamo" and prestamos_activos_vigentes:
        activo_ref = rng.choice(prestamos_activos_vigentes)
        rec_id = activo_ref["id_recurso"]
        prestamo_orig = activo_ref["id_prestamo"]
        f_orig = date.fromisoformat(activo_ref["fecha_prestamo"])
        f_conflicto = min(sumar_dias_habiles(f_orig, 1), fin_sem)
        fila["id_recurso"] = rec_id
        fila["fecha_prestamo"] = f_conflicto.isoformat()
        fila["estado"] = "Activo"
        fila["fecha_devolucion"] = ""
        return (
            "id_recurso",
            rec_id,
            f"El equipo '{rec_id}' sigue prestado ('Activo' sin devolución) en {prestamo_orig} desde {activo_ref['fecha_prestamo']}; no puede volver a prestarse.",
            prestamo_orig,
        )

    if categoria == "Espacios extra":
        campo = rng.choice(["id_recurso", "estado"])
        valor = f"  {fila[campo]}  "
        fila[campo] = valor
        return campo, repr(valor), f"El campo '{campo}' contiene espacios en blanco sobrantes.", None

    if categoria == "Mayúsculas mixtas":
        campo = rng.choice(["estado", "id_recurso"])
        valor = fila[campo].lower() if campo == "id_recurso" else rng.choice(["devuelto", "ACTIVO", "aCtIvO"])
        if campo == "estado":
            if valor.lower() == "activo":
                fila["fecha_devolucion"] = ""
            elif not fila["fecha_devolucion"]:
                fila["fecha_devolucion"] = sumar_dias_habiles(date.fromisoformat(fila["fecha_prestamo"]), 2).isoformat()
        fila[campo] = valor
        return campo, valor, f"Capitalización inconsistente en '{campo}' ('{valor}').", None

    if categoria == "Formato erróneo":
        if rng.random() < 0.5:
            f_pres = date.fromisoformat(fila["fecha_prestamo"])
            mala = f_pres.strftime("%d/%m/%Y")
            fila["fecha_prestamo"] = mala
            return "fecha_prestamo", mala, f"Fecha en DD/MM/YYYY ('{mala}') en lugar del estándar ISO YYYY-MM-DD.", None
        else:
            original = fila["id_usuario"]
            malo = original.replace("-", "")
            fila["id_usuario"] = malo
            return "id_usuario", malo, f"Código de usuario sin guion separador ('{malo}' en vez de '{original}').", None

    if categoria == "Caracteres raros":
        malo = f"{fila['id_recurso']}#!"
        fila["id_recurso"] = malo
        return "id_recurso", malo, f"Contiene símbolos basura ('{malo}') que rompen el cruce con el catálogo.", None

    malo = f"{pref}-99"
    fila["id_recurso"] = malo
    return "id_recurso", malo, f"El código '{malo}' no existe en el catálogo.", None


def generar_escenario(
    dominio_key: str,
    periodo: str = "2026-B",
    n_lote1: int = 30,
    incluir_lote2: bool = True,
    n_lote2: int = 20,
    porcentaje_error: int = 20,
    errores_activos: Optional[List[str]] = None,
    n_usuarios: int = 12,
    semilla_extra: str = "",
    ruta_dominios: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Genera un escenario académico completo, coherente y 100% reproducible.
    En todos los registros válidos ningún recurso puede prestarse mientras siga
    'Activo' (sin devolución), respetando el orden cronológico sin solapamientos
    tanto dentro de L001 como entre L001 y L002.
    """
    dominios = cargar_dominios(ruta_dominios)
    if dominio_key not in dominios:
        raise ValueError(f"Dominio no encontrado: {dominio_key}")

    dominio = dominios[dominio_key]
    semilla = crear_semilla(periodo, dominio_key, semilla_extra)
    rng = random.Random(semilla)

    inicio_sem, fin_sem = rango_fechas_semestre(periodo)
    mitad_sem = inicio_sem + timedelta(days=(fin_sem - inicio_sem).days // 2)

    if errores_activos is None:
        errores_activos = [k for k, v in CATALOGO_ERRORES.items() if v["grupo"] == "Rechazable"]

    errores_fila_activos = [e for e in errores_activos if e != "Correo inválido"]
    inyectar_correo = ("Correo inválido" in errores_activos) and (porcentaje_error > 0)

    usuarios, errores_usuarios = generar_usuarios(
        rng=rng,
        areas=dominio["areas"],
        cantidad=n_usuarios,
        inyectar_correo_invalido=inyectar_correo,
    )

    catalogo_recursos = dominio["recursos"]
    recursos_disp = [r for r in catalogo_recursos if r["estado_recurso"] == "Disponible"]
    recursos_inact = [r for r in catalogo_recursos if r["estado_recurso"] != "Disponible"]

    dias_min = dominio.get("dias_prestamo_min", 1)
    dias_max = dominio.get("dias_prestamo_max", 5)

    mapa_errores: List[Dict[str, Any]] = list(errores_usuarios)
    actualizaciones_upsert: List[Dict[str, Any]] = []
    contador_id = 1

    # Control de disponibilidad real por equipo a lo largo de todo el semestre
    disponible_desde: Dict[str, date] = {r["id_recurso"]: inicio_sem for r in recursos_disp}
    activo_vigente: Dict[str, Optional[Dict[str, Any]]] = {r["id_recurso"]: None for r in recursos_disp}

    def construir_lote(
        lote_nombre: str,
        total_filas: int,
        fecha_ini: date,
        fecha_fin: date,
        es_segundo_lote: bool = False,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
        nonlocal contador_id

        n_errores = round(total_filas * (porcentaje_error / 100.0)) if errores_fila_activos else 0
        n_errores = min(n_errores, max(0, total_filas - 1)) if total_filas > 1 else 0
        n_validos = total_filas - n_errores

        filas_validas: List[Dict[str, Any]] = []
        n_updates = 0

        # 1. En L002, devolver parte de los equipos que quedaron 'Activo' en L001 (UPSERT)
        if es_segundo_lote and n_validos >= 2:
            activos_l1 = [p for p in activo_vigente.values() if p is not None]
            if activos_l1:
                max_devolver = max(1, len(activos_l1) - 1) if len(activos_l1) >= 2 else 1
                n_dev = min(max_devolver, max(1, n_validos // 3))
                elegidos = rng.sample(activos_l1, n_dev)
                for prev in elegidos:
                    f_pres = date.fromisoformat(prev["fecha_prestamo"])
                    f_dev = sumar_dias_habiles(f_pres, rng.randint(dias_min, dias_max))
                    if f_dev < fecha_ini:
                        f_dev = fecha_habil_aleatoria(rng, fecha_ini, min(fecha_ini + timedelta(days=10), fecha_fin))
                    if f_dev > fecha_fin:
                        f_dev = fecha_fin
                    fila_upd = {
                        "id_prestamo": prev["id_prestamo"],
                        "id_usuario": prev["id_usuario"],
                        "id_recurso": prev["id_recurso"],
                        "fecha_prestamo": prev["fecha_prestamo"],
                        "fecha_devolucion": f_dev.isoformat(),
                        "estado": "Devuelto",
                    }
                    filas_validas.append(fila_upd)
                    actualizaciones_upsert.append({
                        "id_prestamo": prev["id_prestamo"],
                        "id_usuario": prev["id_usuario"],
                        "id_recurso": prev["id_recurso"],
                        "estado_anterior": "Activo",
                        "estado_nuevo": "Devuelto",
                        "fecha_devolucion": f_dev.isoformat(),
                    })
                    # Solo tras devolverlo el equipo queda libre desde el siguiente día hábil
                    rec_id = prev["id_recurso"]
                    activo_vigente[rec_id] = None
                    disponible_desde[rec_id] = sumar_dias_habiles(f_dev, 1)
                    n_updates += 1

        # 2. Nuevos préstamos válidos: SOLO sobre equipos libres (nunca sobre un equipo Activo)
        n_nuevos = n_validos - n_updates
        libres_en_lote = [r["id_recurso"] for r in recursos_disp if activo_vigente[r["id_recurso"]] is None]

        if libres_en_lote and n_nuevos > 0:
            objetivo_activos = min(
                len(libres_en_lote),
                max(
                    1,
                    min(
                        len(libres_en_lote) - (1 if not es_segundo_lote and len(libres_en_lote) >= 3 else 0),
                        round(n_nuevos * 0.25),
                    ),
                ),
            )
            if not es_segundo_lote and len(libres_en_lote) >= 4:
                objetivo_activos = min(n_nuevos, max(3, min(len(libres_en_lote) - 1, objetivo_activos)))
            recursos_que_quedan_activos = set(
                rng.sample(libres_en_lote, min(objetivo_activos, len(libres_en_lote), n_nuevos))
            )
        else:
            recursos_que_quedan_activos = set()

        n_devueltos_nuevos = n_nuevos - len(recursos_que_quedan_activos)

        asignaciones_dev: Dict[str, int] = {rid: 0 for rid in libres_en_lote}
        for _ in range(n_devueltos_nuevos):
            if not libres_en_lote:
                break
            rid = rng.choice(libres_en_lote)
            asignaciones_dev[rid] += 1

        for rid in libres_en_lote:
            cant_dev = asignaciones_dev[rid]
            termina_activo = rid in recursos_que_quedan_activos
            total_slots = cant_dev + (1 if termina_activo else 0)
            if total_slots == 0:
                continue

            inicio_rec = max(fecha_ini, disponible_desde[rid])
            habiles = dias_habiles_en_rango(inicio_rec, fecha_fin)
            paso = max(1, len(habiles) // max(1, total_slots))
            cursor_idx = 0

            for _ in range(cant_dev):
                id_p = f"P-{contador_id:03d}"
                contador_id += 1
                usr = rng.choice(usuarios)

                f_pres = habiles[min(cursor_idx, len(habiles) - 1)]
                max_dur_idx = max(1, min(dias_max, paso - 1)) if paso > 1 else 0
                dur_idx = rng.randint(min(dias_min, max_dur_idx), max_dur_idx) if max_dur_idx >= 1 else 0
                idx_dev = min(cursor_idx + dur_idx, len(habiles) - 1)
                f_dev = habiles[idx_dev]
                if f_dev < f_pres:
                    f_dev = f_pres

                filas_validas.append({
                    "id_prestamo": id_p,
                    "id_usuario": usr["id_usuario"],
                    "id_recurso": rid,
                    "fecha_prestamo": f_pres.isoformat(),
                    "fecha_devolucion": f_dev.isoformat(),
                    "estado": "Devuelto",
                })
                disponible_desde[rid] = sumar_dias_habiles(f_dev, 1)
                cursor_idx = min(idx_dev + 1, len(habiles) - 1)

            if termina_activo:
                id_p = f"P-{contador_id:03d}"
                contador_id += 1
                usr = rng.choice(usuarios)
                f_pres = habiles[min(max(cursor_idx, len(habiles) - max(1, paso)), len(habiles) - 1)]
                if disponible_desde[rid] > f_pres and disponible_desde[rid] <= fecha_fin:
                    f_pres = disponible_desde[rid]
                fila_act = {
                    "id_prestamo": id_p,
                    "id_usuario": usr["id_usuario"],
                    "id_recurso": rid,
                    "fecha_prestamo": f_pres.isoformat(),
                    "fecha_devolucion": "",
                    "estado": "Activo",
                }
                filas_validas.append(fila_act)
                activo_vigente[rid] = fila_act

        # 3. Inyectar filas con errores (exactamente 1 error claro por fila)
        ids_previos = [f["id_prestamo"] for f in filas_validas]
        activos_globales = [p for p in activo_vigente.values() if p is not None]

        pool_disponible = list(errores_fila_activos)
        if not recursos_inact and "Recurso inactivo" in pool_disponible:
            pool_disponible.remove("Recurso inactivo")
        if not activos_globales and "Doble préstamo" in pool_disponible:
            pool_disponible.remove("Doble préstamo")
        if not ids_previos and "ID duplicado" in pool_disponible:
            pool_disponible.remove("ID duplicado")
        if not pool_disponible and n_errores > 0:
            pool_disponible = ["Campo vacío"]

        bolsa_errores: List[str] = []
        while len(bolsa_errores) < n_errores:
            mezcla = list(pool_disponible)
            rng.shuffle(mezcla)
            bolsa_errores.extend(mezcla)
        bolsa_errores = bolsa_errores[:n_errores]

        rng.shuffle(filas_validas)
        etiquetadas: List[Tuple[Dict[str, Any], Optional[Dict[str, Any]]]] = [
            (f, None) for f in filas_validas
        ]

        for cat in bolsa_errores:
            id_p = f"P-{contador_id:03d}"
            contador_id += 1
            usr = rng.choice(usuarios)
            rec = rng.choice(recursos_disp)
            f_pres = fecha_habil_aleatoria(rng, fecha_ini, fecha_fin)
            f_dev = sumar_dias_habiles(f_pres, rng.randint(dias_min, dias_max))
            if f_dev > fin_sem:
                f_dev = fin_sem
            fila = {
                "id_prestamo": id_p,
                "id_usuario": usr["id_usuario"],
                "id_recurso": rec["id_recurso"],
                "fecha_prestamo": f_pres.isoformat(),
                "fecha_devolucion": f_dev.isoformat(),
                "estado": "Devuelto",
            }
            campo, val_err, explicacion, id_ref = _inyectar_error_en_fila(
                fila=fila,
                categoria=cat,
                rng=rng,
                dominio=dominio,
                recursos_inactivos=recursos_inact,
                ids_validos_previos=ids_previos,
                prestamos_activos_vigentes=activos_globales,
                rango_inicio=inicio_sem,
                fin_sem=fin_sem,
            )
            meta_err = {
                "lote": lote_nombre,
                "id_registro": fila["id_prestamo"] or "(vacío)",
                "categoria": cat,
                "grupo": CATALOGO_ERRORES[cat]["grupo"],
                "campo": campo,
                "valor_erroneo": val_err,
                "explicacion": explicacion,
            }

            min_pos = 0
            if id_ref:
                for idx_cur, (f_cur, err_cur) in enumerate(etiquetadas):
                    if err_cur is None and f_cur["id_prestamo"] == id_ref:
                        min_pos = idx_cur + 1
                        break
            pos_insert = rng.randint(min_pos, len(etiquetadas))
            etiquetadas.insert(pos_insert, (fila, meta_err))

        lote_final: List[Dict[str, Any]] = []
        n_rechazables = 0
        n_limpiables = 0
        for idx_final, (fila_f, meta_e) in enumerate(etiquetadas):
            lote_final.append(fila_f)
            if meta_e is not None:
                meta_e["fila"] = idx_final + 2  # Fila 1 es encabezado
                mapa_errores.append(meta_e)
                if meta_e["grupo"] == "Rechazable":
                    n_rechazables += 1
                else:
                    n_limpiables += 1

        resumen_lote = {
            "leidos": len(lote_final),
            "insertados": len(filas_validas) - n_updates,
            "actualizados": n_updates,
            "validos_totales": len(filas_validas),
            "errores_totales": n_errores,
            "rechazables": n_rechazables,
            "limpiables": n_limpiables,
        }
        return lote_final, resumen_lote

    lote1, resumen_l1 = construir_lote("L001", n_lote1, inicio_sem, mitad_sem, es_segundo_lote=False)
    lote2: List[Dict[str, Any]] = []
    resumen_l2: Optional[Dict[str, int]] = None

    if incluir_lote2:
        lote2, resumen_l2 = construir_lote(
            "L002", n_lote2, mitad_sem + timedelta(days=1), fin_sem, es_segundo_lote=True
        )

    activos_finales = sum(1 for p in activo_vigente.values() if p is not None)
    total_bd_limpio = resumen_l1["insertados"] + (resumen_l2["insertados"] if resumen_l2 else 0)
    devueltos_finales = total_bd_limpio - activos_finales

    conteo_categorias: Dict[str, int] = {}
    for err in mapa_errores:
        conteo_categorias[err["categoria"]] = conteo_categorias.get(err["categoria"], 0) + 1

    return {
        "metadata": {
            "periodo": periodo.strip().upper(),
            "dominio_key": dominio_key,
            "dominio_nombre": dominio["nombre"],
            "dominio_descripcion": dominio["descripcion"],
            "semilla": semilla,
            "rango_semestre": f"{inicio_sem.isoformat()} a {fin_sem.isoformat()}",
            "porcentaje_error": porcentaje_error,
            "incluir_lote2": incluir_lote2,
            "total_usuarios": len(usuarios),
            "total_recursos": len(catalogo_recursos),
            "total_bd_limpio": total_bd_limpio,
            "activos_finales": activos_finales,
            "devueltos_finales": devueltos_finales,
        },
        "usuarios": usuarios,
        "recursos": catalogo_recursos,
        "lotes": {"L001": lote1, **({"L002": lote2} if incluir_lote2 else {})},
        "resumen_lotes": {"L001": resumen_l1, **({"L002": resumen_l2} if resumen_l2 else {})},
        "actualizaciones_upsert": actualizaciones_upsert,
        "mapa_errores": mapa_errores,
        "conteo_categorias": conteo_categorias,
    }


def _escapar_sql(valor: Any) -> str:
    if valor is None or valor == "":
        return "NULL"
    texto = str(valor).replace("'", "''")
    return f"'{texto}'"


def exportar_tabla(
    registros: List[Dict[str, Any]],
    nombre_tabla: str,
    formato: str,
    delimitador_csv: str = ",",
) -> Tuple[bytes, str]:
    """Exporta una lista de diccionarios al formato elegido y devuelve (bytes, extension)."""
    df = pd.DataFrame(registros)

    if formato == "CSV":
        buf = io.StringIO()
        df.to_csv(buf, index=False, sep=delimitador_csv, lineterminator="\n")
        return buf.getvalue().encode("utf-8-sig"), "csv"

    if formato == "Excel (.xlsx)":
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name=nombre_tabla[:31])
        return buf.getvalue(), "xlsx"

    if formato == "JSON":
        texto = json.dumps(registros, ensure_ascii=False, indent=2)
        return texto.encode("utf-8"), "json"

    if formato == "JSONL":
        lineas = [json.dumps(r, ensure_ascii=False) for r in registros]
        return ("\n".join(lineas) + "\n").encode("utf-8"), "jsonl"

    if formato == "Parquet":
        buf = io.BytesIO()
        df.astype(str).to_parquet(buf, index=False)
        return buf.getvalue(), "parquet"

    if formato == "SQL":
        cols = list(df.columns)
        pk_map = {
            "usuarios": "id_usuario",
            "recursos": "id_recurso",
        }
        pk_col = pk_map.get(nombre_tabla)

        ddl_lines = []
        for c in cols:
            if c == pk_col:
                ddl_lines.append(f"    {c} VARCHAR(50) PRIMARY KEY")
            elif pk_col is not None:
                ddl_lines.append(f"    {c} TEXT NOT NULL")
            else:
                ddl_lines.append(f"    {c} TEXT")

        lineas = [
            f"-- Script SQL generado para PostgreSQL ({nombre_tabla})",
            f"CREATE TABLE IF NOT EXISTS {nombre_tabla} (",
            ",\n".join(ddl_lines),
            ");",
            "",
        ]
        col_list = ", ".join(cols)
        suffix = f" ON CONFLICT ({pk_col}) DO NOTHING;" if pk_col else ";"
        for r in registros:
            vals = ", ".join(_escapar_sql(r.get(c, "")) for c in cols)
            lineas.append(f"INSERT INTO {nombre_tabla} ({col_list}) VALUES ({vals}){suffix}")
        return ("\n".join(lineas) + "\n").encode("utf-8"), "sql"

    if formato == "XML":
        root = ET.Element(f"dataset_{nombre_tabla}")
        for r in registros:
            item = ET.SubElement(root, "registro")
            for k, v in r.items():
                campo = ET.SubElement(item, str(k))
                campo.text = "" if v is None else str(v)
        ET.indent(root, space="  ")
        return ET.tostring(root, encoding="utf-8", xml_declaration=True), "xml"

    raise ValueError(f"Formato no soportado: {formato}")


def generar_archivo_critico(
    registros_base: List[Dict[str, Any]],
    formato: str,
    tipo_error_critico: str,
) -> Tuple[bytes, str, str]:
    """Genera un archivo corrupto aparte para probar fallo crítico (código de salida 2)."""
    muestra = [dict(r) for r in registros_base[: min(8, len(registros_base))]]

    if tipo_error_critico == "Columna faltante":
        sin_estado = [{k: v for k, v in r.items() if k != "estado"} for r in muestra]
        contenido, ext = exportar_tabla(sin_estado, "prestamos_critico", formato)
        return contenido, f"prestamos_LOTE_CRITICO_sin_columna.{ext}", "Se eliminó la columna obligatoria 'estado'."

    if tipo_error_critico == "Delimitador erróneo":
        contenido, _ = exportar_tabla(muestra, "prestamos_critico", "CSV", delimitador_csv=";")
        return contenido, "prestamos_LOTE_CRITICO_delimitador.csv", "Archivo CSV generado con delimitador ';' en lugar de ','."

    if formato in ("JSON", "JSONL"):
        texto = json.dumps(muestra, ensure_ascii=False, indent=2)
        roto = texto[: max(20, len(texto) // 2)]
        return roto.encode("utf-8"), "prestamos_LOTE_CRITICO_roto.json", "Archivo JSON truncado intencionalmente (sintaxis inválida)."

    if formato == "XML":
        contenido, _ = exportar_tabla(muestra, "prestamos_critico", "XML")
        roto = contenido[: max(30, len(contenido) // 2)]
        return roto, "prestamos_LOTE_CRITICO_roto.xml", "Archivo XML truncado sin etiquetas de cierre."

    if formato == "Excel (.xlsx)":
        df = pd.DataFrame(muestra)
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Hoja_Incorrecta_999")
        return buf.getvalue(), "prestamos_LOTE_CRITICO_hoja.xlsx", "Pestaña renombrada a 'Hoja_Incorrecta_999' en lugar del nombre esperado."

    sin_estado = [{k: v for k, v in r.items() if k != "estado"} for r in muestra]
    contenido, ext = exportar_tabla(sin_estado, "prestamos_critico", formato)
    return contenido, f"prestamos_LOTE_CRITICO_sin_columna.{ext}", "Se eliminó la columna obligatoria 'estado'."


def construir_leeme_escenario(
    escenario: Dict[str, Any],
    archivos_paquete: List[str],
    formatos_usados: Dict[str, str],
) -> str:
    """Genera LEEME_ESCENARIO.txt para los estudiantes (contexto y reglas, sin pistas de errores)."""
    meta = escenario["metadata"]
    lista_arch = "\n".join(f"  - {a}" for a in archivos_paquete)
    return (
        "========================================================================\n"
        "ESCUELA POLITÉCNICA NACIONAL — FIEE / DETRI\n"
        "Asignatura: Almacenamiento y Procesamiento de Datos (Carrera de TI)\n"
        "========================================================================\n\n"
        f"Periodo académico : {meta['periodo']}\n"
        f"Laboratorio       : {meta['dominio_nombre']}\n"
        f"Descripción       : {meta['dominio_descripcion']}\n"
        f"Rango lectivo     : {meta['rango_semestre']} (solo días hábiles)\n"
        f"Semilla escenario : {meta['semilla']}\n\n"
        "1. ARCHIVOS INCLUIDOS EN ESTE PAQUETE\n"
        f"{lista_arch}\n\n"
        "   Formatos configurados:\n"
        f"   * Préstamos : {formatos_usados.get('prestamos', 'CSV')}\n"
        f"   * Recursos  : {formatos_usados.get('recursos', 'JSON')}\n"
        f"   * Usuarios  : {formatos_usados.get('usuarios', 'SQL')}\n\n"
        "2. REGLAS DE NEGOCIO Y CALIDAD DE DATOS\n"
        "   - Respalde siempre los archivos originales intactos en la carpeta raw/<lote_id>/.\n"
        "   - Campos obligatorios en préstamos: id_prestamo, id_usuario, id_recurso,\n"
        "     fecha_prestamo y estado.\n"
        "   - Estados permitidos: 'Activo' (fecha_devolucion debe ser NULL/vacía) o\n"
        "     'Devuelto' (fecha_devolucion obligatoria y >= fecha_prestamo).\n"
        "   - Integridad referencial: id_usuario debe existir en usuarios e id_recurso\n"
        "     debe existir en el catálogo de recursos con estado 'Disponible'.\n"
        "   - Regla de disponibilidad: un equipo que se encuentra prestado ('Activo')\n"
        "     NO puede volver a prestarse a otro usuario mientras no sea devuelto.\n"
        "   - Lotes consecutivos: al procesar L002, los préstamos que cambiaron de\n"
        "     'Activo' a 'Devuelto' deben actualizarse mediante UPSERT sin duplicarse.\n"
        "   - Idempotencia: reejecutar el mismo lote no debe duplicar filas válidas\n"
        "     ni registros en cuarentena.\n\n"
        "3. CÓDIGOS DE SALIDA ESPERADOS (INTEGRACIÓN CON ORQUESTADOR)\n"
        "   - 0 : Procesamiento completado, con rechazos en cuarentena u omitido.\n"
        "   - 1 : Error técnico transitorio (ej. fallo de conexión a PostgreSQL).\n"
        "   - 2 : Error crítico permanente de estructura/archivo (detener sin reintento).\n"
    )


def construir_zip_estudiantes(
    escenario: Dict[str, Any],
    formato_prestamos: str = "CSV",
    formato_recursos: str = "JSON",
    formato_usuarios: str = "SQL",
    delimitador_csv: str = ",",
    error_critico: Optional[str] = None,
    incluir_leeme: bool = True,
    hoja_guia_pdf: Optional[Tuple[str, bytes]] = None,
) -> Tuple[bytes, List[str], Optional[Dict[str, str]]]:
    """Empaqueta los archivos listos para entregar a los estudiantes (sin pistas de errores)."""
    buf = io.BytesIO()
    archivos_creados: List[str] = []
    info_critico: Optional[Dict[str, str]] = None

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for nombre_lote, filas in escenario["lotes"].items():
            data, ext = exportar_tabla(filas, f"prestamos_{nombre_lote}", formato_prestamos, delimitador_csv)
            fname = f"prestamos_{nombre_lote}.{ext}"
            zf.writestr(fname, data)
            archivos_creados.append(fname)

        data_rec, ext_rec = exportar_tabla(escenario["recursos"], "recursos", formato_recursos, delimitador_csv)
        fname_rec = f"catalogo_recursos.{ext_rec}"
        zf.writestr(fname_rec, data_rec)
        archivos_creados.append(fname_rec)

        data_usr, ext_usr = exportar_tabla(escenario["usuarios"], "usuarios", formato_usuarios, delimitador_csv)
        fname_usr = f"usuarios.{ext_usr}"
        zf.writestr(fname_usr, data_usr)
        archivos_creados.append(fname_usr)

        if error_critico and error_critico != "Ninguno":
            data_crit, fname_crit, detalle_crit = generar_archivo_critico(
                escenario["lotes"]["L001"], formato_prestamos, error_critico
            )
            zf.writestr(fname_crit, data_crit)
            archivos_creados.append(fname_crit)
            info_critico = {"archivo": fname_crit, "tipo": error_critico, "detalle": detalle_crit}

        if hoja_guia_pdf is not None:
            guia_name, guia_bytes = hoja_guia_pdf
            zf.writestr(guia_name, guia_bytes)
            archivos_creados.append(guia_name)

        if incluir_leeme:
            leeme_txt = construir_leeme_escenario(
                escenario=escenario,
                archivos_paquete=list(archivos_creados),
                formatos_usados={
                    "prestamos": formato_prestamos,
                    "recursos": formato_recursos,
                    "usuarios": formato_usuarios,
                },
            )
            zf.writestr("LEEME_ESCENARIO.txt", leeme_txt.encode("utf-8"))
            archivos_creados.append("LEEME_ESCENARIO.txt")

    return buf.getvalue(), archivos_creados, info_critico


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generador reproducible de datos académicos (EPN - TI).")
    parser.add_argument("--dominio", default="redes_telecom", help="Clave del dominio en dominios.json")
    parser.add_argument("--periodo", default="2026-B", help="Periodo académico (ej. 2026-B, 2027-A)")
    parser.add_argument("--filas-l1", type=int, default=30, help="Cantidad de registros en L001")
    parser.add_argument("--filas-l2", type=int, default=20, help="Cantidad de registros en L002")
    parser.add_argument("--error-pct", type=int, default=20, help="Porcentaje de error (0 a 50)")
    args = parser.parse_args()

    esc = generar_escenario(
        dominio_key=args.dominio,
        periodo=args.periodo,
        n_lote1=args.filas_l1,
        incluir_lote2=True,
        n_lote2=args.filas_l2,
        porcentaje_error=args.error_pct,
    )
    print(f"Escenario OK | {esc['metadata']['dominio_nombre']} ({esc['metadata']['periodo']})")
    print(f"BD final esperada: {esc['metadata']['total_bd_limpio']} ({esc['metadata']['activos_finales']} Activo, {esc['metadata']['devueltos_finales']} Devuelto)")
    print(f"UPSERT en L002: {len(esc['actualizaciones_upsert'])} | Errores: {len(esc['mapa_errores'])}")

    _, archivos_zip, _ = construir_zip_estudiantes(
        esc, "CSV", "JSON", "SQL", error_critico="Columna faltante"
    )
    print("Archivos en ZIP:", archivos_zip)

    sql_u, _ = exportar_tabla(esc["usuarios"], "usuarios", "SQL")
    primera_pk = [l for l in sql_u.decode("utf-8").splitlines() if "PRIMARY KEY" in l]
    print("SQL usuarios PK:", primera_pk[0].strip() if primera_pk else "NO ENCONTRADA")