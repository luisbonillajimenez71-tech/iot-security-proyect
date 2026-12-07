# Estado de calidad de la candidata v2.0

Última actualización: 4 de diciembre de 2026, República Dominicana (UTC−04:00).

## Auditoría definitiva para la defensa virtual del 7 de diciembre de 2026

**La candidata está lista para la defensa con datos sintéticos en Windows** con las dependencias ya instaladas. El recorrido local, incluido el respaldo sin Gemini, se ensayó en navegador. La captura física en Kali y una consulta autenticada al proveedor quedan pendientes. El inicio y el orden del ensayo están en [GUIA_DEMOSTRACION.md](GUIA_DEMOSTRACION.md).

| Comprobación | Resultado observado |
| --- | --- |
| Pruebas unitarias, integración y AppTest | **160 aprobadas**, 0 fallos, 0 errores y 0 omitidas. Sintaxis de 83 archivos Python e importaciones sin errores. Python 3.13.0, Streamlit 1.67.0 y Plotly 7.2.0 en Windows. [Informe exacto](validacion_defensa_final.json) |
| Navegador local | Siete módulos visibles en claro y oscuro, a **1366 × 768** y **1920 × 1080**. Las 28 combinaciones pasaron la inspección del tema, el encabezado, la etiqueta fija y la ausencia de excepciones o desplazamiento horizontal de la página. Se inspeccionaron capturas de las superficies principales, tablas, dona, serie temporal, matriz y mapa lógico. |
| Pantalla compartida | Con Modo presentación se comprobaron títulos de aproximadamente 41–42 px, ejes y etiquetas de mapa de 14 px y la marca **Simulación** fija al desplazarse. A 1366 × 768 los gráficos inferiores y las tablas largas requieren desplazamiento. La recepción y compresión de una videollamada real quedan pendientes. |
| Tema, filtros y sesión | Se conservó el tema tras recargar. Una búsqueda de demostración devolvió los mismos **5 de 35 eventos** tras navegar y alternar el tema. Las regresiones cubren filtros de Dashboard, Monitor e Inventario, aislamiento entre fuentes y lectura del almacén sin cambios. |
| Monitor y reproducción | Reproducción de **35 registros sintéticos**, pausa, reinicio y selección de 4×, con tablas y gráficos actualizados. Se observaron 13 nodos en el mapa lógico. El Monitor normal y su estado de controlador son independientes de la reproducción. |
| Gemini | Plan sintético, análisis individual, análisis de sesión, reconsulta e historial con respuestas simuladas y DTO ficticio. El navegador mostró el error de credencial y el respaldo local predefinido. El ensayo no dispuso de una credencial de proceso y el arnés bloqueó `.env`, DNS externo y conexiones externas. |
| Exportación e integridad | La interfaz preparó el ZIP, mostró las descargas y confirmó SHA-256 de un artefacto. El almacén de ensayo conservó **1 sesión, 1 ejecución y 10 artefactos** tras recargas, navegación y reproducción. Las 12 huellas del ZIP nuevo fueron válidas y la exportación conservó el hash del almacén. |
| Compatibilidad | `pip check` aprobó en Windows. `bash -n` aprobó los cinco scripts Bash. Las pruebas del controlador y de las verificaciones de campo usaron mocks y fixtures. La comprobación con procesos, permisos y sensores reales sigue siendo una prueba de Kali. |

Los filtros del Dashboard y Monitor se perdían al volver a la página. Ahora se conservan por fuente en la misma pestaña y se aíslan de los filtros de la demostración. Se ajustaron la selección y aplicación de velocidad antes del arranque del reloj, la pestaña que se abre desde la navegación lateral de Evidencias y la legibilidad de gráficos en modo presentación. La preferencia de tema es por navegador y dirección. Los filtros, paso y reloj pertenecen a la sesión de la pestaña.

### Resultados experimentales y versión de campo

| Referencia sintética | Resultado reproducido |
| --- | --- |
| [Experimento de 7 casos](experimento_sintetico_v2.json) | **4 VP, 2 VN, 0 FP y 1 FN**. Precisión 4/4 (100 %), sensibilidad 4/5 (80 %), exactitud 6/7 (85,71 %). Coincidieron también los conteos por caso y sus categorías. |
| [Demostración de 12 casos](demo_offline_v2.json) | **8 VP, 3 VN, 0 FP y 1 FN**. Precisión 8/8 (100 %), sensibilidad 8/9 (88,89 %), exactitud 11/12 (91,67 %). Se reprodujeron 35 registros y 13 direcciones observadas. |

La comparación abarcó las cifras deterministas. Las duraciones medidas dependen de la ejecución y del equipo. El ZIP sintético anterior conservó el SHA‑256 de la referencia y sus 12 huellas internas. Las sesiones de prueba se crearon en almacenes temporales y los archivos históricos permanecieron intactos.

- **Investigación de campo.** El historial Git registra la integración de campo v1.3 (`c61f446`, 30 de noviembre de 2026) y el cierre v2.0 RC anterior (`a8bad70`, 1 de diciembre de 2026). La revisión exacta desplegada durante la toma de campo debe confirmarse con la bitácora o el manifiesto original. Las evidencias institucionales y sus resultados quedan a cargo de esa documentación.
- **Defensa académica.** Corresponde al árbol de trabajo de `feature/soc-visual-polish`, posterior a `a8bad70`. Añade interfaz y flujo de demostración sobre las fuentes sintéticas incluidas. En el capítulo IV, mantén la procedencia y los denominadores de cada conjunto. Para 4.1 y 4.2.4 identifica la versión y el entorno de la evidencia. Para 4.2.5 distingue las recomendaciones de las mitigaciones efectivamente aplicadas.

Para aceptar la captura web en Kali quedan pendientes el arranque del servicio, los permisos del usuario, las transiciones reales de inicio y detención, el tiempo máximo y la integridad de la exportación del sensor. La validación interactiva del lunes puede realizarse íntegramente sin sensor ni proveedor externo.

Los apartados siguientes son el historial de auditorías anteriores. Sus pendientes describen el estado de cada comprobación en su fecha.

## Componentes visuales reutilizables

Consolidada la presentación en el módulo existente `dashboard/ui.py`: KPI, chips, encabezados, estados vacíos y los nuevos `panel`, `aviso` y `panel_acciones`. Sin biblioteca paralela, cambios de arquitectura o dependencias. Dashboard delega sus accesos rápidos al panel genérico y contiene su dona en un panel; Monitor reutiliza panel de métricas, aviso y navegación; Inventario utiliza panel de KPI, aviso y navegación; Evidencias contiene sus métricas y reutiliza el aviso interpretativo. Los manejadores de autorización, captura, exportación y datos mantienen su comportamiento.

**Validación:** **142 aprobadas**, 0 omitidas/fallos/errores, sintaxis de 72 archivos Python e importaciones sin errores; `git diff --check` pasó. Tres casos nuevos cubren escape/roles de avisos, contenedor nativo que propaga errores y acciones con iconos repetidos sin claves duplicadas. Se amplió navegación desde Inventario conservando el documento de sesión sin cambios. Informe: [validacion_componentes_ui_v2.json](validacion_componentes_ui_v2.json). API, usos y ejemplo breve en [COMPONENTES_UI.md](COMPONENTES_UI.md).

La inspección visual real en navegador y resoluciones sigue pendiente; AppTest valida elementos y flujos. No se ejecutaron capturas, llamadas externas, commit, push ni merge.

## Monitor en vivo · panel operativo visual

Estado del controlador siempre visible, separado de la preparación de captura, con IP, interfaz, procesos, duración autorizada, progreso, tiempos y contadores informados. La configuración se presenta expandible y se contrae inicialmente durante una captura; se conservan las autorizaciones y los controles existentes de inicio/parada. Detener aparece deshabilitado cuando no hay captura controlada en curso.

Se diferencian visualmente inicio, activo, detención, error, plazo cumplido y falta de respuesta del controlador. Permisos insuficientes se muestra ante una causa `PermissionError` o una denegación explícita del UID, no por una descripción genérica. El timeout de captura requiere fin y plazo confirmados y no se infiere de un código 124 aislado. La ausencia de controlador queda visible sin simular sensores activos.

Barra de vista con refresco automático/manual y **Limpiar filtros**, que solo restablece IP/protocolo. Selector Tabla/Consola con hasta 20 registros recientes de solo lectura; exports y cuatro pestañas conservados. Chips de hora de consulta UTC, ventana y modo de refresco. Estados vacíos específicos también en Tráfico, Comunicaciones e IDS. No se cambió el controlador, sus permisos, las sesiones ni los archivos históricos.

**Verificado:** **139 pruebas aprobadas**, 0 omitidas/fallos/errores; sintaxis de 72 archivos Python e importaciones correctas. Incluye tres casos nuevos de causas de error, plazo/tiempos sin valores inventados y consola/limpieza/refresco sin alterar sesión, además de ampliar la prueba de captura para comprobar que limpiar no envía `start` ni `stop`. Pasaron todos los casos anteriores. `git diff --check` sin errores. Informe: [validacion_monitor_operativo_v2.json](validacion_monitor_operativo_v2.json).

Sigue pendiente comprobar la apariencia a distintas resoluciones en un navegador real y los estados físicos del sensor en Kali; estas pruebas usan AppTest y mocks. Sin capturas reales, nuevas dependencias, commit, push ni merge.

## Dashboard SOC · composición final

Rediseñado exclusivamente el Dashboard y las utilidades visuales necesarias. Encabezado con subtítulo operativo y panorama de disponibilidad de evidencia; total de fuente, selección, procedencia y último registro visibles. El estado general **no es una certificación de salud de la red ni del sensor**.

Cuatro KPIs siguen ahora los filtros: eventos seleccionados, prioridad alta, direcciones únicas y protocolos. Se conserva el total original como denominador visible. Dona de severidad junto a **Actividad reciente**; temporalidad junto a dona de protocolos. Los rankings de direcciones/comunicaciones y categorías continúan disponibles en expanders. Los eventos completos y análisis IA mantienen sus pestañas. **Acciones rápidas** permanece en el área principal; el recorrido guiado y la demo siguen accesibles en el sidebar. No se cambió el motor, persistencia, captura ni formatos de exportación.

**Verificado:** **136 pruebas aprobadas**, 0 omitidas/fallos/errores; sintaxis de 72 archivos Python e importaciones sin errores. Dos regresiones nuevas verifican fuente vacía frente a filtros sin coincidencias, jerarquía de actividad y KPIs filtrados sin datos de relleno. Pasaron también todos los casos anteriores de sesión, navegación, demo, captura simulada, métricas e integridad. `git diff --check` sin errores. Informe: [validacion_dashboard_soc_v2.json](validacion_dashboard_soc_v2.json).

Componentes documentados en [COMPONENTES_UI.md](COMPONENTES_UI.md). Sigue pendiente la inspección visual manual en navegador y distintas resoluciones; AppTest no demuestra el resultado en píxeles. No se hicieron capturas reales, cambios de arquitectura, commit, push ni merge.

## Renovación de interfaz de producto · v2.0 RC

Aplicados cambios de presentación sobre las páginas existentes, sin modificar el controlador, servicios de evaluación, persistencia ni esquemas de evidencias. Se conserva el trabajo anterior sin commit, push o merge.

- Tema compartido azul marino/grafito con acentos moderados, superficies elevadas, sombras discretas, encabezado de marca, tarjetas con iconos, valores completos, badges semánticos y separación de secciones. Paleta común de éxito/advertencia/error/información y severidades. Controles nativos alineados mediante `.streamlit/config.toml`.
- Dashboard con resumen operativo derivado de la selección, procedencia y fecha del último registro, cuatro accesos rápidos, donas y gráficos existentes integrados con la nueva paleta. Los atajos solo navegan, no ejecutan pruebas ni capturas.
- Monitor con panel de estado del controlador, chips de procesos y trazabilidad expandible; interfaz/IP en columnas. Se conserva la autorización y los botones de inicio/parada. Vista de consola de solo lectura de hasta 20 filas de los mismos metadatos observados, sin comandos ni nuevos accesos privilegiados.
- Inventario con encabezado de resultados; pruebas separadas visualmente en preparación, plan, ejecución y resultados; evidencias organizadas en biblioteca, entrega y métricas; configuración con encabezados de capacidades, dependencias y almacenamiento.
- Estilos de hover limitados a punteros adecuados, foco visible, estados deshabilitados nativos, respeto a `prefers-reduced-motion`, fallback para `color-mix` y adaptación a pantallas estrechas. Ningún color sustituye el texto del estado.

**Verificación ejecutada:** suite completa con **134 aprobadas, 0 omitidas, 0 fallos y 0 errores**; sintaxis de **72 archivos Python** e importaciones sin errores. Se mantienen las 130 anteriores y cuatro nuevas de componentes: escape de badges/tonos, estado desconocido sin atribuir actividad, presentación de estados y accesos rápidos que conservan la sesión sin alterar sus datos. `git diff --check` pasó. Informe: [validacion_ui_producto_v2.json](validacion_ui_producto_v2.json).

Documentación breve de utilidades y lugares de uso: [COMPONENTES_UI.md](COMPONENTES_UI.md). Archivos de implementación: `dashboard/ui.py`, `dashboard/styles.css`, `dashboard/navigation.py`, `dashboard/overview.py`, `dashboard/capture.py`, `dashboard/workspace.py`, `dashboard/pages/4_Monitor_en_vivo.py`, `.streamlit/config.toml`; regresiones nuevas en `tests/test_ui_components.py`.

**Límite de esta comprobación:** se intentó acceder al navegador, pero el runtime falló con `helper_unknown_error`. No se verificaron visualmente píxeles, tamaños ni resoluciones reales y no se generaron capturas. AppTest sí comprobó ejecución, elementos y navegación. Se mantiene pendiente una revisión manual de las siete páginas en navegador, especialmente tablas/gráficos en pantallas estrechas y los estados reales del sensor en Kali ya documentados. No se ejecutaron capturas ni llamadas a Gemini.

## Auditoría final de la candidata académica

**Dictamen:** apta para una demostración académica **offline en el entorno Windows ya instalado**, con datos sintéticos explícitos. No se certifica todavía la instalación completa en un equipo nuevo, la presentación en todas las resoluciones ni la operación real del nuevo servicio de captura en Kali. La aceptación final de ese servicio está condicionada a las comprobaciones presenciales enumeradas abajo. Los apartados anteriores se conservan después de este resumen como historial de validaciones.

### Pruebas realmente ejecutadas

| Comprobación | Resultado observado | Evidencia |
|---|---|---|
| Suite completa de unitarias/integración/AppTest | **130 aprobadas, 0 omitidas, 0 fallos, 0 errores** | [auditoria_final_v2.json](auditoria_final_v2.json) |
| Sintaxis/importaciones | **71 archivos Python**, sin errores; módulos comprobados enumerados en el informe | Mismo informe |
| Entorno virtual temporal nuevo, sin dependencias opcionales | **90 aprobadas, 40 omitidas, 0 fallos/errores**, de 130 casos descubiertos | [auditoria_final_entorno_nuevo.json](auditoria_final_entorno_nuevo.json) |
| Instalación completa en ese entorno usando `pip install --no-index` | **No completada**, código 1: sin repositorio local de paquetes; no se habilitaron descargas | [instalacion_auditoria_final.json](instalacion_auditoria_final.json) |
| Dependencias del entorno instalado | `pip check`: **No broken requirements found** | Salida real de consola de esta auditoría |
| ZIP sintético existente, sin modificarlo | **13 entradas; 12 hashes de manifiesto correctos** | [artefactos_auditoria_final.json](artefactos_auditoria_final.json) |
| Script Bash | `bash -n scripts/monitor_live.sh`: código 0; no se ejecutó captura | Salida real de consola |
| Formato de cambios | `git diff --check`: sin errores; avisos de conversión CRLF/LF no son fallos | Salida real de consola |
| Revisión visual en navegador/resoluciones | **No completada:** el runtime de control local falló con `helper_unknown_error` | No se generaron capturas ni se afirma validación visual |

La suite completa se ejecutó con Python 3.13.0, Streamlit 1.67.0, pandas 3.1.1, Plotly 7.2.0, google-genai 3.6.1 y python-dotenv 1.2.4. Bloqueó `.env`, DNS, red externa y subprocesos durante las pruebas, permitiendo solo el loopback interno de AppTest. La comprobación de instalación utilizó procesos Python/pip locales, con índices deshabilitados. No se hicieron pruebas contra la red institucional, consultas reales a Gemini ni capturas físicas.

### Cobertura y compatibilidad comprobadas

- Las siete páginas principales se ejecutaron mediante AppTest, además de las páginas anteriores de compatibilidad. Se comprobó navegación y conservación de sesión; una sesión del esquema anterior, sin campos de captura, permanece idéntica después del recorrido y se puede exportar. No se migraron ni reescribieron sesiones o evidencias reales.
- Componentes visuales compartidos, donas Plotly, rankings, filtros, cantidades/denominadores y estados vacíos cubiertos por las pruebas existentes. El CSS conserva puntos de adaptación para pantallas estrechas. Esto no sustituye una inspección visual en un navegador.
- Inventario generado/importado, filtros, exportaciones CSV/JSON con contexto, importación idéntica sin duplicados y separación entre activos observados/autorizados. El correlador exige IP, puerto, protocolo e intervalo válidos. La copia del EVE controlado conserva el original y valida SHA-256; ZIP/manifestaciones rechazan evidencias alteradas.
- Métricas sintéticas calculadas desde la ejecución: la demo conserva **8 VP, 3 VN, 0 FP y 1 FN**, sin presentar esa matriz como eficacia del IDS real. Disponibilidad usa respuestas válidas y excluye errores. N/D y denominadores nulos no se convierten en cero.
- Inicio/parada del monitor verificados con procesos, reloj, interfaces y transporte simulados: autorización, UID, parámetros cerrados, plazos, carreras, inicios parciales, señales escalonadas, presupuesto de registros y recuperación de respuesta perdida. Tras detener los procesos simulados no quedan procesos marcados vivos. **La ausencia de huérfanos reales en Linux aún no se comprobó.**
- Gemini verificado con SDK instalado y proveedor simulado, incluyendo respuestas válidas, falta de clave simulada, denegación, cuota, modelo y timeout. El entorno sin SDK conserva el núcleo y las funciones offline. El DTO cerrado elimina registros, IP, entorno, firmas y texto libre; no se probaron credenciales reales ni disponibilidad del proveedor.

### Errores reproducibles corregidos

1. **Crítico, corregido:** un fallo al escribir el manifiesto podía dejar una captura etiquetada como finalizada correctamente. Ahora queda en error, conserva los registros y libera el bloqueo únicamente después de terminar los procesos; informa el fallo de sellado.
2. **Importante, corregido:** el mensaje de inicio podía salir de la cola de un log voluminoso y perderse la confirmación. Se conserva la confirmación de esos procesos; su vida se consulta separadamente. Si uno muere antes del siguiente tick, la consulta ya no declara estado activo.
3. **Importante, corregido:** errores repetidos del supervisor podían reiniciar continuamente la fase de parada. Se conserva el plazo de escalado. Las lecturas inaccesibles no impiden consultar PIDs ni solicitar detención; sus contadores quedan N/D.
4. **Importante, corregido:** al volver al monitor, el selector de captura podía conservar una sesión anterior distinta de la sesión central. Sigue ahora la sesión activa. Regresión con dos sesiones de campo.
5. **Importante, corregido:** una sesión de campo con fuentes IDS sintéticas podía describir esos logs como históricos/reales en el contexto IA. Conserva la modalidad de resultados de campo, pero identifica expresamente los registros y alertas sintéticos.

Se añadieron **7 casos de regresión** en `tests/test_final_audit.py`; se mantienen los 123 casos previos. No se introdujeron cambios arquitectónicos ni dependencias nuevas.

### Archivos versionados y secretos

Se revisaron patrones de claves, claves privadas, credenciales en URL y referencias a la red institucional en textos del índice Git y del árbol de trabajo/no ignorados, incluyendo código, documentación, estilos y CSV. Resultado detallado: [auditoria_versionados_final.json](auditoria_versionados_final.json). No se imprimen valores encontrados.

No se detectaron esos patrones en los contenidos revisados. **`.env.example` está versionado y fue excluido sin leerlo**, por la instrucción de no abrir archivos `.env`; el informe lo marca por nombre para que el responsable confirme manualmente que solo contiene marcadores. No se inspeccionaron archivos `.env`, credenciales declaradas, historial completo de commits ni contenidos binarios con ese escáner. El ZIP sintético conocido se verificó aparte por integridad. Esta comprobación heurística no garantiza ausencia universal de datos sensibles ni sustituye la revisión institucional antes de distribuir la rama.

### Verificaciones manuales pendientes

**Importantes antes de presentar captura real como funcional:**

1. En un equipo Kali nuevo, instalar dependencias y preparar el servicio siguiendo [SENSOR_WEB.md](SENSOR_WEB.md); validar versiones, rutas fijas de binarios, reglas/configuración Suricata y soporte de `--include`.
2. Comprobar propietario/modos del código, política, socket y directorios; UID permitido/rechazado, capacidades del usuario de servicio y Streamlit sin root ni sudo general.
3. En laboratorio aislado expresamente autorizado, comprobar interfaces/IP reales, filtro CIDR y ausencia de promiscuidad; los archivos antiguos no deben acreditar sensores activos.
4. Verificar arranque, parada manual, plazo, fallo de un sensor, cierre de la web y reinicio/caída del servicio. Confirmar ausencia de procesos/grupos huérfanos y conservación de registros/manifiesto. No reutilizar una sesión sintética para ello.
5. Comprobar contadores reales y sus límites, actualización de tráfico/IDS, generación de inventario, correlación con una verificación permitida y exportación íntegra, sin enviar registros institucionales a terceros.
6. Revisar las siete páginas en navegador a 1366×768, 1920×1080 y una resolución estrecha, comprobando textos, controles, filtros, gráficos y descarga. Esos tamaños son una lista de aceptación propuesta, no pruebas ejecutadas.
7. Confirmar manualmente los marcadores de `.env.example` y la autorización de toda evidencia que se pretenda distribuir. No incluir datos de campo por comodidad en el repositorio.

**Opcionales para la demo offline:** disponibilidad real de Gemini con credencial autorizada; repositorio de wheels/lock transitivo para instalaciones reproducibles sin Internet. La guía breve de operación está en [GUIA_RAPIDA.md](GUIA_RAPIDA.md). Las capturas de gran tamaño, cuotas físicas y recuperación de directorios después de reiniciar el servicio conservan los límites descritos en la guía del sensor.

## Integración de control web del sensor · 2 de diciembre de 2026

Implementado el control desde **Monitor en vivo**, condicionado a la preparación explícita de un servicio Linux separado. Guía de administración y operación: [SENSOR_WEB.md](SENSOR_WEB.md). No se instaló ni ejecutó ese servicio en este entorno Windows.

- Nuevo paquete `sensor`: política de UID/interfaz/IP/CIDR y límites; controlador de procesos; servicio Unix con autenticación local `SO_PEERCRED`; cliente sin privilegios; unidad systemd. No hay comandos, rutas ni BPF libres recibidos de la interfaz. Streamlit no ejecuta sudo ni se inicia como root; las capacidades se reservan al servicio con usuario dedicado y código instalado por root.
- Interfaz de captura con sesión de campo, interfaces/IP locales autorizadas, alcance y duración, confirmación que cambia al editar los parámetros, inicio, parada y estado real por proceso. Se ofrecen los estados iniciando/activo/deteniendo/detenido/finalizado/error. Activo requiere los dos procesos vivos y mensajes de inicio; no se deduce de un archivo. El estado se consulta también en la barra lateral de los demás módulos.
- Captura IPv4 pasiva y no promiscua. El servicio rechaza interfaces ya marcadas PROMISC y no ofrece activación de promiscuidad. Un único bloqueo y supervisor impiden capturas concurrentes; el script anterior se rechaza si existe la política del servicio. La finalización usa reloj monotónico y señales escalonadas; se distingue el plazo propio de una salida prematura con código 124. El presupuesto de registros y los límites systemd protegen recursos; la retención/cuota física requiere administración.
- Contadores de tcpdump, descartes de kernel y `decoder.pkts` de Suricata, con orígenes distintos y N/D cuando no se informan. Última escritura de registros y tiempos transcurrido/restante. La serie por segundo cuenta únicamente líneas de paquetes tcpdump interpretadas en la ventana filtrada; no convierte flujos EVE en paquetes ni rellena segundos ausentes.
- Directorio nuevo por UUID con registros, autorización/estado y manifiesto SHA-256 final. No se sobrescriben `LAB_DIR/live` ni evidencias históricas. La asociación transaccional evita cambiar la fuente mientras se reclama una ejecución; una respuesta de inicio perdida persiste como pendiente y se resuelve sin reenviar automáticamente la orden. Las verificaciones pueden utilizar instantáneas de EVE del directorio de captura correspondiente.
- Guardado opcional de EVE finalizado al almacén, comprobando el hash contra el manifiesto y la sesión autorizada. Se conserva el original; los límites existentes de 32 MiB por artefacto siguen vigentes. CSV/JSON/ZIP y demostración offline conservan sus formatos. No se envían registros reales a Gemini ni a servicios externos desde esta integración.
- README y guía rápida enlazan la preparación segura; el script Bash anterior mantiene su alternativa de terminal sin modo promiscuo por defecto y reconoce salidas esperadas de timeout.

**Verificación ejecutada:** `scripts/validar_local.py --salida docs/validacion_captura_web_v2.json`: **123 aprobadas, 0 omitidas, 0 fallos, 0 errores**, sintaxis de **69 archivos Python** e importaciones sin errores. Son las 102 pruebas anteriores y 21 nuevas para controlador, política, API, cliente, sesión e interfaz. Procesos, reloj, interfaces y transporte IPC se simularon; no hubo capturas, conexiones a redes reales, lecturas de `.env` ni consultas al proveedor IA. AppTest comprobó autorización, inicio/parada, filtros persistentes y estado al navegar. Informe: [validacion_captura_web_v2.json](validacion_captura_web_v2.json). La sintaxis de `monitor_live.sh` se comprobó con `bash -n` sin ejecutar el script; `git diff --check` no informó errores de formato.

**Aceptación pendiente en Kali:** permisos reales del socket, arranque de systemd, capacidades/libpcap, rutas de binarios, compatibilidad de configuración/`--include` y salida de estadísticas de la versión instalada, inicio y parada efectiva de sensores, ausencia de promiscuidad y cobertura autorizada. El IPC Unix real no se probó en Windows; la integración del transporte es simulada. AppTest no sustituye revisión visual en navegador ni la aceptación del sensor físico. Tras reiniciar el servicio no se reanudan capturas automáticamente: se conservan sus directorios para recuperación administrativa. El presupuesto de bytes es periódico y puede sobrepasarse entre revisiones; una cuota del filesystem limita el uso físico. No se añadieron dependencias ni se realizaron commit, push o merge.

## Acabado visual SOC · 2 de diciembre de 2026

Implementado en la rama independiente `feature/soc-visual-polish`, conservando el trabajo existente. Sin commits, push ni merge. No se modificaron servicios de evaluación, almacenamiento, sensores, reglas IDS ni formatos de exportación. No se añadieron dependencias.

- Sistema visual compartido en los siete módulos: superficies azul marino, contraste secundario, iconos SVG locales, tarjetas con valores completos, tipografía y espaciado compactos, foco visible y distribución adaptable. Las severidades mantienen sus colores comunes.
- Dashboard con donas 2D de protocolos y severidad, cantidades y porcentajes al pasar el cursor. Clasificaciones, direcciones, comunicaciones y hasta 20 hallazgos recientes respetan los filtros. La temporalidad utiliza fechas disponibles y mantiene la etiqueta explícita de datos sintéticos. Las tarjetas generales indican que su denominador es la fuente anterior a los filtros.
- Recorrido de cuatro etapas agrupado en un expander, con la próxima acción destacada según la sesión. La sesión activa sigue visible. La demostración requiere su botón explícito y se presenta en una sección propia; no se genera al navegar. Se corrigió el cambio de fuente de la demo para realizarse antes de instanciar su control Streamlit.
- Monitor con las cuatro pestañas existentes, tarjetas compartidas, dona de protocolos y severidad IDS, rankings compactos, filtros y descargas conservados. Evidencia de sensores agrupada, sin acreditar procesos activos.
- Inventario con cuatro indicadores y servicios inferidos en una sección expandible. Evidencias con filtros en dos columnas, indicadores de sesión y acción de exportación destacada. Configuración separada en capacidades, dependencias y rutas. Las opciones del análisis IA y los detalles del alcance están en expanders; los destinos, puertos y controles de autorización de campo siguen visibles antes de ejecutar.

**Validación real ejecutada:** `scripts/validar_local.py --salida docs/validacion_visual_v2.json`: **102 pruebas aprobadas, 0 omitidas, 0 fallos y 0 errores**, sintaxis de **61 archivos Python** e importaciones sin errores. Incluye las 96 pruebas anteriores y seis casos nuevos para cantidades/porcentajes, denominadores de rankings, ausencia de datos inventados, escape de tarjetas, filtros de donas y navegación por estado. Las pruebas existentes de demo, persistencia, integridad, descargas y campo simulado también pasaron. `git diff --check` terminó sin errores de formato. Informe: [validacion_visual_v2.json](validacion_visual_v2.json).

**Límite de la comprobación visual:** AppTest verificó la ejecución de páginas, controles y gráficos. El runtime del navegador y la inicialización de Computer Use fallaron; no se obtuvo una captura ni se verificó el aspecto a distintas resoluciones en un navegador real. Esa revisión permanece pendiente. El usuario informa que las pruebas de campo ya se realizaron; esta fase no las repitió ni verificó sus resultados. No hubo conexiones a redes reales ni consultas a Gemini.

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
