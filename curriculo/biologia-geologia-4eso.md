# Biología y Geología · 4º ESO · Comunidad de Madrid

Referencia curricular para los apuntes de `apuntes/biologia-geologia/4eso/`.

- **Norma**: Decreto 65/2022, de 20 de julio, del Consejo de Gobierno, por el que
  se establecen para la Comunidad de Madrid la ordenación y el currículo de la
  Educación Secundaria Obligatoria. BOCM núm. 176, de 26 de julio de 2022,
  anexo II, materia «Biología y Geología», epígrafe «4º ESO».
- **Marco estatal**: Real Decreto 217/2022, de 29 de marzo (LOMLOE).
- **Carga lectiva**: en 4º ESO, Biología y Geología **no es obligatoria**: es
  una «materia de opción» del anexo I (artículo 8.2), con 3 horas semanales si
  el alumno la escoge entre las tres materias de opción del curso (en 1º y 3º
  sí es obligatoria, con 3 y 2 horas respectivamente). Con unas 35 semanas
  efectivas salen del orden de **105 sesiones**, más que en 1º o 3º, que es lo
  que reparte la tabla del final.

## Procedencia de este texto

**Transcrito directamente del PDF oficial del BOCM** (`BOCM-20220726-2.pdf`,
ya presente en `fuentes/fiquipedia-enlaces/archivos/www.bocm.es/`), procesado
con

```
pdftotext -layout BOCM-20220726-2.PDF decreto.txt
```

Mismo procedimiento que en `biologia-geologia-1eso.md` y
`biologia-geologia-3eso.md`; el `-layout` no es opcional por el maquetado a
dos columnas del boletín.

Nota legal: el artículo 13 de la Ley de Propiedad Intelectual excluye de la
protección del derecho de autor las disposiciones legales y reglamentarias.

Aviso práctico: `scripts/solapamiento.py` dará muchas coincidencias sobre este
archivo, porque otras fuentes transcriben el mismo texto legal. Es lo esperado.
El detector está pensado para `apuntes/`, no para esta carpeta.

## Qué cambia respecto a 3º ESO

El propio decreto lo dice en la introducción de la materia: en 4º tiene «un
carácter opcional con un currículo más extenso y especializado», pensado para
quien va a elegir un bachillerato de ciencias. Dos bloques son comunes a los
tres cursos en que se imparte (Proyecto científico y Geología); el resto
cambia bastante:

| | 3º ESO | 4º ESO |
|---|---|---|
| Criterios | 19 | **16** (algo menos, ver nota) |
| Bloque de célula | El cuerpo humano entero | **Ciclo celular, mitosis y meiosis** |
| Bloque nuevo | — | **Genética y evolución**: ADN/ARN, expresión génica, herencia mendeliana y hominización |
| Bloque de geología | Procesos internos y externos, sismos y volcanes | Añade la **tectónica de placas** de forma explícita y los **cortes geológicos** (tiempo geológico, fósiles guía) |
| Bloque nuevo | — | **La Tierra en el universo**: origen del universo, sistema solar y astrobiología |
| Salud humana | Enfermedad, inmunidad, sexualidad | **Desaparece como bloque propio**: en 4º el foco pasa de la fisiología humana a la genética, la evolución y la geología |

El salto más grande es de contenido, no solo de nivel: 4º deja casi por
completo la anatomía humana (ya vista en 1º y 3º) para abrir dos bloques
nuevos — genética/evolución y astronomía/astrobiología — que no aparecían
antes en la etapa.

> **Corrección (cotejo con el BOCM, sesión posterior)**: esta ficha decía
> antes «18» criterios en 3º y «once» en 4º. Contados uno a uno contra
> `BOCM-20220726-2.PDF` (`fuentes/fiquipedia-enlaces/archivos/www.bocm.es/`),
> 3º ESO tiene **19** criterios (3+2+5+2+3+4) y 4º ESO tiene **16**
> (4+3+5+2+1+1), no 18 y 11: la diferencia real entre los dos cursos es de
> tres criterios menos, no de siete. Los dieciséis criterios transcritos más
> abajo para 4º ya eran correctos y literales; solo estaba mal el recuento de
> esta introducción.

## Dieciséis criterios en seis competencias específicas

### Competencia específica 1

**1.1.** Analizar conceptos y procesos biológicos y geológicos interpretando
información en diferentes formatos (modelos, gráficos, tablas, diagramas,
fórmulas, esquemas, símbolos, páginas web, etc.), manteniendo una actitud
crítica, obteniendo conclusiones y formando opiniones propias fundamentadas.

**1.2.** Transmitir opiniones propias fundamentadas e información sobre
Biología y Geología de forma clara y rigurosa, facilitando su comprensión y
análisis mediante el uso de la terminología y el formato adecuados (modelos,
gráficos, tablas, vídeos, informes, diagramas, fórmulas, esquemas, símbolos,
contenidos digitales, etc.).

**1.3.** Analizar y explicar fenómenos biológicos y geológicos
representándolos mediante el diseño y la realización de modelos y diagramas y
utilizando, cuando sea necesario, los pasos del diseño de ingeniería
(identificación del problema, exploración, diseño, creación, evaluación y
mejora).

**1.4.** Elaborar hipótesis de manera científica y ser capaz de contrastarlas
a través de la experimentación, observación o argumentación.

### Competencia específica 2

**2.1.** Resolver cuestiones y profundizar en aspectos biológicos y
geológicos localizando, seleccionando, organizando y analizando críticamente
la información de distintas fuentes y citándolas con respeto por la propiedad
intelectual.

**2.2.** Contrastar la veracidad de la información sobre temas biológicos y
geológicos o trabajos científicos, utilizando fuentes fiables y adoptando una
actitud crítica y escéptica hacia informaciones sin una base científica como
pseudociencias, teorías conspiratorias, creencias infundadas, bulos, etc.

**2.3.** Valorar la contribución de la ciencia a la sociedad y la labor de
las personas dedicadas a ella, entendiendo la investigación como una labor
colectiva e interdisciplinar en constante evolución.

### Competencia específica 3

**3.1.** Plantear preguntas e hipótesis que puedan ser respondidas o
contrastadas utilizando métodos científicos, en la explicación de fenómenos
biológicos y geológicos y la realización de predicciones sobre estos.

**3.2.** Diseñar la experimentación, la toma de datos y el análisis de
fenómenos biológicos y geológicos de modo que permitan responder a preguntas
concretas y contrastar una hipótesis planteada evitando sesgos.

**3.3.** Realizar experimentos y tomar datos cuantitativos o cualitativos
sobre fenómenos biológicos y geológicos utilizando los instrumentos,
herramientas o técnicas adecuadas con corrección y precisión.

**3.4.** Interpretar y analizar los resultados obtenidos en un proyecto de
investigación utilizando, cuando sea necesario, herramientas matemáticas y
tecnológicas y obteniendo conclusiones razonadas y fundamentadas o valorar la
imposibilidad de hacerlo.

**3.5.** Cooperar y colaborar en las distintas fases de un proyecto
científico para trabajar con mayor eficiencia, valorando la importancia de la
cooperación en la investigación.

### Competencia específica 4

**4.1.** Resolver problemas o dar explicación a procesos biológicos o
geológicos utilizando conocimientos, datos e información proporcionados por
el docente, el razonamiento lógico, el pensamiento computacional o recursos
digitales.

**4.2.** Analizar críticamente la solución a un problema sobre fenómenos
biológicos y geológicos, cambiando los procedimientos utilizados o las
conclusiones si dicha solución no fuese viable o ante nuevos datos aportados
con posterioridad.

### Competencia específica 5

**5.1.** Identificar los posibles riesgos naturales potenciados por
determinadas acciones humanas sobre una zona geográfica, teniendo en cuenta
sus características litológicas, relieve, vegetación y factores
socioeconómicos.

### Competencia específica 6

**6.1.** Deducir y explicar la historia geológica de un relieve identificando
sus elementos más relevantes a partir de cortes, mapas u otros sistemas de
información geológica y utilizando el razonamiento, los principios
geológicos básicos (horizontalidad, superposición, actualismo, etc.) y las
teorías geológicas más relevantes.

> Nota: la numeración salta directamente de 4.2 a 5.1 y de 5.1 a 6.1 en el
> boletín — las competencias específicas 5 y 6 tienen un único criterio cada
> una en 4º ESO. Se deja literal.

## Contenidos

### A. Proyecto científico

- Formulación de preguntas, hipótesis y conjeturas: planteamiento con
  perspectiva científica.
- Estrategias de utilización de herramientas digitales para la búsqueda de
  información.
  - Técnicas de búsqueda y selección de información teniendo en cuenta la
    autoría, propósito, objetividad, actualización, etc.
- Utilización de herramientas de colaboración y comunicación de procesos,
  resultados o ideas científicas en diferentes formatos de uso frecuente en
  ciencia (presentación, gráficas, vídeo, póster, informe, etc.).
- Fuentes fidedignas de información científica: reconocimiento y utilización.
- Controles experimentales (positivos y negativos): diseño y argumentación
  sobre su importancia para la obtención de resultados científicos objetivos
  y fiables.
- Respuesta a cuestiones científicas mediante la experimentación y el trabajo
  de campo: utilización de los instrumentos y espacios necesarios
  (laboratorio, aulas, entorno, etc.) de forma adecuada y precisa.
- Modelado para la representación y comprensión de procesos o elementos de la
  naturaleza.
- Métodos de observación y de toma de datos de fenómenos naturales.
- Métodos de análisis de resultados y diferenciación entre correlación y
  causalidad.
  - Clasificación, interpretación y comparación de resultados.
  - Tipos de variables. Correlación y causalidad entre variables.
- La labor científica y las personas dedicadas a la ciencia: contribución a
  las ciencias biológicas y geológicas e importancia social.
- La evolución histórica del saber científico: la ciencia como labor
  colectiva, interdisciplinar y en continua construcción.

### B. La célula

- Comprensión de la teoría celular y de su evolución histórica.
- Análisis de las fases del ciclo celular.
- Argumentación sobre la función biológica de la mitosis, la meiosis y sus
  fases.
- Destrezas de observación de las distintas fases de la mitosis al
  microscopio.
- Reconocimiento e importancia del papel biológico de la meiosis.
- Núcleo celular. Estructura y funciones.

### C. Genética y evolución

- Modelo simplificado de la estructura del ADN y del ARN y relación con su
  función y síntesis.
- Estrategias de extracción de ADN de una célula eucariota.
- Análisis de las etapas de la expresión génica, características del código
  genético y resolución de problemas relacionados con estas.
  - Aproximación al concepto de gen.
  - Dogma central de la biología molecular. Transcripción y traducción del
    ADN.
- Relación entre las mutaciones, la replicación del ADN, el cáncer, la
  evolución y la biodiversidad.
- Fenotipo y genotipo: definición y diferencias.
- Estrategias de resolución de problemas sencillos de herencia genética de
  caracteres con relación de dominancia y recesividad con uno o dos genes.
- Estrategias de resolución de problemas sencillos de herencia del sexo y de
  herencia genética de caracteres con relación de codominancia, dominancia
  incompleta, alelismo múltiple y ligada al sexo con uno o dos genes.
- Análisis del proceso evolutivo de una o más características concretas de
  una especie determinada a la luz de la teoría neodarwinista y de otras
  teorías con relevancia histórica (lamarckismo y darwinismo).
- Comprensión del hecho evolutivo, estudio y valoración de los mecanismos de
  evolución.
- La evolución humana y el proceso de hominización.
- Leyes de Mendel.

### D. Geología

- Relieve y paisaje: diferencias, su importancia como recursos y factores que
  intervienen en su formación y modelado.
- Análisis de la estructura y dinámica de la geosfera. Métodos de estudio.
  - Determinar las capas que conforman el interior del planeta en función de
    su composición y de su mecánica, y reconocer las discontinuidades y
    zonas de transición.
- Estudio de los efectos globales de la dinámica de la geosfera desde la
  perspectiva de la tectónica de placas.
  - Teoría de la tectónica de placas y tipos de bordes de placas
    litosféricas.
  - Relación de la distribución de la actividad sísmica y volcánica con la
    dinámica del interior de la Tierra.
- Procesos geológicos externos e internos: diferencias y relación con los
  riesgos naturales. Medidas de prevención y mapas de riesgos.
- Los cortes geológicos: interpretación y trazado de la historia geológica
  que reflejan mediante la aplicación de los principios del estudio de la
  historia de la Tierra (horizontalidad, superposición, intersección,
  sucesión faunística, etc.).
  - El tiempo geológico, ubicación de los acontecimientos geológicos y
    biológicos importantes. Los fósiles guía.

### E. La Tierra en el universo

- Descripción del origen del universo y de los componentes del sistema solar.
  - Estructuras y características principales de los componentes del sistema
    solar.
  - Características que hicieron de la Tierra un planeta habitable.
- Hipótesis sobre el origen de la vida en la Tierra.
- Discusión sobre las principales investigaciones en el campo de la
  astrobiología.
  - Valoración de la habitabilidad de la Tierra y de su fragilidad y la
    importancia del cuidado del medio ambiente.

## Reparto por temas de estos apuntes

| Tema | Bloque | Criterios trabajados |
|---|---|---|
| 01 · El trabajo científico en 4º ESO | A | 2.1, 2.2, 3.1, 3.2 |
| 02 · La célula: ciclo celular, mitosis y meiosis | B | 1.1, 1.3 |
| 03 · ADN, ARN y expresión génica | C | 1.1, 1.2 |
| 04 · Mutaciones, cáncer y biodiversidad | C | 1.1, 2.3 |
| 05 · Genética mendeliana: problemas de herencia | C | 1.4, 3.4 |
| 06 · Herencia del sexo, codominancia y alelismo múltiple | C | 1.4, 3.4 |
| 07 · La evolución y la hominización | C | 1.1, 2.3 |
| 08 · La estructura y dinámica de la geosfera | D | 1.1, 1.3 |
| 09 · Procesos geológicos y riesgos naturales | D | 5.1 |
| 10 · Los cortes geológicos y el tiempo geológico | D | 6.1 |
| 11 · El origen del universo y el sistema solar | E | 1.1, 1.2 |
| 12 · El origen de la vida y la astrobiología | E | 1.1, 2.2, 2.3 |

Advertencias sobre el reparto:

- **Los criterios 3.3, 3.5 y 4.2 se trabajan mal en un apunte.** Realizar
  experimentos con precisión (3.3), cooperar en las fases de un proyecto
  (3.5) y analizar críticamente una solución propia cambiándola ante nuevos
  datos (4.2) se evalúan haciendo un proyecto de investigación real, no
  leyendo un tema. No se fuerzan en la tabla; quedan para el trabajo de
  laboratorio y los proyectos del aula.
- **La genética (bloque C) concentra cinco de los doce temas** porque es,
  con diferencia, el bloque más denso del curso: estructura molecular,
  expresión génica, mutaciones, dos temas de problemas de herencia mendeliana
  y evolución. Partirlo así respeta la regla de «un concepto nuevo por
  sección» de `APUNTES.md` — meter genotipo/fenotipo, dominancia, codominancia
  y ligamiento al sexo en un único apunte sería sobrecarga cognitiva segura.
- **El bloque E (La Tierra en el universo) es nuevo en la etapa**: ni 1º ni
  3º de Biología y Geología tratan astronomía. Se colocan los dos últimos
  temas del curso porque encajan mejor como cierre — de la vida en la Tierra
  a su lugar en el universo — que intercalados entre genética y geología.
