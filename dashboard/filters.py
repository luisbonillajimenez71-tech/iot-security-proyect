"""Preferencias de vista por fuente, solo durante la sesión del navegador."""

import streamlit as st


class Filtros:
    def __init__(self, ambito):
        self.ambito = ambito
        self.valores = st.session_state.setdefault("filtros_vista", {}).setdefault(ambito, {})

    def valor(self, nombre, inicial):
        return self.valores.get(nombre, inicial)

    def indice(self, nombre, opciones, inicial=0):
        anterior = self.valores.get(nombre, opciones[inicial])
        return opciones.index(anterior) if anterior in opciones else inicial

    def widget(self, nombre):
        clave = f"{self.ambito}_{nombre}"
        return {"key": clave, "on_change": self._guardar, "args": (nombre, clave)}

    def _guardar(self, nombre, clave):
        self.valores[nombre] = st.session_state[clave]

    def limpiar(self, **iniciales):
        self.valores.update(iniciales)
        for nombre, valor in iniciales.items():
            st.session_state[f"{self.ambito}_{nombre}"] = valor
