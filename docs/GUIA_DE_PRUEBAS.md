# Guía de despliegue y pruebas del sistema de seguridad IoT

> Documento histórico del prototipo. El resultado de la auditoría v2 y los límites
> actuales de validación están en [ESTADO_V2.md](ESTADO_V2.md). Las versiones de sensores
> mencionadas aquí no se volvieron a verificar durante la auditoría final.

**Proyecto:** Sistema Inteligente de Seguridad Proactiva para Entornos IoT mediante Inteligencia Artificial.

**Institución:** Instituto Tecnológico de las Américas (ITLA).

**Versión:** 1.0 — Prototipo académico.

## 1. Objetivo

Establecer un procedimiento reproducible para la captura, procesamiento, clasificación y análisis de eventos de seguridad en entornos IoT mediante Tcpdump, Suricata, Zeek, Python, Streamlit y Google Gemini.

## 2. Requerimientos

### Equipo anfitrión

- Windows 11.
- Python 3.
- Git.
- Visual Studio Code.
- VMware Workstation o plataforma de virtualización equivalente.
- Conexión Ethernet para las pruebas institucionales, cuando corresponda.

### Sensor Linux

- Kali Linux.
- Suricata.
- Zeek.
- Tcpdump.
- Python 3.
- Git.

Configuración de referencia validada: 8 GB de RAM, cuatro procesadores virtuales y disco virtual de 40 GB.

Versiones utilizadas durante la validación:

- Suricata 8.0.8.
- Zeek 9.0.1.
- Tcpdump 4.99.6.

## 3. Preparación del entorno

Descargar el repositorio:

`git clone https://github.com/luisbonillajimenez71-tech/iot-security-proyect.git`

Acceder al directorio del proyecto:

`cd iot-security-proyect`

Crear un entorno virtual en Windows:

`python -m venv .venv`

Activarlo desde PowerShell:

`.\.venv\Scripts\Activate.ps1`

Instalar las dependencias:

`python -m pip install -r requirements.txt`

Verificar las dependencias:

`python -m pip check`

Ejecutar las pruebas unitarias:

`python -m unittest discover -s tests -t .`

## 4. Configuración de Gemini

Copiar el archivo `.env.example` como `.env` y completar la variable `GEMINI_API_KEY` con una clave autorizada.

Conservar inicialmente el modelo establecido en la plantilla.

La clave no debe compartirse ni incorporarse al repositorio.

El análisis mediante inteligencia artificial es opcional para el procesamiento y visualización de registros.

## 5. Preparación del sensor

Transferir los cuatro scripts del directorio `scripts/` al entorno Kali Linux.

Crear el directorio de trabajo:

`mkdir -p ~/iot-security-lab/scripts`

Acceder al directorio:

`cd ~/iot-security-lab/scripts`

Verificar la sintaxis de los scripts mediante `bash -n` y asignar permisos de ejecución.

`chmod +x *.sh`

Ejecutar el diagnóstico:

`bash setup_sensor.sh`

La ejecución debe finalizar con el mensaje de verificación preliminar satisfactoria.

Si faltan reglas de Suricata, ejecutar `sudo suricata-update` y verificar la configuración mediante:

`sudo suricata -T -c /etc/suricata/suricata.yaml`

## 6. Configuración de red

Para las pruebas de laboratorio se utilizará una red virtual Host-only, manteniendo desconectado el adaptador NAT durante la validación aislada.

Para las pruebas institucionales se utilizará exclusivamente el segmento autorizado por el responsable de tecnología.

Identificar las interfaces mediante:

`ip -br addr`

Confirmar la visibilidad del tráfico y el alcance permitido antes de comenzar.

La conexión en modo puente no garantiza por sí sola la visibilidad de las comunicaciones entre otros dispositivos. Para monitorear dichas comunicaciones puede ser necesario un puerto espejo (SPAN).

## 7. Captura de tráfico

El script de captura recibe cuatro parámetros:

- Interfaz de red.
- Duración en segundos.
- Identificador de la prueba.
- Filtro BPF correspondiente al alcance autorizado.

Sintaxis:

`bash capture.sh INTERFAZ SEGUNDOS ID_PRUEBA FILTRO_BPF`

Introducir SI únicamente después de confirmar que la actividad se encuentra autorizada.

El archivo PCAP será almacenado en el directorio `captures/` del laboratorio.

Cada captura recibe un hash SHA-256 para verificar su integridad.

## 8. Procesamiento de la captura

Ejecutar:

`bash analyze.sh ID_PRUEBA SUBRED_CIDR`

El script procesará la captura mediante Suricata y Zeek y almacenará los resultados en directorios independientes.

No reutilizar identificadores de pruebas ya procesadas.

El parámetro opcional `--lab-checksum` solamente se utilizará en laboratorios virtuales donde se hayan identificado problemas relacionados con checksum offloading.

En las pruebas institucionales se conservará la validación de checksum predeterminada.

## 9. Exportación de registros

Ejecutar:

`bash export.sh ID_PRUEBA`

No ejecutar este script mediante sudo.

Los resultados se almacenarán en un directorio de exportación identificado por prueba y fecha.

Los archivos esperados incluyen:

- eve.json.
- zeek_conn.json, cuando se registren conexiones.
- zeek_http.json, cuando exista tráfico HTTP.
- Otros registros de Zeek, según los protocolos observados.
- SHA256SUMS.txt.

Verificar la integridad desde el directorio de exportación:

`sha256sum -c SHA256SUMS.txt`

Transferir únicamente los registros necesarios mediante un mecanismo autorizado.

## 10. Procesamiento en Windows

Guardar los registros en una carpeta independiente dentro de `data/real/`.

Ejecutar el motor Python indicando las rutas de los registros originales generados.

Ejemplo para una prueba con registros HTTP y de conexiones:

`python main.py data/real/LAB-02/eve.json data/real/LAB-02/zeek_conn.json data/real/LAB-02/zeek_http.json --salida data/real/LAB-02/events.json`

Si alguno de los registros opcionales no existe, omitirlo del comando.

No utilizar los casos sintéticos incluidos en el repositorio para calcular métricas de capturas reales.

## 11. Visualización

Ejecutar:

`python -m streamlit run dashboard/app.py`

Acceder a `http://localhost:8501`.

Seleccionar la opción Subir archivos y cargar los registros originales de Suricata y Zeek.

No cargar events.json ni archivos PCAP.

Revisar los indicadores de severidad, categorías, fuentes y tabla de eventos.

## 12. Análisis mediante inteligencia artificial

Seleccionar un hallazgo y solicitar recomendaciones de mitigación.

Verificar manualmente:

- Interpretación del evento.
- Posibles riesgos.
- Recomendaciones.
- Métodos de verificación.
- Limitaciones de la información disponible.

No enviar información institucional a servicios externos sin autorización expresa.

## 13. Escenarios de validación

| ID | Escenario | Resultado esperado |
|---|---|---|
| T01 | Tráfico legítimo | Registro de actividad normal |
| T02 | Evento HTTP controlado en laboratorio | Detección de la firma personalizada |
| T03 | Observación pasiva de dispositivo IoT autorizado | Generación de registros de comunicación |
| T04 | Procesamiento y clasificación | Visualización de eventos en el dashboard |
| T05 | Verificación de integridad | Coincidencia de hashes SHA-256 |
| T06 | Análisis IA con datos permitidos | Recomendaciones técnicamente pertinentes |

La firma personalizada incluida en `rules/lab-test.rules` se utilizará únicamente en escenarios controlados.

## 14. Evidencias requeridas

Por cada sesión documentar:

- Identificador de prueba.
- Fecha y horario.
- Organización o laboratorio.
- Dispositivos participantes y función.
- Interfaz y segmento autorizado.
- Duración de captura.
- Paquetes capturados y descartados.
- Cantidad de registros generados.
- Alertas y eventos normalizados.
- Hashes de integridad.
- Capturas del dashboard.
- Incidencias y limitaciones.

## 15. Seguridad y privacidad

El prototipo opera mediante monitoreo pasivo y análisis posterior de capturas.

No deben realizarse actividades sobre sistemas críticos, equipos médicos, bases de datos de pacientes o dispositivos fuera del alcance autorizado.

No publicar capturas de tráfico, registros institucionales, credenciales ni información sensible en GitHub.

Las recomendaciones de inteligencia artificial requieren revisión humana y no deben aplicarse automáticamente sobre sistemas de producción.

## 16. Limitaciones

El prototipo procesa capturas mediante un flujo automatizado por lotes. No constituye todavía una plataforma de monitoreo continuo en tiempo real.

Las alertas no representan necesariamente ataques confirmados.

La tasa de detección de una firma personalizada no equivale a la tasa general de detección del sistema.

Los resultados deben interpretarse considerando el entorno, el alcance de captura y las limitaciones de visibilidad de red.
