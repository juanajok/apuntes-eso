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

## Segunda batería (misma fecha)

Once recorridos con cuentas e IA simuladas y revisión automática con axe-core 4.14 (WCAG 2.2 AA y buenas
prácticas) en unas 30 pantallas, a 1280, 640, 390 y 320 px.

Sin fallos: contraste de los textos que axe pudo medir, desbordes, orden y visibilidad del foco, uso solo con
teclado, doble clic, títulos raros, permiso y bloqueo de pagos.

Corregido (prueba: `probar_imprevistos` en `tests/navegador_docente.py`):

- La respuesta pegada de Gemini o Claude se perdía al pulsar Escape.
- El formulario y el editor se perdían al recargar, sin aviso.
- Tras un corte de conexión, el progreso no se reanudaba.
- Aprobar en dos pestañas mostraba un error confuso.
- Los nombres de archivo perdían las letras con tilde («la-c-lula»).
- El error de sesiones salía lejos del campo.
- Si fallaba la cuota o la sesión, no se decía qué hacer.
- Dos botones no eran accesibles por voz con su texto visible.

Añadido después: archivar y recuperar apuntes (`probar_archivo` y `test_experiencia.py`).

## Pendiente

1. **Avisos técnicos**: «matriz determinista de respaldo» (`scripts/brain.py`) llega al docente.
2. **Texto al 200 % en móvil de 390 px**: la barra de pasos sobresale unos 20 px.
3. **Editor**: sigue sin edición visual (UX-23).
4. **Sin comprobar**: lector de pantalla real, Safari, cuentas reales y uso por docentes.
