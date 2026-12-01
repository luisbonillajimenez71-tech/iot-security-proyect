# Auditoría y plan de implementación v2.0

Fecha: 1 de diciembre de 2026 (America/Santo_Domingo). Proyecto final de Seguridad Informática del ITLA: Sistema Inteligente de Seguridad IoT.

## Dictamen y alcance

Existe un prototipo funcional con un núcleo Python independiente, dashboard multipágina, simulación sintética, comprobaciones de campo limitadas, inventario pasivo y scripts de sensor. **Todavía no reúne las condiciones de una candidata a entrega v2.0**: hay resultados de correlación silenciosamente incompletos, entradas que derriban el procesamiento, un instalador incompatible con la promesa de IA opcional y carencias de reproducibilidad y trazabilidad.

Se revisaron todos los archivos fuente y de documentación versionados, scripts, regla IDS, fixtures, dependencias declaradas y configuración Streamlit. No se leyeron `.env` ni `.env.example`, tampoco secretos, historial Git, capturas reales ni directorios de dependencias o entornos de respaldo. La plantilla de entorno queda expresamente fuera de la revisión de contenido. No se encontraron instrucciones `AGENTS.md` en el inventario del proyecto ni en los ancestros comprobados.

Esta etapa cambia únicamente este documento. No se instalaron paquetes, no se ejecutaron instaladores ni sensores, no se contactó Gemini, no se hicieron pruebas contra dispositivos o redes externas, no se eliminaron archivos existentes y no se publicó nada en GitHub. Las pruebas adicionales usaron datos sintéticos, mocks y directorios temporales de prueba.

El ejecutor aislado falló antes de iniciar procesos (`helper_unknown_error: setup refresh had errors`). Las inspecciones y pruebas se realizaron mediante los comandos elevados aprobados. Las comprobaciones Python iniciales bloquearon lecturas de nombres que contienen `.env`, red y subprocesos. AppTest requirió permitir exclusivamente loopback para el socket interno de asyncio en Windows; Gemini fue sustituido por stubs. La prueba de exportación ejecutó solamente `export.sh` sobre un laboratorio temporal sintético.

Las prioridades significan:

- **Crítico / P0:** bloquea una entrega fiable; no implica automáticamente una vulnerabilidad explotable remotamente.
- **Importante / P1:** afecta seguridad, integración, portabilidad, operación o validez de resultados y debe resolverse para v2.0.
- **Opcional / P2:** mejora posterior que puede diferirse con alcance documentado.

Las referencias `archivo:línea` corresponden al código auditado, antes de implementar el plan. Se distinguen resultados reproducidos, observaciones estáticas y verificaciones pendientes.

## 1. Arquitectura actual

```text
Kali / VMware
  iniciar.sh -> setup_sensor.sh
             -> configurar_alcance.py -> capture.sh -> PCAP
             -> analyze.sh -> Suricata EVE + Zeek JSON
             -> export.sh -> export/<caso-fecha>/ + SHA256SUMS.txt
  monitor_live.sh -> tcpdump texto + Suricata EVE en live/

Python compartido Windows / Linux
  core.parser -> core.normalizer -> core.detection -> eventos comunes
       |              |                    |
       +-> main.py + core.metrics          +-> dashboard/app.py
       +-> simulator.inventario            +-> simulator.correlacion

Streamlit
  app.py: carga, filtros, resumen, hallazgos, análisis Gemini
  pages/1: plan Gemini -> motor sintético -> evaluador -> JSON/CSV
  pages/2: plan/manual -> ICMP/HTTP/cabeceras/TLS -> JSON/CSV
           evidencia cargada + exportación -> correlación
  pages/3: exportación verificada -> inventario pasivo -> JSON/CSV
  pages/4: lectores de live/ -> fragmentos con refresco cada 2 segundos
```

El contrato común está en `core/normalizer.py:6`: identificador, fecha UTC, fuente, tipo, extremos, protocolo, firma, categoría, severidad y detalles. `core.process` deduplica por hash truncado del registro original, clasifica y ordena. No hay base de datos, cola, API entre Windows y Kali, autenticación propia ni almacenamiento persistente de sesiones Streamlit. `LAB_DIR` y el sistema de archivos conectan los procesos. Transferir logs y compartir directorios sigue siendo una operación externa.

El paquete `simulator` mezcla simulación, verificaciones activas, inventario pasivo, lectores en vivo e IA. Además, `simulator/alcance_campo.py:5` depende de `dashboard.pruebas_locales`: una capa de dominio depende de la capa de presentación. Las páginas contienen orquestación, validación y renderizado en scripts extensos; `2_Pruebas_de_campo.py` concentra más de 600 líneas.

## 2. Funcionalidades implementadas y límites

| Área | Implementado | Límite actual |
|---|---|---|
| Ingesta | JSONL y arrays JSON; BOM; avisos por sintaxis dañada; omisión de stats | Lectura completa en memoria y validación insuficiente de tipos |
| Normalización | Suricata y heurísticas Zeek; UTC; deduplicación | Sin esquema versionado; TLS Zeek cae como `conn`; se pierde UID/flow_id como campos de enlace comunes |
| Detección | Severidad Suricata, notice Zeek, puertos de riesgo, ventana de 10 puertos/60 s | Heurísticas, no prueba de ataque ni vulnerabilidad; ventana costosa con muchos registros |
| Métricas CLI | VP/FN/FP/VN, precisión, detección, falsos positivos y tiempo hasta primer evento | Coincidencia solo por extremos y tiempo; CSV poco validado |
| Dashboard | Muestras, ruta local, subida múltiple, exportaciones con SHA-256, filtros, gráficos y hallazgos | No permite volver a importar `events.json`; procesamiento se repite en reruns |
| Gemini | Análisis de resumen, selección de escenarios, selección de verificaciones del catálogo | Servicio externo opcional en parte del flujo; configuración con efectos durante importación |
| Simulación | Siete escenarios; generación de registros sin tráfico real; evaluación y descarga | IA necesaria para crear el plan desde UI; complejidad no modifica el motor; SIM-07 no compara antes/después |
| Campo | IPv4 RFC1918, exclusión de red/broadcast, ICMP, GET/HEAD HTTP, TLS validado | ICMP usa argumentos Linux; TLS verifica identidad por IP; ejecución secuencial sin cancelación |
| Autorización UI | Confirmación ligada al hash de destinos/casos/puertos; máximo 10 equipos | No existe objeto de autorización persistente y común a CLI, captura y verificaciones |
| Correlación | Extremos bidireccionales, ventana UTC, protocolo y firmas Suricata | Solo CAM-01/02; sin puerto ni identidad de flujo; no incorpora notices Zeek como alertas asociadas |
| Inventario | IPs observadas locales, protocolos, destinos/puertos, servicios posibles, firmas | No identifica fabricante, MAC, función o condición IoT; servicios inferidos también de intentos fallidos |
| En vivo | Lectura acotada de texto tcpdump y EVE; tablas, métricas y CSV | Solo IPv4 en lector tcpdump; no Zeek en vivo; sin estado fiable del proceso ni enlace con inventario/correlación |
| Evidencias | Copia de EVE/Zeek y manifiesto; verificación SHA-256 con lista permitida | Hash PCAP solo impreso; descargas de páginas sin paquete/manifiesto común |
| Instalación | Kali, apt, venv, pip check, comprobaciones y menú local | Dependencias sin versiones fijadas; IA puede abortar instalación; monitor vivo fuera del menú |

## 3. Hallazgos críticos (P0)

### C-01. Correlación incompleta y asociaciones incorrectas

Evidencia: `simulator/correlacion.py:53` solo asigna protocolo a CAM-01 y CAM-02; en `:79` descarta los demás. CAM-03 y CAM-04 se ejecutan y exportan desde `dashboard/pages/2_Pruebas_de_campo.py:371`, pero nunca obtienen eventos asociados. Reproducido con eventos sintéticos coincidentes: CAM-02=1, CAM-03=0, CAM-04=0. CAM-02 también asoció un evento al puerto 9999 aunque la comprobación indicaba puerto 80.

Impacto: un informe puede mostrar ausencia de observación cuando sí hay evidencia, o atribuir tráfico ajeno. La condición temporal puntual tampoco representa flujos que comenzaron antes de la comprobación; `core/normalizer.py:50` usa inicio de flow y se omite duración/fin como criterio de solapamiento. La UI valida presencia de fechas, pero fechas inválidas, sin zona o invertidas se convierten en cero coincidencias en lugar de un error explícito.

Aceptación: fixtures positivos y negativos para los cuatro CAM; extremos, protocolo y puerto correctos en ambas direcciones; intervalos UTC validados; solapamiento de conexiones y tolerancia temporal documentados; casos no soportados o evidencia inválida producen estado explícito, nunca cero silencioso. Separar tráfico observado, alerta IDS y causalidad.

### C-02. Entradas JSON mal tipadas derriban la aplicación

Evidencia: `core/normalizer.py:58,87` llama `.upper()` sobre datos no validados; `simulator/alertas_vivo.py:45,48` presupone objeto y subobjeto de alerta. Reproducido: registro flow con `proto: 42` produce `AttributeError`; una línea `[]` en EVE vivo también. `dashboard/app.py:258` no captura `AttributeError`; la página del monitor solo captura `OSError` para IDS. La tolerancia a JSON inválido no protege frente a JSON válido con esquema incorrecto.

Impacto: interrupción al importar o visualizar logs; con archivos subidos, basta un registro defectuoso. No se demostró ejecución de código ni exposición remota.

Aceptación: validar tipos y rangos por registro y por sección; rechazar u omitir con aviso localizado sin perder registros válidos; cubrir objetos/listas/null, protocolos, IP, puerto, severidad, fechas y alertas; lecturas concurrentes o parciales no derriban fragmentos. Errores visibles y consistentes en CLI/UI.

### C-03. Instalación puede fallar por una IA declarada opcional

Evidencia estática: `configuracion.py:5,12` carga configuración y lanza `ValueError` sin clave durante la importación; `instalar.sh:163` importa ese módulo bajo `set -e`. Por ello, la rama que anuncia IA pendiente en `:169` no es alcanzable si falta la clave. La plantilla no se inspeccionó: no se afirma qué contiene ni si una instalación concreta fallará. Un valor de plantilla no vacío tampoco demuestra credencial funcional.

Aceptación: instalación y arranque local completos sin clave; IA marcada como no configurada; validación de configuración diferida al uso; ninguna llamada a proveedor en importaciones, instalación o pruebas ordinarias; clave ausente, placeholder, denegada y timeout con errores seguros y accionables. Simulación manual offline disponible sin Gemini.

## 4. Hallazgos importantes (P1)

| ID | Evidencia e impacto | Acción y criterio de aceptación |
|---|---|---|
| I-01 | `dashboard/pages/2_Pruebas_de_campo.py:296-311` y `:474`: `st.stop()` por falta de destinos/subred interrumpe la página antes de correlación. AppTest inicial confirmó que el encabezado de correlación no se alcanza. Los resultados de correlación en `:580` tampoco se invalidan al cambiar captura, sensor o archivo. | Separar las secciones o páginas y ligar resultados a huella de todos los insumos. Correlacionar evidencia histórica sin configurar una nueva prueba; cambiar cualquier insumo oculta el resultado anterior. |
| I-02 | `pages/1_Simulacion_IA.py:40` permite 1, `generador_ia.py:47` exige 2–20. Cambiar cantidad/complejidad después de generar no invalida plan/resultados. | Contrato único y estado asociado a configuración. Pruebas de valores mínimo/máximo e invalidación. |
| I-03 | `motor.py:74` genera ocho puertos con expectativa positiva, pero detector exige diez. SIM-05 produjo FN. SIM-06 evalúa un caso mixto como un único positivo; SIM-07 solo genera HTTPS. Complejidad solo se envía al planificador. | Definir si SIM-05 es un FN pedagógico intencional o un escenario inconsistente; documentarlo sin bajar el umbral para maquillar métricas. Implementar comparación antes/después o acotar el nombre de SIM-07. Semillas/fechas fijas y casos normales/positivos exigidos por código, no solo por prompt. |
| I-04 | `scripts/analyze.sh:72` carga regla de laboratorio solo mediante `EXTRA_RULES`; instalador y menú no la seleccionan; `monitor_live.sh` tampoco. SIM-02 fabrica una alerta con SID 1000099, distinta de SID 1000001 en `rules/lab-test.rules:1`. | Opción explícita y solo de laboratorio; prueba `suricata -T` de la regla y reproducción offline de PCAP sintético que active SID 1000001. UI y documentación deben distinguir alerta fabricada de detección real del IDS. |
| I-05 | `scripts/export.sh:56` produce formato de manifiesto dependiente de plataforma. Git Bash generó `hash *./eve.json`, rechazado por `pruebas_locales.py:65-69`. Fallo reproducido exportación → listado → verificación en Windows; no implica fallo confirmado en Kali. | Parser estricto que admita marcadores válidos de modo texto/binario sin permitir rutas arbitrarias, o emisor canónico multiplataforma. Roundtrip válido en Windows y Kali; traversal, duplicados, hashes inválidos, archivo faltante/adicional y enlaces rechazados. |
| I-06 | `capture.sh:108` imprime SHA-256 del PCAP pero no lo persiste; exportación no incluye metadatos de alcance, versiones, reglas o checksum. Descargas de simulación/campo/inventario/correlación no tienen manifiesto común. | Paquete versionado con session_id, modo sintético/real, UTC, autorización/alcance, versiones y hashes de artefactos seleccionados. Persistir hash del PCAP sin obligar a compartir su contenido. Alteración comprobable; instrucciones de verificación offline. SHA-256 demuestra coincidencia con el manifiesto disponible, no autenticidad si ambos pueden ser sustituidos. |
| I-07 | `pruebas_locales.py` rechaza enlaces finales, pero no asegura todos los ancestros ni evita reemplazo entre comprobación y apertura/procesamiento. `analyze.sh:83-90` usa sudo y `chown -R` en rutas derivadas de `LAB_DIR` sin defensa explícita frente a enlaces/preparación concurrente. | Resolver y confinar rutas, validar ancestros/propiedad, reducir privilegios al análisis offline y trabajar con instantáneas verificadas. Pruebas con enlaces en laboratorio temporal y rutas fuera de base; ninguna operación privilegiada debe seguir rutas controladas inesperadas. Riesgo local condicionado a acceso de escritura; no se explotó. |
| I-08 | `core/parser.py:12` lee todo el archivo; dashboard repite lectura, hashes y clasificación en reruns. `_port_scans` construye ventanas, conjuntos y recorre todos sus eventos repetidamente: coste cuadrático en casos densos. No hay cuotas propias por lote/registro. | Límites configurables de tamaño, archivos y registros, lectura incremental y ventana eficiente; caché por identidad segura sin saltarse integridad. Benchmark sintético de 100 000 eventos y presupuesto publicado en VM objetivo; errores de límite sin bloqueo ni memoria sin control. |
| I-09 | `campo.py:42` usa `ping -c -W` en Windows; `seguridad_servicios.py:107` valida TLS usando IP como identidad/SNI. Certificado válido para DNS puede fallar por identidad IP; fallo TLS genérico mantiene `respuesta=True` tras TCP. | Adaptador de plataforma o deshabilitar ICMP claramente en Windows. Distinguir TCP, negociación TLS, confianza e identidad; DNS/SNI autorizado opcional sin ampliar destino. Pruebas con subprocess/socket/HTTP/TLS simulados; no desactivar validación de certificados. |
| I-10 | `monitor_live.sh:131-137` informa códigos pero no falla al morir un sensor ni supervisa al otro; señales actúan sobre procesos wrapper y su propagación queda sin demostrar. Archiva tráfico y EVE, no un paquete completo de sesión; sin heartbeat. No está en `iniciar.sh`. | Estado starting/running/stopped/failed por sensor y sesión, propagación de códigos y cierre/recolección de procesos. Integrar acceso desde menú y documentar otra terminal para campo. Pruebas con binarios falsos y fallo temprano, timeout, Ctrl+C, lock y reintentos; no capturas reales en CI. |
| I-11 | `alertas_vivo.py:29` y `monitor_vivo.py:52` usan ventanas de bytes distintas; el primero limita alertas y el segundo líneas. Pueden mezclar instantes y mostrar archivos de sesiones terminadas. Lector tcpdump solo reconoce IPv4; la lectura de tráfico no captura errores OSError. | Publicar inicio/fin, truncamiento, zona horaria y sesión de cada ventana; refresco manual disponible; estados sin archivo/sin tráfico/sin alertas/sensor caído diferenciados. Fixtures de rotación, truncamiento, IPv6 no soportado y permisos. |
| I-12 | `dashboard/app.py:421` omite IP de extremos, pero envía firma y categoría de logs sin redactar. Estos textos podrían contener IP, dominio u otros datos y pueden contener instrucciones maliciosas para la IA. `analizador_ia.py:62` devuelve mensaje bruto del proveedor. Ruta local de logs en `app.py:203` admite cualquier archivo legible. | DTO de salida con lista permitida, límites, redacción y vista previa exacta; tratar logs como datos no confiables; errores sin contenido sensible. Restringir lectura local a fuentes aprobadas o modo explícito de usuario local. Pruebas con secretos ficticios y prompt injection, nunca secretos reales. Mantener servicio en loopback; un despliegue remoto requiere diseño adicional de acceso. |
| I-13 | `core/normalizer.py:65-89` interpreta TLS Zeek como conn y elimina UID del contrato común; no usa flow_id Suricata. Inventario cuenta ambos sensores como eventos independientes del mismo tráfico y puede inferir servicios en puertos efímeros al observar respuestas. | Esquema versionado con tipo TLS, identificadores de flujo, dirección/rol, duración y procedencia. Diferenciar registros, conexiones y dispositivos; mantener 'servicio posible' y confianza sin afirmar vulnerabilidad. Fixtures Zeek DNS/HTTP/TLS/notice y flujo bidireccional con ambos sensores. |
| I-14 | `core/metrics.py:31-42` presupone fechas y columnas válidas; valores `esperado` desconocidos pasan como negativos; sin validar fin >= inicio. Métricas CLI son fracciones y simulación porcentajes; tiempos miden cosas distintas. | Esquema CSV estricto y mensajes por fila; unidades explícitas y nombres consistentes; precisión de cero denominador como N/D; pruebas de zonas, intervalos, empates y casos inválidos. No presentar tiempo de procesamiento como latencia de detección de Suricata. |
| I-15 | `requirements.txt` tiene cinco dependencias directas sin versión ni lock. README pide Python >=3.11, guías dicen Python 3. `instalar.sh:46` usa curl antes de instalarlo; venv Windows y Linux no son transferibles. El instalador solo compila tres archivos. | Matriz explícita Python/OS, lock reproducible por plataforma cuando haga falta, comprobación de versión y bootstrap sin herramientas asumidas. Recrear venv en cada OS; validar todos los módulos/páginas; instalación limpia Kali sin clave y entorno Windows offline de desarrollo. No asumir vulnerabilidades solo por falta de pinning: no se ejecutó escaneo de CVE. |
| I-16 | `GUIA_DE_PRUEBAS.md` describe v1.0, cuatro scripts y solo procesamiento por lotes; inicio rápido y menú dicen v1.2. No explica monitor/planes/inventario completos ni cómo importar exportaciones a `LAB_DIR/export` en Windows. Recomienda puente mientras otra guía propone host-only para laboratorio. | README central y guías v2 coherentes con flujos reales, topología host-only/puente/SPAN y limitaciones; separar laboratorio aislado de campo autorizado. Procedimiento Windows↔Kali que preserve bytes y hashes, sin copiar venv ni secretos. |
| I-17 | No hay automatización CI/configuración de pruebas visible. Los 22 tests cubren un subconjunto; correlación e inventario usan mayormente process simulado. `pip check` solo comprueba compatibilidad declarada. | CI Windows/Linux sin secretos, sin red en ejecución de pruebas, con fixtures y mocks; distinguir unitarias, integración sintética, UI y validación Kali pendiente. Ejecutar controles locales antes de proponer publicación; no publicar automáticamente. |
| I-18 | `pages/3_Inventario_IoT.py:101` compara subred canónica del resultado con texto original. `192.168.1.8/24` genera `192.168.1.0/24` y el propio resultado queda oculto por 'La configuracion cambio'. Reproducido con AppTest. | Comparar configuración canónica validada; aceptar CIDR equivalente y bloquear solo cambios efectivos. Estado de integridad asociado a huella/instante de verificación. |

## 5. Duplicación y deuda de arquitectura

No se identificaron archivos fuente enteros duplicados en la revisión. Sí hay lógica repetida que facilita divergencias:

- Construcción de `BASE/LAB_DIR` en scripts, lectores vivos y `dashboard/pruebas_locales.py`; solo este último aplica `expanduser().resolve()`. `LAB_DIR=~/...` literal puede interpretarse de manera distinta.
- Inserción de `sys.path`, configuración de página y encabezados en todas las páginas.
- Conversión de fechas en `normalizer`, `correlacion` y pandas en UI, con políticas distintas para fechas sin zona.
- Matriz VP/FN/FP/VN y cocientes en `core.metrics` y `simulator.evaluador`, con unidades diferentes.
- HTTPConnection, medición, captura de errores y resultado en `campo` y `seguridad_servicios`.
- Clientes Gemini, instrucciones, timeout, parseo y manejo de fallos en tres módulos distintos.
- Exportación JSON/CSV y manejo de estado replicados; importaciones repetidas dentro de la página de campo.

Objetivo: `core` para esquemas/ingesta/detección; servicios de aplicación para casos de uso; adaptadores de archivos, IA y sensor; componentes UI reutilizables. Mover verificación de evidencia fuera de `dashboard`; separar `simulation`, `field`, `inventory` y `live` sin reescritura total. Centralizar primero los contratos que fallan, después extraer duplicación; mantener API compatible o migración explícita.

## 6. Diseño visual y experiencia de usuario

La revisión visual se limita al código y al árbol de componentes AppTest. No se hizo inspección en navegador ni se certifican contraste, responsive o accesibilidad. Se observaron:

- El panel principal tiene portada, tarjetas y colores propios; las otras páginas usan títulos/componentes sin el mismo sistema visual. Cinco tarjetas y tablas de muchas columnas requieren comprobación a 1366×768 y en ventana estrecha.
- Uso mezclado de acentos, nombres de producto, versiones y terminología. 'Simulación de ataques con IA' puede sugerir tráfico activo cuando se fabrican registros; proponer 'Simulación sintética de escenarios'.
- Se oculta firma en tablas principales aunque es evidencia relevante; no hay filtros de fecha/IP/fuente ni enlaces desde hallazgos a eventos originales. Los KPI principales muestran todos los eventos mientras gráficos usan filtros: falta indicarlo.
- El selector de entorno es una etiqueta y no carga configuración ni separa físicamente datos. No debe aparentar aislamiento entre organizaciones.
- Errores iniciales por campos vacíos interrumpen la página; correlación histórica depende de una configuración de ejecución nueva. Falta un recorrido claro configurar → revisar alcance → ejecutar → correlacionar → exportar.
- Campos internos en inglés/español, `respuesta` y listas anidadas se muestran directamente en tablas; las fechas del panel son RD, EVE vivo conserva UTC y tcpdump usa hora local del sensor. Indicar siempre zona.
- Ejecución de campo puede durar varios minutos con hasta 40 comprobaciones secuenciales y pausas; falta cancelar, duración estimada y estado por dispositivo.
- IA falla con nombre de excepción genérico en planes; no ofrece selección manual de escenarios como alternativa. El éxito de integridad necesita contexto temporal y no debe significar autenticidad.
- AppTest emitió avisos de deprecación para `use_container_width` en el entorno instalado; migrar tras fijar versión compatible, sin inferir fallo actual.

Aceptación UX v2: estilo y vocabulario comunes; mensajes de estado accionables; origen/modo/alcance visibles; integridad y hora contextualizadas; operaciones históricas independientes; resultados invalidados al cambiar entradas; teclado, foco, contraste y tablas revisados en navegador en ambas plataformas. Las mejoras de filtros, evidencia visible y estados forman parte de P1. Cambios meramente estéticos quedan en P2.

## 7. Pruebas locales realizadas

Entorno observado: Windows, Python 3.13.0; streamlit 1.67.0, pandas 3.1.1, plotly 7.2.0, google-genai 3.6.1 y python-dotenv 1.2.4 según metadatos instalados. Son versiones observadas, no una matriz soportada certificada. Git Bash 5.2.37.

| Comprobación | Resultado |
|---|---|
| Suite existente, equivalente a `python -B -m unittest discover -s tests -t .`, bajo bloqueo de red/.env | 22 pruebas, 0 fallos y 0 errores |
| Parseo AST de todos los módulos propios `.py` | 35 archivos válidos, sin importarlos para la comprobación sintáctica |
| `main.py` sin argumentos sobre fixtures incluidos | 17 eventos; 4 VP, 1 VN, 0 FP/FN; avisos esperados por línea dañada y stats |
| `python -B -m pip check` | No broken requirements found |
| `bash -n` individual para instalar, iniciar y cinco scripts shell | 7/7 válidos; no se ejecutó su operación de sensor |
| Un caso de cada escenario SIM-01..07, sin Gemini | VN, VP, VP, VP, FN, VP, VN; confirma SIM-05 bajo umbral |
| Correlación mock con extremos/fecha coincidentes | CAM-03/04=0; CAM-02 asocia puerto equivocado |
| Datos mal tipados | `proto:42` y EVE vivo `[]` causan AttributeError |
| Verificador con manifiesto texto canónico sintético | Acepta válido; rechaza alteración de bytes y traversal |
| `export.sh` sobre laboratorio temporal sintético | Retorna 0 y se lista; verificador rechaza marcador binario `*./` generado por Git Bash |
| AppTest de app y cuatro páginas con IA sustituida y sin logs reales | Cinco arranques sin excepciones; campo se detiene antes de correlación |
| AppTest inventario con CIDR equivalente no canónico y backend simulado | Resultado oculto indebidamente; reproducido I-18 |

El primer intento AppTest con bloqueo de todo socket fue impedido por el socketpair interno de asyncio en Windows; se repitió permitiendo solo loopback. Ese fallo pertenece al arnés de auditoría, no a la aplicación. No hubo llamada de IA ni se pulsó ejecución de verificaciones reales.

No se midió cobertura de líneas/ramas. No se ejecutaron validación de regla Suricata, reproducción PCAP con IDS, instalación limpia Kali, gestión real de señales con sudo, revisión visual en navegador ni evaluación real del proveedor. La configuración/versión del modelo predeterminado no se validó contra Gemini. Estas comprobaciones no deben darse por aprobadas basándose en los tests actuales.

### Cobertura existente

- `test_core.py`: esquema, muestras, línea dañada, escaneo y métricas (4).
- `test_scan.py`: DNS como no escaneo y flow multipuerto (2).
- `test_flow.py`: fecha de inicio de flujo (1).
- `test_alcance_campo.py`: selección individual/múltiple, duplicados, vacía, fuera de red y no inventariada (6).
- `test_correlacion.py`: coincidencia, tiempo, destino, firma, protocolo y ausencia de eventos con mock (6).
- `test_inventario.py`: locales, destino externo y vacío con mock (3).

### Pruebas faltantes prioritarias

1. Regresiones de C-01/C-02/C-03 e I-01/I-02/I-05/I-18; convertir las reproducciones temporales en tests mantenidos durante implementación.
2. Parser/normalizador: archivos vacíos, arrays, BOM, JSON no objeto, null y secciones mal tipadas, fecha inválida/epoch, IP/puertos, duplicación, TLS y notices; proceso completo con archivos reales sintéticos, sin mock de `process`.
3. Detección: 9/10/11 puertos, ventana a 59/60/61 segundos, repetidos, eventos fuera de orden, extremos/protocolos distintos, prioridad de categorías y volumen. Separar actividad compatible con escaneo de ataque confirmado.
4. Evidencias: roundtrip CLI→manifest→dashboard; modo texto/binario, enlaces y ancestros, faltantes, adicionales, hashes y bytes alterados; esquema y procedencia de todos los formatos descargados; CSV con celdas que empiezan como fórmulas si admite texto no confiable.
5. IA con mocks: ausencia de clave, JSON truncado/mal tipado, identificadores desconocidos, tamaños, duplicados de campo, plan sin casos normales, 401/403/404/429, timeout y redacción de datos ficticios. Ninguna dependencia de API en CI.
6. Campo con adaptadores simulados: argumentos por OS, timeouts y binario ausente, cierre de conexiones, estado HTTP, HEAD no soportado, TLS por IP/DNS y errores de confianza. Límites/autorización y cambio de alcance comprobados antes de cualquier ejecución.
7. Lectores vivos con archivos sintéticos: escritura parcial, truncamiento, rotación, límites de bytes/líneas, permisos y archivos eliminados entre consulta/apertura, JSON válido no objeto y métricas de ventana.
8. Scripts con ejecutables falsos en PATH: errores por etapa, reintentos sin sobrescribir evidencia, lock, señales, códigos y estado; integración Linux posterior con PCAP sintético offline.
9. UI AppTest: filtros, estados vacíos, independencia de secciones, invalidación, falta de IA, descargas y errores. QA visual separada de las aserciones de componentes.

## 8. Implementación priorizada y criterios de aceptación

Las fases siguientes son propuestas para una etapa posterior; no se implementaron en esta auditoría. Cada fase debe entregarse con diff revisable y pruebas propias antes de avanzar.

| Orden | Trabajo | Dependencias | Salida verificable |
|---|---|---|---|
| F0 / P0 | Fijar contratos de entrada/salida, estados de evidencia/correlación y configuración opcional. Corregir C-01, C-02 y C-03 con regresiones. | Auditoría | Todos los criterios C aprobados; 22 pruebas existentes conservadas o sustituidas con justificación; suite offline sin clave |
| F1 / P1 | Resolver I-01/02/18; seleccionar plan sintético manual; validar esquemas/fechas de casos y resultados; definir semántica SIM-05/06/07 y métricas. | F0 | UI histórica independiente; configuración y resultados vinculados; suite determinista de siete escenarios con expectativas justificadas, sin exigir artificialmente 100% |
| F2 / P1 | Servicio común de evidencias, manifiestos portables, contención de rutas, metadatos y sanitización IA. Resolver I-05/06/07/12. | F0 | Roundtrip Windows/Linux y rechazo de alteraciones; vista previa del DTO IA sin datos ficticios sensibles; sin lectura fuera de base |
| F3 / P1 | Normalización y correlación por flujo; catálogo/regla controlada conectados; validación de CSV/métricas. Resolver I-04/13/14. | F0, F2 | PCAP sintético reproduce SID real; artefactos enlazados por sesión/flujo; métricas y unidades inequívocas |
| F4 / P1 | Adaptadores OS/servicios, supervisión del monitor, reintentos por etapa y límites de recursos. Resolver I-08/09/10/11. | F0, F2 | Windows informa capacidades; Kali offline procesa fixture; fallos/salida/señales reproducidos con mocks; límites y presupuesto medidos |
| F5 / P1 | Consolidar arquitectura/duplicación, lock y matriz soportada, CI local reproducible y guías v2. Resolver I-15/16/17. | F1–F4 | Instalación Kali sin IA y recreación Windows documentadas; comandos de validación únicos; sin publicación automática |
| F6 / P1 | QA UX, accesibilidad y recorrido de demostración sobre evidencia sintética; preparar candidata de entrega. | F1–F5 | Acta de checks, capturas autorizadas, limitaciones y revisión de todos los P0/P1; sin cambios funcionales ocultos |

### P2 opcional

- Tema visual común más elaborado, topología interactiva y filtros avanzados adicionales.
- Catálogo editable de activos con alias/rol y comparación histórica, manteniendo separadas inferencia y confirmación manual.
- SQLite u otro almacén local cuando exista necesidad demostrada de historial; no introducir infraestructura distribuida para la entrega académica.
- IPv6 y Zeek en vivo: declarar fuera de alcance v2 si no se implementan y prueban. El sistema actual no debe presentarse como cobertura IPv6 completa.
- Firma digital de manifiestos para autenticidad si existe un modelo definido de custodia de claves; no equiparar hashes con firma.
- Lint, type checking gradual y empaquetado Python para retirar `sys.path` manual, una vez estabilizados contratos.

## 9. Puerta de salida de v2.0 candidata

La entrega podrá denominarse candidata cuando se cumpla lo siguiente:

- Cero P0 abiertos y todos los P1 resueltos o retirados del alcance de forma explícita y revisada; ninguna función anunciada queda desconectada. P2 diferibles documentados.
- Suite local determinista en Windows y Linux soportados, sin secretos, dispositivos, API ni Internet durante las pruebas. Sin errores de importación/arranque de las cinco páginas. Cobertura de rutas críticas demostrada por casos, además de una medición de cobertura si se incorpora.
- Instalación limpia Kali y arranque sin clave; matriz y locks publicados en el artefacto local de entrega; core utilizable con biblioteca estándar; entorno Windows creado aparte.
- Demostración reproducible con registros y PCAP sintéticos: regla Suricata real, Zeek JSON, normalización, inventario, correlación de los cuatro CAM con comprobaciones simuladas y paquete verificable. Nunca presentar alertas fabricadas como validación de Suricata.
- Monitoreo con estado de sesión, fallos y finalización comprobados mediante stubs y, posteriormente, laboratorio aislado expresamente autorizado. Cero capturas externas como requisito de CI.
- Manifiestos y descargas verificables entre plataformas; procedencia/modo/alcance/UTC/versiones preservados. Evidencia real, claves y directorios de exportación protegidos de incorporación accidental a Git.
- QA visual en navegador para 1366×768 y ventana estrecha, navegación por teclado, contraste y claridad de mensajes; filtros y descargas correctos. Sin asumir aprobación visual a partir de AppTest.
- README y ambas guías alineados en v2.0, con modo Windows, modo Kali, transferencia íntegra y topología de laboratorio. Limitaciones de visibilidad, inferencia, causalidad y uso de IA visibles.
- Registro final de versión/commit de referencia, comandos y resultados de pruebas, incidencias pendientes y evidencias sintéticas de la demostración. No hace falta publicar ni crear un tag remoto para evaluar la candidata.

## 10. Orden recomendado de la próxima intervención

Empezar con C-02 y C-03 para estabilizar ingesta y modo sin IA; continuar con C-01 y la independencia de correlación en UI; después resolver portabilidad de manifiestos y vinculación de resultados. Mantener cambios pequeños por fase y no ampliar funcionalidades antes de cerrar las regresiones confirmadas. La validación Kali y visual pendiente forma parte de la puerta de entrega, no de los resultados ya obtenidos.
