# 015 · Versiones auditables y materiales disponibles

Dos huecos detectados al revisar `6fcfb21c`: no se conservaba la versión
inicial completa ni las propuestas rechazadas, y la unidad podía pedir observar
imágenes o sonidos sin materiales disponibles. Esta especificación cierra
ambos huecos sin cambiar la guarda de carga (UX-55).

## Criterios de aceptación

1. **Versión inicial.** En una creación automática se guarda la primera versión
   completa del QMD en `versiones/inicial.qmd`, antes de la pre-revisión y de
   cualquier corrección. Si hubo una corrección previa a la primera composición
   válida, la versión guardada es la primera completa; el archivo no debe
   perderse aunque después se recorte el texto.
2. **Versiones aceptadas.** Cada corrección aceptada se guarda como
   `versiones/aceptada-<etapa>-v<vuelta>.qmd`; la etapa es `pre-revision`,
   `jueces` o `presupuesto` según el origen de la corrección (por ejemplo,
   `aceptada-pre-revision-v0.qmd` o `aceptada-presupuesto-v1.qmd`), con su
   respuesta y su carga en `versiones/registro.jsonl`. Las versiones no se
   sobrescriben entre rondas.
3. **Propuestas rechazadas.** Toda propuesta de corrección que no se aplique
   se conserva en `versiones/rechazos/` con el texto o la respuesta completa y
   una entrada en `versiones/registro.jsonl` que incluye etapa, vuelta, intento,
   motivo y carga cuando existe. Esto incluye las rechazadas por la guarda de
   carga, por composición, por secciones o por criterios. La propuesta rechazada
   no se evalúa con jueces; el registro debe permitir inspeccionarla después.
4. **UX-55 revisada (3 %).** La guarda permite hasta un 3 % de aumento de
   palabras sin superar el máximo; actividades y pasos no crecen. Las
   propuestas que superan ese margen o el máximo se rechazan y quedan
   registradas con su motivo.
5. **Materiales disponibles.** El formulario y la petición admiten
   `materiales` (texto, máximo 6 000 caracteres): enlaces, fragmentos,
   descripciones, procedencia y alternativas accesibles. Si se aporta, el
   diseño, la redacción, la pre-revisión y los jueces de contenido reciben los
   materiales; se usan solo esos para detalles observables y se citan
   procedencia y alternativas. Si no se aporta, no se pide observar imágenes,
   vídeos o sonidos ni se describen como vistos; se trabaja con fuentes
   textuales verificables o se declara la limitación.
6. **Reglas de contenido asociadas.** Los prompts de redacción y control
   incluyen: definir los términos técnicos antes de usarlos; no ampliar el
   tiempo dentro de una sesión que ya agota su máximo; no presentar la cita
   como condición suficiente para reutilizar fragmentos, distinguiendo cita,
   licencia, derecho de cita y permisos; ofrecer alternativas accesibles cuando
   se exijan materiales audiovisuales u orales.
7. **Límites de la recuperación histórica.** Los archivos de `6fcfb21c` no
   contienen la versión inicial de 4 540 palabras ni la propuesta rechazada de
   3 447; no se reconstruyen ni se atribuyen efectos a explicaciones
   concretas. La trazabilidad completa empieza con las ejecuciones nuevas.

## Verificación

- `tests/test_control_previo.py`: `test_guarda_version_inicial_y_rechazos_con_motivo`,
  `test_pre_revision_se_registra_y_corrige_antes_de_los_jueces`,
  `test_materiales_aportados_y_ausencia_en_los_prompts`,
  `test_configurar_rechaza_materiales_excesivos`,
  `test_reglas_de_materiales_terminos_tiempo_y_citas`.
- `tests/navegador_ux.py`: campo de materiales y persistencia en la petición.
