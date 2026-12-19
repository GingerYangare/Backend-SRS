# Distribución de tareas y seguimiento

Registrar estas actividades como Issues en GitHub Projects. Cada integrante debe asignarse las tareas correspondientes, realizar commits propios y solicitar revisión del otro integrante.

| Responsable | Issue / componente | Evidencia esperada |
|---|---|---|
| Paz Mera Ricardo | Autenticación, usuarios, perfiles y configuración | Endpoints de login y administración; pruebas de bloqueo, expiración y RBAC. |
| Paz Mera Ricardo | Plan de cuentas, ingresos, egresos y asiento automático | Comprobante y movimiento de caja con Debe = Haber; prueba de reverso. |
| Yangare Ginger | Pacientes, consentimiento, historial y terceros | CRUD, validación de cédula y bitácora; pruebas de duplicidad y consentimiento. |
| Yangare Ginger | Colaboradores, horarios, citas y API por cédula | Calendarios, excepciones, solapamientos, reprogramación y token. |
| Yangare Ginger | Consultas, prescripciones, órdenes, certificados y reportes | Servicios clínicos, documentos PDF e informes PDF/XLSX. |
| Ambos | Integración, pruebas, documentación y revisión de IA | Pull requests revisados, ejecución de `python -m pytest -q`, README y anexo de IA. |

## Convención sugerida de commits

- `feat(pacientes): registrar y validar pacientes`
- `feat(citas): validar disponibilidad y solapamientos`
- `feat(contabilidad): registrar asiento equilibrado`
- `test(api): agregar pruebas de reglas de negocio`
- `docs(readme): documentar ejecución y endpoints`

La tabla es una asignación inicial para coordinar el trabajo. La contribución individual solo queda demostrada cuando cada integrante registra sus cambios en el repositorio remoto.
