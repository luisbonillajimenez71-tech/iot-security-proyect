# Control web de captura · Kali Linux

El servidor Streamlit **no ejecuta sudo ni inicia sensores directamente**. Un servicio local dedicado ejecuta únicamente tcpdump y Suricata mediante argumentos validados. No expone HTTP ni escucha en una dirección de red: utiliza `/run/iot-security-sensor/control.sock`, permisos de grupo y comprobación del UID del cliente mediante `SO_PEERCRED`. El cliente verifica también la identidad del servicio.

Esta preparación corresponde al administrador. Los comandos siguientes se documentan para Kali; **no se ejecutaron durante el desarrollo en Windows**. No requieren ni almacenan una contraseña sudo en la aplicación. No se debe añadir ninguna regla `NOPASSWD` ni conceder capacidades al Python/Streamlit del operador.

## 1. Preparar usuarios y código confiable

Detén primero las capturas y servicios de sensores externos que puedan competir por la interfaz. Verifica que `/usr/bin/tcpdump`, `/usr/bin/suricata`, `/usr/sbin/ip` y `/usr/bin/python3` sean ejecutables del sistema. El controlador usa esas rutas fijas; si la distribución difiere, el administrador debe revisar el código instalado, nunca introducir una ruta desde la web.

Desde la raíz del repositorio, sustituyendo `usuario_web` por el usuario **sin privilegios** que ejecutará Streamlit:

```bash
OPERADOR=usuario_web
sudo groupadd --system iot-operators
sudo useradd --system --gid iot-operators --home-dir /nonexistent --shell /usr/sbin/nologin iot-sensor
sudo usermod -aG iot-operators "$OPERADOR"
id -u "$OPERADOR"
sudo install -d -o root -g root -m 0755 /opt/iot-security-sensor/sensor /etc/iot-security-sensor
sudo install -o root -g root -m 0644 sensor/__init__.py sensor/policy.py sensor/controller.py sensor/daemon.py /opt/iot-security-sensor/sensor/
sudo install -o root -g root -m 0644 sensor/run_sensor.py /opt/iot-security-sensor/run_sensor.py
```

Si las cuentas o el grupo ya existen, verifica su configuración en lugar de recrearlos. El usuario de servicio y el operador deben ser distintos. Solo el administrador puede modificar `/opt/iot-security-sensor` y `/etc/iot-security-sensor`; **no enlaces esos directorios al checkout escribible del operador**. Tras cambios de código se requiere una reinstalación explícita por el administrador. El servicio usa Python estándar y no necesita las dependencias de Streamlit.

## 2. Establecer la política del sensor

```bash
sudoedit /etc/iot-security-sensor/policy.json
```

Ejemplo **ficticio**, que debe reemplazarse con el UID, interfaz, IP y alcance aprobados. No contiene la dirección institucional y no autoriza por sí mismo ninguna red:

```json
{
  "operator_uid": 1000,
  "interfaces": {
    "eth0": {
      "addresses": ["192.0.2.10"],
      "networks": ["192.0.2.0/24"]
    }
  },
  "max_duration": 120,
  "max_capture_bytes": 134217728
}
```

Configura solo las interfaces/IP necesarias, nunca `any` ni `lo`. Las redes pueden ser más estrechas que la autorización general del laboratorio. El límite absoluto es 600 segundos; el presupuesto por captura admite 1 MiB–1 GiB. La web puede restringir el alcance a una subred o host `/32`, pero no ampliarlo fuera de la política y de la sesión. Solo se admite IPv4. La IP debe estar actualmente asignada a la interfaz y coincidir con el origen guardado en la sesión. Una interfaz ya marcada `PROMISC` se rechaza: el administrador debe investigar antes de utilizarla.

```bash
sudo chown root:root /etc/iot-security-sensor/policy.json
sudo chmod 0644 /etc/iot-security-sensor/policy.json
```

## 3. Preparar Suricata

```bash
sudo install -o root -g root -m 0644 /etc/suricata/suricata.yaml /etc/iot-security-sensor/suricata.yaml
sudoedit /etc/iot-security-sensor/suricata.yaml
```

Revisa estas condiciones antes de habilitar el servicio:

1. Configuración y reglas locales de confianza, legibles por `iot-sensor`, sin rutas de otro usuario ni recursos descargados automáticamente.
2. Modo IDS pasivo con libpcap, sin IPS/inline, comandos de respuesta, scripts Lua, plugins o acciones externas no revisados.
3. En todas las entradas `pcap`, `promisc: no`; incluir también una entrada `interface: default` con ese valor. El controlador añade un YAML propio con la interfaz validada y `promisc: no`, mediante `--include`. No ofrece activación de modo promiscuo desde la web.
4. EVE habilitado como archivo regular **relativo** `eve.json`, con eventos `alert`, `flow` y `stats`. Activar estadísticas de decodificación. Un intervalo de estadísticas de 2 segundos facilita observar contadores. No usar Redis, syslog remoto, plugins de salida externos ni nombres de archivo absolutos fuera del directorio de captura.
5. Logs y otros outputs relativos al directorio `-l` entregado por el controlador. Desactivar extracción de archivos y PCAP adicional si no están autorizados. No configurar otro usuario en `run-as` que requiera cambiar privilegios.
6. La versión instalada debe admitir `--pcap`, `--include` y los campos `pcap.promisc`. Si no son compatibles, no debilitar el control: validar/actualizar la configuración con el administrador.

Valida **sin capturar** la configuración instalada:

```bash
sudo -u iot-sensor /usr/bin/suricata -T -c /etc/iot-security-sensor/suricata.yaml
```

Si falla por permisos o reglas, corrige esos recursos concretos; no ejecutes Streamlit como root ni amplíes sudo. La validación efectiva de versiones, capacidades y ausencia de promiscuidad sigue requiriendo un laboratorio autorizado. Referencias primarias: [configuración oficial Suricata](https://github.com/OISF/suricata/blob/main/suricata.yaml.in) y [opción --include](https://docs.suricata.io/en/latest/command-line-options.html).

## 4. Instalar el servicio

```bash
sudo install -o root -g root -m 0644 sensor/iot-security-sensor.service /etc/systemd/system/iot-security-sensor.service
sudo systemctl daemon-reload
sudo systemctl enable --now iot-security-sensor
sudo systemctl status iot-security-sensor
```

El servicio usa `User=iot-sensor`, capacidades de captura acotadas a ese servicio, `NoNewPrivileges`, directorios limitados, límite de memoria/tareas y `KillMode=control-group`. No otorga privilegios al operador ni a su intérprete Python. Revisa los límites según el tamaño de las reglas; un fallo de memoria no debe resolverse ejecutando la web como root. Documentación de [capacidades y aislamiento systemd](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html).

Habilitar el servicio **no inicia una captura**. Cierra y vuelve a abrir la sesión del operador para aplicar su pertenencia al grupo. El código, la política, el socket y sus directorios padres no deben ser escribibles por el operador. El socket admite un único UID configurado; otros integrantes requieren una decisión explícita de administración, no permisos universales.

## 5. Operar desde la plataforma

1. Inicia Streamlit como el operador habitual, con el entorno del proyecto. Conserva la publicación local de `.streamlit/config.toml`; si se abre a otros equipos, se requiere autenticación y autorización del despliegue antes de hacerlo.
2. Prepara una **sesión de campo** con el entorno, red e IP local asignados. Una sesión sintética nunca sirve para capturar tráfico real.
3. Abre **Monitor en vivo → Control de captura pasiva**. Selecciona sesión, interfaz, IP local, CIDR autorizado y duración. Marca la confirmación y pulsa **Iniciar monitoreo**. No se aceptan BPF ni comandos libres: el servicio construye `ip and net CIDR`.
4. Consulta estados `iniciando`, `activo`, `deteniendo`, `detenido`, `finalizado` o `error`, el tiempo y cada proceso. `Activo` exige ambos procesos vivos y sus mensajes de inicio; un log existente nunca basta. Un proceso vivo todavía puede no producir paquetes ni demostrar salud completa del motor.
5. Mantén **Actualización automática** para tráfico y alertas. El estado de procesos se refresca cada 2 segundos aunque se desactive el refresco de tablas; también aparece en la barra lateral al navegar. Los controles y filtros se conservan. El supervisor sigue funcionando si cierras la página.
6. Pulsa **Detener monitoreo** para solicitar una finalización segura. No vuelvas a iniciar hasta que ambos procesos hayan terminado. Si la respuesta al inicio se pierde, la sesión conserva una solicitud pendiente: utiliza **Resolver solicitud de captura pendiente**, sin reenviar el inicio. No se autoriza una evaluación mientras esa asociación sea incierta.
7. Al terminar, pulsa **Guardar registros finalizados en la sesión**. Se verifica el SHA-256 de EVE contra el manifiesto y se copia al almacén, sin mover los originales. Se genera el inventario y quedan disponibles los exports de sesión existentes. El almacén acepta hasta 32 MiB por artefacto; para EVE mayor, conserva el original y prepara segmentos verificables con el procedimiento de evidencias. No se trunca silenciosamente.

Los registros reales de esta integración **no se envían a Gemini ni a ningún servicio externo**. La asociación de EVE permite a las verificaciones existentes conservar instantáneas locales y correlacionar por IP, puerto e intervalo. La autorización de captura no autoriza verificaciones contra todos los dispositivos: se mantienen los controles del catálogo y del alcance de campo.

## Conservación, límites y errores

- Cada captura crea `/var/lib/iot-security-sensor/captures/UUID/`: `trafico.log`, stderr de tcpdump, directorio Suricata, autorización/estado en `status.json`, configuración pcap generada y `manifest.json` con SHA-256 al finalizar. Son directorios independientes; no se sobrescribe `LAB_DIR/live` ni evidencia histórica. La política de retención y cuotas del filesystem corresponde al administrador. Nunca borres capturas para iniciar otra automáticamente.
- Un bloqueo exclusivo y un supervisor serializan los inicios. El script Bash anterior se rechaza cuando detecta la política del servicio, para evitar capturas paralelas desde los dos mecanismos. Detener otros servicios independientes de Suricata/tcpdump antes de la preparación sigue siendo responsabilidad del administrador.
- El plazo se mide con reloj monotónico y no depende de una pestaña. Detención: SIGINT, después SIGTERM si no finaliza en 5 segundos, y SIGKILL tras otros 2 segundos; se informa error si hubo terminación forzada. El bloqueo no se libera mientras un proceso continúe vivo. Systemd detiene además todo el grupo si cae el controlador. Reiniciar el servicio **no reanuda capturas** ni presenta un estado anterior como activo; los directorios conservados siguen disponibles para recuperación por el administrador.
- El código no depende de `sudo timeout`. Distingue un fin por su propio plazo de una salida prematura: una salida 124 antes del plazo es error. Los códigos reales quedan visibles.
- `Capturados`: contador informado por tcpdump; `Descartados`: descartes de kernel que informa tcpdump; `Decodificados`: `stats.decoder.pkts` de Suricata. Pueden tener denominadores distintos. N/D significa que aún no se informó el contador, no cero. Referencia: [manual mantenido por tcpdump](https://github.com/the-tcpdump-group/tcpdump/blob/master/tcpdump.1.in).
- La serie por segundo cuenta líneas IPv4 interpretadas de tcpdump dentro de la ventana y filtros. No usa registros EVE de flujos como si fueran paquetes y no rellena huecos. Los extremos de la ventana pueden contener segundos incompletos. Las fechas del controlador son UTC.
- El presupuesto de bytes se revisa periódicamente y puede tener sobrepaso entre revisiones; para un límite físico estricto usa una cuota del volumen del sensor. La memoria también depende del ruleset y del tráfico. No hay eliminación automática para compensar falta de espacio.
- En Windows o sin socket compatible no hay botones operativos de captura; continúan la demo, simulación, consultas e importaciones. La ausencia de servicio nunca se presenta como captura activa.

Diagnóstico del servicio: `sudo journalctl -u iot-security-sensor --no-pager -n 100`. Los logs pueden ser sensibles; no los publiques ni los pegues en un proveedor IA. Las pruebas automatizadas usan procesos, reloj y transporte simulados; no sustituyen la aceptación presencial del servicio systemd, libpcap, permisos e interfaces.
