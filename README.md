# Proyecto IoT Security

**IoT Security Center · v2.0 RC.** En Dashboard, pulsa **Iniciar o continuar
demostración** para recorrer una evaluación sintética con reproducción de tráfico,
inventario, escenarios, métricas y evidencias verificables. La demostración funciona
sin Internet y permite solicitar un análisis con Gemini por separado. Consulta la
[guía para la defensa](docs/GUIA_DEMOSTRACION.md).

Los datos válidos de `data/demo/` se usan para la vista de ejemplo. `data/sample/`
conserva los dos avisos intencionales para probar la tolerancia del parser.
El estado y las pruebas actuales están al inicio de
[docs/ESTADO_V2.md](docs/ESTADO_V2.md); los resultados previos se conservan como historial.

**Captura desde la web en Kali:** el administrador debe preparar primero el
servicio local restringido según [docs/SENSOR_WEB.md](docs/SENSOR_WEB.md).
Después, Monitor en vivo permite autorizar, iniciar, consultar y detener una
captura sin ejecutar Streamlit como root ni conceder sudo general. Sin ese
servicio, y en Windows, se conservan el análisis y las simulaciones.

Estado de la candidata, límites de validación e instrucciones de demostración:
[docs/ESTADO_V2.md](docs/ESTADO_V2.md). La auditoría abarca también archivos nuevos
todavía sin commit; no implica publicación ni validación de sensores reales.

Validación local sin red externa ni lectura de `.env`:

    python -B scripts/validar_local.py

`requirements.txt` fija las cinco versiones directas observadas durante la auditoría;
no es un lock transitivo ni prueba una instalación limpia con paquetes en Kali.

## Probar el motor de eventos
Requiere Python 3.11 o superior. El motor no necesita librerías externas.

    python main.py
    python -m unittest discover -s tests -t .

Con logs reales:

    python main.py ruta/eve.json --casos ruta/casos.csv --salida events.json

## Uso desde el dashboard 

Iniciar la interfaz desde la raíz del repositorio:

    python -m streamlit run dashboard/app.py

El menú se organiza en **Monitoreo** (Dashboard, Monitor en vivo e Inventario IoT),
**Validación y análisis** (Sesiones de evaluación, Pruebas de seguridad, Evidencias y
métricas) y **Sistema** (Configuración). Simulación sintética y campo se ejecutan
desde Pruebas de seguridad, siempre en sesiones de modalidad separada. Los archivos
de páginas anteriores se conservan como herramientas de compatibilidad.

### Recorrido integrado

1. Crear una sesión con entorno y modalidad en **Sesiones de evaluación**. Para
   campo, indicar una subred RFC1918 e IP del sensor. El identificador UUID y las
   fechas UTC se generan automáticamente. La IP del sensor puede completarse después.
2. En **Inventario IoT**, seleccionar esa sesión y vincular una exportación con
   manifiesto SHA-256, importar los logs originales o cargar muestras. Se conservan
   copias verificables de la evidencia y se genera el inventario automáticamente.
   Las muestras se marcan como sintéticas; los activos observados no quedan autorizados.
3. En **Pruebas de seguridad**, elegir un activo, varios o todos los ya autorizados
   del inventario. También se admite entrada manual explícita. Autorizar dispositivos,
   casos y puertos (máximo diez dispositivos por sesión). Guardar un plan manual o
   pedir a Gemini que seleccione únicamente identificadores de un catálogo cerrado.
4. Revisar el plan guardado y confirmar expresamente la ejecución real. Cambiar el
   alcance invalida el plan y la autorización anterior. La simulación manual no necesita
   clave, Internet, Suricata ni Zeek. Los planes nunca se interpretan como código o shell.
5. Mantener el monitor abierto con **Abrir monitor en otra pestaña**. Los sensores se
   ejecutan fuera de Streamlit en Kali; cambiar de página no inicia ni detiene capturas.
   La ejecución de campo y las lecturas del monitor usan sesiones de navegador distintas.
6. Asociar explícitamente el EVE en vivo a la sesión desde Inventario IoT para obtener
   correlación automática al terminar cada lote. Se conserva una instantánea y se
   comprueban intervalo, extremos, protocolo y puerto para CAM-01 a CAM-04. Si el IDS
   aún no escribió datos, actualizar la correlación posteriormente, sin descargar y
   volver a subir resultados. También pueden asociarse exportaciones históricas locales.
7. Consultar y exportar por sesión y entorno en **Evidencias y métricas**: resultados
   JSON/CSV, historial, logs, inventario, correlaciones y ZIP con manifiesto SHA-256.
   Al filtrar un entorno también se puede preparar un paquete con todas sus sesiones
   (hasta 20 sesiones y 256 MiB por paquete).
   El Dashboard puede usar **Sesión de evaluación** como origen de eventos.
8. Revisar el resumen agregado sanitizado antes de solicitar análisis con Gemini.
   No se transmiten IP, firmas, entorno, texto libre ni logs originales. Las
   recomendaciones se guardan como evidencia y nunca se aplican automáticamente.

### Persistencia, estados y métricas

Las sesiones se guardan en `LAB_DIR/evaluations/sessions.sqlite3` mediante la biblioteca
estándar SQLite. Por defecto `LAB_DIR` es `~/iot-security-lab`; puede establecerse antes
de arrancar tanto en Windows como en Kali. No copiar un entorno virtual entre sistemas.
Los artefactos son inmutables, se comprueban al consultarlos/exportarlos y no se borran
al cambiar de página. El ZIP contiene `sesion.json`, `metricas.csv`, evidencias y
`SHA256SUMS.txt`. No incluye archivos de configuración de claves ni configura
servicios externos. Los logs originales pueden contener datos sensibles: revisarlos
antes de compartir el paquete.

Estados: borrador, lista, ejecutando, completada, fallida e interrumpida. SQLite bloquea
ejecuciones simultáneas de la misma sesión sin mantener transacciones abiertas durante
una verificación. Se persiste progreso por comprobación. Tras un cierre inesperado,
la sesión puede quedar ejecutando: solo marcarla interrumpida después de comprobar
que la otra pestaña o proceso ya no continúa. Una nueva ejecución conserva las anteriores.
Las consultas a evidencias y al monitor pueden continuar mientras se ejecuta campo.

Para el capítulo IV se distinguen: respuesta/disponibilidad, comprobaciones con eventos
IDS, comprobaciones con alertas, alertas únicas observadas, VP/VN/FP/FN y precisión de
clasificación sintética, duración de ejecución y tiempo de procesamiento de correlación.
La disponibilidad porcentual usa solo resultados con respuesta/no respuesta y excluye
errores de ejecución; no expresa la seguridad ni la disponibilidad de toda la red.
La clasificación sintética no demuestra eficacia real de Suricata. N/D indica una
medida no evaluada; sin fuente IDS no se informa cero detecciones. La asociación
temporal no prueba causalidad y no se calcula una tasa general de detección sin una
verdad de referencia. La correlación exige relojes sincronizados y cobertura de la
comunicación; los huecos del IDS o conexiones aún no volcadas pueden requerir una
actualización posterior. SIM-05 sigue mostrando un falso negativo bajo el umbral actual;
los resultados no se alteran para obtener una precisión artificialmente perfecta.

**Configuración** consulta versiones instaladas, herramientas en PATH, directorios,
plataforma y presencia de clave en el proceso. No ejecuta herramientas ni comprueba
conectividad, no muestra claves y no inspecciona `.env`. La carga opcional de ese archivo
solo ocurre al solicitar una operación de IA. La existencia de clave/herramienta no
acredita acceso al proveedor, permisos de captura ni salud de un sensor.

La evidencia se limita a 32 MiB por artefacto y 128 MiB por sesión. Para capturas mayores,
preparar segmentos autorizados. La asociación en vivo usa exclusivamente el EVE local
de `LAB_DIR/live/suricata/eve.json`; no descubre ni contacta sensores remotos.

El Dashboard conserva la carga por ruta, archivos y exportaciones verificadas, y
añade filtros de fecha, fuente e IP/firma/protocolo. Las tarjetas resumen la fuente
completa; los gráficos y las tablas respetan los filtros. Los componentes visuales
compartidos están en `dashboard/ui.py` y `dashboard/styles.css`.

Las muestras se identifican como sintéticas. Para otras fuentes, el operador debe
declarar su procedencia: la serie temporal solo se habilita para registros declarados
reales y agrupa las fechas disponibles sin fabricar actividad ni rellenar huecos.
El manifiesto SHA-256 comprueba integridad, no demuestra que una captura sea real.

El monitor lee los archivos locales generados por `scripts/monitor_live.sh` en Kali;
no inicia sensores desde la interfaz. Distingue archivos ausentes, vacíos, disponibles
y no accesibles. Su existencia o fecha de escritura **no confirma que el sensor esté
activo**. Zeek se utiliza en el análisis de capturas y no tiene un proceso en vivo
supervisado por esta interfaz.

Las pruebas de interfaz se incluyen en la suite unitaria y se omiten si faltan las
dependencias del dashboard. Utilizan fixtures y mocks, sin Gemini ni dispositivos.

    from core import process
    from core.metrics import summarize
    events, errors = process("data/sample/eve.json")

Cada evento es un diccionario:

| Campo | Contenido |
|---|---|
| id | Identificador de 12 caracteres |
| timestamp | ISO 8601 en UTC (puede ser None) |
| source | suricata o zeek |
| type | alert, flow, dns, http, conn, notice, etc. |
| src_ip, src_port | Origen (pueden ser None) |
| dst_ip, dst_port | Destino (pueden ser None) |
| protocol | TCP, UDP, etc. (puede ser None) |
| signature | Nombre de la alerta (puede ser None) |
| category | Categoría asignada |
| severity | alta, media, baja o info |
| details | Datos originales de la sección del evento |

`details` puede contener datos sensibles: no debe enviarse directamente a servicios
externos. El analizador integrado construye un DTO con campos permitidos y descarta
estos detalles antes de consultar Gemini.

## Matriz de pruebas
Usar `data/sample/casos.csv` como plantilla. Anotar la hora de inicio y fin de cada
prueba con zona horaria (-04:00). `esperado` es `si` o `no`.

`segundos_hasta_evento` mide desde la hora anotada hasta el primer evento registrado;
no es la latencia interna de Suricata.

## Reglas
- Los datos de `data/sample/` son sintéticos: no son resultados del proyecto.
- No subir logs reales, claves ni datos personales.
