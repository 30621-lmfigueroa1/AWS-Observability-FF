# Sistema distribuido en AWS con observabilidad

Avance de Sistemas Distribuidos · Universidad de las Fuerzas Armadas ESPE  
Avance del 11 de diciembre de 2026

El proyecto representa dos servicios de una fintech. El servicio de identidad autentica al usuario y emite un JWT. La API de transacciones valida la firma, la vigencia y el rol antes de permitir el acceso. El avance se ejecuta en local con Docker Compose. La API devuelve un pago de demostración.

## Qué incluye el avance

- Servicio de identidad propio con JWT firmado con HS256 y dos roles: `cliente` y `admin`.
- API con una consulta de pagos protegida y una ruta de fallo simulado para el rol `admin`.
- Métricas HTTP de ambos servicios en Prometheus. El tablero de Grafana muestra peticiones por segundo, respuestas 401/403, errores 500 y latencia p95.
- Un script de configuración local y un script para verificar el flujo completo.

```mermaid
flowchart LR
    U[Usuario de prueba] -->|Credenciales| I[Servicio de identidad]
    I -->|JWT| U
    U -->|JWT Bearer| A[API de transacciones]
    P[Prometheus] -->|Scrape| I
    P -->|Scrape| A
    G[Grafana] -->|Consultas| P
```

## Cómo ejecutarlo

Se necesita Docker con Compose y Python 3. En Windows, abre Docker Desktop antes de ejecutar los comandos. Puedes usar `py` si `python` no está disponible.

Ejecuta estos comandos desde la carpeta del proyecto.

```bash
python scripts/configurar.py
docker compose up --build -d --wait
docker compose ps
```

El primer comando genera el archivo local `.env` con credenciales de demostración. Para entrar a Grafana usa `admin` y la contraseña del campo `GRAFANA_ADMIN_PASSWORD`. El archivo `.env.example` documenta las variables del proyecto.

## Cómo verificarlo

1. Abre [Prometheus Targets](http://127.0.0.1:9090/targets) y confirma que `identidad` y `transacciones` están en estado **UP**. Espera a que Prometheus obtenga un par de muestras para que el tablero pueda calcular las tasas.
2. Ejecuta `python scripts/probar_avance.py`. El script comprueba el inicio de sesión y la validación del JWT, consulta pagos con acceso válido, verifica las respuestas `401` y `403`, genera un `500` controlado y comprueba el formato de las métricas de ambos servicios.
3. Abre el [tablero de Grafana](http://127.0.0.1:3000/d/aws-obs-avance/sistema-distribuido-observabilidad). El tablero actualiza sus paneles cada cinco segundos. Los de errores y latencia calculan sus valores sobre el último minuto.

| Servicio | Ruta | Resultado |
| --- | --- | --- |
| Identidad · puerto 8080 | `POST /auth/login` | Recibe los campos JSON `usuario` y `password`. Devuelve el JWT si las credenciales son válidas. |
| Identidad · puerto 8080 | `GET /auth/verify` | Valida el JWT recibido como `Authorization: Bearer <token>`. |
| Transacciones · puerto 8081 | `GET /api/pagos` | Devuelve el pago de demostración a clientes y administradores autenticados. |
| Transacciones · puerto 8081 | `POST /api/error` | Devuelve un 500 controlado para el administrador cuando `SIMULAR_ERROR=1`. |
| Ambos servicios | `GET /metrics` | Expone contadores por ruta y estado HTTP, y un histograma de latencia. |

Para detener el entorno, ejecuta `docker compose down`. Los datos de Grafana y Prometheus se conservan en los volúmenes de Compose.

## Pendiente para la entrega final

- Desplegar los servicios y la observabilidad en AWS con los puertos necesarios.
- Configurar las reglas de alerta y el contacto de Telegram en Grafana.
- Validar el disparo y la recuperación de los incidentes y preparar el informe técnico con las evidencias.
