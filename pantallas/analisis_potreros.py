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


def mostrar_analisis_potreros(finca):

    st.title("Análisis de potreros")

    periodo = st.date_input(
        "Período de análisis",
        value=(date.today() - timedelta(days=6), date.today()),
        max_value=date.today()
    )

    if len(periodo) != 2:
        st.info("Selecciona las dos fechas.")
        return

    inicio, fin = periodo
    totales = calcular_potreros(finca, inicio, fin)

    if not totales:
        st.info("No hay producción registrada en el período.")
        return

    st.subheader("Área de los potreros")

    areas = {}

    for potrero in sorted(totales):
        areas[potrero] = st.number_input(
            f"Área del potrero {potrero} (ha)",
            min_value=0.0,
            value=0.0,
            step=0.1,
            key=f"area_potrero_{potrero}"
        )

    filas = []

    for potrero, litros in totales.items():
        area = areas[potrero]

        if area <= 0:
            continue

        filas.append({
            "Potrero": potrero,
            "Área (ha)": area,
            "Leche registrada (L)": litros,
            "Litros por ha": litros / area
        })

    if not filas:
        st.info("Ingresa las áreas para calcular el ranking.")
        return

    filas.sort(
        key=lambda fila: fila["Litros por ha"],
        reverse=True
    )

    st.subheader("Ranking por litros registrados por hectárea")
    st.dataframe(filas, hide_index=True)

    promedio = sum(
        fila["Litros por ha"] for fila in filas
    ) / len(filas)

    st.metric("Promedio entre potreros (L/ha)", round(promedio, 2))

    st.bar_chart(
        {str(f["Potrero"]): f["Litros por ha"] for f in filas}
    )

    st.caption(
        "Indicador orientativo basado en los registros de leche. "
        "La lactancia y la alimentación influyen en el resultado."
    )
