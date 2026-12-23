import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../Crear apuntes.html",import.meta.url),"utf8");
const data = JSON.parse(html.match(/<script id="catalogo" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const js = html.match(/<script id="logica">([\s\S]*?)<\/script>/)[1];
const app = {};
vm.runInNewContext(js,app);

const grupo = (materia,curso)=>data.grupos.find(g=>g.materia===materia&&g.curso===curso);
const conCriterios = data.grupos.filter(g=>Object.keys(g.criterios).length);
const sinCriterios = data.grupos.filter(g=>!Object.keys(g.criterios).length);

assert.equal(data.grupos.length,230);
assert.deepEqual([...new Set(data.grupos.map(g=>g.etapa))].sort(),["bach","eso","primaria"]);
assert.equal(data.grupos.reduce((n,g)=>n+g.temas.length,0),140);
assert.ok(conCriterios.length>0 && sinCriterios.length>0,"El catálogo debe tener grupos con y sin criterios.");

// --- Normalización de temas (P06) -----------------------------------------
assert.equal(app.normalizar("  LA   Célula "),"la celula");
assert.equal(app.normalizar("Física y Química"),"fisica y quimica");
const bio1 = grupo("Biología y Geología","1º ESO");
const celula = bio1.temas.find(t=>t.titulo==="La célula");
assert.ok(celula,"Falta el tema de ejemplo «La célula».");
for(const variante of ["La célula","la celula","  LA   CÉLULA  ","La   Celula"]){
  assert.equal(app.buscarTema(bio1,variante)?.titulo,"La célula",variante);
  const p = app.mensaje(data,bio1,variante,3,"Equilibrado","",false);
  assert.ok(p.includes("Saberes de referencia: "+celula.saberes),variante);
  assert.ok(p.includes("Criterios disponibles para esta propuesta:"),variante);
  for(const codigo of celula.codigos) assert.ok(p.includes(codigo+". "),variante);
  for(const codigo of Object.keys(bio1.criterios).filter(c=>!celula.codigos.includes(c))) {
    assert.ok(!p.includes(codigo+". "),`${variante} no debe incluir el criterio ${codigo}`);
  }
}
assert.equal(app.buscarTema(bio1,"La célula: ciclo celular, mitosis y meiosis"),null);

// --- Límites de título y programación (P11, P07) ---------------------------
assert.equal(app.problemaTema("La célula"),"");
assert.equal(app.problemaTema("a".repeat(120)),"");
assert.match(app.problemaTema("a".repeat(121)),/120/);
assert.match(app.problemaTema("Tema con {llaves}"),/\{/);
assert.match(app.problemaTema("Tema con <etiquetas>"),/</);
assert.match(app.problemaTema("   "),/Escribe un tema/);
const programacion = "1.1. Practicar deportes colectivos y hábitos saludables.\n2.1. Valorar la cooperación y el juego limpio.\nTexto suelto sin código.";
assert.deepEqual([...app.parsearProgramacion(programacion)].map(c=>c.codigo),["1.1","2.1"]);

// --- Mensaje habitual (texto para Word) ------------------------------------
assert.equal(app.mensaje(data,bio1,"   ",1,"Equilibrado","",false),"");
for (const g of data.grupos) {
  for(const tema of g.temas){
    const p = app.mensaje(data,g,tema.titulo,3,"Con apoyo","Incluir una tabla",false);
    for(const parte of [tema.titulo,g.materia,g.curso,"3 sesiones","Incluir una tabla","Autoevaluación","Soluciones", "DUA"]) assert.ok(p.includes(parte),parte);
    assert.ok(p.includes("1.") || p.includes("2."));
    assert.ok(!p.includes("criterios_evaluacion:"));
  }
  const p = app.mensaje(data,g,"Tema nuevo",1,"Equilibrado","",false);
  assert.ok(p.includes("1 sesión") && !p.includes("criterios_evaluacion:"));
  if (Object.keys(g.criterios).length) {
    assert.ok(p.includes("Criterios disponibles para esta propuesta:"));
    for (const [codigo,texto] of Object.entries(g.criterios)) assert.ok(p.includes(codigo+". "+texto),codigo);
  } else {
    assert.ok(p.includes("Criterios de la programación del centro"),g.materia);
    assert.ok(p.includes("No inventes códigos"),g.materia);
  }
}

// --- Materias sin currículo: programación del centro (P07) -----------------
const deporte = grupo("Deporte","1º ESO");
const deGeneric = app.mensaje(data,deporte,"Baloncesto y hábitos saludables",3,"Equilibrado","",false,programacion);
assert.ok(deGeneric.includes("Criterios de la programación del centro:"));
assert.ok(deGeneric.includes("1.1. Practicar deportes colectivos"));
assert.ok(deGeneric.includes("2.1. Valorar la cooperación"));
assert.ok(!deGeneric.includes("Pídelos al docente"));
const deQmd = app.mensaje(data,deporte,"Baloncesto y hábitos saludables",3,"Equilibrado","",true,programacion);
assert.ok(deQmd.includes("Códigos permitidos: 1.1, 2.1"));
assert.ok(deQmd.includes("1.1. Practicar deportes colectivos"));
assert.equal(app.mensaje(data,deporte,"Baloncesto y hábitos saludables",3,"Equilibrado","",true),"");

// --- Mensaje QMD: contrato coherente con la app (P01/P02) ------------------
const prohibidas = [
  /gu[ií]a\s+(?:pedag[oó]gica\s+)?adjunta/i,
  /El programa añadirá/i,
  /El programa inserta/i,
  /el programa monta/i,
  /El programa (?:añadir|insertar|montar)/i,
  /Cierra con un resumen visual/i,
  /Autoevaluación con 8 a 12 preguntas/i,
  /sin envolverlo en un bloque de código/i,
  /rúbrica sencilla/i,
];
const obligatorias = [
  "Ficha de la unidad","¿Qué vas a aprender?","¿Qué necesitas recordar?","Resumen visual",
  "Para ampliar","Error frecuente","Ejemplo resuelto","Ejemplo a medias","●","●●","●●●",
  "Rúbrica de autochequeo","Lo esencial en 5 líneas","### Ejercicios",
  "bloque:","saberes_basicos:","criterios_evaluacion:","trazabilidad:","dua:","autoevaluacion:",
  "8 a 12","único bloque de código markdown","Códigos permitidos:","Aula Clara",
  "No escribas en el cuerpo","Autoevaluación","Soluciones",
];
for (const g of conCriterios) {
  const p = app.mensaje(data,g,"Tema nuevo",3,"Equilibrado","",true);
  const codigos = Object.keys(g.criterios);
  for(const parte of obligatorias) assert.ok(p.includes(parte),`${g.materia} ${g.curso}: falta ${parte}`);
  assert.ok(p.includes("Códigos permitidos: "+codigos.join(", ")),`${g.materia} ${g.curso}: códigos permitidos`);
  for(const [codigo,texto] of Object.entries(g.criterios)) assert.ok(p.includes(codigo+". "+texto),codigo);
  for(const regex of prohibidas) assert.doesNotMatch(p,regex,`${g.materia} ${g.curso}: ${regex}`);
  assert.ok(!/^## Autoevaluación/m.test(p),"No debe pedir el encabezado Autoevaluación en el cuerpo");
  assert.ok(!/^## Soluciones/m.test(p),"No debe pedir el encabezado Soluciones en el cuerpo");
}
// Con tema guardado, QMD ofrece todos los códigos del grupo y conserva los saberes.
const qmdCelula = app.mensaje(data,bio1,"la celula",3,"Equilibrado","",true);
assert.ok(qmdCelula.includes("Saberes de referencia: "+celula.saberes));
assert.ok(qmdCelula.includes("Códigos permitidos: "+Object.keys(bio1.criterios).join(", ")));
assert.ok(qmdCelula.includes("Código permitido") || qmdCelula.includes("Códigos permitidos:"));

// El HTML sigue siendo autocontenido y sus scripts compilan.
assert.doesNotMatch(html,/<(?:script|img|link) [^>]*(?:src|href)="https?:/);
for (const match of html.matchAll(/<script id="(?:logica|interfaz)">([\s\S]*?)<\/script>/g)) new vm.Script(match[1]);
console.log("Catálogo, mensaje Word, mensaje QMD y materias sin currículo comprobados.");
