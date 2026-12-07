# IoT Security Center · Guía rápida

1. **Instalar.** Usa Python 3.11 o posterior. Abre una terminal en la carpeta del proyecto. Estos comandos requieren acceso autorizado al repositorio de paquetes o una copia local de las dependencias.

   Windows:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   Kali Linux:
   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```
   Si el entorno ya está instalado, continúa con el paso 2. No borres carpetas de sesiones ni evidencias al actualizar.

2. **Iniciar.** Desde la raíz del proyecto, ejecuta el comando correspondiente. Abre `http://127.0.0.1:8501` en el mismo equipo.

   Windows:
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
   ```
   Kali Linux:
   ```bash
   .venv/bin/python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
   ```
   Ejecuta Streamlit como usuario normal. Conserva el mismo `LAB_DIR` para consultar tus sesiones anteriores; puedes ver la ruta en **Configuración**. Para usar análisis y simulaciones no necesitas Suricata, Zeek ni una clave de Gemini.

3. **Demostración interactiva.** En Dashboard pulsa **Iniciar o continuar demostración**. Sigue el [recorrido de la defensa](GUIA_DEMOSTRACION.md) para reproducir registros sintéticos, consultar resultados y exportar evidencias. El tema se recuerda en el mismo navegador y dirección. Los filtros de vista se conservan al navegar en la misma pestaña. La demostración tiene filtros propios y funciona sin red ni sensores físicos.

4. **Preparar una evaluación real.** En **Sesiones de evaluación**, crea una sesión con modalidad **Verificaciones de campo**, entorno e **IP del evaluador / prefijo** aprobados por la institución. Revisa la sesión activa antes de continuar. Crear la sesión o identificar un dispositivo no autoriza automáticamente verificaciones contra él.

5. **Monitorear desde Kali.** Un administrador debe preparar una sola vez el servicio según [SENSOR_WEB.md](SENSOR_WEB.md). Después abre **Monitor en vivo → Control de captura pasiva**, selecciona sesión, interfaz, IP, alcance y duración. Confirma la autorización y pulsa **Iniciar monitoreo**. Para finalizar, pulsa **Detener monitoreo** y espera a que los procesos terminen. Al finalizar, usa **Guardar registros finalizados en la sesión**. No ejecutes Streamlit como root ni guardes contraseñas sudo. Si aparece una solicitud pendiente, usa su botón de resolución antes de intentar otro inicio.

   Puedes navegar mientras capturas: el estado continúa en la barra lateral. Las pestañas del monitor muestran resumen, tráfico, comunicaciones y alertas. El **Mapa lógico de comunicaciones** usa los pares registrados que coinciden con los filtros. Al pasar el cursor por el centro de un enlace se muestran dirección, protocolo y conteo. El mapa no representa la topología física. Un contador N/D no equivale a cero. En Windows o sin servicio preparado, consulta archivos y sesiones almacenadas; no se simula un sensor activo. El mecanismo Bash anterior permanece documentado en la guía del sensor y se bloquea al instalar la política de control web.

6. **Importar y consultar inventario.** En **Inventario IoT**, selecciona la sesión y abre **Vincular registros e inventario**. Declara si los datos son reales o sintéticos. Vincula una exportación con manifiesto, o importa los logs JSON originales y pulsa **Guardar logs e inventario**. Se admiten `eve.json` y `zeek_conn.json`, `zeek_http.json`, `zeek_dns.json`, `zeek_notice.json`, `zeek_ssl.json`. Para archivos grandes, usa JSON por línea. Las capturas controladas desde la web ya están vinculadas: no las reasocies a la fuente Bash anterior.

   Filtra por IP o protocolo y abre **Exportar inventario** para descargar el CSV, JSON y manifiesto SHA-256. La descarga respeta los filtros. Los servicios posibles se infieren de los registros; no son vulnerabilidades confirmadas.

7. **Realizar pruebas.** En **Pruebas de seguridad**, selecciona casos del catálogo en **Preparar alcance y plan**. Para campo, escoge únicamente destinos expresamente autorizados. Revisa los casos, puertos y alcance en **Revisar plan** antes de confirmar en **Ejecutar**. Usa **Resultados e IDS** para consultar lo obtenido. La captura puede permanecer activa mientras se realizan las verificaciones. Sin fuente IDS, la detección queda como no evaluada. Gemini es opcional: el plan manual y la demostración funcionan sin conexión. Las respuestas de IA requieren revisión humana y utilizan resúmenes sanitizados.

8. **Consultar y exportar resultados.** En **Evidencias y métricas**, selecciona el entorno, modalidad y sesión. Revisa resultados y denominadores. Pulsa **Preparar paquete ZIP con SHA-256** y descarga el paquete, manifiesto y métricas disponibles. Conserva los archivos completos para la entrega. No compartas registros institucionales, paquetes de evidencias ni claves con servicios externos.

La [auditoría y sus límites](ESTADO_V2.md) documentan por separado la investigación de campo, el ensayo de defensa en Windows y las comprobaciones físicas pendientes en Kali.

## Demostración con Gemini

1. Abre **Configuración → Capacidades** y pulsa **Comprobar conexión con Gemini**. La consulta usa datos ficticios y el modelo configurado en `GEMINI_MODEL`. Para realizarla, inicia la aplicación con `GEMINI_API_KEY` en su configuración privada.
2. En **Dashboard**, pulsa **Iniciar o continuar demostración**. La sesión y las recomendaciones locales están disponibles sin Internet.
3. Para generar un plan, entra a **Pruebas de seguridad → Preparar alcance y plan → Plan con Gemini**. Revisa los casos antes de ejecutarlos localmente.
4. En **Dashboard**, pulsa **Abrir análisis con Gemini** y elige **Sesión completa** o **Hallazgo individual**. Puedes solicitar otra respuesta sin perder las anteriores.
5. En **Evidencias y métricas → Análisis con IA → Historial de análisis de la sesión**, selecciona una respuesta guardada. La aplicación verifica SHA-256 antes de mostrarla. Usa **Consultar recomendaciones locales predefinidas** si quieres presentar el ejemplo sin conexión.
