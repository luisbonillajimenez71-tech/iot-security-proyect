# Demostración interactiva · defensa del 7 de diciembre de 2026

## Antes de compartir pantalla

1. Abre una terminal en la raíz del proyecto y ejecuta el comando de tu sistema. Con las dependencias instaladas, abre `http://127.0.0.1:8501` y comparte solo la ventana del navegador. Si necesitas preparar el entorno, sigue la [guía rápida](GUIA_RAPIDA.md).

   Windows (PowerShell)

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
   ```

   Kali Linux

   ```bash
   .venv/bin/python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
   ```

2. En **Dashboard**, pulsa **Iniciar o continuar demostración**. El primer inicio prepara una sesión ficticia con el catálogo incluido. Los siguientes accesos recuperan esa demostración. Activa **Modo presentación**. Si falta espacio, contrae la barra lateral con el botón junto al logotipo. La etiqueta **Simulación** permanece visible al desplazarte.
3. Haz una prueba de lectura con quien reciba la pantalla. Si las celdas o los ejes se ven pequeños, amplía el navegador al 125 % y presenta un gráfico o tabla por vez. A 1366 × 768 conviene desplazarse hasta el gráfico antes de explicarlo.
4. Usa **Siguiente**, **Anterior** o el selector del recorrido. Si recargas la página, vuelve al Dashboard y reabre la demostración guardada. El paso, los filtros y el reloj pertenecen a la sesión de la pestaña. La preferencia de tema se conserva en el mismo navegador y dirección.

## Recorrido para la defensa

1. **Dashboard y visualizaciones.** Presenta la sesión y la etiqueta de datos sintéticos. Muestra los indicadores, la actividad temporal y la distribución por severidad. Cambia un filtro para explicar cómo incide en la vista.
2. **Monitoreo simulado.** Pulsa **Reproducir** y abre **Tráfico**, **Comunicaciones** o **Alertas IDS**. Usa **Pausar**, **Reiniciar** y **Velocidad** según el tiempo disponible. A 1×, un minuto del registro dura 2,5 segundos en pantalla. Los contadores y las gráficas se actualizan según los registros ya reproducidos. Si cambias de módulo, la reproducción se pausa. Esta pantalla no ejecuta una captura, una prueba física de los sensores ni conexiones con dispositivos.
3. **Inventario.** Muestra las direcciones observadas, sus protocolos y la procedencia sintética. Las IP de ejemplo representan registros ficticios y no acreditan que una dirección sea un dispositivo IoT confirmado.
4. **Planificación.** Abre el catálogo defensivo y la pestaña **Revisar plan**. El plan de inicio ya está preparado. Para demostrar una edición, selecciona escenarios y pulsa **Guardar plan sintético**.
5. **Ejecución.** Pulsa **Ejecutar plan de la sesión** una sola vez si quieres mostrar una ejecución nueva del motor sintético. Este botón guarda sus propios resultados. Puedes continuar con la ejecución que ya incluye la demostración.
6. **Resultados y correlación.** Muestra la matriz de confusión y explica sus denominadores. De los 12 casos iniciales se obtuvieron 8 VP, 3 VN, 0 FP y 1 FN. La precisión es 8/8 (100 %), la sensibilidad 8/9 (88,89 %) y la exactitud 11/12 (91,67 %). En **Correlación sintética**, enseña la asociación entre casos y registros ficticios. Identifica las evidencias originales del capítulo IV con la versión y el entorno que consten en la bitácora de campo.
7. **Análisis con Gemini.** Si hay Internet y una credencial válida configurada, revisa **Ver el resumen sanitizado que se envía a Gemini** y pulsa **Analizar resumen sanitizado con Gemini**. Deja claves y configuración privada fuera de la pantalla compartida. La respuesta, si llega, queda guardada en la sesión.
8. **Recomendaciones defensivas.** Explica cuáles surgen del análisis consultado y cuáles vienen del material local predefinido. Relaciona cada medida con la evidencia sintética y sus límites.
9. **Exportación e integridad.** En **Exportaciones**, pulsa **Preparar paquete ZIP con SHA-256** y descarga el paquete y el manifiesto. En **Artefactos e integridad**, selecciona un archivo y pulsa **Comprobar y consultar evidencia** para mostrar la verificación.

## Plan alternativo sin Gemini

1. Si hay un error de credencial, cuota, modelo o conexión, continúa al paso **Recomendaciones defensivas**. También puedes abrir **Consultar recomendaciones locales predefinidas** desde Análisis con IA.
2. Identifica en pantalla que las recomendaciones locales vienen del material de la demostración. La reproducción, el inventario, la matriz, la correlación y las descargas siguen disponibles sin conexión.
