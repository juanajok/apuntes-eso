# Física y Química · 4º ESO · Comunidad de Madrid

Referencia curricular para los apuntes de `apuntes/fisica-quimica/4eso/`.

- **Norma**: Decreto 65/2022, de 20 de julio, del Consejo de Gobierno, por el que
  se establecen para la Comunidad de Madrid la ordenación y el currículo de la
  Educación Secundaria Obligatoria. BOCM núm. 176, de 26 de julio de 2022,
  anexo II, materia «Física y Química», epígrafe «4º ESO».
- **Marco estatal**: Real Decreto 217/2022, de 29 de marzo (LOMLOE).
- **Carga lectiva**: en 4º ESO, Física y Química **no es obligatoria**: es una
  «materia de opción» del anexo I (artículo 8.2), con 3 horas semanales si el
  alumno la escoge entre las tres materias de opción del curso. Con unas 35
  semanas efectivas salen del orden de **105 sesiones**, el mismo orden de
  magnitud que en 3º ESO, que es lo que reparte la tabla del final.

## Procedencia de este texto

**Transcrito directamente del PDF oficial del BOCM** (`BOCM-20220726-2.pdf`,
ya presente en `fuentes/fiquipedia-enlaces/archivos/www.bocm.es/`), procesado
con

```
pdftotext -layout BOCM-20220726-2.PDF decreto.txt
```

Mismo procedimiento que en `fisica-quimica-2eso.md` y `fisica-quimica-3eso.md`;
el `-layout` no es opcional por el maquetado a dos columnas del boletín.

Nota legal: el artículo 13 de la Ley de Propiedad Intelectual excluye de la
protección del derecho de autor las disposiciones legales y reglamentarias.

Aviso práctico: `scripts/solapamiento.py` dará muchas coincidencias sobre este
archivo, porque otras fuentes transcriben el mismo texto legal. Es lo esperado.
El detector está pensado para `apuntes/`, no para esta carpeta.

## Qué cambia respecto a 3º ESO

Conviene tenerlo presente al escribir: en 4º el currículo es «más extenso y
especializado» (así lo dice el propio decreto en la introducción de la
materia), pensado para quien va a elegir un bachillerato de ciencias.

| | 3º ESO | 4º ESO |
|---|---|---|
| Criterios | 15 | **15** (mismo número; ver nota) |
| Modelo atómico | Núcleo, electrones, isótopos | **Modelos históricos hasta Bohr-Sommerfeld**, configuración electrónica y tabla periódica |
| Enlace y compuestos | Iones, enlace iónico/covalente, masa molecular | Añade **enlace metálico** y una **introducción a la química orgánica** (grupos funcionales, alcanos/alquenos/alquinos) |
| Cálculos químicos | Fórmulas, ajuste sencillo | Añade el **mol**, la constante de Avogadro, la **concentración molar** y la **estequiometría** con rendimiento de reacción |
| Cinemática | Movimiento, velocidad y aceleración de forma cualitativa | **MRU, MRUA y MCU** con ecuaciones y gráficas |
| Fuerzas | Leyes de Newton | Añade **carácter vectorial**, ley de la gravitación universal y **presión en fluidos** (Arquímedes, Pascal) |
| Energía | Formas y transformaciones, uso racional | Añade **energía mecánica** (cinética y potencial), su conservación y las **ondas** como transporte de energía |

El patrón es el mismo que entre 2º y 3º: los mismos bloques (A-E) se repiten en
todos los cursos, pero cada curso añade una capa de formalización matemática y
de modelos más abstractos sobre el mismo terreno.

> **Corrección (cotejo con el BOCM, sesión posterior)**: esta ficha decía antes
> «diecisiete» criterios en 4º ESO, copiando por error el recuento de otra
> materia. Contados uno a uno contra `BOCM-20220726-2.PDF`
> (`fuentes/fiquipedia-enlaces/archivos/www.bocm.es/`), 4º ESO tiene **quince**
> criterios (3+3+3+2+2+2, en las seis competencias específicas), el mismo
> número que 3º. Los quince criterios transcritos más abajo ya eran correctos
> y literales; solo estaba mal el recuento en esta introducción.

## Quince criterios en seis competencias específicas

### Competencia específica 1

**1.1.** Comprender y explicar con rigor los fenómenos fisicoquímicos
cotidianos a partir de los principios, teorías y leyes científicas adecuadas,
expresándolos de manera argumentada, utilizando diversidad de soportes y
medios de comunicación.

**1.2.** Resolver los problemas fisicoquímicos planteados mediante las leyes y
teorías científicas adecuadas, razonando los procedimientos utilizados para
encontrar las soluciones y expresando los resultados con corrección y
precisión.

**1.3.** Reconocer y describir situaciones problemáticas reales de índole
científica y emprender iniciativas en las que la ciencia, y en particular la
física y la química, pueden contribuir a su solución.

### Competencia específica 2

**2.1.** Emplear las metodologías propias de la ciencia en la identificación y
descripción de fenómenos científicos a partir de situaciones tanto observadas
en el mundo natural como planteadas a través de enunciados con información
textual, gráfica o numérica.

**2.2.** Predecir, para las cuestiones planteadas, respuestas que se puedan
comprobar con las herramientas y conocimientos adquiridos, tanto de forma
experimental como deductiva, aplicando el razonamiento lógico-matemático en su
proceso de validación.

**2.3.** Aplicar las leyes y teorías científicas más importantes para validar
hipótesis de manera informada y coherente con el conocimiento científico
existente, diseñando los procedimientos experimentales o deductivos
necesarios para resolverlas y analizando los resultados críticamente.

### Competencia específica 3

**3.1.** Emplear fuentes variadas fiables y seguras para seleccionar,
interpretar, organizar y comunicar información relativa a un proceso
fisicoquímico concreto, relacionando entre sí lo que cada una de ellas
contiene, extrayendo en cada caso lo más relevante para la resolución de un
problema y desechando todo lo que sea irrelevante.

**3.2.** Utilizar adecuadamente las reglas básicas de la física y la química,
incluyendo el uso correcto de varios sistemas de unidades, las herramientas
matemáticas necesarias y las reglas de la nomenclatura avanzadas, consiguiendo
una comunicación efectiva con toda la comunidad científica.

**3.3.** Aplicar con rigor las normas de uso de los espacios específicos de la
ciencia, como el laboratorio de física y química, asegurando la salud propia y
colectiva, la conservación sostenible del medio ambiente y el cuidado por las
instalaciones.

### Competencia específica 4

**4.1.** Utilizar de forma eficiente recursos variados, tradicionales y
digitales, mejorando el aprendizaje autónomo y la interacción con otros
miembros de la comunidad educativa, de forma rigurosa y respetuosa y
analizando críticamente las aportaciones de cada participante.

**4.2.** Trabajar de forma versátil con medios variados, tradicionales y
digitales, en la consulta de información y la creación de contenidos,
seleccionando y empleando con criterio las fuentes y herramientas más fiables,
desechando las menos adecuadas y mejorando el aprendizaje propio y colectivo.

### Competencia específica 5

**5.1.** Establecer actividades de cooperación como forma de construir un
medio de trabajo eficiente en la ciencia.

**5.2.** Emprender, de forma autónoma y de acuerdo a la metodología adecuada,
proyectos científicos que involucren al alumnado en la mejora de la sociedad y
que creen valor para el individuo y para la comunidad.

### Competencia específica 6

**6.1.** Reconocer y valorar, a través del análisis histórico de los avances
científicos, así como de situaciones y contextos actuales (líneas de
investigación, instituciones científicas, etc.), que la ciencia es un proceso
en permanente construcción.

**6.2.** Detectar las necesidades tecnológicas, ambientales, económicas y
sociales más importantes que demanda la sociedad, entendiendo la capacidad de
la ciencia para darles solución a través de la implicación de la ciudadanía.

## Contenidos

### A. Las destrezas científicas básicas

- Diseño del trabajo experimental y emprendimiento de proyectos de
  investigación: estrategias en la resolución de problemas mediante el uso de
  la experimentación y el tratamiento del error mediante la indagación, la
  deducción, la búsqueda de evidencias y el razonamiento lógico-matemático,
  haciendo inferencias válidas de las observaciones y obteniendo conclusiones
  que vayan más allá de las condiciones experimentales para aplicarlas a
  nuevos escenarios.
  - La investigación científica.
  - La medida y su error.
  - Análisis de datos experimentales.
- Empleo de diversos entornos y recursos de aprendizaje científico, como el
  laboratorio o los entornos virtuales, utilizando de forma correcta los
  materiales, sustancias y herramientas tecnológicas y atendiendo a las normas
  de uso de cada espacio asegurando y protegiendo así la salud propia y
  comunitaria, la seguridad en redes y el respeto hacia el medio ambiente.
  - Proyecto de investigación sencillo.
  - Utilización adecuada del material de laboratorio e instrumentos de
    medida.
  - Aplicación responsable de las normas de seguridad en el laboratorio.
- Uso del lenguaje científico: manejo adecuado de distintos sistemas de
  unidades y sus símbolos. Utilización de herramientas matemáticas adecuadas
  en diferentes escenarios científicos y de aprendizaje.
  - Las magnitudes.
  - Ecuaciones dimensionales.
  - El informe científico.
  - Expresión de resultados de forma rigurosa en diferentes formatos.
- Estrategias de interpretación y producción de información científica en
  diferentes formatos y a partir de diferentes medios: desarrollo del criterio
  propio basado en lo que el pensamiento científico aporta a la mejora de la
  sociedad para hacerla más justa, equitativa e igualitaria.
  - Utilización de herramientas tecnológicas en el entorno científico.
  - Selección, comprensión e interpretación de la información relevante de un
    texto de divulgación científica.
- Valoración de la cultura científica y del papel de científicos y científicas
  en los principales hitos históricos y actuales de la física y la química
  para el avance y la mejora de la sociedad.

### B. La materia

- Sistemas materiales: resolución de problemas y situaciones de aprendizaje
  diversas sobre las disoluciones y los gases, entre otros sistemas
  materiales significativos.
  - Los gases. Ley general de los gases.
  - Disoluciones.
- Modelos atómicos: desarrollo histórico de los principales modelos atómicos
  clásicos y cuánticos y descripción de las partículas subatómicas,
  estableciendo su relación con los avances de la física y la química.
  - Las partículas elementales.
  - Evolución de los modelos atómicos hasta el modelo de Bohr-Sommerfeld.
- Estructura electrónica de los átomos: configuración electrónica de un átomo
  y su relación con la posición del mismo en la tabla periódica y con sus
  propiedades fisicoquímicas.
  - Configuración electrónica de los elementos y posición en la tabla
    periódica.
- Compuestos químicos: su formación, propiedades físicas y químicas y
  valoración de su utilidad e importancia en otros campos como la ingeniería
  o el deporte.
  - El enlace químico: iónico, covalente y metálico.
  - Compuestos químicos de especial interés.
- Cuantificación de la cantidad de materia: cálculo del número de moles de
  sistemas materiales de diferente naturaleza, manejando con soltura las
  diferentes formas de medida y expresión de la misma en el entorno
  científico.
  - Masa atómica y molecular.
  - Concepto de mol. Constante de Avogadro.
  - Concentración molar de una disolución.
- Nomenclatura inorgánica: denominación de sustancias simples, iones y
  compuestos químicos binarios y ternarios mediante las normas de la IUPAC.
- Introducción a la nomenclatura de los compuestos orgánicos: denominación de
  compuestos orgánicos monofuncionales a partir de las normas de la IUPAC
  como base para entender la gran variedad de compuestos del entorno basados
  en el carbono.
  - Grupos funcionales principales.
  - Nomenclatura de alcanos, alquenos y alquinos.
  - Compuestos orgánicos de interés industrial y biológico.

### C. El cambio

- Ecuaciones químicas: ajuste de reacciones químicas y realización de
  predicciones cualitativas y cuantitativas basadas en la estequiometría,
  relacionándolas con procesos fisicoquímicos de la industria, el
  medioambiente y la sociedad.
  - Ajuste de ecuaciones químicas.
  - Cálculos estequiométricos. Rendimiento de una reacción.
  - Reacciones químicas de especial interés.
- Descripción cualitativa de reacciones químicas de interés: reacciones de
  combustión, neutralización y procesos electroquímicos sencillos, valorando
  las implicaciones que tienen en la tecnología, la sociedad o el
  medioambiente.
  - Tipos de reacciones químicas.
- Factores que influyen en la velocidad de las reacciones químicas:
  comprensión de cómo ocurre la reordenación de los átomos aplicando modelos
  como la teoría de colisiones y realización de predicciones en los procesos
  químicos cotidianos más importantes.
  - Aproximación al concepto de velocidad de reacción química.
  - Introducción a la energía en las reacciones químicas.
  - Mecanismo de las reacciones químicas.
  - Factores que influyen en la velocidad de una reacción química.

### D. La interacción

- Predicción y comprobación, utilizando la experimentación y el razonamiento
  matemático, de las principales magnitudes, ecuaciones y gráficas que
  describen el movimiento de un cuerpo, relacionándolo con situaciones
  cotidianas y con la mejora de la calidad de vida.
  - Movimiento rectilíneo y uniforme.
  - Movimiento rectilíneo uniformemente acelerado.
  - Movimiento circular uniforme.
- La fuerza como agente de cambios en los cuerpos: principio fundamental de la
  física que se aplica a otros campos como el diseño, el deporte o la
  ingeniería.
- Carácter vectorial de las fuerzas: uso del álgebra vectorial básica para la
  realización gráfica y numérica de operaciones con fuerzas y su aplicación a
  la resolución de problemas relacionados con sistemas sometidos a conjuntos
  de fuerzas, valorando su importancia en situaciones cotidianas.
  - Naturaleza vectorial de las fuerzas.
- Principales fuerzas del entorno cotidiano: reconocimiento del peso, la
  normal, el rozamiento, la tensión o el empuje, y su uso en la explicación
  de fenómenos físicos en distintos escenarios.
  - Fuerzas que actúan sobre los cuerpos.
  - Cálculo de la resultante de las fuerzas que actúan sobre un cuerpo en
    diferentes situaciones.
- Ley de la gravitación universal: atracción entre los cuerpos que componen
  el universo. Concepto de peso.
- Fuerzas y presión en los fluidos: efectos de las fuerzas y la presión sobre
  los líquidos y los gases, estudiando los principios fundamentales que las
  describen.
  - Concepto de presión. Presión hidrostática. Presión atmosférica.
  - Principio de Arquímedes y principio de Pascal.
  - Física de la atmósfera.

### E. La energía

- La energía: formulación y comprobación de hipótesis sobre las distintas
  formas y aplicaciones de la energía, a partir de sus propiedades y del
  principio de conservación, como base para la experimentación y la
  resolución de problemas relacionados con la energía mecánica en situaciones
  cotidianas.
  - Energía cinética y energía potencial.
  - Energía mecánica. Conservación de la energía mecánica.
- Transferencias de energía: el trabajo y el calor como formas de
  transferencia de energía entre sistemas relacionados con las fuerzas o la
  diferencia de temperatura.
  - El trabajo y la energía mecánica. Potencia.
  - Efecto del calor sobre los cuerpos.
  - Transformación entre calor y trabajo.
- Reconocimiento del transporte de energía mediante ondas mecánicas y
  electromagnéticas. La luz y el sonido como ondas que transfieren energía.
  - Utilización de la energía del Sol como fuente de energía limpia y
    renovable.
- La energía en nuestro mundo: estimación de la energía consumida en la vida
  cotidiana mediante la búsqueda de información contrastada, la
  experimentación y el razonamiento científico, comprendiendo la importancia
  de la energía en la sociedad.

## Reparto por temas de estos apuntes

| Tema | Bloque | Criterios trabajados |
|---|---|---|
| 01 · El trabajo científico en 4º ESO | A | 2.1, 2.2, 3.2, 3.3 |
| 02 · Gases y disoluciones | B | 1.2, 3.2 |
| 03 · Modelos atómicos y partículas subatómicas | B | 1.1, 6.1 |
| 04 · Estructura electrónica y tabla periódica | B | 1.1, 3.2 |
| 05 · El enlace químico | B | 1.1, 1.2 |
| 06 · El mol y los cálculos químicos | B | 1.2, 3.2 |
| 07 · Formulación y nomenclatura inorgánica | B | 3.2 |
| 08 · Introducción a la química orgánica | B | 1.1, 3.2 |
| 09 · Ecuaciones químicas y estequiometría | C | 1.2, 2.2, 2.3 |
| 10 · Tipos de reacciones y velocidad de reacción | C | 1.1, 2.3 |
| 11 · Cinemática: movimiento rectilíneo y circular | D | 1.2, 2.2 |
| 12 · Fuerzas, gravitación y presión en fluidos | D | 1.1, 1.2, 3.2 |
| 13 · Energía, trabajo, calor y ondas | E | 1.1, 1.2, 1.3 |

Advertencias sobre el reparto:

- **Los criterios 3.1, 4.1, 4.2, 5.1, 5.2 y 6.2 se trabajan mal en un apunte.**
  Emplear fuentes variadas de forma autónoma (3.1), trabajar con medios
  digitales (4.1, 4.2), cooperar en un proyecto (5.1, 5.2) y detectar
  necesidades sociales de la ciencia (6.2) se evalúan haciendo un proyecto de
  investigación real, no leyendo un tema. No se fuerzan en la tabla; quedan
  para las situaciones de aprendizaje y el trabajo de laboratorio del aula.
- **El bloque B concentra siete de los trece temas** porque es, con
  diferencia, el más extenso del curso (modelos atómicos, estructura
  electrónica, enlace, mol y dos nomenclaturas). Es una decisión didáctica
  para no amontonar conceptos nuevos en un único apunte, coherente con la
  regla de «un concepto nuevo por sección» de `APUNTES.md`.
- **La química orgánica (tema 08) es solo introductoria**, tal y como pide el
  decreto («introducción a la nomenclatura», «compuestos monofuncionales»): no
  se pretende agotar el tema, sino sentar las bases de la nomenclatura
  orgánica antes de un eventual bachillerato de ciencias.
