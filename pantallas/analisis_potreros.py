import streamlit as st
from datetime import date, timedelta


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


def mostrar_analisis_potreros(finca, supabase):

    st.title("Análisis de potreros")

    # 1. REGISTRAR POTRERO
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
                step=0.1,
                format="%.2f"
            )

            guardar = st.form_submit_button(
                "Guardar potrero"
            )

        if guardar:

            if area <= 0:
                st.error("El área debe ser mayor que cero.")

            else:
                try:
                    (
                        supabase.table("potreros")
                        .insert({
                            "numero": int(numero),
                            "nombre": nombre.strip() or None,
                            "area_hectareas": float(area)
                        })
                        .execute()
                    )

                    st.success(
                        "Potrero registrado correctamente."
                    )

                except Exception:
                    st.error(
                        "No se pudo guardar el potrero. "
                        "Comprueba si el número ya existe "
                        "o si la conexión funciona."
                    )

    # 2. CONSULTAR ÁREAS DE SUPABASE
    st.subheader("Áreas registradas")

    try:
        respuesta = (
            supabase.table("potreros")
            .select("numero, nombre, area_hectareas")
            .order("numero")
            .execute()
        )

        areas = {
            int(p["numero"]): float(p["area_hectareas"])
            for p in respuesta.data
            if p["area_hectareas"] is not None
        }

    except Exception:
        st.error(
            "No se pudieron consultar los potreros."
        )
        return

    if not areas:
        st.info(
            "Todavía no hay potreros registrados."
        )
        return

    st.dataframe(
        respuesta.data,
        hide_index=True
    )

    # 3. SELECCIONAR PERÍODO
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
        st.info("Selecciona las dos fechas.")
        return

    inicio, fin = periodo

    # 4. CALCULAR PRODUCCIÓN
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

    # 5. CALCULAR LITROS POR HECTÁREA
    filas = []

    for potrero, litros in totales.items():

        area = areas.get(potrero, 0)

        if area <= 0:
            st.warning(
                f"El potrero {potrero} no tiene "
                "un área válida registrada."
            )
            continue

        filas.append({
            "Potrero": potrero,
            "Área (ha)": area,
            "Leche registrada (L)": litros,
            "Litros por ha": round(litros / area, 2)
        })

    if not filas:
        st.info(
            "Registra las áreas de los potreros "
            "para calcular el ranking."
        )
        return

    # 6. ORDENAR DE MAYOR A MENOR
    filas.sort(
        key=lambda fila: fila["Litros por ha"],
        reverse=True
    )

    # 7. MOSTRAR RANKING
    st.subheader("Ranking de potreros")

    st.dataframe(
        filas,
        hide_index=True
    )

    # 8. PROMEDIO
    promedio = sum(
        fila["Litros por ha"]
        for fila in filas
    ) / len(filas)

    st.metric(
        "Promedio entre potreros (L/ha)",
        round(promedio, 2)
    )

    # 9. GRÁFICO
    st.subheader("Comparación por hectárea")

    st.bar_chart({
        str(f["Potrero"]): f["Litros por ha"]
        for f in filas
    })

    st.caption(
        "Indicador orientativo del período. "
        "La etapa de lactancia, la alimentación "
        "y la ocupación del potrero influyen "
        "en la producción registrada."
    )
