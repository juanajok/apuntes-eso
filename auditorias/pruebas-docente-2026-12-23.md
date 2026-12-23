# Pruebas de claridad para docentes · 23 de diciembre de 2026

Recorrido con cuentas e IA simuladas en Chromium, a 1280 y 390 px. No participaron docentes reales.

## Corregido (prueba: `tests/navegador_docente.py`)

- La ventana de aprobación mostraba la palabra «null».
- «Abrir Mis cuentas» daba un error de título en lugar de abrir las cuentas.
- Ayudas y avisos quedaban pegados al campo siguiente.
- «Mis cuentas» y la bienvenida: rediseño completo (spec 005, prueba `tests/navegador_cuentas.py`).
- Clave de API: servicio sin preseleccionar, opción de mostrar la clave y ayuda para elegir modelo.
- «Nuevo con IA»: dos secciones, datos opcionales plegados y pagos ocultos si no hay claves (spec 010).
- Página del apunte: «Qué hacer ahora», aprobación junto a las descargas, archivos técnicos plegados y una pregunta que explica cada control (spec 010).
- Ayuda: siete preguntas breves con acceso directo (spec 010).
- «Mis apuntes» vacío: botón para crear el primero (spec 010).
- Editor: explicación de los símbolos presentes en el texto (spec 010).

## Pendiente

1. **Editor**: sigue sin edición visual (UX-23).
2. **Sin comprobar**: contraste de colores, lector de pantalla, Safari, cuentas reales y uso por docentes.
