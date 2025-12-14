#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Dec 12 16:46:59 2025

@author: paugarcia
"""

# radio_trafico.py
# radio_trafico.py
# radio_trafico.py
import time
import pyttsx3

from tfg import (
    obtener_aeronaves_ivao_catalunya,
    detectar_pares_conflicto,      # VFR-VFR
    generar_mensajes_trafico,
    distancia_nm,
)


def detectar_pares_conflicto_ifr(aeronaves, sep_vertical_ft=1000, sep_horizontal_nm=5):
    """
    Devuelve lista de pares (i, j, dist_nm) de aeronaves IFR en conflicto.
    Aquí se filtra por rules == 'I' (IFR).
    """
    pares = []
    n = len(aeronaves)

    for i in range(n):
        for j in range(i + 1, n):
            a1 = aeronaves[i]
            a2 = aeronaves[j]

            # Solo IFR contra IFR
            if a1.get("rules") != "I" or a2.get("rules") != "I":
                continue

            if abs(a1["alt"] - a2["alt"]) > sep_vertical_ft:
                continue

            d_nm = distancia_nm(a1["lat"], a1["lon"], a2["lat"], a2["lon"])
            if d_nm <= sep_horizontal_nm:
                pares.append((i, j, d_nm))

    return pares


INTERVALO = 15  # segundos entre ciclos de radio (ajusta al refresh del radar)


def configurar_voz():
    engine = pyttsx3.init()
    engine.setProperty("rate", 170)
    engine.setProperty("volume", 0.9)

    voices = engine.getProperty("voices")
    # Ejemplo: Mónica (es-ES) en tu lista: índice 97
    engine.setProperty("voice", voices[97].id)

    return engine


def bucle_radio():
    engine = configurar_voz()

    while True:
        print("Actualizando tráficos IVAO Cataluña para radio...")
        aeronaves = obtener_aeronaves_ivao_catalunya(max_aviones=200)

        # --- Tráfico VFR ---
        pares_vfr = detectar_pares_conflicto(aeronaves)  # ya filtra VFR-VFR
        mensajes_vfr = generar_mensajes_trafico(aeronaves, pares_vfr)

        # --- Tráfico IFR ---
        pares_ifr = detectar_pares_conflicto_ifr(aeronaves)
        mensajes_ifr = generar_mensajes_trafico(aeronaves, pares_ifr)

        mensajes = []

        if mensajes_vfr:
            print("Conflictos VFR encontrados:")
            for m in mensajes_vfr:
                print("VFR:", m)
            mensajes.extend(mensajes_vfr)

        if mensajes_ifr:
            print("Conflictos IFR encontrados:")
            for m in mensajes_ifr:
                print("IFR:", m)
            mensajes.extend(mensajes_ifr)

        if mensajes:
            for msg in mensajes:
                engine.say(msg)
        else:
            # Mensaje de “sigo vivo” cuando no hay conflictos
            print("Sin tráficos en conflicto en este ciclo.")
            engine.say("SIN INFORMACIONES DE TRÁFICO" "TFG PAU GARCIA")
        engine.runAndWait()

        print(f"Esperando {INTERVALO} segundos para el siguiente ciclo...\n")
        time.sleep(INTERVALO)


if __name__ == "__main__":
    bucle_radio()

