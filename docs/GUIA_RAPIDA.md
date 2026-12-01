# IoT Security Center · v2.0 RC

1. **Iniciar la plataforma.** Abre una terminal en la carpeta del proyecto. En Windows ejecuta:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
   ```

   En Kali utiliza Python 3.11 o posterior:

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   .venv/bin/python -m streamlit run dashboard/app.py
   ```

   Si ya tienes el entorno instalado, ejecuta solo la última línea. Abre la dirección local que muestra Streamlit. No necesitas Gemini ni sensores para consultar evidencias o usar **Crear demostración offline**. La demo crea una sesión sintética independiente.

2. **Preparar una evaluación real.** En Dashboard elige **1. Preparar evaluación**. En **Crear sesión de evaluación**, selecciona **Verificaciones de campo**, indica el entorno y la **IP del evaluador / prefijo** asignados por la institución. Pulsa **Crear sesión**. Se calcula la subred; todavía no hay destinos autorizados. Confirma la sesión activa antes de continuar. No reutilices una sesión de demostración para datos reales.

3. **Iniciar el monitor en Kali.** Instala previamente Tcpdump y Suricata según la configuración del laboratorio. En una segunda terminal, desde el proyecto y sin anteponer `sudo`, ejecuta:

   ```bash
   bash scripts/monitor_live.sh
   ```

   Selecciona la interfaz autorizada, una duración de 1 a 600 segundos y un filtro BPF limitado al alcance aprobado; confirma escribiendo `SI`. El script solicita los permisos necesarios. No utiliza Zeek: sus registros deben importarse por separado si están disponibles. Abre **Monitor de tráfico → Fuente local del sensor**. Las pestañas muestran resumen, tráfico, comunicaciones y alertas. Mantén el monitor abierto en otra pestaña mientras evalúas. Un archivo reciente no demuestra que el sensor siga activo. Si configuraste `LAB_DIR`, usa el mismo valor en ambas terminales.

4. **Importar evidencias.** En **Inventario IoT**, selecciona la sesión y declara la procedencia. Vincula una exportación local con manifiesto SHA-256 o abre **Importar logs originales a la sesión**. Los nombres admitidos son `eve.json`, `zeek_conn.json`, `zeek_http.json`, `zeek_dns.json`, `zeek_notice.json` y `zeek_ssl.json`. Usa JSON por línea para archivos grandes. Pulsa **Guardar logs e inventario**. La importación persiste una copia local; repetir exactamente el mismo lote y procedencia reutiliza las evidencias. Para correlación en vivo, confirma expresamente que la fuente IDS local pertenece a la sesión y pulsa **Asociar fuente IDS en vivo**.

5. **Consultar y exportar inventario.** Revisa direcciones observadas, equipos asociados a alertas, protocolos y servicios posibles. Usa el buscador por IP y el filtro por protocolo. Descarga CSV, JSON y el manifiesto SHA-256: los archivos incluyen sesión, entorno, modalidad, fecha y procedencia. La descarga respeta los filtros; el contador indica cuántas direcciones exportas. Los activos observados no están autorizados automáticamente. Los servicios posibles no son vulnerabilidades confirmadas. Puedes ver los registros guardados desde **Monitor → Sesión almacenada**, aunque no tengas sensores instalados.

6. **Realizar pruebas de seguridad.** Abre el tercer paso del Dashboard. En una sesión de campo, selecciona individualmente o en grupo los dispositivos permitidos, o introduce sus IP autorizadas. **Todos los autorizados del inventario** incluye solo destinos que autorizaste previamente. Selecciona verificaciones del catálogo y revisa los puertos en las opciones avanzadas. Marca la autorización, guarda el alcance y plan, revisa el resumen y confirma la ejecución real. La disponibilidad de un servicio no demuestra una vulnerabilidad. Sin evidencia IDS vinculada, su detección queda como no evaluada. Nunca ejecutes verificaciones fuera del permiso institucional.

7. **Consultar y exportar resultados.** Abre el cuarto paso o **Evidencias y métricas**. Selecciona la sesión correcta, consulta resultados y métricas con sus denominadores, y prepara el paquete ZIP con SHA-256. Descarga también los resultados y métricas disponibles. Conserva el paquete completo y su manifiesto para la entrega. Gemini es opcional; las recomendaciones offline de la demostración se identifican como ejemplos predefinidos.

La navegación tiene cuatro etapas y conserva los siete módulos. Las opciones avanzadas no sustituyen los controles de autorización. La validación real del sensor y de la instalación nueva en Kali debe realizarse en el laboratorio aprobado; no se ha ejecutado desde Windows.
