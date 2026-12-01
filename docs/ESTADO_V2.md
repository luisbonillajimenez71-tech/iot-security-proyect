# Estado de calidad de la candidata v2.0

Fecha: 1 de diciembre de 2026, República Dominicana (UTC−04:00).

## Actualización para entrega al operador

Validación local del 1 de diciembre de 2026: **96 pruebas aprobadas, 0 omitidas, 0 fallos y 0 errores**. Incluye las 90 pruebas previas y seis pruebas nuevas. Se comprobaron sintaxis de **60 archivos Python** e importaciones, sin errores. Informe: [validacion_operador_v2.json](validacion_operador_v2.json). No se añadieron dependencias ni se hicieron commit, push o merge.

- Recorrido de cuatro etapas: preparar evaluación; monitorear e identificar dispositivos; realizar pruebas de seguridad; consultar y exportar resultados. Se conservan los siete módulos y páginas de compatibilidad. Sesión activa y siguiente paso visibles; acceso adicional al monitor. Botones con etiquetas multilínea y opciones de alcance/puertos dentro de expanders.
- Sesiones de campo desde la IP/prefijo configurables del evaluador: se deriva la subred y se conserva el origen. Sin direcciones institucionales fijas ni autorización automática de destinos. La selección reutiliza el alcance guardado y conserva las confirmaciones de autorización para ejecutar verificaciones reales.
- Inventario con total de direcciones, equipos asociados a alertas, protocolos y servicios posibles; búsqueda por IP y filtro por protocolo. Descargas CSV/JSON del subconjunto visible, con sesión, entorno, modalidad, fecha y procedencia. JSON incluye referencias y hashes de las fuentes. Manifiesto SHA-256 independiente para ambas descargas; consultar no agrega artefactos. El inventario original sigue persistido como evidencia.
- Importar un lote idéntico con la misma procedencia reutiliza las evidencias tras verificar sus hashes y no vuelve a crear el inventario. Se conservan los datos originales y los avisos intencionales de los fixtures.
- Monitor con pestañas **Resumen, Tráfico, Comunicaciones y Alertas IDS**, filtros, refresco y exportaciones. Las sesiones almacenadas leen como máximo los últimos **2 MiB por fuente** y presentan hasta 1000 eventos normalizados, sin cargar cada blob completo. Los lectores locales siguen acotados. Una vista parcial no verifica el hash completo: se avisa expresamente; el paquete de evidencias conserva la verificación íntegra. Los arreglos JSON mayores que la ventana no tienen previsualización garantizada: usar JSONL. Los conteos corresponden a la ventana, no a toda la red.
- Nueva [GUIA_RAPIDA.md](GUIA_RAPIDA.md): inicio Windows/Kali, sesión real, monitor, importación, inventario, autorización y exportación.

**Verificado con AppTest, fixtures y almacenes temporales:** creación de sesión de campo configurable sin destinos autorizados; filtros y tres descargas de inventario; navegación conservando sesión; cuatro pestañas del monitor; demostración offline, matriz y paquete íntegro. Las pruebas de servicio cubren exportaciones sintéticas y etiquetadas reales usando exclusivamente fixtures, hashes, ausencia de duplicados, lectura acotada de un archivo mayor de 2 MiB y rechazo de una evidencia pequeña alterada. La validación bloqueó `.env`, DNS, red externa y subprocesos; solo permitió el loopback interno de AppTest.

**Pendiente de validación presencial:** instalación nueva en Kali, permisos y captura efectiva de sensores, alcance aprobado en la red institucional y revisión visual en navegador/tamaños físicos. No se contactaron redes ni dispositivos reales. AppTest verifica ejecución y controles, no sustituye esa validación. La interfaz continúa indicando que la captura activa no está verificada. Gemini real tampoco se validó en esta entrega.

## Actualización para la demostración · IoT Security Center v2.0 RC

Validación anterior completada el 1 de diciembre de 2026 a las **11:44 a. m. (UTC−04:00)**, antes de las 12:30 p. m. solicitadas. Los resultados de la auditoría inicial de 76 pruebas se conservan abajo como referencia histórica; aquella corrida tuvo **90 pruebas aprobadas**, sin omisiones, fallos ni errores. No se hicieron commit, push ni merge.

### Recorrido de demostración terminado y verificado

- Identidad compartida **IoT Security Center · v2.0 RC**, marca vectorial de escudo/circuito, tema oscuro y contraste secundario mejorado. Espaciado más compacto, respetando la cabecera nativa. La revisión visual en navegador continúa pendiente: se intentó acceder al navegador y el runtime falló con `helper_unknown_error`.
- Dashboard con recorrido guiado, simplificado posteriormente a cuatro etapas en la entrega al operador. Hay acciones de creación/selección en estados sin sesiones. La sesión activa se conserva al cambiar de módulo y aparece con entorno, modalidad e identificador.
- Botón **Crear demostración offline**: crea explícitamente una sesión nueva sintética, guarda un plan de 12 casos, ejecuta el motor local y genera inventario, correlación sintética, matriz, métricas, recomendaciones predefinidas y evidencias. No llama a Gemini, no abre conexiones ni inicia sensores. Las sesiones reales existentes no se modifican.
- Inventario con IP de documentación; eventos con `synthetic: true`, identificador del caso y escenario. Las fechas de eventos son ficticias y fijas desde `2026-11-25T14:00:00+00:00`; la fecha de creación de sesión es la fecha real de ejecución. Solo los tiempos de procesamiento, UUID y metadatos de creación varían entre corridas.
- Gráficas temporales sintéticas habilitadas exclusivamente con etiqueta visible de datos ficticios. La vista real conserva su declaración de procedencia; una gráfica no acredita actividad física.
- Catálogo ampliado a 12 escenarios: MQTT sin cifrar, avisos fabricados de autenticación/comunicación, DNS legítimo y FTP sin cifrar, además de los siete anteriores. Los avisos de anomalías son fabricados, no un nuevo detector físico validado. El catálogo real se mantiene en cuatro verificaciones no destructivas.
- Monitor con IP/protocolo, temporalidad, relaciones entre dispositivos, tabla de registros/paquetes, alertas y última actualización. Permite fuente local o sesión almacenada. Una sesión histórica/sintética no se presenta como captura activa. **Captura activa verificada: no disponible**, porque no se supervisan procesos. Los scripts y lectores del sensor Kali se conservaron.
- Contexto sanitizado de IA distingue registros sintéticos/históricos/resultados de campo, disponibilidad y alertas sin confirmación. La plataforma no confirma vulnerabilidades: el DTO lo expresa y la instrucción prohíbe inferir vulnerabilidad por disponibilidad. La respuesta solicita resumen, evidencia, riesgos, recomendaciones priorizadas y limitaciones. El ejemplo offline está etiquetado como texto predefinido, no como generación de Gemini.
- Evidencias filtrables por entorno y modalidad; exportación de sesión, resultados, métricas con numeradores/denominadores/origen y manifiesto independiente. Referencias orientativas a 4.1, 4.2.4 y 4.2.5; deben alinearse con los títulos definitivos del documento académico.

### Resultados actuales comprobados

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Suite completa, conservando los 76 casos anteriores | **90 aprobadas, 0 omitidas, 0 fallos, 0 errores** | `validacion_demo_v2.json` |
| Sintaxis e importaciones | **59 archivos Python**, sin errores; **33 módulos** importados | Mismo informe |
| Entorno virtual temporal sin paquetes | **61 aprobadas, 29 omitidas** de 90; sin fallos/errores | `validacion_demo_minima_v2.json` |
| Flujo de UI | Creación desde Dashboard, navegación guiada, inventario, pruebas, matriz, evidencias/ZIP y selección conservada entre dos sesiones | `tests/test_demo.py`, AppTest sin servidor de captura |
| Sesión local de demostración ejecutada | **13 dispositivos ficticios, 35 registros, 0 avisos, 12 casos** | `demo_offline_v2.json` |
| Matriz calculada desde los casos | **8 VP, 3 VN, 0 FP, 1 FN**; se conserva el FN de SIM-05 | JSON anterior y `matriz_confusion.json` dentro del ZIP |
| Integridad del paquete de ejemplo | Todos los archivos enumerados por el manifiesto verificados | `demo_sintetica_v2.zip` y digest del JSON de prueba |
| Muestras del Dashboard | **0 avisos**, mismos 17 eventos que las muestras originales | `data/demo/`; prueba de comparación |
| Fixtures originales de parser | Conservados: **2 avisos intencionales** | `data/sample/eve.json`: línea JSON dañada y registro `stats` omitido |

Las fuentes Python actuales tienen SHA-256 `22fe703044266eb79d1270074815a8c70e8575ba9401ade0b7743558c530a0aa` en ambas corridas. Es diferente de la huella histórica de la auditoría inicial. El ZIP de ejemplo tiene SHA-256 `6590876c898afc226e22156c07ce44647c5d5b737bc348322b7f13181b67eefe`. Contiene solo la sesión sintética creada en un almacén temporal; no se guardó una sesión de campo real ni se activó la demo en el almacén del operador sin que pulse el botón.

Las métricas nuevas son de **clasificación sintética**, no de eficacia del IDS: precisión `8/(8+0)`, sensibilidad `8/(8+1)` y exactitud `(8+3)/12`. Los porcentajes y tiempos están en los artefactos calculados. No se han ajustado a mano para mejorar la presentación.

### Iniciar la presentación

Desde el repositorio y con las dependencias ya instaladas:

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

1. En Dashboard, pulsar **Crear demostración offline**. Se selecciona automáticamente la sesión creada y su fuente de datos.
2. Usar **Identificar dispositivos** y **Planificar pruebas** para mostrar inventario y catálogo. Los pasos solo navegan; no lanzan operaciones reales.
3. En Pruebas de seguridad, mostrar resultados, matriz y correlación sintética ya obtenidos. Ejecutar nuevamente el plan es opcional y sigue siendo offline.
4. En Evidencias y métricas, mostrar el ejemplo de recomendaciones offline y los denominadores. No pulsar Gemini si se desea una demostración sin Internet.
5. Preparar el ZIP y descargarlo junto al manifiesto. También está disponible el paquete sintético de ejemplo guardado en `docs/demo_sintetica_v2.zip`.
6. Abrir el monitor en otra pestaña, elegir **Sesión almacenada** y la sesión de demostración. Mostrar temporalidad y filtros con las etiquetas sintéticas visibles.

Para el capítulo IV: 4.1 puede documentar plataforma y contexto ficticio; 4.2.4, resultados y matriz calculados; 4.2.5, recomendaciones offline y limitaciones. El paquete no debe presentarse como captura física, resultado real de ataque ni mitigación aplicada.

Persisten los pendientes de Kali, proceso de sensores, Gemini real y QA visual descritos en las secciones históricas siguientes. No se accedió a redes laborales, no se leyeron secretos y no se publicaron cambios.

**Dictamen:** el árbol de trabajo está verificado para una demostración local offline en Windows con las versiones indicadas. No se declara una entrega multiplataforma certificada: faltan instalación completa en Kali, validación con sensores reales, acceso real a Gemini y revisión visual en navegador. Las pruebas con mocks acreditan lógica de integración, no disponibilidad de servicios externos ni eficacia frente a ataques reales.

Rama revisada: `feature/final-platform-v2`. Referencia local: `d31a010`, igual que `main` al iniciar la auditoría; `git rev-list --count main..HEAD` devolvió **0**. Las funcionalidades v2 residen en cambios locales y archivos nuevos todavía sin commit. Se revisaron estos cambios además del código existente, reglas, scripts, requisitos y documentación. No se hizo commit, push, merge, fetch ni despliegue.

## 1. Funcionalidades terminadas en código

| Área | Implementación disponible | Alcance acreditado |
|---|---|---|
| Dashboard SOC | Tema oscuro, componentes comunes, indicadores adaptables, tablas con firmas, filtros y gráficos interactivos | Arranque, datos y filtros comprobados con AppTest; apariencia final pendiente de revisión visual |
| Navegación | Dashboard, sesiones, inventario, pruebas de seguridad, evidencias, configuración y monitor | Navegación real entre páginas en AppTest, conservando sesión seleccionada |
| Sesiones | UUID, entorno, modalidad, alcance, UTC, estado, historial y SQLite | Persistencia entre instancias del almacén, exclusión de ejecuciones simultáneas y recuperación manual verificadas |
| Inventario | Importación de logs/exportaciones, generación pasiva y procedencia propia del inventario | Fixtures; seleccionar activos no los autoriza automáticamente |
| Pruebas de seguridad | Simulación y campo en la misma sección, con modalidades separadas; planes manuales y Gemini opcional | Simulación ejecutada; campo validado mediante mocks, sin tráfico real |
| Alcance de campo | Individual, múltiple y todos los activos ya autorizados; puertos y catálogo cerrados; máximo diez destinos | Validación de subred privada, dispositivos, plan y huella de autorización comprobada |
| Correlación | CAM-01 a CAM-04, extremos bidireccionales, intervalo, protocolo y puerto; solapamiento de conexiones | Eventos y EVE sintéticos; sin descarga/reimportación de resultados locales |
| Evidencias | Artefactos inmutables, comprobación de hash, JSON/CSV, ZIP por sesión/entorno y manifiestos | Persistencia, aislamiento y alteraciones verificadas con SQLite y archivos temporales |
| Métricas | Disponibilidad, observación IDS, alertas únicas, precisión sintética y tiempos diferenciados | Fórmulas y estados N/D comprobados; no se calcula eficacia real sin verdad de referencia |
| IA | Carga bajo demanda, planes JSON validados, resúmenes agregados sanitizados y recomendaciones guardadas | Clientes falsos: éxito, ausencia de credencial, denegación, modelo, cuota y timeout |
| Configuración | Versiones locales, herramientas encontradas, rutas, plataforma y presencia de configuración IA | No consulta Internet, no lee `.env` ni revela claves; presencia no significa funcionamiento |
| Monitor | Lectores locales acotados, refresco, descargas y metadatos de archivos | Lectores/fragmentos probados con fixtures; proceso y captura reales no comprobados |

Las páginas anteriores permanecen registradas como herramientas de compatibilidad. La navegación principal usa el flujo integrado. El comando de arranque continúa siendo `python -m streamlit run dashboard/app.py`.

## 2. Funcionalidades verificadas y correcciones reproducidas

Se añadieron regresiones en `tests/test_quality_v2.py`. Antes de corregir, la corrida inicial de nueve métodos de prueba reprodujo los siguientes fallos; los casos y subcasos correspondientes pasan en la corrida final:

| Fallo reproducido | Corrección |
|---|---|
| Un plan sintético guardado no podía volver a validarse por sus campos canónicos | Se admiten los campos generados por el propio sistema, manteniendo el rechazo de comandos y campos arbitrarios |
| Asociar el EVE en vivo perdía la identificación sintética del inventario histórico | Se guardan `inventario_procedencia` e `inventario_fuentes` de forma independiente; inventarios antiguos sin esos datos se muestran sin verificar |
| Una lista en lugar del objeto de archivos producía `AttributeError` | Rechazo explícito con `ValueError` antes de procesar o sustituir fuentes |
| Exportar un entorno `None` podía incluir todos los entornos | Nombre de entorno explícito obligatorio; se mantiene aislamiento de los paquetes |
| Un objeto JSON válido con formato multilínea no se leía correctamente | Se acepta objeto completo, además de JSONL y arrays; continúa la tolerancia a líneas dañadas |
| Líneas EVE `[]`, `null` o alerta no objeto detenían el lector vivo | Se omiten los tipos incorrectos y se conserva la alerta válida del fixture |
| Una SQLite dañada producía una excepción no manejada al abrir sesiones | Error recuperable en UI; no se borra ni reinicia automáticamente el almacén |
| Errores operativos de SQLite escapaban de las acciones de UI | Mensaje de almacenamiento accionable y sin traza interna |
| Los planificadores propagaban errores brutos del proveedor y no cerraban el cliente | Transporte JSON común, cierre incluso ante error y mensajes públicos sin contenido del proveedor |

También se comprobaron planes Gemini válidos, fallos simulados 401/403/404/429, timeout y falta de credencial. Estos códigos se simularon: no hubo llamadas reales al proveedor. Las cinco dependencias directas se fijaron a las versiones instaladas verificadas; no se creó un lock transitivo ni se descargaron paquetes.

## 3. Pruebas de la auditoría inicial y resultados reales (referencia de 76 casos)

### Entorno observado

- Windows, Python **3.13.0**.
- Streamlit **1.67.0**, pandas **3.1.1**, Plotly **7.2.0**, google-genai **3.6.1**, python-dotenv **1.2.4**.
- Los metadatos de las dependencias fijadas permiten Python 3.11 o superior; no se ejecutó la matriz completa de versiones de Python.

| Comprobación | Resultado observado | Evidencia |
|---|---|---|
| Suite completa final | **76 aprobadas, 0 omitidas, 0 fallos, 0 errores** | `validacion_v2.json` |
| Sintaxis Python | **55 archivos**, sin errores de AST | Mismo informe |
| Importaciones con dependencias | **31 módulos**, sin errores; páginas ejecutadas mediante AppTest | Mismo informe |
| Entorno virtual nuevo, sin pip ni paquetes externos | **76 cargadas: 51 aprobadas y 25 omitidas**, 0 fallos/errores | `validacion_v2_minima.json` enumera las omisiones |
| Importaciones en ese entorno mínimo | **28 módulos**, sin errores | Mismo informe mínimo |
| CLI con muestras desde el entorno mínimo | Salida 0; 17 eventos; matriz sintética: 4 VP, 1 VN, 0 FP, 0 FN | Ejecución de `main.py`; muestras originales del repositorio |
| `python -m pip check` | `No broken requirements found.` | Metadatos del entorno instalado, sin instalación ni consulta de CVE |
| `bash -n`, individual | **7/7**: instalar, iniciar, setup_sensor, capture, analyze, export y monitor_live | Validación sintáctica con Git Bash; scripts operativos no ejecutados |
| Finales de línea de scripts | Los siete `.sh` tienen LF en índice y árbol de trabajo | `git ls-files --eol -- '*.sh'` |
| Revisión de patrones de credenciales | Sin coincidencias de los patrones de alta confianza inspeccionados | `seguridad_v2.json`; exclusiones detalladas abajo |
| Experimento de siete escenarios | 4 VP, 2 VN, 0 FP, 1 FN | `experimento_sintetico_v2.json` |

Las dos corridas finales probaron las mismas fuentes Python: SHA-256 `5b414fe0b7c2b8a66357d731a3df58adee06910d0af3b531c98fb2c562f82b80`. Es una huella del contenido de los archivos Python enumerados, no un commit ni una firma de autenticidad. Los informes incluyen fecha UTC, versiones, omisiones y duración real del validador.

El arnés `scripts/validar_local.py` bloquea `.env`, DNS, procesos externos y red externa. Permite únicamente loopback interno requerido por asyncio/AppTest en Windows. Los clientes Gemini, llamadas HTTP/TLS/ping de campo y sensores de las pruebas se sustituyeron por mocks o fixtures. No se iniciaron capturas ni verificaciones sobre redes laborales, dispositivos reales o sistemas externos.

Los avisos `missing ScriptRunContext` corresponden al arnés AppTest en modo de prueba. No se observó una excepción de aplicación en la suite final. No se midió cobertura de líneas/ramas ni rendimiento de grandes capturas. La inspección visual/responsive en navegador no se certifica a partir de AppTest.

### Alcance de la revisión de datos sensibles

Se revisaron el índice Git y el árbol de trabajo, incluidos archivos nuevos, con patrones de claves de alta confianza y extensiones de capturas, bases de datos y claves privadas. El informe no contiene valores coincidentes: solo nombres/conteos. No aparecieron `.env`, PCAP, SQLite, PEM o KEY versionados en la comprobación por extensión.

No se leyeron `.env` ni `.env.example`. Tampoco se inspeccionó todo el historial Git ni se hizo una auditoría forense de datos personales. Por tanto, **no se certifica ausencia universal de secretos**; la plantilla excluida requiere revisión privada del operador antes de publicar. Las muestras incluidas están identificadas como sintéticas. Los ZIP de sesiones pueden contener logs originales sensibles: deben revisarse antes de compartirlos. SHA-256 verifica coincidencia de bytes, no autoría si alguien puede sustituir datos y manifiesto.

## 4. Limitaciones conocidas

- **Kali/VMware:** no se ejecutó instalación limpia con apt/pip, Suricata, Zeek ni tcpdump. La compatibilidad de diseño y la sintaxis no sustituyen esa prueba.
- **Instalador (observación estática):** usa `curl` antes del paso que puede instalarlo y exige conectividad a GitHub. La instalación en un Kali mínimo sin esa herramienta no está acreditada. El instalador y menú conservan rótulos v1.2; las guías previas se marcaron como históricas.
- **Reglas:** no se ejecutó `suricata -T` ni reproducción de PCAP para la regla de laboratorio. SIM-02 fabrica un evento, no demuestra que Suricata haya detectado la firma real. La carga de reglas extra sigue dependiendo de `EXTRA_RULES`.
- **Sensores:** la UI informa existencia, tamaño y última escritura del archivo; **funcionamiento no verificado** para Suricata, Zeek y tcpdump. No hay supervisión de procesos. En `monitor_live.sh` la propagación de códigos y señales queda pendiente: imprimir códigos o “iniciados” no acredita salud del proceso.
- **Captura:** el modo puente de VMware no garantiza visibilidad de toda la subred. El lector tcpdump actual reconoce IPv4; Zeek se utiliza por lotes, no como sensor vivo integrado.
- **Correlación:** requiere evidencia adecuada, IP del sensor y relojes sincronizados. Una coincidencia de IP/puerto/tiempo no demuestra causalidad. Datos aún no volcados, paquetes perdidos y visibilidad incompleta pueden exigir recalcular. No se validó sincronización real con IDS.
- **IA real:** acceso, cuota, disponibilidad del modelo configurado y calidad de mitigaciones no se probaron contra Google. Los casos de éxito/error acreditados usan clientes falsos. La presencia de una clave no prueba validez y no se revela su valor.
- **TLS:** se verifica contra IP como identidad; un certificado emitido para DNS puede fallar. Disponibilidad TCP, confianza del certificado y seguridad del dispositivo son conceptos distintos.
- **SIM-05/06/07:** SIM-05 expone un FN bajo el umbral actual; SIM-06 se evalúa como caso mixto agregado; SIM-07 no implementa una comparación experimental completa antes/después de mitigación. La complejidad de IA selecciona escenarios, no transforma el motor.
- **Escala y almacenamiento:** lectura de logs y algunas ventanas de clasificación trabajan en memoria. Límites: 32 MiB por artefacto, 128 MiB por sesión, paquetes de entorno de hasta 20 sesiones/256 MiB. No se hizo benchmark de esos máximos, prueba de carga ni ensayo de apagado físico durante escritura.
- **Aplicación local:** no hay diseño de autenticación multiusuario, cifrado de SQLite ni firma digital de evidencias. Se conserva el enlace del servidor a loopback; no se evaluó exposición remota.
- **UI:** apariencia, contraste, teclado y adaptación móvil necesitan revisión humana en navegador. AppTest valida componentes y recorridos, no certifica accesibilidad visual.

## 5. Funcionalidades y verificaciones pendientes

| Prioridad | Pendiente antes de aprobar la entrega completa |
|---|---|
| Importante | Instalar desde un checkout nuevo en Kali autorizado; registrar versiones, permisos, paquetes y resultados. Resolver/comprobar bootstrap del instalador en una imagen mínima |
| Importante | Validar regla y PCAP de laboratorio offline con Suricata/Zeek reales, conservando hashes y versiones |
| Importante | Verificar supervisión, salida, señales, bloqueo y fallos tempranos del monitor; mantener etiquetas de salud sin inferencias |
| Importante | Ejecutar QA visual en navegador Windows/Kali y revisar accesibilidad/responsive |
| Importante | Probar Gemini real solo con un resumen sanitizado aprobado en un entorno con conexión autorizada; documentar modelo, errores y limitaciones |
| Importante | Revisar privadamente plantilla excluida, datos a entregar y todos los archivos nuevos antes de preparar el commit; crear el artefacto de entrega con esos archivos |
| Importante | Definir una matriz de Python/plataformas y lock transitivo o procedimiento reproducible de dependencias; probar una instalación completa nueva con paquetes |
| Opcional | Historial comparativo antes/después real de SIM-07, IPv6, Zeek vivo, migraciones/backup formal, firma digital y medición de cobertura/rendimiento |

Ningún pendiente se declara aprobado por tener pruebas con mocks. No se propone publicar ni crear tags automáticamente.

## 6. Instrucciones de instalación

### Windows: aplicación local sin sensores

Requiere Python 3.11 o superior; la versión ejecutada en esta auditoría fue 3.13.0. Desde un checkout nuevo:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B scripts/validar_local.py
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

La instalación de paquetes requiere un entorno con descargas autorizadas; **no se ejecutó esa descarga durante esta auditoría**. El arranque por defecto usa muestras y no exige clave API, Suricata ni Zeek. No es necesario activar el entorno virtual desde PowerShell. No se debe copiar `.venv` entre Windows y Linux.

Para aislar datos de una demostración, antes del arranque puede establecerse una carpeta nueva:

```powershell
$env:LAB_DIR = Join-Path $env:TEMP "iot-v2-demo"
```

Sin paquetes externos, puede comprobarse el núcleo mediante `python main.py` y el validador: las pruebas de UI/SDK se omiten expresamente. Eso no habilita Streamlit sin instalar sus dependencias.

### Kali: procedimiento propuesto, todavía no ejecutado aquí

Usar un checkout independiente en una VM y red de laboratorio autorizados:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -B scripts/validar_local.py
.venv/bin/python -m streamlit run dashboard/app.py
```

Para preparar el sensor existe `bash instalar.sh`, como usuario normal, sin sudo en la invocación. El script usa sudo internamente, instala dependencias y accede a Internet; no ejecutarlo en el entorno laboral para esta revisión. Revisar primero la limitación del bootstrap de `curl`. Captura/análisis con `iniciar.sh` y monitor con `scripts/monitor_live.sh` requieren autorización independiente y permisos adecuados. Ninguna de esas operaciones se acredita como ejecutada en esta auditoría.

La IA es opcional. Configurar la credencial privadamente solo si se requiere probar el proveedor. Nunca imprimirla, incorporarla al repositorio o incluirla en evidencias. Configuración no inspecciona `.env`; su carga se difiere a una solicitud explícita de IA.

## 7. Recorrido manual alternativo de la auditoría inicial

1. Iniciar Streamlit en Windows con un `LAB_DIR` de demostración. Abrir Dashboard y mostrar que los datos por defecto se etiquetan como sintéticos. La vista temporal real no debe fabricar actividad con esas muestras.
2. Abrir Configuración: enseñar plataforma, versiones y disponibilidad declarada sin claves. No afirmar que un sensor está encendido.
3. Crear una sesión **sintética** para “Laboratorio”. En Pruebas de seguridad guardar un plan manual con SIM-01 y SIM-02; ejecutarlo. Este recorrido no llama a Gemini ni genera tráfico real.
4. Seleccionar la sesión como origen del Dashboard. Revisar resultados, filtros y firmas. Mostrar Evidencias y métricas, consultar artefactos y descargar JSON/CSV/ZIP. Abrir el manifiesto para explicar integridad frente a autenticidad.
5. Para mostrar un FN pedagógico, incluir SIM-05. No cambiar el umbral ni reclasificarlo para mejorar la cifra. Para presentar los siete escenarios usar el experimento JSON adjunto.
6. Mostrar el monitor en otra pestaña. Si no hay archivos, conservar el estado vacío/no verificado; no inventar paquetes ni encender capturas en la red laboral.
7. Si se desea explicar el flujo de campo sin red, crear otra sesión de campo, cargar muestras y revisar inventario/selección/alcance; **no pulsar ejecución real**. La comprobación ejecutable de campo y correlación en esta auditoría está en los tests con mocks, no en dispositivos físicos.
8. Mostrar el resumen sanitizado antes de cualquier solicitud de IA. En la demostración offline no pulsar Gemini: explicar los casos simulados verificados y reservar acceso real para el laboratorio autorizado.

Para repetir las pruebas sin cambiar los informes conservados:

```text
python -B scripts/validar_local.py
```

Para registrar una nueva corrida puede usarse `--salida` con otro nombre dentro del repositorio. Revisar el contenido antes de compartirlo. Los tests crean sus propios almacenes temporales; sus sesiones mock no representan sesiones reales persistentes del operador.

## 8. Evidencias útiles para el capítulo IV

| Archivo | Uso válido |
|---|---|
| `validacion_v2.json` | Fecha, plataforma, versiones, 76 pruebas aprobadas, sintaxis/importaciones y huella Python de esta corrida |
| `validacion_v2_minima.json` | Núcleo en entorno nuevo sin paquetes; 51 aprobadas/25 omitidas; no es una instalación completa de UI |
| `seguridad_v2.json` | Alcance y resultado de revisión por patrones; no certificación universal de privacidad |
| `experimento_sintetico_v2.json` | Resultados reales de ejecutar el motor sobre siete escenarios fabricados, con tiempos de procesamiento medidos |
| `tests/test_evaluation.py` | Protocolo reproducible de sesiones, autorización, integridad, concurrencia y correlación CAM-01..04 mediante EVE mock |
| `tests/test_quality_v2.py` | Regresiones de los fallos reproducidos y casos de proveedor/navegación simulados |
| ZIP generado por sesión | Artefactos, metadatos, CSV, historial y manifiesto; solo podrá llamarse evidencia real si su procedencia y adquisición se acreditan |

El experimento de siete casos produjo:

| Escenario | Resultado |
|---|---|
| SIM-01 | VN |
| SIM-02 | VP |
| SIM-03 | VP |
| SIM-04 | VP |
| SIM-05 | FN |
| SIM-06 | VP |
| SIM-07 | VN |

Totales: **4 VP, 2 VN, 0 FP, 1 FN**. Sensibilidad sintética: **80 %**; precisión sintética: **100 %**; exactitud sintética: **85,71 %**. La muestra es pequeña, fija por catálogo y fabricada; estas cifras no describen eficacia de Suricata/Zeek en una red real. El archivo conserva el tiempo de procesamiento observado; se midió durante validaciones locales concurrentes y no debe presentarse como benchmark ni latencia del IDS.

En campo, la disponibilidad usa resultados con respuesta/no respuesta y excluye errores de ejecución. Observación IDS y alertas son conteos separados; sin fuente se informa N/D. No hay en esta auditoría una matriz real de ataques, tasa general de detección, evidencias de pacientes/organizaciones ni resultados de mitigación aplicada. Esas conclusiones no deben añadirse al capítulo IV a partir de los fixtures.
