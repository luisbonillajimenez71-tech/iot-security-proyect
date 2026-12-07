---
name: IoT Security Center
description: Consola local para operar, interpretar y documentar evaluaciones defensivas de IoT.
colors:
  graphite: "#090E17"
  sidebar: "#0E1624"
  surface: "#111827"
  field: "#111827"
  raised: "#1D293A"
  divider: "#2C3A4D"
  control-border: "#687B94"
  selected: "#182D4B"
  primary: "#8AB9FF"
  traffic: "#2DD4BF"
  text: "#F1F5F9"
  muted: "#AAB9CE"
  success: "#86D6AF"
  warning: "#F3C47B"
  error: "#F5A1AD"
  severity-high: "#B94561"
  severity-medium: "#9E6217"
  severity-low: "#5A6FC3"
  severity-info: "#65758D"
  protocol-icmp: "#7963BA"
  protocol-other: "#65758D"
  light-bg: "#F5F7FA"
  light-surface: "#FFFFFF"
  light-sidebar: "#EAF0F8"
  light-action: "#2563EB"
  light-text: "#0F172A"
  light-muted: "#4B5C72"
typography:
  display:
    fontFamily: 'Inter, "Segoe UI", "DejaVu Sans", system-ui, sans-serif'
    fontSize: "2.125rem"
    fontWeight: 650
    lineHeight: 1.13
    letterSpacing: "-.025em"
  metric:
    fontSize: "2.25rem"
    fontWeight: 650
    lineHeight: 1
    letterSpacing: "-.035em"
  title:
    fontSize: "1rem"
    fontWeight: 650
    lineHeight: 1.4
    letterSpacing: "-.025em"
  body:
    fontFamily: 'Inter, "Segoe UI", "DejaVu Sans", system-ui, sans-serif'
    fontSize: ".9375rem"
    lineHeight: 1.5
  label:
    fontSize: ".75rem"
    fontWeight: 600
    lineHeight: 1.3
  mono:
    fontFamily: 'Consolas, "Liberation Mono", monospace'
    fontSize: ".75rem"
rounded:
  chip: "4px"
  navigation: "7px"
  native: ".5rem"
  surface: "10px"
spacing:
  quarter: ".25rem"
  half: ".5rem"
  three-quarters: ".75rem"
  one: "1rem"
  one-and-half: "1.5rem"
  two: "2rem"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.graphite}"
    rounded: "{rounded.surface}"
  button-secondary:
    textColor: "{colors.text}"
    rounded: "{rounded.surface}"
  button-tertiary:
    textColor: "{colors.primary}"
    rounded: "{rounded.surface}"
  input:
    backgroundColor: "{colors.field}"
    textColor: "{colors.text}"
    rounded: "{rounded.native}"
  navigation-selected:
    backgroundColor: "{colors.selected}"
    textColor: "{colors.text}"
    rounded: "{rounded.navigation}"
  chip-status:
    backgroundColor: "{colors.raised}"
    typography: "{typography.label}"
    rounded: "{rounded.chip}"
    padding: ".25rem .5rem"
  card-metric:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.surface}"
    padding: ".75rem 1rem"
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.surface}"
    padding: ".75rem 1rem"
---

# IoT Security Center

## Overview

Una consola de grafito para leer actividad de red, seguir una evaluación y consultar su evidencia. Las superficies sólidas, los títulos compactos y los iconos lineales facilitan pasar de los indicadores al registro que los respalda. El circuito de la marca retoma los dos colores funcionales de la interfaz.

- La procedencia, la fuente y el alcance de la selección acompañan a los registros.
- El azul identifica acciones y navegación. El turquesa guía la lectura del tráfico observado.
- Los estados combinan palabras y color. Los avisos y estados vacíos indican qué dato falta o qué acción está disponible.

## Colors

El azul de acción destaca botones principales, selección y foco. El turquesa identifica la serie temporal de tráfico observado y refuerza las relaciones visibles en el mapa de comunicaciones. Los gráficos de protocolos mantienen su propia leyenda y reutilizan azul y turquesa para TCP y UDP, respectivamente.

El grafito da continuidad al fondo. La navegación lateral, los paneles y las cabeceras de tabla se distinguen por su tono. Los separadores estructurales son discretos y los bordes de controles tienen mayor contraste. Las etiquetas de éxito, advertencia y error conservan sus colores semánticos. La severidad utiliza una escala propia con sus categorías escritas.

En claro, el fondo #F5F7FA enmarca paneles blancos y una barra lateral azul grisácea. El texto #0F172A y la acción #2563EB mantienen el foco en el contenido. Las tintas de las series se comparten entre temas. Las fuentes de color de la aplicación están en `.streamlit/config.toml` y `dashboard/theme.py`.

| Combinación | Contraste calculado |
| --- | --- |
| Texto principal sobre grafito | 16,43:1 |
| Texto secundario sobre superficie | 9,21:1 |
| Texto oscuro sobre azul de acción | 7,89:1 |
| Turquesa sobre superficie | 8,32:1 |
| Borde de control sobre campo | 3,24:1 |

## Typography

Inter encabeza la familia local cuando está instalada. Segoe UI, DejaVu Sans y las fuentes de sistema cubren el resto de los entornos. Consolas o Liberation Mono se reservan para la consola y marcas de tiempo. Los indicadores y las tablas usan cifras tabulares.

El título de página mide 34 px, con peso 650, y baja a 28 px en pantallas de hasta 640 px. Las cifras de los indicadores destacados miden 36 px y bajan a 24 px en ese mismo intervalo. Los encabezados de sección parten de 16 px y los chips de 12 px. Las descripciones de página y sección tienen un ancho máximo de `72ch`.

## Layout

El contenido usa un ancho máximo de 1620 px y separaciones de 4, 8, 12, 16, 24 y 32 px. Los márgenes laterales pasan de 32 a 24 px a partir de 1100 px hacia abajo y a 16 px hasta 640 px. A partir de 1101 px, la barra lateral expandida tiene un ancho máximo de 250 px.

Dashboard muestra primero procedencia, fuente, sesión, recuento seleccionado, última marca disponible y estado del controlador. Los indicadores preceden a una fila con actividad temporal y severidad. La fila siguiente reúne actividad reciente a la izquierda y protocolos y resumen de la evaluación a la derecha. Los detalles de categorías y comunicaciones se abren según sea necesario. El resumen de evaluación corresponde a la sesión completa. Los recuentos, gráficos y tablas de eventos siguen los filtros actuales.

Hasta 640 px, las columnas principales se apilan, los indicadores se mantienen en dos columnas y el último ocupa el ancho completo cuando queda solo. La barra de pestañas permite desplazamiento horizontal. Las tablas conservan el orden de lectura con las columnas de identificación y comparación en primer lugar.

## Elevation & Depth

La profundidad proviene del contraste tonal y de bordes de 1 px. Una sombra corta y tenue (`0 6px 15px rgb(0 0 0 / 15%)`) distingue los indicadores destacados, las superficies de análisis y el control del sensor. Las transiciones de fondo y borde duran 150 ms y se desactivan con la preferencia de movimiento reducido.

## Shapes

Las superficies y botones usan esquinas de 10 px, los controles nativos parten de 8 px y la selección lateral usa 7 px. Los chips usan 4 px y un punto que refuerza la etiqueta de estado. La marca vectorial encierra dos trazas y sus terminales en un cuadrado redondeado. Los iconos de sección mantienen el trazo lineal. [Marca vectorial](dashboard/assets/mark.svg)

## Components

- **Controles y navegación.** Los botones principales usan azul con texto oscuro. Los secundarios usan un borde visible y los terciarios muestran un texto azul. El área de los botones y los enlaces laterales mide al menos 44 px de alto. La navegación seleccionada suma una línea lateral azul al cambio de fondo. El foco por teclado usa un contorno azul de 2 px.
- **Indicadores, chips y avisos.** Cada indicador reúne una etiqueta, una cifra y su contexto. Los chips nombran la procedencia y el estado. Los avisos combinan encabezado, icono y borde semántico. Los estados vacíos usan separadores finos y sugieren una acción vinculada al motivo del vacío.
- **Monitor e inventario.** El control del sensor se presenta por separado de la consulta de registros. El mapa de Comunicaciones muestra hasta 14 pares de direcciones de la selección. El grosor representa su recuento y el punto central muestra el desglose por sentido y protocolo, disponible también en la tabla. El mapa representa relaciones registradas y el inventario muestra direcciones observadas. La autorización se consulta en el alcance de la sesión. [Monitor y mapa](dashboard/pages/4_Monitor_en_vivo.py)
- **Pruebas.** Las cuatro pestañas permiten preparar alcance y plan, revisar el plan, ejecutar y consultar resultados e IDS. La revisión indica el origen del plan. La ejecución de campo muestra el alcance guardado junto a su confirmación.
- **Evidencias.** Resultados experimentales, artefactos e integridad, exportaciones y análisis tienen pestañas propias. La biblioteca sitúa primero los datos que identifican el archivo y mantiene visible la huella. El panel de verificación muestra el resultado de la comprobación SHA-256 antes de la vista previa. La matriz de simulación conserva valores escritos en cada celda.
- **Gemini.** El análisis de sesión selecciona una ejecución terminada. El análisis de hallazgo usa la agrupación de eventos seleccionada. Ambos exponen el resumen sanitizado antes de consultar. Las respuestas guardadas se leen tras verificar su integridad y muestran el modelo cuando está disponible, la fecha UTC y la ejecución o hallazgo asociado cuando corresponda. Las respuestas de fuentes sin sesión permanecen durante la sesión de la aplicación. [Dashboard](dashboard/overview.py) · [Análisis guardados](dashboard/ia.py)

Los módulos comparten el tema de Streamlit, las reglas de superficie y los componentes de presentación. [Tema](.streamlit/config.toml) · [Estilos](dashboard/styles.css) · [Componentes](dashboard/ui.py) · [Sesiones, pruebas y evidencias](dashboard/workspace.py)

## Do's and Don'ts

- Identifica la procedencia como real, sintética o sin verificar y muestra el estado del sensor en su propio contexto.
- Usa el azul para las acciones y el turquesa para las trazas de tráfico. Acompaña las categorías y los estados con etiquetas visibles.
- Expresa por separado la integridad del artefacto, la procedencia declarada y el alcance autorizado.
- Mantén los detalles técnicos disponibles en tablas y exportaciones, y muestra denominadores y alcance junto a los indicadores que los necesitan.

## Auditoría de presentación anterior

La siguiente revisión corresponde a la identidad visual anterior.

Revisión en Edge local con una sesión sintética. Las posiciones se midieron desde el borde superior del primer pantallazo de 1366 × 768, sin desplazamiento.

| Hallazgo | Corrección | Comprobación |
| --- | --- | --- |
| Las etiquetas seleccionadas del catálogo tenían texto blanco sobre azul claro. | Fondo más oscuro, texto claro y foco visible. | Contraste de 2,04:1 a 11,99:1 en colores computados. |
| El resumen y los atajos relegaban la actividad del Dashboard. | Gráficos y actividad reciente primero; separadores en los grupos de gráficos. | Primer gráfico de 689 a 397 px. |
| El Monitor acumulaba selectores, filtros y opciones en líneas separadas. | Fuente y sesión comparten fila; las opciones de vista se abren desde la barra de filtros. | Pestañas de 867 a 570 px. |
| Las métricas de evidencias empezaban bajo tres niveles de selección y contexto. | Filtros en una fila y sin un botón que vuelve a la misma página. | Pestañas de 514 a 328 px. |
| Los textos auxiliares, el botón de despliegue y los recuadros competían con los datos. | Jerarquía común, tipografía local, navegación más discreta y barra de Streamlit en modo de visualización. | Revisión de los siete módulos y las cuatro rutas de compatibilidad a 1366 × 768 y 1920 × 1080. |

La comprobación de accesibilidad fue focalizada. Incluyó contraste de la selección y foco visible en la navegación por teclado. Algunos controles nativos de las tablas muestran etiquetas en inglés.
