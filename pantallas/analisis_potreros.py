import streamlit as st
from datetime import date, timedelta


# ============================================================
# CALCULAR PRODUCCIÓN POR POTRERO
# ============================================================

def calcular_potreros(finca, inicio, fin):
    totales = {}

    for vaca in finca.vacas.values():

        for fecha, registro in vaca.registros.items():

            dia = date.fromisoformat(fecha)

            if not inicio <= dia <= fin:
                continue

            potrero = registro["potrero"]

            manana = registro["litros_manana"]
            tarde = registro["litros_tarde"]

            if manana is None and tarde is None:
                continue

            litros = (manana or 0) + (tarde or 0)

            totales[potrero] = (
                totales.get(potrero, 0) + litros
            )

    return totales


# ============================================================
# PANTALLA PRINCIPAL
# ============================================================

def mostrar_analisis_potreros(finca, supabase):

    st.title("Análisis de potreros")

    # --------------------------------------------------------
    # 1. REGISTRAR NUEVO POTRERO
    # --------------------------------------------------------

    with st.expander("Registrar nuevo potrero"):

        with st.form("formulario_nuevo_potrero"):

            numero = st.number_input(
                "Número del potrero",
                min_value=1,
                step=1
            )

            nombre = st.text_input(
                "Nombre del potrero"
            )

            area = st.number_input(
                "Área en hectáreas",
                min_value=0.0,
                step=0.01,
                format="%.2f"
            )

            guardar = st.form_submit_button(
                "Guardar potrero"
            )

        if guardar:

            if area <= 0:
                st.error("APP-001: El área debe ser mayor que cero.")

            elif numero < 1:
                st.error("APP-002: El número debe ser positivo.")

            else:
                try:
                    datos = {
                        "numero": int(numero),
                        "nombre": nombre.strip() or None,
                        "area_hectareas": float(area)
                    }

                    respuesta = (
                        supabase.table("potreros")
                        .insert(datos)
                        .execute()
                    )

                    st.success("Potrero registrado correctamente.")

                except Exception as error:

                    codigo = getattr(error, "code", None)

                    if not codigo and error.args:
                        if isinstance(error.args[0], dict):
                            codigo = error.args[0].get("code")

                    st.error("No se pudo guardar el potrero.")

                    st.write("Operación: insertar en potreros")
                    st.write("Tipo de error:", type(error).__name__)
                    st.write("Código:", codigo or "No disponible")

                    mensajes = {
                        "23505": "Existe un valor duplicado.",
                        "23502": "Falta un campo obligatorio.",
                        "23514": "Un dato incumple una condición de la tabla.",
                        "22P02": "Un valor tiene un formato inválido."
                    }

                    st.info(
                        mensajes.get(
                            str(codigo),
                            "Se necesita revisar el código de error."
                        )
                    )
                        
    # --------------------------------------------------------
    # 2. CONSULTAR POTREROS
    # --------------------------------------------------------

    st.subheader("Potreros registrados")

    try:

        respuesta = (
            supabase.table("potreros")
            .select("numero, nombre, area_hectareas")
            .order("numero")
            .execute()
        )

        potreros = respuesta.data or []

        areas = {
            int(p["numero"]): float(p["area_hectareas"])
            for p in potreros
            if p["area_hectareas"] is not None
        }

    except APIError as e:

        st.error("No se pudieron consultar los potreros.")
        st.code(
            f"Código: {e.code}\n"
            f"Mensaje: {e.message}\n"
            f"Detalles: {e.details}\n"
            f"Sugerencia: {e.hint}"
        )

        return

    except Exception as e:

        st.error("Error inesperado al consultar los potreros.")
        st.exception(e)

        return

    st.dataframe(
        potreros,
        hide_index=True
    )

    # --------------------------------------------------------
    # 3. SELECCIONAR PERÍODO
    # --------------------------------------------------------

    st.divider()

    st.subheader("Período de análisis")

    periodo = st.date_input(
        "Selecciona las fechas",
        value=(
            date.today() - timedelta(days=6),
            date.today()
        ),
        max_value=date.today()
    )

    if len(periodo) != 2:

        st.info(
            "Selecciona las dos fechas."
        )

        return

    inicio, fin = periodo

    # --------------------------------------------------------
    # 4. CALCULAR PRODUCCIÓN
    # --------------------------------------------------------

    totales = calcular_potreros(
        finca,
        inicio,
        fin
    )

    if not totales:

        st.info(
            "No hay producción registrada "
            "en el período seleccionado."
        )

        return

    # --------------------------------------------------------
    # 5. CALCULAR LITROS POR HECTÁREA
    # --------------------------------------------------------

    filas = []

    for potrero, litros in totales.items():

        area = areas.get(potrero, 0)

        if area <= 0:

            st.warning(
                f"El potrero {potrero} no tiene "
                "un área válida registrada."
            )

            continue

        litros_por_ha = litros / area

        filas.append({
            "Potrero": potrero,
            "Área (ha)": area,
            "Leche registrada (L)": litros,
            "Litros por ha": litros_por_ha
        })

    if not filas:

        st.info(
            "Registra las áreas de los potreros "
            "para calcular el ranking."
        )

        return

    # --------------------------------------------------------
    # 6. ORDENAR RANKING
    # --------------------------------------------------------

    filas.sort(
        key=lambda fila: fila["Litros por ha"],
        reverse=True
    )

    # --------------------------------------------------------
    # 7. MOSTRAR RANKING
    # --------------------------------------------------------

    st.subheader("Ranking de potreros")

    filas_visibles = [
        {
            "Potrero": fila["Potrero"],
            "Área (ha)": fila["Área (ha)"],
            "Leche registrada (L)": fila["Leche registrada (L)"],
            "Litros por ha": round(fila["Litros por ha"], 2)
        }
        for fila in filas
    ]

    st.dataframe(
        filas_visibles,
        hide_index=True
    )

    # --------------------------------------------------------
    # 8. INDICADORES
    # --------------------------------------------------------

    promedio = sum(
        fila["Litros por ha"]
        for fila in filas
    ) / len(filas)

    mejor = filas[0]

    menor = filas[-1]

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Mayor L/ha",
            f"Potrero {mejor['Potrero']}"
        )

        st.caption(
            f"{mejor['Litros por ha']:.2f} L/ha"
        )

    with col2:

        st.metric(
            "Promedio L/ha",
            f"{promedio:.2f}"
        )

    with col3:

        st.metric(
            "Menor L/ha",
            f"Potrero {menor['Potrero']}"
        )

        st.caption(
            f"{menor['Litros por ha']:.2f} L/ha"
        )

    # --------------------------------------------------------
    # 9. GRÁFICO
    # --------------------------------------------------------

    st.subheader("Comparación por hectárea")

    grafico = {
        f"Potrero {fila['Potrero']}": fila["Litros por ha"]
        for fila in filas
    }

    st.bar_chart(grafico)

    # --------------------------------------------------------
    # 10. NOTA DE INTERPRETACIÓN
    # --------------------------------------------------------

    st.caption(
        "Indicador orientativo del período. "
        "La etapa de lactancia, la alimentación "
        "y la ocupación del potrero influyen "
        "en la producción registrada."
    )
