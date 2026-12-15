# SGC-Med – Backend API

Backend académico para el **Sistema de Gestión de Citas para un Consultorio Médico (SGC-Med)**. Proyecto estructurado conforme a la SRS T02.01 y a la SDD T02.02: monolito modular, API REST versionada y separación de responsabilidades en modelo, repositorio, servicio y controlador.

## Tecnologías

- Python 3.11 o superior
- FastAPI y OpenAPI 3.1 (Swagger UI en `/docs`)
- SQLAlchemy 2 y base de datos relacional
- SQLite para ejecución local; PostgreSQL para ejecución con Docker Compose
- Argon2 para almacenar contraseñas mediante hash con sal
- PyJWT para tokens de acceso
- ReportLab y OpenPyXL para exportaciones PDF/XLSX

## Ejecutar localmente

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Abrir `http://127.0.0.1:8000/docs`. El archivo `.env.example` contiene valores de desarrollo. Cambie `SECRET_KEY` y `ADMIN_PASSWORD` antes de publicar el servicio. El usuario inicial se crea al arrancar por primera vez:

- usuario: `admin`
- contraseña inicial: `Admin123456`
- perfil: `Administrador`

Cambie la contraseña desde la gestión de credenciales antes de utilizar datos reales. No cargue información clínica real en este entorno de demostración.

## Ejecutar con PostgreSQL y Docker

```bash
docker compose up --build
```

El servicio se publica en el puerto 8000. Cambie las contraseñas y secretos de `docker-compose.yml` para cualquier despliegue real. Configure HTTPS/TLS en un proxy inverso (por ejemplo, Nginx o Traefik) y cifrado del volumen/base de datos a nivel de infraestructura.

## Arquitectura

```text
app/
  controllers/   # Endpoints HTTP y control de acceso
  services/      # Reglas de negocio y transacciones
  repositories/  # Consultas y acceso a persistencia
  models.py      # Entidades SQLAlchemy / modelo de datos
  schemas.py     # Validación de entrada y salida
  security.py    # Hash Argon2, JWT y RBAC
  database.py    # Sesiones y conexión relacional
```

## Servicios principales

| Módulo | Endpoints de referencia | Funcionalidad |
|---|---|---|
| Autenticación | `POST /api/v1/auth/login` | Token JWT, bloqueo tras cinco intentos fallidos y expiración por inactividad |
| Usuarios | `/api/v1/auth/users` | Alta, consulta, actualización e inactivación; perfiles Administrador, Médico, Recepción y Contador |
| Pacientes | `/api/v1/patients` | Registro, búsqueda por identificación/apellidos, actualización, consentimiento y terceros de facturación |
| Colaboradores | `/api/v1/doctors` | Médicos, especialidades, calendarios y excepciones |
| Citas | `/api/v1/appointments` | Agenda, validación de horario, prevención de cruces, reprogramación y cancelación |
| Consultas | `/api/v1/consultations` | Consulta clínica, adendas, prescripciones y órdenes médicas |
| Certificados | `POST /api/v1/certificates` | Emisión con secuencia anual |
| Ingresos y egresos | `/api/v1/invoices`, `/api/v1/expenses`, `/api/v1/journal` | Comprobantes, caja y asiento contable equilibrado dentro de una operación de base de datos |
| Reportes | `/api/v1/reports` | Libro Diario e informes de comprobantes PDF/XLSX; historia clínica PDF |
| Servicio externo | `GET /api/v1/pacientes/{cedula}/citas` | Citas agrupadas en atendidas, canceladas y pendientes; requiere token Bearer |

## Autenticación

En Swagger, ejecute `POST /api/v1/auth/login` y copie `access_token`. Use el botón **Authorize** e introduzca `Bearer <token>`. Las rutas aplican perfiles según la operación. El token caduca a los 15 minutos y la sesión se rechaza cuando supera 15 minutos sin actividad.

## Configuración inicial contable

Se crean cuentas demostrativas `1.1.01` (Caja general), `4.1.01` (Ingresos por servicios) y `5.1.01` (Gastos operativos). La emisión de comprobantes genera una transacción de caja y un asiento con Debe = Haber. El IVA inicial es 15 % y se modifica en `/api/v1/configuration/parameters` con la clave `iva_rate`, sujeto a la tasa vigente que configure el consultorio.

## Tareas programadas y respaldo

- Recordatorios: configure SMTP en `.env` y ejecute `python -m scripts.run_reminder_scheduler`. El planificador revisa cada cinco minutos; el intervalo de anticipación se lee de `reminder_hours`.
- Respaldo SQLite: `python -m scripts.backup_sqlite`. Crea una copia y elimina respaldos con más de 30 días. En PostgreSQL programe `pg_dump` y una política de retención equivalente.

## Pruebas

```bash
python -m pytest -q
```

Las pruebas incluidas cubren validación de cédula, hash de contraseñas, rechazo de citas solapadas, historial de reprogramación y balance del asiento contable. La cifra global de cobertura del 70 % de la lógica de negocio debe medirse y ampliarse antes de declarar cumplido RNF-MAN-01.

## Alcance y restricciones conocidas de esta versión académica

Esta versión implementa una base funcional de los flujos principales y expone documentación OpenAPI. Antes de considerarla apta para producción deben completarse y probarse: integración real con el SRI (requiere credenciales y especificación de ambiente), despliegue HTTPS/TLS, cifrado en reposo a nivel de infraestructura, pruebas de carga de 30 usuarios y 50 000 pacientes, política de respaldo y recuperación con PostgreSQL, validación completa de todos los campos tributarios, y asociación explícita entre cuentas de usuario y registros de médicos para limitar cada operación al profesional autenticado. La generación de PDF está incluida para historia clínica, certificados, prescripciones, órdenes, Libro Diario y resumen de comprobantes.

No usar datos personales o clínicos reales en el entorno local de demostración.
