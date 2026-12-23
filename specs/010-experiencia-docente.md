# 010 · Experiencia docente: edición, versiones y confianza

Criterios de aceptación surgidos de las pruebas de usuario masivas de
diciembre de 2026. El detalle de los recorridos y de los hallazgos que quedan
pendientes está en `auditorias/pruebas-usuario-masivas.md`.

## Edición segura

1. Editar un apartado y guardar conserva una línea en blanco antes del
   siguiente encabezado `##`. Si el texto de un apartado no termina en salto de
   línea, la unión de secciones lo normaliza; nunca se pega el siguiente
   encabezado al final del apartado anterior.
2. Guardar sin haber modificado el texto se rechaza con un mensaje claro, sin
   crear una versión, sin llamar a los jueces y sin consumir cuota. El botón de
   guardar permanece deshabilitado mientras no haya cambios.
3. Cerrar el editor con cambios sin guardar pide confirmación. Cancelar
   conserva el texto; aceptar lo descarta.
4. «Corregir este apartado» busca el hallazgo en los títulos `##` y `###` (sin
   distinguir mayúsculas ni tildes, y sin confundir «Evaluación» con
   «Autoevaluación»). Si no encuentra una coincidencia, avisa y abre el texto
   completo en lugar de preseleccionar la primera sección en silencio. El
   botón incluye el apartado en su nombre accesible, que empieza por el texto
   visible.
5. El selector de apartados se reconstruye al editar encabezados `##` en el
   texto completo, conserva la selección por título y no muestra secciones
   desincronizadas.
6. Los errores al guardar (sintaxis no permitida, trabajo en curso, etc.) se
   muestran en el propio diálogo con `role="alert"`, reciben el foco y se
   desplazan a la vista. El mensaje de sintaxis no permitida identifica la
   línea afectada.
7. Si la revisión o la edición usa servicios de pago, el botón que inicia la
   operación permanece deshabilitado hasta marcar el permiso de gasto. Tras
   completar una revisión, continuación o edición con pago, la casilla
   «Bloquear los servicios de pago» vuelve a quedar marcada.

## Versiones y aprobación

1. Solo la última versión de cada trabajo puede aprobarse. Intentar aprobar una
   versión anterior devuelve un error y la interfaz no ofrece el botón de
   aprobación para esas versiones; indica que hay una versión más reciente.
2. La ficha de un trabajo muestra «Versión N de M» y si es la última o una
   versión anterior. La biblioteca marca las versiones anteriores de la misma
   familia.
3. «Reintentar» o «Volver a configurar» desde una versión crea una nueva
   versión enlazada a ella (`anterior`), no un trabajo suelto. El formulario
   informa de que se creará una versión nueva antes de enviar.
4. «Pasar los siete controles con IA» explica si va a repetir una revisión ya
   existente y que ello crea otra versión y consume consultas. Mantiene la
   revisión de un texto guardado sin cambiar el texto.
5. La confirmación de aprobación muestra enlaces a Word y PDF, resume que los
   siete controles están superados y el estado de la revisión docente, exige
   marcar que el docente ha abierto y comprobado los documentos y ofrece
   cancelar.
6. En móvil, el estado y los dictámenes aparecen antes que las acciones. El
   botón de aprobar no queda por encima de las evidencias.
7. «Qué hacer ahora» abre la página de la versión más reciente y resume la
   situación en una frase y hasta tres pasos. Solo nombra botones visibles en
   ese estado. No aparece mientras se prepara el apunte ni en versiones
   anteriores. En móvil incluye un enlace a los documentos.
8. «Aprobar esta versión» y «Registrar mi revisión de páginas» van justo
   después de las descargas. El QMD y el informe están plegados en «Archivos
   técnicos».
9. Cada uno de los siete controles lleva debajo la pregunta que responde.

## Calidad y revisión docente

1. El panel «Calidad de los apuntes» cuenta la primera versión de cada trabajo
   que se aprobó o recibió una revisión docente. Si la primera versión
   aprobada o auditada es posterior, se cuenta esa; las revisiones posteriores
   no se cuentan. Se actualiza al registrar una revisión sobre la versión que
   corresponde, sin depender de que sea la primera que superó los controles.
2. El diálogo de revisión docente explica la regla anterior y advierte de que
   una revisión no independiente se guarda en la ficha pero no cuenta en la
   tasa. Si la versión ya estaba aprobada, advierte de que marcar un error
   importante retira la aprobación.
3. La ficha indica si la revisión docente es independiente y si cuenta para la
   tasa.

## Biblioteca y navegación

1. La búsqueda por texto normaliza tildes, mayúsculas, ordinales y separadores,
   y exige que aparezcan todos los términos escritos: «4 ESO», «Física 3º ESO»
   y «Biología 4º ESO» encuentran las versiones correspondientes.
2. Al abrir un trabajo desde «Mis apuntes», la barra marca «Mis apuntes» como
   página actual; al crearlo desde el formulario, marca «Crear apunte».
3. El indicador «En curso · N» tiene nombre accesible, está deshabilitado
   cuando N es 0 y abre el trabajo cuando hay uno activo.
4. Los estados de la biblioteca distinguen con texto y color los casos que
   requieren acción. Las versiones anteriores llevan su etiqueta.
5. «Archivar este apunte» oculta de la lista un trabajo con todas sus versiones,
   sin borrar archivos ni cambiar su estado ni la medición de calidad. No pide
   confirmación porque se puede deshacer. No se ofrece mientras hay una versión
   en curso.
6. El filtro «Archivados (N)» los muestra y «Recuperar este apunte» los devuelve
   a la lista. Si una búsqueda coincide con apuntes archivados, se indica. Crear
   una versión nueva a partir de un apunte archivado también lo recupera.

## Formulario, fuentes y costes

1. En «Nuevo con IA» sin cuentas, la vía manual (Gemini o Claude en otra
   pestaña) está disponible como opción visible y no obliga a configurar una
   cuenta. En «Del catálogo» sin temas, el formulario pasa a «Nuevo con IA» y
   explica que no hay apuntes preparados, sin mostrar a la vez la promesa de
   copiar un tema inexistente.
2. Los criterios de la programación se validan por línea. Las líneas sin
   formato `código texto` se señalan con su número y no se envían como si
   fueran criterios utilizable; cambiar de etapa, materia o curso limpia el
   filtro del temario para que no oculte «Tu programación».
3. El resultado y el resumen indican la programación del centro cuando se ha
   aportado y distinguen «todas las fuentes marcadas» del recuento de sitios
   consultados.
4. El selector de sitios recomendados muestra cuántos hay marcados y permite
   marcar todos, desmarcar todos o quedar solo con el currículo.
5. La búsqueda del temario da feedback del número de propuestas y Enter elige
   la única coincidencia si la hay.
6. El aviso de coste distingue una suscripción (sin cargo por consulta desde
   Aula Clara, consume cuota del plan) de una API de pago (cargo posible y
   coste estimado si hay tarifas). No muestra «coste desconocido» cuando no
   hay APIs de pago involucradas. El botón distingue «Redactar y revisar texto»
   cuando no hay revisión de páginas.
7. Una API de pago configurada y bloqueada explica en el bloque de pagos que no
   aparece en los selectores mientras «Bloquear los servicios de pago» esté
   marcado, y ofrece autorizarla y seleccionarla en un clic. El selector de
   páginas indica que los servicios de solo texto (como DeepSeek) no se ofrecen
   para revisar imágenes y que se puede elegir «Yo revisaré las páginas» para
   obtener un borrador.
8. Mientras un trabajo está activo, la sección de fuentes no presenta estados
   falsos: indica que se están consultando o permanece oculta hasta tener el
   resultado.
9. Las fases del progreso distinguen la comprobación local del QMD de la
   revisión con jueces y no prometen comprobaciones de IA antes de lanzarlas.
10. El foco vuelve al control que abrió el diálogo al cerrarlo. Si la bienvenida
    se abrió sola, al cerrarla el foco pasa a un control útil del formulario.
11. La barra fija móvil no tapa el control enfocado al desplazarse ni el
    contenido del formulario; el formulario reserva margen inferior para ella.
    Los bordes de los campos tienen contraste suficiente y los controles
    táctiles principales alcanzan al menos 44 px.

### Imprevistos (23 de diciembre de 2026)

1. Recargar o cerrar la pestaña con texto escrito en el formulario, el editor o
   el recuadro de la respuesta pide confirmación. Cerrar la ventana de Gemini o
   Claude con una respuesta pegada también.
2. Las sesiones no válidas se explican junto al campo, que recibe el foco, y no
   se envían.
3. Tras un corte de conexión, la consulta se reintenta cada cinco segundos. El
   aviso desaparece al recuperarla y no se repite ni mueve la página.
4. Si la versión ya se aprobó en otra pestaña, se muestra ese estado.
5. Si no se creó el apunte, el primer paso de «Qué hacer ahora» depende del
   motivo: cuota, sesión u otro.
6. Los nombres de los archivos descargados conservan las letras con tilde, sin
   la tilde («la-celula»).

### Ayuda, biblioteca vacía y editor (23 de diciembre de 2026)

1. «Ayuda» muestra ocho preguntas plegadas con respuestas breves. Las que
   remiten a otra pantalla incluyen un acceso directo, que cierra la ayuda y
   lleva el foco al título de destino.
2. «Mis apuntes» sin apuntes ofrece «Crear mi primer apunte» y oculta los
   filtros, el recuento y la medición de calidad.
3. El editor incluye «¿Qué significan los símbolos del texto?», plegado. Solo
   explica los símbolos presentes en el apartado visible, o en el texto completo
   si está abierto, y advierte de los que no se deben borrar.

### Formulario por secciones (23 de diciembre de 2026)

1. El formulario tiene dos secciones: «1. Qué apunte quieres» y «2. Quién lo
   escribe y lo revisa» («2. Quién lo revisa» en «Del catálogo»).
2. En «Nuevo con IA» quedan a la vista el curso, el tema, el enfoque y las
   sesiones. Indicaciones, materiales y criterios están plegados en
   «Personalizar el apunte (opcional)». El resumen indica cuántos datos se han
   añadido, y el bloque se abre al reutilizar un apunte que los tenga.
3. Los criterios de la programación, obligatorios en algunas optativas, siempre
   quedan a la vista.
4. «Bloquear los servicios de pago» solo aparece si hay alguna clave de API. Sin
   claves, el bloqueo sigue activo aunque no se muestre.
5. La vía manual se ofrece en el resumen solo cuando falta una cuenta. En los
   demás casos está en «Prefiero usar Gemini o Claude manualmente».

## Revisión docente de páginas

La revisión de páginas hecha por el docente se registra desde la ficha y
cuenta como control de Presentación. Sus criterios están en
[011-revision-paginas.md](011-revision-paginas.md).

## Pre-revisión y comprobaciones

La ficha muestra, plegadas en «Detalle de las comprobaciones previas», la
pre-revisión separada («Primera lectura de la IA»: hallazgos y si se corrigieron
antes de los jueces) y las comprobaciones deterministas («Comprobaciones
automáticas»: verificado y pendiente de valoración), además del presupuesto de
alcance. Si hay avisos, el bloque plegado lo indica. Sus criterios están en
[013-control-previo-y-alcance.md](013-control-previo-y-alcance.md).

## Originalidad no comprobada

Cuando no hay fuentes adecuadas para comparar, Originalidad se muestra como
«No comprobada · No había fuentes adecuadas para comparar», sin nota ni
«Superado», y no impide revisar ni aprobar si el resto de controles está
superado. Sus criterios están en
[012-originalidad-no-comprobada.md](012-originalidad-no-comprobada.md).

## Asistente portátil

El asistente portátil conserva sus propios criterios en
[003-asistente.md](003-asistente.md), incluida la coherencia del modo QMD con
el contrato de la aplicación.

## Verificación

- `tests/test_experiencia.py`: reglas de aprobación, versión, edición sin
  cambios y recuento de calidad.
- `tests/navegador_ux.py`: recorridos de edición, versiones, biblioteca,
  formulario, progreso, foco y móvil con servidor temporal y proveedores
  simulados.
- `tests/navegador_aula.py`, `tests/navegador_cuentas.py`,
  `tests/navegador.py` y `tests/asistente.mjs`: flujos existentes y del
  asistente portátil.
- `python scripts/validar.py` y `python -m unittest discover -s tests -v`.
