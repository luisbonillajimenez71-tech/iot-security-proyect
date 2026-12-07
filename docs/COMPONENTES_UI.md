# Sistema visual · IoT Security Center v2.0

La presentación sigue en Streamlit/Plotly. No hay framework nuevo, fuentes remotas ni imágenes externas. Las utilidades no consultan sensores, ejecutan pruebas ni guardan evidencias.

| Componente | Archivo | Uso |
|---|---|---|
| `iniciar_pagina` | `dashboard/ui.py` | Identidad, encabezado y estilos compartidos en los siete módulos |
| `indicadores` | `dashboard/ui.py` | Tarjetas con SVG local, valores completos y N/D para ausencia de medida |
| `panorama_dashboard` | `dashboard/ui.py` | Estado de disponibilidad de evidencia, procedencia, total/selección y última fecha; no atribuye salud a la red |
| `chip_html`, `chips`, `contexto` | `dashboard/ui.py` | Badges de procedencia, modalidad, proceso y contexto; texto escapado y tonos cerrados |
| `seccion` | `dashboard/ui.py` | Títulos compactos, iconos y etapas opcionales en pruebas, inventario, evidencias y configuración |
| `vacio` | `dashboard/ui.py` | Estados sin datos con título/ayuda escapados; usado en los módulos y gráficos |
| `aviso` | `dashboard/ui.py` | Bloques informativos con tonos cerrados y roles status/alert; Monitor, Inventario y Evidencias |
| `panel` | `dashboard/ui.py` | Context manager nativo con borde y encabezado opcional; dona de Dashboard, resumen de Monitor, KPIs de Inventario y métricas de Evidencias |
| `panel_acciones` | `dashboard/ui.py` | Panel genérico de navegación con prefijo de claves; Dashboard, Monitor e Inventario |
| `estado_monitor` | `dashboard/ui.py` | Panel de centro de control; presenta exclusivamente el estado recibido, desconocido queda sin verificar |
| `acciones_rapidas` | `dashboard/navigation.py` | Configura cuatro destinos y delega su renderizado a `panel_acciones` |
| Donas/rankings/temporalidad | `dashboard/ui.py` | Tema Plotly común, leyendas y hover legibles; cantidades y porcentajes proceden de los datos filtrados |
| `consola_eventos` y selector Tabla/Consola | `dashboard/ui.py`, `dashboard/pages/4_Monitor_en_vivo.py` | Hasta 20 filas de los mismos metadatos recientes, con cabecera de consola y contenido nativo de solo lectura |

## Apariencia clara y oscura

- El sol y la luna están en la esquina superior derecha. Streamlit aplica el tema a sus controles, tablas, formularios y bloques de código. El primer uso inicia en oscuro si el navegador aún está en la opción del sistema.
- `.streamlit/config.toml` define los dos temas nativos. `dashboard/theme.py` reutiliza esos colores y añade los tokens SOC de `dashboard/styles.css`. Plotly usa el tema nativo para sus superficies y ejes. Las tintas de series conservan el significado de severidades y protocolos en ambos temas.
- `dashboard/assets/theme-switch.js` vincula los botones con el menú de apariencia de Streamlit 1.67 desde el navegador. No hay un widget de Python ni una operación sobre la sesión. La única preferencia guardada es el modo de color y se conserva en el mismo navegador y dirección, si admite almacenamiento local. El menú `⋮` de Streamlit también ofrece `Light` y `Dark`.

Hover discreto solo en dispositivos con puntero; foco visible para teclado y respeto de `prefers-reduced-motion`. Distribución adaptable a 1050/600 px, valores que pueden envolver y tablas/gráficos con ancho ajustable. Los badges tienen texto además de color; los botones deshabilitados conservan su estado nativo. Hay fallback si el navegador no soporta `color-mix`.

La captura sigue utilizando el controlador y sus permisos existentes. Las confirmaciones, sesiones, esquemas JSON/CSV/ZIP, SHA-256 y la separación real/sintético no cambian. El monitor conserva tiempos, contadores y detalle de procesos dentro de una sección de trazabilidad. No se presentan estados de salud calculados a partir de la mera existencia de logs.

La revisión visual real a distintas resoluciones debe distinguirse de AppTest: este comprueba renderizado lógico, controles y navegación; no prueba píxeles, sombras ni comportamiento del navegador.

Dashboard utiliza `indicadores(..., destacado=True)` para jerarquizar su primera tarjeta. Sus cuatro KPIs se calculan sobre la selección filtrada, conservando el total original en el panorama. La vista principal combina dona de severidad, actividad reciente, temporalidad y protocolos en dos filas; los rankings adicionales se conservan en un expander. El recorrido de evaluación se presenta en el sidebar y las acciones rápidas permanecen en el área principal. La columna visual «Actividad» usa la firma o, si falta, la categoría; los eventos originales y las exportaciones mantienen su esquema.

El monitor mantiene su estado visible fuera de la preparación de captura. Muestra IP, duración autorizada y progreso solo cuando se informan valores válidos; ausencias se presentan como N/D. `estado_presentado` identifica plazo cumplido únicamente con fin y duración confirmados. `estado_error` distingue una causa real de permisos, una falta de respuesta del controlador y su indisponibilidad, sin deducirlas por menciones genéricas a permisos. `Limpiar filtros` restablece solo IP/protocolo; no borra logs, no cambia la sesión y no envía inicio/parada al sensor.

## Uso de los componentes compartidos

Se mantiene un único módulo público de presentación, `dashboard/ui.py`; no hay una biblioteca paralela ni migración de arquitectura. `items_kpi` y `resultados` deben proceder de la sesión/fuente actual:

```python
from dashboard.ui import AZUL, indicadores, chips, seccion, panel, aviso, tabla_datos, panel_acciones

chips([("Históricos", "info")])
with panel("Resultados", "De la sesión seleccionada", icon="archivo"):
    indicadores(items_kpi)  # Tuplas (título, valor, detalle, color); None se presenta como N/D.
    tabla_datos(resultados)
aviso("Interpretación", "La disponibilidad no demuestra seguridad.", tono="info")
panel_acciones([("Pruebas", "security_tests.py", "fact_check")], prefijo="resultados")
```

Tonos admitidos: `info`, `success`, `warning`, `error`, `neutral`. Los textos de componentes HTML se escapan. Los errores operativos existentes mantienen sus controles/avisos nativos; `aviso` no los captura ni modifica. `panel` admite widgets dentro del `with`, devuelve el contenedor nativo y propaga excepciones. Cada panel de acciones necesita un `prefijo` único por página; el índice permite repetir iconos sin duplicar claves. Solo navega al pulsar: no debe usarse para sustituir autorizaciones o acciones de captura.
