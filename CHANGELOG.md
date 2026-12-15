# Registro de cambios

## En preparación para publicación

- Se tiparon las respuestas de usuarios y se filtraron las entradas de los errores de validación.
- Se añadieron sesiones revocables, cookies HttpOnly para web, validación de claims JWT y límites de acceso en el login.
- Se validaron importes, estados, campos obligatorios y rangos de búsqueda. Las cuentas duplicadas devuelven 409.
- Alembic adopta el esquema anterior, convierte precios a `NUMERIC(14,2)` y agrega restricciones de integridad.
- La interfaz de inventario y usuarios usa páginas del servidor. El panel recibe estadísticas agregadas de PostgreSQL.
- Las fotografías validan el contenido decodificado y usan un bloqueo por vehículo, un índice de portada única y una cola de limpieza.
- Se añadieron comprobaciones de salud, arranque Docker sin privilegios y pruebas con PostgreSQL y servicios simulados.
- Se actualizaron Pillow y dnspython y se añadieron Ruff y auditoría de dependencias a CI.
- Se actualizaron la guía de instalación, las capturas y la documentación de auditoría y entrevistas.
