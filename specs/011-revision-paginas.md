# 011 · Revisión docente de páginas

Cuando el docente elige «Yo revisaré las páginas» (o no tiene una cuenta con
visión), Aula Clara debe permitirle cerrar el circuito: revisar Word y PDF y
registrar su propia revisión como control de **Presentación**, para poder
aprobar la versión. La revisión docente no es una nota de IA y se conserva con
su fecha y observaciones.

## Criterios de aceptación

1. Una versión con las seis revisiones de texto resueltas (superadas, o
   Originalidad «No comprobada» si no había fuentes adecuadas) y el control de
   Presentación pendiente queda en «Borrador disponible». La ficha muestra un bloque «Páginas de Word y PDF» con
   **Registrar mi revisión de páginas** y explica que completa el séptimo
   control y permite aprobar. El texto de documentos indica que hay que abrir
   Word y PDF, revisar las páginas y registrar la revisión.
2. El botón abre un diálogo con:
   - resultado obligatorio: «Sí, la presentación está correcta» o «No, hay
     defectos que corregir»;
   - observaciones (obligatorias si hay defectos; máximo 800 caracteres);
   - casilla obligatoria que declara que se han abierto Word y PDF y revisado
     recortes, solapamientos, tablas, figuras, fórmulas y páginas vacías;
   - explicación de que la revisión cuenta como Presentación, se guarda con
     fecha y que, si hay defectos, la versión queda bloqueada.
3. `POST /paginas` acepta `{id, ok, nota}` y valida: tarea existente, no
   activa, con QMD, Word y PDF; huella de los documentos sin cambios; seis
   dictámenes de texto presentes y resueltos (superados, o Originalidad «No
   comprobada»); sin dictamen de Presentación previo; `ok` booleano y `nota` de
   texto (obligatoria si `ok` es falso). Un intento inválido no modifica la
   versión.
4. Al registrar `ok: true`, se añade a `jueces` un dictamen de Presentación
   con `docente: true`, `puntos: null`, `minimo: 90`, `ok: true`, evidencia,
   fecha y nota. Si los siete controles están resueltos (Originalidad revisada
   o no comprobada) la versión pasa a `revision` («Pendiente de tu aprobación»)
   y puede aprobarse con el diálogo de aprobación y la revisión docente
   opcional; si Originalidad no está comprobada, la aprobación muestra el aviso
   y exige reconocerlo. La ficha
   muestra «Revisión docente» en Presentación, sin nota de IA ni «Mínimo».
5. Al registrar `ok: false`, se añade el dictamen de Presentación con
   `docente: true`, `ok: false` y el problema descrito; la versión pasa a
   `bloqueado`, no se puede aprobar y se indica que hay que corregir la
   presentación. Corregir el texto crea otra versión, que necesita una nueva
   revisión de páginas o la revisión con IA.
6. La revisión de páginas es única por versión y no se puede modificar ni
   borrar. Repetir la revisión con IA o editar el texto crea una versión nueva
   sin heredar el dictamen docente.
7. `revision_guardada` y el diálogo de revisión de un texto guardado admiten
   «Yo revisaré las páginas» como opción de páginas, aunque no haya cuentas
   con visión. Se necesita una cuenta para el texto; se pueden ejecutar las
   seis revisiones de texto y después registrar la revisión docente de
   páginas. La opción local sigue respetando la compatibilidad con «Limitar
   la búsqueda a sitios recomendados».
8. El informe y los documentos descargados incluyen el dictamen docente en
   `jueces` y el estado final; el informe no presenta la revisión docente como
   una valoración de IA. La aprobación y la revisión docente posterior
   (`/auditar`) siguen las reglas de [010-experiencia-docente.md](010-experiencia-docente.md).

## Verificación

- `tests/test_experiencia.py`: registro correcto, defectos, validaciones,
  huella, duplicado, aprobación posterior y revisión guardada con páginas
  locales.
- `tests/navegador_ux.py`: bloque de páginas, diálogo, estado bloqueado con
  defectos, paso a «Pendiente de tu aprobación», aprobación y opción «Yo
  revisaré las páginas» en la revisión de un guardado.
- `tests/navegador_aula.py`: la revisión con cuentas con visión no cambia.
