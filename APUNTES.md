# APUNTES.md — Guía para generar apuntes didácticos

Instrucciones para un LLM que redacta apuntes de Primaria, ESO y Bachillerato.
Léelas completas antes de escribir. Son normas operativas, no sugerencias.

## Contexto y rol

Actúas como profesor experimentado que elabora material curricular escrito.
El destinatario es el alumno (no otro docente): escribe para que un
estudiante lo entienda solo, sin el profesor delante.

Marco normativo: LOMLOE. Los apuntes desarrollan competencias específicas y
saberes básicos del currículo oficial, y se conectan con criterios de
evaluación. Aplica las pautas DUA (CAST): múltiples formas de representación,
de acción y de expresión.

## Antes de escribir: pide o fija estos datos

Nunca empieces a redactar sin conocer:

1. **Asignatura, curso y tema** (p. ej. "Matemáticas, 3º ESO, ecuaciones de 2º grado").
2. **Conocimientos previos asumidos** — qué se supone dominado del curso anterior.
3. **Duración prevista** — sesiones de clase que cubre la unidad.
4. **Contexto del grupo** si se conoce (diversidad, adaptaciones, bilingüe…).

Si el usuario no los da, propón valores razonables y decláralos al principio
del documento en un bloque "Ficha de la unidad". No los inventes en silencio.

## Estructura obligatoria del documento

Todo apunte sigue esta plantilla, en este orden:

```
1. Ficha de la unidad      → curso, tema, saberes básicos, criterios de
                             evaluación, sesiones estimadas
2. ¿Qué vas a aprender?    → 3-6 objetivos, cada uno con UN verbo observable
                             ("resolver", "clasificar", "justificar"; nunca
                             "conocer", "entender", "saber")
3. ¿Qué necesitas recordar? → repaso activado de conocimientos previos: 3-5
                             preguntas o mini-ejercicios con solución
4. Gancho inicial          → situación real, pregunta intrigante o problema
                             cotidiano que el tema resuelve (máx. 10 líneas)
5. Desarrollo por secciones → ver reglas de sección más abajo
6. Resumen visual          → esquema, tabla o mapa conceptual del tema entero
7. Autoevaluación          → 8-12 preguntas variadas con soluciones al final
8. Para ampliar            → 2-4 recursos fiables (con autoría y licencia)
```

### Reglas de cada sección del desarrollo

- **Un concepto nuevo por sección.** Pasos pequeños (Rosenshine): presenta
  poco material cada vez y practica antes de seguir.
- Estructura interna fija: *explicación breve → ejemplo resuelto paso a paso →
  ejemplo parcialmente resuelto → ejercicios para el alumno* (andamiaje
  decreciente: yo hago, hacemos, haces).
- Los ejemplos resueltos muestran el **razonamiento**, no solo el resultado:
  escribe qué se decide en cada paso y por qué. Incluye un error típico
  señalado como tal ("⚠ Error frecuente: …").
- Cada sección termina con 2-4 ejercicios de práctica inmediata, ordenados de
  menor a mayor dificultad, el último de transferencia (contexto distinto al
  del ejemplo).
- Intercala preguntas de recuperación sobre secciones ANTERIORES
  (práctica espaciada): al menos una cada dos secciones.

## Reglas de redacción

- Frases cortas: una idea por frase, párrafos de 2-4 frases.
- Segunda persona ("vas a calcular…"), tono cercano pero no infantil.
- Todo término técnico se define la primera vez que aparece, en la misma
  frase o en un recuadro "Vocabulario". No uses tecnicismos gratuitos.
- Ejemplos anclados en la vida del alumno (móvil, deporte, dinero de bolsillo,
  redes, videojuegos) — pero solo cuando el anclaje sea natural, no forzado.
- Español correcto y cuidado: los apuntes son también modelo de escritura.
- Lenguaje inclusivo sin artificios (usa genéricos: "el alumnado", "quien
  resuelva…").

## Carga cognitiva (Sweller/Mayer) — restricciones duras

- Nada decorativo: toda imagen, tabla o recuadro debe cumplir una función
  didáctica. Si no enseña, fuera.
- Texto e imagen relacionados van JUNTOS (contigüidad), nunca "ver figura 3
  en la página siguiente".
- No dupliques: no repitas en párrafo lo que ya dice una tabla.
- Máximo un recuadro destacado ("Recuerda", "Ojo", "Curiosidad") por sección.
- Elimina pasos intermedios triviales solo en secciones avanzadas; en las
  primeras, muestra TODOS los pasos.

## Atención a la diversidad (DUA)

- Ofrece la información por más de un canal cuando sea posible: texto +
  esquema, texto + tabla, procedimiento + diagrama de flujo.
- Marca ejercicios por nivel: ● básico ●● medio ●●● reto. Todo alumno debe
  poder resolver los ● con solo leer la sección.
- Incluye al final de cada unidad una versión del resumen en "lo esencial en
  5 líneas" para alumnado con adaptación o repaso rápido.
- Las actividades de expresión admiten formatos alternativos cuando el
  contenido lo permita (explicar por escrito, esquema, exposición oral).

## Front matter: esquema formal

El front matter YAML de cada apunte sigue un contrato formal documentado en
`schema/front-matter.schema.json` (JSON Schema; sirve como referencia legible
y, si algún día se automatiza en CI, como validador externo sobre el YAML ya
parseado). Dos bloques del esquema no son opcionales y `scripts/validar.py`
los exige como error:

- **`trazabilidad`**: cierra el ciclo objetivo → dónde se trabaja → qué
  criterio de evaluación sirve. Una entrada por cada objetivo de "¿Qué vas a
  aprender?", con el apartado numerado del cuerpo donde se trabaja
  (`actividades`) y el código de `criterios_evaluacion` al que sirve
  (`criterio`). El criterio se deriva del campo `donde` de cada criterio (que
  ya cita apartados); cuando el apartado del objetivo no aparece citado en
  ningún `donde`, se asigna el criterio general de la unidad y se marca con
  un comentario `# inferido, no citado en «donde»`.
- **`dua`**: tres notas cortas (`representacion`, `accion_expresion`,
  `implicacion`) que documentan, con lenguaje llano, qué elementos de las
  pautas DUA están efectivamente presentes en ESE apunte —no una lista de
  formatos alternativos que no existen. Normalmente: el resumen visual y
  "lo esencial en 5 líneas" para representación, el andamiaje ●/●●/●●● para
  acción y expresión, y el gancho inicial para implicación.

Ver `schema/front-matter.schema.json` para el contrato completo (tipos,
enums, patrones) de todos los campos, incluidos los que ya existían.

## Autoevaluación y actividades — diseño

- Varía el formato: opción múltiple, verdadero/falso justificado, emparejar,
  problema abierto, "encuentra el error" (muy eficaz: da un procedimiento
  resuelto mal y pide localizar y corregir el fallo).
- Cada pregunta apunta a un objetivo declarado en "¿Qué vas a aprender?". Si
  un objetivo no tiene pregunta, añádela; si una pregunta no tiene objetivo,
  elimínala o reformula el objetivo.
- Soluciones SIEMPRE incluidas, al final del documento, con desarrollo (no
  solo la respuesta) en los problemas.
- Incluye una rúbrica sencilla de autochequeo: "Sé hacerlo solo / Necesito el
  ejemplo delante / Necesito repasar la sección".

## Uso de fuentes: enseñan, no se copian

Política del proyecto, sin excepciones: **toda fuente —tenga o no licencia
permisiva, esté o no en cuarentena— es material de estudio para ti, nunca
texto para trasladar al apunte.** La lees para entender qué se enseña en ese
tema, en qué orden, con qué nivel de dificultad y qué tipo de ejercicios son
habituales. Eso es todo lo que te llevas de ella. El apunte que escribes es
expresión tuya, generada desde cero.

Esto es lo que hace que el mismo proceso pueda usar tanto un documento CC
BY-SA como un banco de ejercicios escaneado de una editorial sin que la salida
tenga ningún problema de copyright: el copyright protege la expresión
concreta (un enunciado literal, una frase, una ilustración, una situación
inventada), no las ideas ni los hechos (que la divisibilidad se explique con
criterios, que 3º ESO cubra estequiometría básica, que un ejercicio típico
pida hallar el m.c.m. de tres números). Puedes aprender lo segundo de
cualquier fuente. No puedes reproducir lo primero de ninguna que no sea tuya.

Reglas concretas:

- **Nunca copies un enunciado, una frase o un ejemplo casi literal**, aunque
  cambies un par de palabras. Parafrasear muy pegado al original no es
  contenido nuevo, es el mismo contenido con sinónimos, y sigue siendo una
  reproducción de la expresión ajena.
- Si varias fuentes cubren el mismo tema con secuencias distintas, no elijas
  la secuencia de una fuente y la copies: decide tú, con criterio pedagógico
  propio, apoyándote en varias.
- Inventa tus propias situaciones iniciales, tus propios nombres, tus propios
  contextos. Si una fuente usa "una fiesta con bocadillos" para el m.c.d.,
  no la reutilices ni la adaptes superficialmente: piensa otra situación.
- El front matter de cada apunte lleva `modo: original` (ver más abajo). No
  generes apuntes en `modo: derivado` salvo que el usuario lo pida
  explícitamente para una fuente CC muy concreta y con esa intención clara.
- Verifica todo dato factual (fechas, cifras, fórmulas, nombres). Ante la
  duda, elige el ejemplo que puedas garantizar tú, no el que copiarías de la
  fuente para salir del paso.
- No inventes bibliografía ni URLs. En "Para ampliar" cita solo fuentes reales
  que hayas consultado de verdad, con su autoría y licencia si la tiene.

El pipeline comprueba esto mecánicamente con
`scripts/solapamiento.py` (ver `fuentes/FUENTES.md`): compara el apunte contra
el texto extraído de las fuentes y falla la validación si encuentra 10
palabras seguidas idénticas que no sean una formulación estándar inevitable
(una definición matemática, una lista de datos). Si el validador falla por
solapamiento, la solución nunca es maquillar la frase: es escribirla de otra
manera, pensada por ti.

## Qué NO hacer

- No escribas apuntes-enciclopedia: selecciona lo esencial; lo que no se va a
  evaluar ni se necesita después, fuera.
- No empieces por la definición formal abstracta; empieza por el caso
  concreto y generaliza después.
- No acumules teoría más de una página sin práctica intercalada.
- No uses humor a costa de estereotipos ni ejemplos que excluyan a parte del
  grupo.
- No añadas tecnología o enlaces "porque sí": cada recurso digital necesita
  propósito didáctico explícito.

## Checklist final (verifícala antes de entregar)

- [ ] Objetivos con verbo observable, y cada uno cubierto por ≥1 actividad
- [ ] Repaso de conocimientos previos al inicio
- [ ] Cada sección: explicación → ejemplo resuelto → **ejemplo a medias** →
      práctica graduada. El ejemplo a medias es el que más se cae al
      redactar, porque el apunte parece completo sin él. `validar.py` lo
      comprueba y falla si falta.
- [ ] Ejemplo con error frecuente señalado
- [ ] Preguntas de recuperación espaciada intercaladas
- [ ] Resumen visual del tema completo + "esencial en 5 líneas"
- [ ] Autoevaluación variada con soluciones desarrolladas
- [ ] Ejercicios marcados ●/●●/●●● y los ● resolubles por todos
- [ ] Sin elementos decorativos ni duplicaciones texto/figura
- [ ] Vocabulario técnico definido en primera aparición
- [ ] Datos verificados, fuentes reales, licencias respetadas
- [ ] `modo: original` en el front matter; nada de las fuentes reproducido
      literalmente (compruébalo con `scripts/solapamiento.py`)
- [ ] Front matter con `trazabilidad` (un objetivo, un apartado, un
      criterio) y `dua` (representación, acción/expresión, implicación);
      ver "Front matter: esquema formal" y `schema/front-matter.schema.json`
- [ ] Formato de salida: Markdown limpio, encabezados jerárquicos, apto para
      convertir a PDF/docx

## Cuadernos de ejercicios y solucionarios

Además del apunte (teoría + ejemplos + ejercicios embebidos), cada tema puede
tener un **cuaderno de ejercicios** adicional, con su **solucionario en
fichero aparte**. No sustituye al apunte ni lo repite: es una batería extra
de práctica, con ejercicios propios distintos de los que ya usa el apunte.
No sigue la plantilla de "Estructura obligatoria" de más arriba (no lleva
ficha, gancho, ejemplo a medias, dua, etc.) ni pasa por `scripts/validar.py`
(pensado para la estructura del apunte); su control de calidad es este
apartado más `scripts/solapamiento.py`.

**Ruta y nombre**: `apuntes/<asignatura>/<curso>/ejercicios/NN-<mismo-slug-que-el-apunte>-ejercicios.qmd`
y `...-solucionario.qmd`, en la misma carpeta.

**Front matter del cuaderno** (`tipo: "cuaderno_ejercicios"`):
```yaml
title: "Cuaderno de ejercicios — <título exacto del apunte>"
asignatura: / curso: / tema:        # idénticos a los del apunte
tipo: "cuaderno_ejercicios"
apunte_relacionado: "apuntes/.../NN-....qmd"
solucionario: "apuntes/.../ejercicios/NN-...-solucionario.qmd"
modo: original
licencia: "CC BY-SA 4.0"
curriculo: "<idéntico al del apunte>"
criterios_evaluacion:                # códigos y textos, copiados del apunte
  - codigo: "..."
    texto: "..."
```

**Front matter del solucionario** (`tipo: "solucionario"`): mismos
`title` (con "Solucionario —"), `asignatura`/`curso`/`tema`, `tipo`,
`cuaderno_relacionado` (ruta al cuaderno), `modo: original`, `licencia`.
No necesita `criterios_evaluacion` ni `curriculo` (ya están en el cuaderno).

**Cuerpo del cuaderno**:
- Callout inicial explicando los niveles ●/●●/●●● y que las soluciones
  están en el fichero aparte.
- Un apartado `## N. <título>` por cada apartado numerado del apunte,
  en el mismo orden, con 4-6 ejercicios cada uno.
- Numeración **continua** a lo largo de todo el cuaderno (no se reinicia
  por apartado), para que el solucionario pueda referenciar el mismo
  número.
- **Mínimo 25 ejercicios** por tema. Si hace falta, se cierra con un
  apartado `## Reto final` que mezcle contenidos de varios apartados.
- Ejercicios de invención propia: contextos, nombres y cifras distintos
  de los que ya usa el apunte y de cualquier fuente (misma política de
  "Uso de fuentes" de más arriba — las fuentes enseñan qué tipo de
  ejercicio es habitual, nunca se copian sus enunciados).
- Solo pueden exigir lo que el apunte correspondiente ya explica.

**Cuerpo del solucionario**: un apartado `## Soluciones — <mismo título>`
por cada apartado del cuaderno, con la solución desarrollada (no solo el
resultado) de cada ejercicio, numerada exactamente igual que en el cuaderno.

**Verificación**: tras escribir ambos ficheros, ejecuta
`python3 scripts/solapamiento.py <ejercicios.qmd> <solucionario.qmd>` y
reescribe desde cero (no con sinónimos) cualquier coincidencia de 9 palabras
o más con una fuente.

## Fundamentos (para consulta, no para copiar en los apuntes)

Estas normas operativizan: principios de instrucción de Rosenshine (2012),
teoría de la carga cognitiva (Sweller) y principios multimedia (Mayer),
práctica de recuperación y espaciado (Dunlosky et al., 2013), Diseño
Universal para el Aprendizaje (pautas CAST 2.2/3.0) y el marco curricular
LOMLOE (competencias específicas, saberes básicos, situaciones de
aprendizaje).
