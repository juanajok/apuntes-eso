import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../Crear apuntes.html",import.meta.url),"utf8");
const data = JSON.parse(html.match(/<script id="catalogo" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const js = html.match(/<script id="logica">([\s\S]*?)<\/script>/)[1];
const app = {};
vm.runInNewContext(js,app);
assert.equal(data.grupos.length,11);
assert.equal(data.grupos.reduce((n,g)=>n+g.temas.length,0),140);
for (const g of data.grupos) {
  for(const tema of g.temas){
    const p = app.mensaje(data,g,tema.titulo,3,"Con apoyo","Incluir una tabla",false);
    for(const parte of [tema.titulo,g.materia,g.curso,"3 sesiones","Incluir una tabla","Autoevaluación","Soluciones", "DUA"]) assert.ok(p.includes(parte),parte);
    assert.ok(p.includes("1.") || p.includes("2."));
    assert.ok(!p.includes("criterios_evaluacion:"));
  }
  const p = app.mensaje(data,g,"Tema nuevo",1,"Equilibrado","",true);
  assert.ok(p.includes("1 sesión") && p.includes("criterios_evaluacion:"));
  assert.ok(p.includes(g.criterios["1.1"]));
  assert.equal(app.mensaje(data,g,"   ",1,"Equilibrado","",false),"");
}
assert.doesNotMatch(html,/<(?:script|img|link) [^>]*(?:src|href)="https?:/);
for (const match of html.matchAll(/<script id="(?:logica|interfaz)">([\s\S]*?)<\/script>/g)) new vm.Script(match[1]);
console.log("11 grupos y 140 temas comprobados.");
