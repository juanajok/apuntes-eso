# Sesiones simuladas de experiencia docente

Fecha: 18 de diciembre de 2026.

Tres subagentes realizaron recorridos independientes representando perfiles de Primaria, ESO y Bachillerato. Se usaron navegador y cuentas simuladas, con servidores temporales. Las respuestas de IA también eran simuladas. El Word y el PDF del recorrido de ESO se generaron realmente. Los perfiles son hipótesis, no personas ni testimonios, y no permiten medir tasas de éxito de docentes reales.

## Perfil de Primaria

Una docente simulada con poca experiencia informática recorrió la conexión de cuentas en Chromium. La prueba automatizada completó el asistente de cuenta.

Señaló posibles dificultades al decidir qué producto acepta la cuenta del colegio, al interpretar el coste desconocido y al escoger entre formulaciones curriculares largas. Son hipótesis de comprensión que requieren contraste con docentes.

## Perfil de ESO

Un docente simulado de ciencias seleccionó Física y Química de 3.º, un tema y fuentes. La prueba en Chromium completó la generación de Word y PDF, la revisión de siete dimensiones con respuestas simuladas, la revisión posterior y la aprobación.

Se confirmó por inspección de código que la primera búsqueda selecciona un máximo de tres páginas entre todos los sitios marcados. El texto «se consultarán los sitios marcados» podía hacer pensar que se consultaban todos. Se ha cambiado para indicar que se buscan páginas relacionadas y que se consultan hasta tres en esa primera búsqueda. Una ampliación posterior por un hallazgo de rigor puede recuperar más páginas. La interfaz muestra después las páginas efectivamente utilizadas.

## Perfil de Bachillerato

Una docente simulada recorrió la aplicación a 320 × 750 píxeles, sin cuentas configuradas. En Bachillerato, Historia de España, buscó «hispania» y eligió «La Hispania romana». El botón de configuración abrió el diálogo de cuentas, Escape devolvió el foco al botón y pudo abrir Mis apuntes.

Se reprodujo un desbordamiento horizontal: la barra móvil imponía un ancho mínimo superior al de la pantalla. Se ha corregido el ancho de la columna y de la barra. La repetición exacta midió 320 píxeles de pantalla y 320 píxeles de ancho total, sin elementos visibles fuera de la pantalla. Se ha añadido el caso a la prueba de navegador para evitar regresiones.

## Qué queda por contrastar

- La compatibilidad de planes educativos con cada proveedor y las instrucciones que ofrece el centro.
- La comprensión del coste, las fuentes y las valoraciones de IA por docentes reales.
- El tiempo necesario para terminar cada tarea y los errores que las personas cometen sin ayuda.
- El uso con lectores de pantalla, reconocimiento de voz y otras tecnologías de apoyo.
- El resultado pedagógico de apuntes generados con cuentas reales y revisados por especialistas.

Los perfiles simulados pueden detectar problemas de flujo y contradicciones observables. Sus opiniones no constituyen una prueba de usabilidad con docentes ni acreditan accesibilidad o calidad pedagógica.
