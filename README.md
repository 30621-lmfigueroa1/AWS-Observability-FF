# Index Zero · Sistema distribuido en AWS

Laboratorio académico de identidad, transacciones y observabilidad. Usa la opción A del enunciado. Flask emite JWT RS256 y una API distinta valida la firma y los permisos. Los pagos son ficticios.

```mermaid
flowchart LR
    C[Cliente de pruebas] -->|POST /auth/login| I[Identidad Flask]
    I -->|JWT firmado RS256| C
    C -->|Authorization Bearer| A[API de transacciones Flask]
    P[Prometheus] -->|lee /metrics de identidad| I
    P -->|lee /metrics de transacciones| A
    G[Grafana OSS] -->|consulta PromQL| P
    G -->|FIRING y RESOLVED| T[Grupo de Telegram]
```

## Ejecutar localmente

Se requiere Python 3.13, Docker con Compose v2 o posterior y acceso a los registros de imágenes. En Linux, ejecuta los comandos con un usuario normal que tenga acceso al motor de Docker.

```text
python -m pip install -r requirements.txt
python scripts/init_lab.py
docker compose up -d --build
docker compose ps
```

El inicializador solicita contraseñas de laboratorio para los usuarios `cliente` y `admin`, guarda hashes scrypt, genera las claves de firma y crea `.env`. La contraseña inicial de Grafana está en `GRAFANA_ADMIN_PASSWORD` de ese archivo. Usa `admin` para entrar a Grafana. En una instalación con el volumen de Grafana existente, se conserva la contraseña de su base de datos.

| Componente | Acceso local | Uso |
| --- | --- | --- |
| Identidad | `127.0.0.1:8081` | `POST /auth/login` emite un JWT de 10 minutos. `GET /auth/verify` verifica el Bearer y devuelve sus claims principales. |
| Transacciones | `127.0.0.1:8082` | `GET /api/pagos` requiere un JWT válido. `POST /api/error` requiere el rol `admin` y una simulación habilitada. |
| Prometheus | `127.0.0.1:9090` | Ambos servicios deben aparecer con estado `UP` en **Status → Targets**. |
| Grafana | `127.0.0.1:3000` | Paneles de peticiones, 401/403, 500 y latencia p95. |

El JWT contiene `sub`, `role`, `iss`, `aud`, `iat` y `exp`. La API recibe solo la clave pública. Los fallos de autenticación generan 401 y un cliente autenticado que intente ejecutar la simulación recibe 403. Los colectores exponen contadores por servicio, ruta y código e histogramas de latencia.

## Activar avisos de Telegram

1. Crea un bot con **@BotFather** y añádelo al grupo privado de pruebas. Envía al grupo `/start@nombre_del_bot` para que el asistente pueda encontrar el grupo.
2. Ejecuta `python scripts/connect_telegram.py` en el host donde corre el laboratorio. Escribe el token en la entrada oculta, verifica el nombre del grupo y confirma. En EC2 usa `sudo python3 /opt/index-zero-lab/index-zero/scripts/connect_telegram.py`.
3. Comprueba el punto de contacto con **Alerting → Contact points → Telegram Index Zero → Test**. Para cambios posteriores en el stack con Telegram, usa los dos archivos Compose.

```text
docker compose -f docker-compose.yml -f docker-compose.telegram.yml up -d --build
```

El archivo adicional provisiona el punto de contacto, la plantilla, el envío de recuperaciones y la política para alertas críticas de este proyecto. Alternativamente, si la interfaz bloquea el botón **Test** para puntos provisionados, usa una ejecución de prueba de las reglas y comprueba el mensaje en Telegram. Mantén `.env`, `.secrets/`, tokens JWT y datos privados fuera de GitHub y de las capturas.

| Alerta | Condición Grafana | Notificación |
| --- | --- | --- |
| Disponibilidad | Más de 5 respuestas 500 del servicio de transacciones en 1 minuto | Crítica. Indica servicio, incidente, estado y valor observado. |
| Identidad | Más de 10 respuestas 401/403 por servicio en 1 minuto | Crítica. Indica servicio, incidente, estado y valor observado. |

Prometheus recolecta cada 5 s y Grafana evalúa cada 10 s. Las reglas usan `increase(...[1m])`, que estima la variación a partir de muestras. Prometheus necesita al menos dos muestras para calcularla. El valor del aviso puede tener decimales.

## Validar los escenarios

1. Espera al menos un minuto con ambos targets `UP`. Abre el tablero y el historial de alertas.
2. Ejecuta los tres escenarios por separado. Deja que cada alerta vuelva a Normal antes del siguiente escenario. Para el escenario operativo, cambia `ENABLE_INCIDENTS=1` en `.env` y vuelve a ejecutar el mismo comando `docker compose ... up -d` con el que levantaste el stack.

```text
python scripts/simulate.py normal
python scripts/simulate.py seguridad
python scripts/simulate.py operativo
```

- **Flujo normal.** Inicio de sesión, verificación y lectura de pagos con HTTP 200.
- **Incidente de seguridad.** 15 respuestas 401 con un token fijo inválido en la API local. Espera el aviso FIRING y después RESOLVED.
- **Incidente operativo.** 8 respuestas 500 controladas con el usuario `admin`. Espera FIRING y después RESOLVED. El servicio permanece disponible para la siguiente petición válida.

Los eventos salen de la ventana al cabo de aproximadamente un minuto sin nuevas respuestas de ese tipo. El intervalo de evaluación y la agrupación pueden añadir demora. Registra la hora y la zona horaria de las capturas. Vuelve a poner `ENABLE_INCIDENTS=0` tras la demostración.

## Despliegue en la cuenta autorizada

El entorno del curso se desplegó en **AWS-maflores** (`158709926622`), región `us-east-2`, con el perfil `aws-laboratorio`. La instancia se llama `index-zero-lab`. Si vas a reproducirlo en otra cuenta, verifica el perfil y la región con STS antes de crear recursos.

1. Revisa en AWS la cobertura de la instancia, el volumen y el egreso elegido. Lanza una EC2 Linux x86-64 en la región autorizada con espacio suficiente para las imágenes y volumen raíz cifrado. Usa una instancia capaz de ejecutar cuatro contenedores y confirma que esté cubierta por el plan. Para una instalación con Docker y PyJWT, verifica también que Python 3.13 esté disponible o usa un entorno virtual de Python compatible con las dependencias.
2. Asocia un perfil de instancia con acceso de Systems Manager. Mantén el Security Group sin puertos entrantes y habilita salida HTTPS para SSM, el registro de imágenes y Telegram. Comprueba que SSM Agent esté en línea antes de continuar.
3. Copia el código fuente a la instancia por un canal autenticado, como SCP sobre Session Manager. Instala Docker y Compose según la guía oficial para la distribución. Genera las claves y las credenciales dentro de la instancia como usuario normal. Si usas un `umask` restrictivo para extraer el archivo, da permisos de lectura a los archivos de `observability/` y de recorrido a sus directorios para los usuarios internos de los contenedores. Levanta el stack igual que en local.
4. Usa Session Manager para una sesión de shell y para redirigir el puerto de Grafana. Ejecuta los escenarios desde la instancia. Los cuatro puertos del stack se publican solo en loopback.

```text
aws ssm start-session --target i-REEMPLAZAR --region REGION_AWS --profile PERFIL_AUTORIZADO --document-name AWS-StartPortForwardingSession --parameters portNumber=3000,localPortNumber=3000
```

Desde esa misma máquina local, abre `http://127.0.0.1:3000`. Para el informe, registra el ID de EC2, la región, el Security Group, los cuatro servicios activos, las dos reglas y las notificaciones de Telegram con hora.

Usa `docker compose down` con los mismos archivos de la ejecución cuando termine el laboratorio. Para detener los cargos de AWS cuando ya no se necesite la demostración, revisa aparte el estado de EC2, los volúmenes y cualquier IP pública asociada.

## Referencias

- [Grafana Alerting y provisión por archivos](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/)
- [Punto de contacto de Telegram](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/integrations/configure-telegram/)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [Sesiones y reenvío de puertos de AWS Systems Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html)
- [Instalación de Docker Engine](https://docs.docker.com/engine/install/)
