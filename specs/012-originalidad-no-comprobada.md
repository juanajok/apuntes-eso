# 012 · Originalidad no comprobada

Cuando no hay fuentes adecuadas para comparar la originalidad, Aula Clara no
debe bloquear el resto de la revisión ni inventar una nota. La dimensión queda
como **no comprobada**, se conserva el aviso y el docente puede revisar y
aprobar la versión si el resto de los controles se han superado y ve
explícitamente que la originalidad no se contrastó.

## Criterios de aceptación

1. Si en una revisión con IA no hay fragmentos de comparación (porque la
   búsqueda limitada a sitios recomendados no encontró páginas adecuadas o
   porque el corpus local no aportó muestras afines), Originalidad no se envía
   a ningún juez. En su lugar se registra un dictamen de Originalidad con:
   - `no_comprobada: true`;
   - `ok: null` y `puntos: null` (no se le asigna nota ni se marca como
     superada);
   - `evidencia` que contiene «No comprobada · No había fuentes adecuadas para
     comparar»;
   - `motivo` con el motivo y `fecha`;
   - `problemas: []` y `lecturas: []`.
2. El aviso «Originalidad no comprobada · No había fuentes adecuadas para
   comparar» se añade a los avisos de la versión y permanece en
   `informe.json`, en la ficha y en la biblioteca. No se añade como error ni
   provoca rondas de corrección.
3. El resto de los jueces de contenido continúa con normalidad. Los controles
   completos para pasar a `revision` son: los cinco jueces de texto restantes
   superados, Originalidad no comprobada y el control de Presentación superado
   (automático o revisión docente de páginas). No se exige `muestras` cuando
   Originalidad está no comprobada. Si algún otro control falta o suspende, la
   versión no pasa a `revision`.
4. La ficha muestra Originalidad con la insignia «No comprobada» y el texto
   «No comprobada · No había fuentes adecuadas para comparar», sin nota, sin
   «Superado» y sin la nota de «Valoración de la IA»; no se ofrece como
   problema a corregir.
5. El diálogo de aprobación muestra el aviso de Originalidad no comprobada,
   indica que la aprobación no certifica la originalidad y exige marcar la
   declaración de comprobación (que incluye haber leído ese aviso) antes de
   habilitar «Confirmar aprobación». La versión puede aprobarse si el resto de
   los controles está superado; el estado final y el informe conservan el
   dictamen no comprobado y el aviso.
6. «Registrar mi revisión de páginas» está disponible cuando las cinco
   revisiones de texto restantes están superadas y Originalidad no comprobada,
   aunque no haya muestras. La revisión docente de páginas no altera el
   dictamen de Originalidad.
7. Al repetir la revisión con IA o crear una versión nueva se recalcula el
   estado de Originalidad. Si la nueva versión tiene fuentes adecuadas, se
   revisa con normalidad; si no, vuelve a quedar no comprobada. El aviso no se
   pierde al aprobar, auditar o generar un borrador.
8. No se recurre a las muestras del corpus local para simular una originalidad
   pertinente cuando la búsqueda está limitada a sitios recomendados y no hay
   páginas; las muestras locales solo se usan en el modo sin esa limitación.

## Relación con la pre-revisión

La pre-revisión no evalúa Originalidad: no asigna notas ni sustituye al juez.
Cuando no hay fuentes adecuadas, Originalidad sigue quedando «No comprobada» y
las comprobaciones deterministas lo indican en «pendiente de valoración». El
presupuesto de alcance y la pre-revisión se describen en
[013-control-previo-y-alcance.md](013-control-previo-y-alcance.md).

## Verificación

- `tests/test_experiencia.py`: dictamen no comprobado, controles completos,
  aprobación, revisión docente de páginas y rechazo si falta otro control.
- `tests/navegador_ux.py`: creación con búsqueda limitada sin páginas, aviso en
  ficha y biblioteca, revisión de páginas, aprobación con aviso y persistencia
  del dictamen en el informe.
- `tests/navegador_aula.py`: la revisión con fuentes adecuadas sigue exigiendo
  las muestras y el séptimo dictamen como hasta ahora.
