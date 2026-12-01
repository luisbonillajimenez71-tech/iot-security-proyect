# Inicio rápido - IoT Security v1.2

> Esta guía conserva el flujo de sensor v1.2. Para la interfaz integrada, sesiones,
> pruebas verificadas y demostración de la candidata v2, consultar [ESTADO_V2.md](ESTADO_V2.md).

## 1. Requisitos recomendados

- Máquina virtual Kali Linux.
- 8 GB de RAM.
- 4 procesadores virtuales.
- 40 GB de almacenamiento.
- Adaptador de red en modo puente.
- Conexión a Internet para la instalación y la IA.
- Autorización para monitorear los dispositivos.

## 2. Descargar el proyecto

```bash
cd ~
git clone https://github.com/luisbonillajimenez71-tech/iot-security-proyect.git
cd iot-security-proyect
```

## 3. Instalar el sistema

```bash
bash instalar.sh
```

El instalador prepara las dependencias, el entorno
virtual, las reglas de Suricata y los directorios.

Ejecutar como usuario normal, sin sudo.

## 4. Configurar inteligencia artificial

Abrir el archivo .env:

```bash
nano .env
```

Completar GEMINI_API_KEY con una clave propia.

Conservar el modelo indicado en .env.example.

No compartir ni publicar este archivo.

La IA es opcional para la captura y el procesamiento.

## 5. Iniciar el sistema

```bash
./iniciar.sh
```

El menú permite:

1. Realizar nueva prueba.
2. Analizar captura existente.
3. Consultar pruebas almacenadas.
4. Verificar integridad de registros.
5. Abrir dashboard web.
6. Verificar estado del sensor.
0. Salir.

## 6. Realizar una prueba

Seleccionar la opción 1.

Introducir un identificador único, la interfaz,
la duración y el alcance autorizado.

Seleccionar la modalidad de monitoreo disponible
según los dispositivos o la subred autorizada.

Confirmar la autorización antes de capturar.

El sistema realiza la captura, el análisis,
la exportación y la verificación de integridad.

Si no se capturan paquetes, revisar la interfaz,
el filtro y la actividad de los dispositivos.

## 7. Visualizar resultados

Seleccionar la opción 5 del menú.

Abrir en el navegador:

http://127.0.0.1:8501

Seleccionar Pruebas almacenadas y elegir la prueba.

El sistema verifica los hashes SHA-256 y carga
los registros automáticamente.

## 8. Directorios

Por defecto, los datos se almacenan en:

~/iot-security-lab/

- captures: capturas PCAP originales.
- results: resultados de Suricata y Zeek.
- export: registros exportados y manifiestos SHA-256.
- evidence: evidencias de las pruebas.

## 9. Identificadores recomendados

Panadería:

- PAN-01: tráfico legítimo.
- PAN-02: evento controlado autorizado.
- PAN-03: prueba adicional.

Centro Médico Siglo 21:

- S21-01: tráfico legítimo.
- S21-02: evento controlado autorizado.
- S21-03: prueba adicional.

## 10. Seguridad y limitaciones

El sistema realiza monitoreo pasivo, no explotación.

El modo puente no garantiza visibilidad de todas
las comunicaciones entre dispositivos de una red.

No capturar tráfico fuera del alcance autorizado.

El ajuste de checksum debe utilizarse únicamente
cuando esté justificado por el entorno de laboratorio.

No publicar capturas ni registros reales en GitHub.

No enviar datos sensibles a servicios externos.

En entornos médicos, utilizar exclusivamente
dispositivos y datos de prueba autorizados.

Las recomendaciones de IA requieren revisión humana.
