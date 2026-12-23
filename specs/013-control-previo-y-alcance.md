# 013 · Control previo, alcance y comprobaciones deterministas

Las correcciones automáticas no deben premiar añadir contenido para satisfacer
un juez a costa de empeorar otro. Antes de los jueces se hace una **pre-revisión
separada**, se aplica un **presupuesto de alcance configurable** y se registran
las **comprobaciones deterministas** indicando qué se ha verificado y qué queda
pendiente de valoración. El docente conserva las sesiones elegidas y los
umbrales de los jueces no cambian.

## Criterios de aceptación

1. **Presupuesto configurable por etapa y asignatura.** Existe
   `config/limites.json`, con valores iniciales en el rango de 6-7 actividades
   y 5.000-6.000 palabras (4.000-5.000 en Primaria), y minutos de sesión. La resolución aplica, en orden:
   por defecto → etapa → asignatura → grupo. El presupuesto resuelto se guarda
   en la versión y en el informe. Los valores se validan (enteros positivos y
   rangos razonables); una configuración inválida no se ignora en silencio.
2. **Diseño y redacción respetan el presupuesto.** El prompt de `disenar()`
   recibe el presupuesto y pide como máximo ese número de pasos; cada paso
   declara `minutos` enteros y la suma por sesión no supera los minutos de
   sesión. El prompt de redacción y el de corrección reciben el presupuesto.
   Si el plan supera actividades o minutos, `validar_plan()` lo rechaza.
3. **Carga medible; mínimo como aviso.** Se cuentan las palabras del cuerpo
   (sin front matter) y las actividades con ancla `#act-...` del QMD, además de
   los pasos del plan. El máximo de palabras y actividades es un techo y, si se
   supera en una ejecución automática, se devuelve como hallazgo de presupuesto
   antes de los jueces. El mínimo de palabras (`palabras_min`) es una
   **hipótesis pedagógica y un aviso**, no una barrera: se muestra en la ficha y
   en `comprobaciones.bajo_minimo`, y no impide que la primera redacción o una
   corrección sigan adelante. La extensión real debe depender del contenido, la
   edad y el uso previsto; no se fuerza a alcanzar una cifra a costa de claridad
   o carga de lectura. En una revisión de un guardado, el máximo se avisa sin
   impedir que los jueces valoren.
4. **Las correcciones no aumentan la carga (salvo margen del 3 %).** Toda corrección (pre-revisión o
   dictámenes de jueces) compara palabras, actividades del QMD y pasos del plan
   con la versión anterior. Si algunas aumenta, se **reintenta una vez** con una
   tarea de carga explícita: máximo de palabras, actividades y pasos del
   borrador original, y orden de recortar o fusionar antes de añadir. Si la
   segunda tentativa vuelve a aumentar, la corrección no se aplica: se conserva
   la versión anterior, se registra el motivo y no se empeora la carga. El
   mínimo no se usa para bloquear una reducción ni para forzar un crecimiento;
   su incumplimiento queda como aviso. Las correcciones para completar
   autoevaluación o apoyos no cuentan como aumento de carga.
5. **Pre-revisión separada y registrada.** En una redacción automática, tras
   las comprobaciones locales y antes de los jueces, se hace una llamada
   separada con `prompts/control.md` y las rúbricas de contenido. Devuelve
   hallazgos concretos (dimensión, gravedad, apartado, evidencia, corrección),
   no notas. Se guardan en `pre_revision` (fecha, vuelta, hallazgos, estado y
   motivo). Si hay hallazgos corregibles, el redactor corrige antes de los
   jueces; después los jueces evalúan la versión corregida de forma
   independiente, sin conocer ni reutilizar el dictamen de la pre-revisión.
   Si la corrección no supera la composición (por ejemplo, porque pierde una
   sección obligatoria), no conserva los criterios del plan vigente o incumple
   el rango de carga, se reintenta una vez con la lista de secciones
   obligatorias, la actualización de criterios/trazabilidad y el objetivo de
   carga; si tampoco se aplica, se registra y los jueces continúan con la
   versión anterior. Si la pre-revisión
   falla, se registra y los jueces continúan. En una revisión de un guardado no
   se ejecuta (no hay redactor).
6. **Trazabilidad de la pre-revisión.** El consumo de la pre-revisión se
   registra con rol propio; los hallazgos y su estado se conservan en
   `informe.json` y se muestran en la ficha. La UI distingue pre-revisión de
   jueces y no presenta sus hallazgos como notas.
7. **Comprobaciones deterministas con alcance explícito.** La versión guarda
   `comprobaciones` con:
   - `limites` y `carga` (palabras, actividades, pasos, minutos);
   - `excedido`: límites máximos superados; `bajo_minimo`: mínimo de palabras
     incumplido, solo como aviso;
   - `verificadas`: qué se ha podido comprobar mecánicamente (estructura,
     códigos, referencias internas, autoevaluación, cálculos, presupuesto,
     tiempos si el plan los declara, fuentes disponibles);
   - `pendientes`: qué queda para valoración (evidencia curricular, rigor,
     pedagogía/carga cualitativa, accesibilidad, evaluación, originalidad,
     presentación visual y atribución de fuentes).
   Se muestra en la ficha, en `informe.json` y en la descarga.
8. **Contexto para completar autoevaluación y apoyos.** Las llamadas
   `completar_autoevaluacion()` y `completar_apoyos()` reciben el plan (y los
   criterios/objetivos disponibles), además del borrador o cuerpo, y conocen el
   presupuesto. No generan preguntas o apoyos desligados de lo planificado.
   Sus prompts conservan el formato de salida actual.
9. **Citar el currículo sin fuentes externas.** La regla de fuentes indica que,
   si no hay fuentes externas adecuadas, se cite el currículo o el listado
   oficial facilitado (por ejemplo, «listado curricular facilitado, Decreto
   64/2022, bloque A»); si un dato no consta, se indique sin inventar enlaces.
   La regla aparece en el encargo del redactor, en la corrección, en la
   pre-revisión y en la restricción de fuentes recomendadas. No se pide una
   fuente externa que no existe.
10. **Trazabilidad y pruebas.** El presupuesto, la pre-revisión y las
    comprobaciones quedan en `informe.json`; `calidad.version()` incluye la
    configuración de límites y el prompt de control. Pruebas unitarias cubren
    configuración, plan, carga, presupuesto, pre-revisión, correcciones sin
    aumento, comprobaciones y prompts de completar; las pruebas de navegador
    cubren la visualización y el flujo corregido.

## Fuera de alcance

- Cambiar los umbrales de los jueces o el número de sesiones elegido.
- Reescribir automáticamente un QMD que supere el presupuesto en una revisión
  de guardado.
- Sustituir la revisión docente de páginas o la valoración de Originalidad.
- Imponer un mínimo de palabras: el presupuesto es un techo y una orientación
  de extensión.
