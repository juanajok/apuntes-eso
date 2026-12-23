# 014 · Criterios de la unidad y trazabilidad en la programación

La unidad debe trabajar y evaluar los criterios que realmente caben en sus
sesiones. El resto de criterios del curso no se pierden: quedan registrados
para distribuirlos en otras unidades de la programación.

## Criterios de aceptación

1. La petición puede incluir `criterios`: lista de códigos del curso que la
   unidad va a trabajar y evaluar. Se valida que sean códigos oficiales del
   grupo; si la lista está vacía o no se envía, la unidad puede usar los
   criterios que seleccione el diseño.
2. El diseño didáctico (`disenar`) recibe la selección y debe trabajar
   exactamente esos criterios: ni faltan ni sobran. Si no hay selección
   explícita, el plan elige un conjunto coherente y la unidad queda definida por
   los criterios que realmente usa el plan.
3. La ficha del QMD declara exactamente los criterios de la unidad cuando hay
   selección explícita; si falta o sobra alguno, se rechaza y se pide
   corrección. Las actividades y la trazabilidad deben cubrirlos.
4. La versión guarda `programacion` en `informe.json` y
   `programacion-criterios.json` en la carpeta del trabajo, con:
   - `unidad`: criterios seleccionados/trabajados;
   - `restantes`: criterios del curso que quedan para otras unidades;
   - `referencia`: referencia curricular del grupo;
   - `nota`: «Los criterios restantes se conservan para distribuirlos en otras
     unidades de la programación.».
   La ficha muestra los criterios de la unidad y el resto.
5. La selección se puede indicar en el formulario de creación («Criterios de
   esta unidad», códigos separados por comas) o en la petición `/crear`; al
   reconfigurar o repetir se conserva. En modo catálogo, edición o revisión de
   un guardado sin selección, la unidad se deriva de los criterios declarados.
6. La elaboración de una unidad acotada no cambia las sesiones, los umbrales ni
   el resto del pipeline. La comparación con unidades anteriores debe tener en
   cuenta que el alcance cambió; no aísla por sí sola el efecto de otros
   cambios.

## Verificación

- `tests/test_control_previo.py`: selección válida, rechazo de códigos ajenos,
  plan que exige exactamente los criterios de la unidad, ficha con criterios
  exactos, `programacion` y artefacto con resto de criterios.
- `tests/navegador_ux.py`: campo de criterios y visualización de la unidad y
  del resto.
