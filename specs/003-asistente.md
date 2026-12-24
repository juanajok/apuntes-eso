# 003 · Asistente para docentes

## Base

1. Un solo HTML funciona desde disco, sin cuenta, dependencias externas ni servidor.
2. El formulario ofrece únicamente combinaciones válidas de asignatura y curso.
   Se puede elegir un tema del catálogo o escribir uno propio. El ejemplo se
   puede sustituir y el contexto personal se borra al reiniciar.
3. Una vista previa explica qué se pedirá a la IA. La petición completa
   contiene criterios del grupo, objetivos, andamiaje, DUA y soluciones.
   El modo habitual entrega texto para clase. La opción de integración usa
   el contrato de redactar con entrada estándar.
4. Copiar, seleccionar manualmente o descargar la petición es posible sin
   enviarla a terceros. Tras copiar se explica el siguiente paso.
5. Con teclado y en móvil deben estar disponibles las mismas operaciones.

## Criterios de aceptación de la revisión UX (P01-P15)

### P01/P02 · Mensaje QMD coherente y completo

- El mensaje con «Preparar la respuesta para el generador QMD» no incluye las
  frases del modo Word que contradicen el contrato: ni «Cierra con un resumen
  visual, … Autoevaluación … Soluciones razonadas al final», ni «rúbrica
  sencilla» fuera de la guía, ni «sin envolverlo en un bloque de código».
- No hay referencias a una «guía pedagógica adjunta» ni a «el programa» como
  si fueran piezas que viajan con el mensaje. La guía y la estructura se
  explican dentro del propio mensaje.
- El mensaje incluye la estructura obligatoria de `APUNTES.md`: secciones
  «Ficha de la unidad», «¿Qué vas a aprender?», «¿Qué necesitas recordar?»,
  gancho inicial, apartados con «Ejemplo resuelto», «Ejemplo a medias» con
  huecos `___`, «Error frecuente», ejercicios ●/●●/●●●, «Resumen visual»,
  «Lo esencial en 5 líneas», rúbrica de autochequeo y «Para ampliar».
- El mensaje incluye la ficha YAML completa que espera `scripts/redaccion.py`
  (`bloque`, `saberes_basicos`, `criterios_evaluacion`, `trazabilidad`, `dua`
  y `autoevaluacion` con 8-12 pares `id`/`pregunta`/`solucion`), pide un único
  bloque de código markdown y prohíbe escribir en el cuerpo «## Autoevaluación»
  o «## Soluciones», explicando que Aula Clara las monta antes de «Para ampliar».
- El mensaje enumera los **códigos permitidos del grupo** (todos los criterios
  oficiales del grupo, no solo los del tema guardado) y sus textos. Con un
  tema guardado se conservan además sus saberes de referencia.
- Si el grupo no tiene criterios (materia de programación del centro) y no se
  han pegado criterios, la opción QMD queda desactivada y no se genera mensaje
  QMD vacío de sentido. Si se pegan criterios con códigos, esos códigos pasan a
  ser los permitidos.
- El mensaje genérico (sin QMD) conserva su contrato de texto para Word.
- El mensaje se construye en el propio HTML. El campo `contrato` del catálogo
  (`prompts/redactor.md`) se conserva solo por compatibilidad con
  `scripts/actualizar_asistente.py --check` y no se inyecta en el mensaje.

### P03 · Relación con Aula Clara

- La interfaz distingue dos caminos explícitos: **solo chat** y **con Aula
  Clara**. El segundo explica que Word/PDF y los siete controles se hacen en
  Aula Clara, y que el mensaje de este asistente **no se importa solo** en
  «Nuevo con IA».
- No se afirma que «Abrir Aula Clara.sh» esté siempre «en esta misma carpeta».
  Se indica que el botón «Abrir Aula Clara» solo funciona en el equipo donde
  la app está arrancada (`127.0.0.1:8741`) y que, si el HTML está suelto o en
  el móvil, hay que usar el camino del chat.
- La ayuda describe cómo llevar una respuesta QMD a Aula Clara: modo asistido
  de «Nuevo con IA» («Prefiero usar Gemini o Claude manualmente») pegando la
  respuesta, o `--proveedor entrada`.

### P04 · Selector «Elegir del temario»

- El modal incluye un buscador que filtra por título sin distinguir
  mayúsculas, tildes ni espacios repetidos, y muestra cuántos temas coinciden.
- La cabecera del modal (título y botón Cerrar) permanece visible al desplazar
  listas largas; el cierre está siempre dentro del viewport en escritorio y
  móvil. El buscador también permanece visible al desplazarse.
- El tema actual se marca en la lista (`aria-current="true"`); al abrir, el
  foco va al buscador y, tras elegir o cerrar con Escape, vuelve a «Elegir del
  temario». La trampa de Tab sigue funcionando. El contenedor desplazable del
  cuerpo no entra en el orden de tabulación (`tabindex="-1"`), de modo que
  Firefox no añade una parada intermedia entre el buscador y Cerrar.
- El modal no produce desbordamiento horizontal a 320 px.

### P06 · Coincidencia de tema y transparencia

- La coincidencia con un tema guardado se hace normalizando mayúsculas,
  tildes y espacios: «La célula», «la celula» y «  LA   CÉLULA  » usan la
  misma ficha guardada (saberes y códigos del tema).
- La vista previa indica cuántos criterios de evaluación incluye el mensaje y
  si usa la ficha de un tema guardado con saberes de referencia o todos los
  criterios del grupo.

### P07 · Materias sin currículo (si se abordan)

- Las materias sin criterios oficiales se identifican en la interfaz y
  muestran un campo «Criterios de la programación del centro» (hasta 16 000
  caracteres) que se incorpora al mensaje.
- QMD se desactiva si no hay códigos; con criterios pegados que tengan códigos,
  se habilitan y se usan como códigos permitidos.
- El contexto muestra contador y aviso visible al alcanzar el límite de 800
  caracteres.

### P08 · Cambios de etapa, materia y curso

- Al cambiar de etapa, materia o curso se conserva el tema si existe en el
  nuevo grupo (tema guardado o contenido del temario, comparando normalizado).
- Si el tema se pierde o el curso cambia porque el nuevo grupo no lo tiene, se
  muestra un aviso visible con «Deshacer» que restaura etapa, materia, curso y
  tema. No hay cambios de curso silenciosos.

### P09 · «Empezar de nuevo»

- Restaura el estado inicial completo y coherente: ESO, Biología y Geología,
  1.º ESO, «La célula», 3 sesiones, Equilibrado, sin contexto, sin QMD, «Más
  opciones» cerrado. El foco va a la etapa.
- Si hay cambios respecto al estado inicial, pide confirmación en línea; se
  puede cancelar con el botón o con Escape y el foco vuelve a «Empezar de
  nuevo». Sin cambios, reinicia sin preguntar.

### P10 · Borrador local y privacidad

- Los cambios se guardan en `localStorage` de este navegador y se restauran al
  recargar, con un aviso que permite descartar el borrador.
- «Empezar de nuevo» (confirmado) y «Descartar borrador» eliminan el guardado.
- El pie aclara que los datos se guardan en este navegador y no se envían a
  ningún servidor hasta que se pegan en una IA.
- Si `localStorage` no está disponible, se avisa antes de salir si hay cambios.

### P11 · Límites del título

- El campo de tema admite 120 caracteres (mismo límite que la app) y muestra un
  contador. Rechaza `{ } < >` con mensaje visible, `aria-invalid` y foco en el
  campo al intentar copiar o ver el mensaje; no se copia nada inválido.

### P12 · Contraste de bordes

- Los bordes de campos, selects, textarea, contador y opciones de enfoque no
  seleccionadas alcanzan al menos 3:1 sobre el fondo blanco; el foco visible y
  los textos mantienen su contraste.

### P13 · Objetivos táctiles

- En 320 px, los botones, enlaces-botón y resúmenes interactivos tienen al
  menos 44 px de alto (incluidos «Cómo se usa», «Elegir del temario», «Ver
  mensaje completo», chats, «Empezar de nuevo», ±, borrar y cerrar). La casilla
  QMD tiene 24×24 px y su etiqueta es un objetivo de 44 px de alto.

### P14 · Foco en los límites de sesiones

- Al pulsar con teclado − hasta 1 o + hasta 30, el botón que se deshabilita no
  deja el foco en `BODY`: el foco pasa al botón opuesto y sigue visible.

### P15 · Ayuda en móvil

- En 320×750 el modal de ayuda mantiene título y Cerrar visibles, no corta el
  contenido al final (se puede leer completa) y no tiene desbordamiento
  horizontal. La trampa de Tab y Escape siguen funcionando.

### Fuera de alcance

- P05 (títulos truncados del catálogo incrustado y su extracción en
  `scripts/curriculos.py`) no se aborda en este cambio: exige tocar el
  generador del catálogo y regenerar los datos. Las pruebas de esta spec
  asumen el catálogo actual.

### Regresiones que se conservan

- Copiar (con portapapeles y con selección manual), descargar `.txt`, seleccionar
  del catálogo, contador de sesiones 1-30, enfoque, contexto, QMD, trampa de Tab,
  cierre con Escape y clic en fondo, y retorno de foco.
- Sin peticiones externas ni errores de consola al cargar la página.
