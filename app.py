#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 18:16:51 2025

@author: paugarcia
"""


import streamlit as st
from streamlit_folium import st_folium
from streamlit_autorefresh import st_autorefresh
import pandas as pd
import pyttsx3

from tfg import (
    obtener_aeronaves_ivao_catalunya,
    crear_mapa_aeronaves_streamlit,
    detectar_conflictos,
    detectar_pares_conflicto,
    generar_mensajes_trafico,
)


def resaltar_conflictos(row, indices_conflicto):
    """
    Devuelve estilo CSS para cada fila: fondo rojo si el índice está en conflicto.
    """
    if row.name in indices_conflicto:
        return ["background-color: #ffcccc"] * len(row)
    else:
        return [""] * len(row)


st.set_page_config(
    page_title="Radar IVAO Cataluña",
    layout="wide"
)

# Estado de radio y mensajes previos (por si luego quieres usarlos)
if "radio_activa" not in st.session_state:
    st.session_state["radio_activa"] = False
if "ultimos_mensajes" not in st.session_state:
    st.session_state["ultimos_mensajes"] = []

st.title("Radar de vuelos IVAO sobre Cataluña (TFG PAU GARCIA)")
st.write("Mapa en tiempo real basado en el feed Whazzup v2 de IVAO.")

modo_demo = st.checkbox("Usar datos de prueba (demo de conflicto)", value=False)

# Botón para activar/parar la radio
col_radio, _ = st.columns([1, 3])
with col_radio:
    if st.session_state["radio_activa"]:
        if st.button("Detener informaciones de tráfico"):
            st.session_state["radio_activa"] = False
    else:
        if st.button("Empezar a dar informaciones de tráfico"):
            st.session_state["radio_activa"] = True

# Estado inicial
if "aeronaves" not in st.session_state:
    st.session_state["aeronaves"] = None

col1, col2, col3, col4 = st.columns(4)
with col1:
    max_aviones = st.slider("Máx. aeronaves", 10, 300, 150, 10)
with col2:
    intervalo = st.slider("Refresco (s)", 10, 120, 30, 5)
with col3:
    auto = st.checkbox("Auto-actualizar", value=False)
with col4:
    filtro_rules = st.selectbox(
        "Reglas de vuelo",
        options=["Todos", "Solo IFR", "Solo VFR"],
        index=0,
    )

# --- Lógica de actualización de datos ---

if modo_demo:
    # Datos de prueba: dos tráficos VFR en conflicto
    st.session_state["aeronaves"] = [
        {
            "callsign": "ECERC",
            "destino": "LEBL",
            "vel": 120,
            "lat": 41.3000,
            "lon": 2.1000,
            "alt": 3500,
            "heading": 90,
            "rules": "V",
            "ac_type": "C172",
        },
        {
            "callsign": "ECLLM",
            "destino": "LEBL",
            "vel": 130,
            "lat": 41.3050,   # ~1 NM de distancia aprox.
            "lon": 2.1050,
            "alt": 3600,      # 100 ft más alto
            "heading": 270,
            "rules": "V",
            "ac_type": "PA28",
        },
    ]
else:
    if auto:
        st_autorefresh(interval=intervalo * 1000, key="auto_refresh")
        st.session_state["aeronaves"] = obtener_aeronaves_ivao_catalunya(
            max_aviones=max_aviones
        )
    elif st.button("Actualizar ahora"):
        st.session_state["aeronaves"] = obtener_aeronaves_ivao_catalunya(
            max_aviones=max_aviones
        )

aeronaves = st.session_state["aeronaves"]

# --- Panel de métricas + mapa y tabla ---

if aeronaves:
    df = pd.DataFrame(aeronaves)

    # Aplicar filtro VFR/IFR antes de todo
    if filtro_rules == "Solo IFR":
        df = df[df["rules"] == "I"]
    elif filtro_rules == "Solo VFR":
        df = df[df["rules"] == "V"]

    # Ajustar también la lista de aeronaves usada para mapa/conflictos
    aeronaves_filtradas = df.to_dict(orient="records")

    # Detectar conflictos SOLO entre los filtrados (para mapa/tabla)
    conflictos_indices = detectar_conflictos(aeronaves_filtradas)
    num_conflictos = len(conflictos_indices)

    # Detectar pares en conflicto (solo VFR) para mensajes de tráfico
    pares_conflicto = detectar_pares_conflicto(aeronaves_filtradas)
    mensajes_trafico = generar_mensajes_trafico(aeronaves_filtradas, pares_conflicto)

    # Métricas
    m1, m2, m3, m4 = st.columns(4)
    num_vuelos = len(df)
    alt_media = df["alt"].mean() if num_vuelos > 0 else 0
    vel_media = df["vel"].mean() if num_vuelos > 0 else 0

    m1.metric("Vuelos en la zona", num_vuelos)
    m2.metric("Altitud media (ft)", f"{alt_media:,.0f}")
    m3.metric("Velocidad media (kt)", f"{vel_media:,.0f}")
    m4.metric("Vuelos en posible conflicto", num_conflictos)

    # Mapa + tabla en dos columnas
    c_mapa, c_tabla = st.columns((2, 1))

    with c_mapa:
        # Usar aeronaves_filtradas para que el mapa respete el filtro VFR/IFR
        mapa = crear_mapa_aeronaves_streamlit(
            aeronaves_filtradas,
            conflictos=conflictos_indices
        )
        if mapa is None:
            st.warning("No hay aeronaves en la zona definida.")
        else:
            st_folium(mapa, width=900, height=650)
            if auto and not modo_demo:
                st.caption(
                    f"Auto-actualización activada cada {intervalo} s. "
                    "Los datos se recargan automáticamente."
                )
            else:
                st.caption(
                    "Mapa mostrado con los últimos datos descargados. "
                    "Pulsa 'Actualizar ahora' para refrescar."
                )

    with c_tabla:
        st.subheader("Detalle de vuelos")

        # Seleccionamos columnas a mostrar (ya filtradas)
        df_mostrar = df[["callsign", "destino", "alt", "vel", "heading"]].copy()
        df_mostrar.rename(columns={
            "callsign": "Callsign",
            "destino": "Aeropuerto estimado",
            "alt": "Altitud (ft)",
            "vel": "Velocidad (kt)",
            "heading": "Rumbo (°)"
        }, inplace=True)

        # Aplicar estilo: filas en conflicto en rojo claro
        styled = df_mostrar.style.apply(
            resaltar_conflictos,
            axis=1,
            indices_conflicto=conflictos_indices
        )

        st.dataframe(styled, width="stretch", height=650)

    # Panel con mensajes de tráfico generados
    with st.expander("Mensajes de tráfico generados (tráfico VFR en conflicto)", expanded=True):
        if mensajes_trafico:
            for msg in mensajes_trafico:
                st.write(f"- {msg}")
        else:
            st.write("No hay tráficos VFR en conflicto en este momento.")

    # Lectura automática por voz si la radio está activa (solo local, en cada refresco)
    if st.session_state["radio_activa"] and mensajes_trafico:
        engine = pyttsx3.init()
        engine.setProperty("rate", 170)
        engine.setProperty("volume", 0.9)

        voices = engine.getProperty("voices")
        # Ejemplo: Mónica (es-ES), índice 97 de tu lista
        engine.setProperty("voice", voices[97].id)

        for msg in mensajes_trafico:
            engine.say(msg)
        engine.runAndWait()

else:
    st.info("Pulsa 'Actualizar ahora' o activa 'Auto-actualizar mapa' para cargar los vuelos.")

st.info(
    "Versión demo V1.0 programa TFG. TOTS ELS DRETS RESERVATS"
)



