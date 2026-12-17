"use strict";
const $=id=>document.getElementById(id);
const nombres={cola:"En espera",trabajando:"En proceso",error:"Interrumpido",bloqueado:"Corregir",
  corregir:"Corrección docente",revision:"Por aprobar",borrador:"Borrador",aprobado:"Aprobado"};
let catalogo, tareas=[], elegido="", reloj, vista="inicio";
const activo=t=>["trabajando","cola"].includes(t.estado);
const grupo=()=>catalogo.grupos.find(g=>g.id===$("grupo").value);
const tema=()=>grupo().temas.find(t=>t.id===$("tema").value);
const nuevo=()=>document.querySelector("input[name=modo]:checked").value==="nuevo";

function nodo(tipo,valor,clase=""){
  const n=document.createElement(tipo);
  n.className=clase;n.textContent=valor;return n;
}
function opciones(id,datos,valor){
  $(id).replaceChildren(...datos.map(([v,t])=>new Option(t,v)));
  if(datos.some(([v])=>v===valor)) $(id).value=valor;
}
function aviso(err){
  $("error").textContent=err.message;
  $("error").hidden=false;
  $("error").scrollIntoView({block:"center"});
}
async function api(url,datos){
  const res=await fetch("/"+url,datos?{method:"POST",headers:{"X-Aula":"1","Content-Type":"application/json"},
    body:JSON.stringify(datos)}:{});
  if(!res.ok){
    if(res.status===400)throw Error((await res.json()).error);
    throw Error("No se pudo completar la operación. Comprueba que Aula Clara está abierta.");
  }
  return res.json();
}
function etapas(paso){
  $("pasos").replaceChildren(...["Configurar","Preparar","Revisar","Descargar"].map((nombre,i)=>{
    const li=nodo("li","",i===paso?"activo":i<paso?"hecho":"");
    li.append(nodo("span",i<paso?"✓":i+1),nombre);
    if(i===paso)li.setAttribute("aria-current","step");
    return li;
  }));
}
function mostrar(id){
  clearTimeout(reloj);vista=id;
  for(const v of ["inicio","anteriores","trabajo"])$(v).hidden=id!==v;
  $("avance").hidden=id==="anteriores";
  $("error").hidden=true;
  $("crear").removeAttribute("aria-current");$("historial").removeAttribute("aria-current");
  $(id==="anteriores"?"historial":"crear").setAttribute("aria-current","page");
  etapas(0);window.scrollTo(0,0);
}
function panel(titulo,...contenido){
  $("cabecera").textContent=titulo;
  $("contenido").replaceChildren(...contenido);
  $("modal").showModal();
}
function materias(valor){
  const lista=catalogo.grupos.filter(g=>g.etapa===$("etapa").value).map(g=>g.materia);
  opciones("materia",[...new Set(lista)].sort((a,b)=>a.localeCompare(b,"es")).map(m=>[m,m]),valor);
}
function grupos(id){
  opciones("grupo",catalogo.grupos.filter(g=>g.etapa===$("etapa").value&&g.materia===$("materia").value).map(g=>[g.id,g.curso]),id);
}
function temas(id){
  if($("temario").value)$("titulo").value="";
  temario();
  opciones("tema",grupo().temas.map(t=>[t.id,t.titulo]),id);
}
function temario(){
  const s=$("temario"),g=grupo();
  const unidades=g.temas.map(t=>t.titulo);
  const programa=g.programacion?$("programacion").value.split("\n").filter(t=>/^\s*\d+\.\d+/.test(t))
    .map(t=>t.replace(/^\s*\d+\.\d+\.?\s*/,"").trim().slice(0,120)).filter(Boolean):g.temario;
  const titulos=new Set();
  s.replaceChildren(new Option("Escribir un tema propio o elegir de la lista",""));
  for(const [etiqueta,lista] of [["Unidades de este curso",unidades],[g.programacion?"Tu programación":"Contenidos del currículo",programa]]){
    const bloque=document.createElement("optgroup");bloque.label=etiqueta;
    for(const titulo of lista){
      if(titulos.has(titulo)||titulo.length>120)continue;
      bloque.append(new Option(titulo,titulo));titulos.add(titulo);
    }
    if(bloque.childElementCount)s.append(bloque);
  }
  s.disabled=!titulos.size;
  if(s.disabled)s.options[0].text="Introduce primero los criterios de tu centro";
  s.value=titulos.has($("titulo").value)?$("titulo").value:"";
  $("ayudaTema").textContent=s.disabled?"Escribe el título o añade más abajo los criterios de tu programación para elegir uno.":
    "Puedes modificar el título. La IA creará un apunte nuevo para tu clase.";
}
function revisarGuardado(t){
  const cuenta=nodo("select","");cuenta.id="cuentaRevision";
  const campo=nodo("label","Cuenta para revisar el texto y las páginas");campo.append(cuenta);
  const permiso=nodo("label","","seguro"),aceptar=nodo("input","");
  aceptar.type="checkbox";
  permiso.append(aceptar,"Permitir servicios de pago para esta revisión");
  const disponibles=catalogo.proveedores.filter(p=>cuentas[p]&&!motores.texto.includes(p)
    &&(!t.datos.solo_recomendadas||catalogo.motores_recomendados.includes(p)));
  permiso.hidden=!disponibles.some(pago);
  const enviar=nodo("button","Iniciar los siete controles","primary"),nota=nodo("p","","note");
  const conectar=nodo("button","Configurar otra cuenta","link");
  conectar.onclick=()=>{$("modal").close();misCuentas()};
  const alerta=nodo("p","","warn");alerta.setAttribute("role","alert");
  function actualizar(){
    const lista=disponibles.filter(p=>aceptar.checked||!pago(p));
    opciones("cuentaRevision",lista.map(p=>[p,etiquetasIA[p]]),cuenta.value||t.datos.revisor);
    enviar.disabled=campo.hidden=!lista.length;
    nota.textContent=lista.length?"Se enviarán el texto, el currículo, muestras de las fuentes e imágenes de Word y PDF a la cuenta que elijas. Se consumirá cuota.":
      "Necesitas una cuenta que pueda leer texto e imágenes y respete la selección de fuentes de este apunte.";
  }
  aceptar.onchange=actualizar;
  enviar.onclick=async()=>{
    enviar.disabled=true;
    try{
      const nueva=await api("revisar",{id:t.id,revisor:cuenta.value,sin_coste:!aceptar.checked});
      $("modal").close();abrir(nueva.id);
    }catch(e){alerta.textContent=e.message;enviar.disabled=false}
  };
  panel("Revisar el apunte guardado",nodo("p","Se conservará el original. Revisaremos una copia con el mismo texto y las mismas fuentes permitidas, sin redactar de nuevo."),
    nodo("p",Object.keys(catalogo.jueces).join(" · "),"note"),campo,permiso,nota,alerta,enviar,conectar);
  actualizar();
}

let cuentas, manual=false;
const suscripciones=["chatgpt","claude","codex","agy","grok","ollama"];
function preferida(){
  try{return localStorage.getItem("aula.redactor")||""}catch{return ""}
}
function recordar(p){
  try{localStorage.setItem("aula.redactor",p)}catch{}
}
const etiquetasIA={agy:"Google · Antigravity",grok:"Grok · Grok Build",claude:"Claude Code · Mi suscripción",codex:"Codex · Mi ChatGPT",
  "gemini-web":"Gemini con mi cuenta del centro","claude-web":"Claude con mi cuenta",
  local:"Comprobación básica en mi equipo",chatgpt:"ChatGPT · Mi plan",ollama:"Ollama · En este equipo",
  gemini:"Gemini del centro · Automático",anthropic:"Claude del centro · Automático"};
const pago=p=>Object.hasOwn(motores.servicios,p);
const asistido=p=>p.endsWith("-web");
const soloRecomendadas=()=>$("soloRecomendadas").checked;
const sitiosMarcados=()=>Array.from($("sitiosAprobados").querySelectorAll(":checked"),c=>c.value);
function cargarSitios(){
  const bancos=catalogo.bancos_docentes;
  const docentes=nodo("fieldset","","tipoSitio"), apoyo=nodo("fieldset","","tipoSitio");
  docentes.append(nodo("legend","Bancos y materiales docentes"));
  apoyo.append(nodo("legend","Fuentes especializadas de apoyo"));
  for(const [sitio,nombre] of Object.entries(catalogo.sitios_recomendados)){
    const etiqueta=nodo("label","","seguro"), casilla=nodo("input","");
    casilla.type="checkbox";casilla.value=sitio;casilla.checked=true;
    etiqueta.append(casilla,nombre);
    (bancos[sitio]?docentes:apoyo).append(etiqueta);
  }
  $("sitiosAprobados").append(docentes,apoyo);
  const enlaces=nodo("details","");
  enlaces.append(nodo("summary","Abrir los bancos de recursos"));
  for(const [sitio,url] of Object.entries(bancos)){
    enlaces.append(externo(catalogo.sitios_recomendados[sitio],url));
  }
  $("sitiosAprobados").append(enlaces);
  const manuales=nodo("details","");
  manuales.append(nodo("summary","Fuentes para consultar manualmente"));
  for(const ficha of catalogo.referencias_manuales){
    manuales.append(externo(ficha.nombre,ficha.url),nodo("p",ficha.detalle,"note"));
  }
  $("sitiosAprobados").append(manuales);
}
function proveedores(reiniciar=false){
  const auto=[...suscripciones,...Object.keys(motores.servicios)].filter(p=>cuentas[p]&&(!pago(p)||!$("seguro").checked)
    &&(!soloRecomendadas()||catalogo.motores_recomendados.includes(p)));
  const lista=ps=>ps.map(p=>[p,etiquetasIA[p]]);
  const anterior=$("proveedor").value;
  const preferencia=preferida();
  const seleccion=reiniciar||!anterior?preferencia:anterior;
  const disponibles=manual?["gemini-web","claude-web"]:auto;
  opciones("proveedor",lista(disponibles),seleccion);
  if(!manual&&suscripciones.includes(seleccion)&&!auto.includes(seleccion)){
    $("proveedor").add(new Option("Selecciona otra cuenta","",true,true),0);
    $("proveedor").value="";
  }
  const predeterminado=nuevo()&&!manual?$("proveedor").value:"local";
  const revisor=reiniciar||!anterior?predeterminado:$("revisor").value;
  opciones("revisor",lista(["local",...auto]),revisor);

}
const dimensiones=()=>Object.keys(catalogo.jueces).filter(n=>n!=="Presentación");
function reparto(){
  const r=$("revisor").value;
  if(!r||r==="local"||$("revisionIA").hidden)return {panel:{},segundo:"",arbitro:""};
  const panel={};
  dimensiones().forEach((n,i)=>{if($("juez"+i)?.value)panel[n]=$("juez"+i).value});
  return {panel,segundo:$("segundo").value,arbitro:$("arbitro").value};
}
function revisoresExtra(d){
  return [...new Set([...Object.values(d.panel||{}),d.segundo,d.arbitro].filter(Boolean))];
}
function limitesPorProveedor(){
  return Object.fromEntries([...$("limitesProveedor").querySelectorAll("select")]
    .filter(s=>s.value).map(s=>[s.dataset.proveedor,Number(s.value)]));
}
function mostrarLimites(proveedores){
  const zona=$("limitesProveedor"),clave=JSON.stringify(proveedores);
  if(zona.dataset.clave===clave)return;
  zona.dataset.clave=clave;
  const anteriores=limitesPorProveedor();
  zona.replaceChildren();
  for(const proveedor of proveedores){
    const label=nodo("label","Límite para "+etiquetasIA[proveedor]),select=nodo("select","");
    select.dataset.proveedor=proveedor;
    for(const valor of ["",1,2,3]){
      const opcion=nodo("option",valor||"Usar límite general");
      opcion.value=valor;
      select.append(opcion);
    }
    select.value=anteriores[proveedor]||"";
    label.append(select);zona.append(label);
  }
}
function mostrarReparto(r,falta){
  const cuentas=Array.from($("revisor").options).filter(o=>o.value!=="local"&&o.value!==r);
  const zona=$("reparto");
  zona.hidden=falta||r==="local"||!cuentas.length;
  const clave=JSON.stringify([r,cuentas.map(o=>o.value),zona.hidden]);
  if(zona.dataset.clave!==clave){
    zona.dataset.clave=clave;
    $("dimensiones").replaceChildren();
    dimensiones().forEach((n,i)=>{
      const label=nodo("label",n),select=nodo("select","");
      select.id="juez"+i;
      label.append(select);$("dimensiones").append(label);
      opciones(select.id,[["","Usar "+etiquetasIA[r]],...cuentas.map(o=>[o.value,o.text])],"");
    });
    $("segundo").replaceChildren();$("arbitro").replaceChildren();
  }
  const otras=cuentas.filter(o=>!Object.values(reparto().panel).includes(o.value));
  opciones("segundo",[["","Sin segunda lectura"],...otras.map(o=>[o.value,o.text])],$("segundo").value);
  const arbitros=otras.filter(o=>o.value!==$("segundo").value);
  $("elegirArbitro").hidden=!$("segundo").value||!arbitros.length;
  opciones("arbitro",[["","Conservar la revisión más exigente"],...arbitros.map(o=>[o.value,o.text])],
           $("elegirArbitro").hidden?"":$("arbitro").value);
  const extra=revisoresExtra(reparto());
  mostrarLimites(r&&r!=="local"&&!falta?[r,...extra]:[]);
  $("destinos").textContent=extra.length?"También enviaremos material a "+extra.map(p=>etiquetasIA[p]).join(", ")+".":"";
  $("destinos").hidden=!extra.length;
}
function registrarRevision(t){
  const resultado=nodo("select","");resultado.id="resultadoDocente";
  resultado.append(new Option("Selecciona una opción",""),new Option("Lo usaría tal cual","bien"),
    new Option("Solo haría cambios menores","menor"),new Option("Hay que corregir un error importante","grave"));
  const eleccion=nodo("label","¿Qué cambiarías antes de llevarlo a clase?");eleccion.append(resultado);
  const nota=nodo("textarea","");nota.maxLength=800;nota.rows=4;
  const detalle=nodo("label","Indica el apartado y la corrección. Evita datos personales.");detalle.append(nota);
  const check=nodo("input","");check.type="checkbox";check.id="independiente";
  const declaracion=nodo("label","","seguro");declaracion.append(check,"He evaluado la versión completa sin participar en su creación y sin consultar los dictámenes.");
  const guardar=nodo("button","Guardar revisión","primary"),mensaje=nodo("p","","warn");
  mensaje.setAttribute("role","alert");
  guardar.onclick=async()=>{
    if(!resultado.value){mensaje.textContent="Elige una opción.";return}
    guardar.disabled=true;
    try{
      await api("auditar",{id:t.id,resultado:resultado.value,nota:nota.value,independiente:check.checked});
      $("modal").close();abrir(t.id);
    }catch(e){mensaje.textContent=e.message;guardar.disabled=false}
  };
  panel("Revisión docente",nodo("p","Se guarda una sola vez por versión. Un error importante impide aprobarla. Podrás corregirla creando otra versión."),eleccion,detalle,declaracion,mensaje,guardar);
}
function calidadTrabajo(t){
  const c=t.controles,g=t.gasto,d=t.datos;
  $("auditar").hidden=!!t.auditoria||!["revision","aprobado"].includes(t.estado);
  $("auditar").onclick=()=>registrarRevision(t);
  const zona=$("calidadTrabajo");zona.replaceChildren();
  if(t.auditoria){
    const ficha=t.auditoria;
    zona.append(nodo("p","Revisión docente · "+({bien:"Sin cambios",menor:"Cambios menores",grave:"Necesita corrección"})[ficha.resultado]+" "+ficha.nota,
      ficha.resultado==="grave"?"warn":"control"));
  }
  if(!g||activo(t))return;
  const info=nodo("details","");
  info.append(nodo("summary","Comprobaciones y consumo"));
  if(c?.legibilidad){
    info.append(nodo("p",c.calculos?"Expresiones revisadas automáticamente: "+c.calculos+".":"No se han identificado cálculos compatibles con la revisión automática."));
    if(c.omitidas)info.append(nodo("p","Igualdades que requieren revisión manual por su formato: "+c.omitidas+"."));
    if(c.legibilidad.palabras)info.append(nodo("p","Legibilidad orientativa · Fernández-Huerta "+c.legibilidad.fernandez_huerta+" · Szigriszt "+c.legibilidad.szigriszt+". Una puntuación mayor indica una lectura más sencilla."));
    if(c.similitud.length)info.append(nodo("p","Mayor similitud de vocabulario con las muestras: "+Math.max(...c.similitud).toLocaleString("es-ES")+" en una escala de 0 a 1. Por sí sola no demuestra copia."));
  }
  info.append(nodo("p",g.consultas+" consultas de IA · "+t.vuelta+" rondas de corrección · "+g.hallazgos+" observaciones acumuladas."));
  if(g.consultas){
    const euros=n=>n.toLocaleString("es-ES",{style:"currency",currency:"EUR",maximumFractionDigits:6});
    info.append(nodo("p",g.tokens+" unidades de texto (tokens) comunicadas en "+g.medidas+" de "+g.consultas+" consultas. "+
      (g.euros===null?"Coste desconocido. Faltan tarifas o datos de uso.":"Coste estimado "+euros(g.euros)+(g.por_hallazgo===null?"":" · "+euros(g.por_hallazgo)+" por observación")+".")));
    if(t.consumo.some(f=>f.rol==="Redacción")&&t.consumo.some(f=>Object.hasOwn(catalogo.jueces,f.rol)&&f.proveedor===d.proveedor))
      info.append(nodo("p","La redacción y parte de la revisión comparten proveedor. Pueden cometer errores similares."));
    info.append(nodo("p","Las notas expresan el cumplimiento de los criterios. La fiabilidad histórica se consulta en Mis apuntes."));
  }
  if(t.tiempos?.Total){
    const segundos=n=>n.toLocaleString("es-ES",{maximumFractionDigits:2})+" s";
    info.append(nodo("p","Tiempo total "+segundos(t.tiempos.Total)+
      (g.primera_ronda?" · Superó la revisión en la primera ronda.":"")));
    for(const [etapa,duracion] of Object.entries(t.tiempos)){
      if(etapa!=="Total")info.append(nodo("p",etapa+" · "+segundos(duracion)));
    }
    for(const [rol,uso] of Object.entries(g.roles||{})){
      const medicion=uso.medidas?" · "+uso.tokens+" tokens en "+uso.medidas+" consultas medidas":" · Sin medición de tokens";
      info.append(nodo("p",rol+" · "+uso.consultas+" consultas"+medicion));
    }
    for(const [juez,bloqueos] of Object.entries(g.bloqueos||{})){
      info.append(nodo("p",juez+" · "+bloqueos+" rondas bloqueadas"));
    }
  }
  zona.append(info);
}
function mostrarCalidad(datos){
  const zona=$("medicion"),r=datos.total;
  zona.replaceChildren(nodo("h2","Calidad de los apuntes"));
  const tasa=x=>x.toLocaleString("es-ES",{maximumFractionDigits:2})+" %";
  function resumen(x){
    return x.auditados+" de "+x.candidatos+" con revisión independiente · "+x.graves+" con errores importantes"+
      (x.auditados?". Límite inferior orientativo al 95 % de confianza: "+tasa(x.inferior)+".":"");
  }
  zona.append(nodo("p",r.auditados?tasa(r.aceptacion)+" sin errores importantes en la muestra revisada.":"Aún no hay revisiones independientes para estimar la fiabilidad.","dato"));
  if(r.candidatos)zona.append(nodo("p",resumen(r)));
  const detalle=nodo("details","");
  detalle.append(nodo("summary","Cómo se mide y resultados por curso"),
    nodo("p","Se cuenta la primera versión de cada trabajo que supera las siete revisiones. Solo las evaluaciones marcadas como independientes determinan el porcentaje. Una muestra pequeña o elegida a mano puede dar una impresión equivocada. El objetivo es alcanzar un 99 % sin errores importantes."),
    nodo("p","Para aportar una revisión, abre un apunte que haya superado los controles y pulsa «Registrar revisión docente»."));
  for(const [k,v] of Object.entries(datos.grupos)){
    if(!v.candidatos)continue;
    const [id,...config]=k.split(" · "),grupo=catalogo.grupos.find(g=>g.id===id);
    const fila=nodo("details","");
    fila.append(nodo("summary",(grupo?grupo.materia+" · "+grupo.curso:id)+(v.auditados?" · "+tasa(v.aceptacion):" · Sin datos")),
      nodo("p",resumen(v)),nodo("small","Versión y motores · "+config.join(" · ")));
    detalle.append(fila);
  }
  zona.append(detalle);
  const ensayo=datos.ensayo;
  if(ensayo){
    const pruebas=nodo("details","");
    const [medidos,total]=ensayo.cobertura,m=ensayo.total;
    pruebas.append(nodo("summary","Pruebas técnicas del sistema"),
      nodo("p",(ensayo.origen==="sintético"?"Casos de prueba generados":"Casos con etiquetas de especialistas")+" · "+(ensayo.proveedor==="local"?"Comprobaciones en este equipo":etiquetasIA[ensayo.proveedor]||ensayo.proveedor)),
      nodo("p","Se evaluaron "+medidos+" de "+total+" casos. Se detectaron "+m.tp+" de "+(m.tp+m.fn)+" errores. Se rechazaron "+m.fp+" de "+(m.fp+m.tn)+" ejemplos válidos."),
      nodo("p","Estas pruebas se mantienen separadas de los resultados de revisión docente."));
    zona.append(pruebas);
  }
}

function refrescar(){

  const ia=nuevo(), p=ia?$("proveedor").value:"local", r=$("revisor").value;
  const falta=ia&&!p, sinTema=!ia&&!tema();
  $("sinTemas").hidden=!sinTema;
  $("crearDesdeTema").hidden=$("deLista").hidden=ia||sinTema;
  $("campoProgramacion").hidden=!ia||!grupo().programacion;
  $("programacion").required=!$("campoProgramacion").hidden;
  $("deIA").hidden=!ia;
  $("sitiosAprobados").hidden=$("ayudaSitios").hidden=!soloRecomendadas();
  $("tipoFlujo").hidden=$("cambiarModo").hidden=!ia;
  $("tipoFlujo").textContent=manual?"Redacción manual en otra pestaña":"Redacción automática";
  $("cambiarModo").hidden=!ia||soloRecomendadas();
  $("cambiarModo").textContent=manual?"Volver a la redacción automática":"Prefiero usar Gemini o Claude manualmente";
  $("redaccion").hidden=!ia||!$("proveedor").options.length;
  $("revisionIA").hidden=$("explica").hidden=falta;
  $("empezar").formNoValidate=falta||sinTema;
  $("titulo").required=ia;$("sesiones").disabled=!ia;
  $("nombre").textContent=ia?$("titulo").value.trim()||"Tu nuevo tema":tema()?.titulo||"Tu nuevo tema";
  const n=ia?Number($("sesiones").value):tema()?.sesiones||3;
  $("ficha").textContent=[grupo().materia,grupo().curso,n+(n===1?" sesión":" sesiones")].join(" · ");
  $("nombreCentro").textContent=catalogo.centros[$("centro").value];
  const anterior=$("visual").dataset.revisor;
  const visual=anterior===r?$("visual").value:r;
  const disponibles=Array.from($("revisor").options).filter(o=>!motores.texto.includes(o.value));
  opciones("visual",disponibles.map(o=>[o.value,o.value==="local"?"Yo revisaré las páginas · Borrador":o.text]),visual);
  $("visual").dataset.revisor=r;
  $("campoVisual").hidden=falta||r==="local";
  $("rendimiento").hidden=falta||r==="local";
  const v=$("visual").value;
  mostrarReparto(r,falta);
  $("activarRevision").hidden=falta||sinTema||v!=="local";
  $("activarRevision").textContent=disponibles.length>1?"Activar los siete controles con IA":"Conectar una cuenta para la revisión completa";
  $("rutaIA").hidden=falta||sinTema;
  $("rutaIA").textContent=r==="local"?"Solo borrador. Puedes pasar los siete controles después desde Mis apuntes.":
    (v==="local"?"Revisión de texto. Falta elegir una cuenta para las páginas.":"Revisión automática de texto y páginas. ")+
    (v==="local"?"":Object.keys(catalogo.jueces).join(" · "))+
    (soloRecomendadas()&&!sitiosMarcados().length?" Sin fuentes no se podrá comprobar la originalidad.":"");
  $("plan").hidden=![p,r,v,...revisoresExtra(reparto())].includes("chatgpt");
  const nombre=p==="gemini-web"?"Gemini":"Claude";
  $("guiaIA").hidden=!ia;
  $("guiaIA").textContent=falta?
    "Abre Mis cuentas para elegir tu suscripción o guardar una clave de API. Si ya guardaste una clave, desmarca el bloqueo de pago para usarla. Después, Aula Clara podrá escribir, revisar y corregir el apunte sin que tengas que cambiar de pestaña.":
    asistido(p)?
    "Aula Clara prepara el mensaje. Tú lo envías a "+nombre+" en otra pestaña y traes aquí la respuesta. Te guiaremos paso a paso.":
    "Aula Clara usará "+etiquetasIA[p]+" para diseñar la secuencia didáctica y redactar el apunte. Puede pedir hasta tres correcciones.";
  $("limite").textContent=$("seguro").checked?"Tu cuenta personal mantiene sus propios límites de uso y posibles cargos.":
    "Cada consulta con una clave de API puede generar un cargo. La revisión requiere varias consultas.";
  $("explica").textContent=r==="local"?"Comprobamos la estructura y los criterios del curso. "+
    (catalogo.fuentes?"Buscamos frases repetidas en "+catalogo.fuentes+" documentos. ":"No hay documentos para comparar el texto. ")+
    "Descargarás un borrador. Tendrás que revisar el contenido y las soluciones.":
    "La IA revisará el texto, tus indicaciones, el currículo y fragmentos de otras fuentes. "+
    (v==="local"?"Sin revisión de páginas obtendrás un borrador.":"Se enviarán imágenes de las páginas a "+etiquetasIA[v]+".")+
    (catalogo.fuentes?"":" Sin fuentes para comparar, el resultado será un borrador.");
  $("pie").textContent=falta?"Tus datos de clase se conservarán mientras conectas tu cuenta.":
    ia&&!manual&&r!=="local"?"Redacción con "+etiquetasIA[p]+". Revisión de texto con "+etiquetasIA[r]+(v==="local"?". Obtendrás un borrador.":". Páginas con "+etiquetasIA[v]+"."):
    asistido(p)?"Primero te mostraremos el mensaje para "+nombre+". Todavía no se enviará nada.":
    [p,r,v].every(x=>["local","ollama"].includes(x))?"Todo se procesa en este equipo.":"Evita datos personales. Cada consulta cuenta para el límite de tu cuenta.";
  if(!$("destinos").hidden)$("pie").textContent+=" "+$("destinos").textContent;
  $("empezar").disabled=false;
  $("empezar").querySelector("span").textContent=sinTema?"Crear un apunte nuevo":falta?"Configurar mi cuenta":
    asistido(p)?"Empezar con "+nombre:ia?(r==="local"?"Redactar borrador":"Redactar y revisar"):r==="local"?"Preparar apunte":"Revisar apunte";
}
function externo(texto,url){
  const a=nodo("a",texto);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a;
}
async function asistir(d){
  try{
    const prompt=await api("encargo",d), gemini=d.proveedor==="gemini-web";
    const nombre=gemini?"Gemini":"Claude";
    const texto=nodo("textarea","");texto.value=prompt;texto.readOnly=true;texto.rows=4;
    texto.setAttribute("aria-label","Mensaje preparado para "+nombre);
    const ver=nodo("details","");
    ver.append(nodo("summary","Leer el mensaje antes de copiarlo"),texto);
    const copiar=nodo("button","Copiar el mensaje para "+nombre,"primary");
    const estado=nodo("p","","indicacion");estado.setAttribute("role","status");
    copiar.onclick=async()=>{
      try{
        await navigator.clipboard.writeText(prompt);
        copiar.textContent="✓ Mensaje copiado";
        estado.textContent="Ya puedes abrir "+nombre+" en el paso 2.";
      }catch{
        ver.open=true;texto.focus();texto.select();
        estado.textContent="El navegador ha seleccionado el mensaje. Pulsa Ctrl + C (⌘ + C en Mac). En el móvil, toca «Copiar».";
      }
    };
    const abrir=externo("Abrir "+nombre+" en otra pestaña ↗",gemini?"https://gemini.google.com/app":"https://claude.ai/new");
    abrir.className="abrirChat";
    const entrada=nodo("textarea","");entrada.rows=4;entrada.id="respuesta";
    entrada.placeholder="Pega aquí la respuesta de "+nombre;
    const etiqueta=nodo("label",entrada.placeholder);etiqueta.htmlFor=entrada.id;
    const enviar=nodo("button","Comprobar el texto y crear Word y PDF","primary");
    const error=nodo("div","");error.id="errorRespuesta";error.setAttribute("role","alert");
    enviar.disabled=true;
    entrada.oninput=()=>{enviar.disabled=!entrada.value.trim();error.replaceChildren()};
    enviar.onclick=async()=>{
      enviar.disabled=true;enviar.textContent="Comprobando la respuesta…";
      await crear({...d,respuesta:entrada.value});
      enviar.disabled=false;enviar.textContent="Comprobar el texto y crear Word y PDF";
    };
    panel("Tu apunte con "+nombre,
      nodo("h3","1. Copia el mensaje que hemos preparado"),
      nodo("p","Incluye el tema «"+d.titulo+"», tus indicaciones y el currículo. Puedes copiarlo tal cual. Evita los datos personales del alumnado."),
      ver,copiar,estado,
      nodo("h3","2. Pide a "+nombre+" que escriba el apunte"),
      nodo("p","Deja abierta esta página. Pulsa el enlace y, si te lo pide, inicia sesión con "+(gemini?"la cuenta de Google de tu centro.":"tu cuenta de Claude.")),
      abrir,
      nodo("p","En una conversación nueva, pulsa donde escribirías un mensaje. Pega el texto con Ctrl + V (⌘ + V en Mac) y pulsa la flecha de enviar. En el móvil, mantén pulsado el recuadro y elige «Pegar»."),
      nodo("h3","3. Trae la respuesta a Aula Clara"),
      nodo("p","Espera a que "+nombre+" termine. Pulsa «Copiar» junto a su respuesta completa. Vuelve a esta pestaña y pega el texto en el recuadro igual que antes."),
      etiqueta,entrada,error,
      nodo("p",d.revisor==="local"?"Obtendrás un borrador para revisar antes de compartirlo.":"También enviaremos el apunte a "+etiquetasIA[d.revisor]+" para revisarlo."),enviar);
    $("modal").scrollTop=0;
  }catch(e){aviso(e)}
}
function encargo(){
  return {...reparto(),grupo:grupo().id,tema:nuevo()?"":tema().id,titulo:$("titulo").value,
    centro:$("centro").value,proveedor:nuevo()?$("proveedor").value:"local",revisor:$("revisor").value,visual:$("visual").value,sin_coste:$("seguro").checked,
    sesiones:nuevo()?Number($("sesiones").value):tema().sesiones,
    simultaneas:Number($("simultaneas").value),simultaneas_por_proveedor:limitesPorProveedor(),
    contrastar_originalidad:$("contrastarOriginalidad").checked,
    solo_recomendadas:soloRecomendadas(),sitios_recomendados:sitiosMarcados(),
    programacion:nuevo()&&grupo().programacion?$("programacion").value:"",
    contexto:nuevo()?$("apoyo").value+". "+$("contexto").value:""};
}
async function crear(datos){
  $("empezar").disabled=true;
  try{
    const t=await api("crear",datos);
    if($("modal").open)$("modal").close();
    $("seguro").checked=true;proveedores();abrir(t.id);
  }catch(e){
    if($("modal").open && $("errorRespuesta")){
      const detalle=nodo("details","");
      detalle.append(nodo("summary","Ver el motivo"),nodo("p",e.message));
      $("errorRespuesta").replaceChildren(nodo("p","No hemos podido preparar el apunte. Comprueba que has pegado toda la respuesta, desde la primera hasta la última línea. Si sigue fallando, pide a la IA que repita la respuesta completa con el formato solicitado.","warn"),detalle);
      $("errorRespuesta").scrollIntoView({block:"center"});
    }else if($("modal").open)$("contenido").append(nodo("p",e.message,"warn"));
    else aviso(e);
  }
  finally{refrescar()}
}
function enlace(t,archivo,texto){
  const a=nodo("a",texto);
  a.href="/tareas/"+t.id+"/"+archivo;
  a.download="";return a;
}
const fasesTrabajo=["Preparar fuentes","Diseñar la unidad","Redactar","Revisar contenido","Preparar documentos","Revisar páginas"];
function progresoTrabajo(t){
  const zona=$("progresoTrabajo");zona.hidden=!activo(t);
  if(!activo(t))return;
  const paso=t.paso||"";
  const fase=paso.includes("páginas")?5:paso.includes("Word")?4:
    paso.includes("Comprobando")||paso.includes("Revisando el contenido")?3:
    paso.includes("Redactando")||paso.includes("Corrigiendo")?2:
    paso.includes("secuencia")?1:0;
  const mensajes=[
    "Estamos reuniendo el currículo y las fuentes disponibles para este tema.",
    "Estamos organizando los objetivos, las explicaciones y las actividades para tu grupo.",
    t.vuelta?"Estamos incorporando las correcciones propuestas antes de volver a revisar.":"Estamos preparando las explicaciones, los ejemplos y los ejercicios. Esta fase puede tardar varios minutos.",
    "Estamos comprobando el temario, el rigor, la pedagogía, la originalidad, la accesibilidad y las actividades.",
    "Estamos preparando los archivos que podrás abrir, editar y compartir.",
    "Estamos comprobando la presentación de las páginas de Word y PDF."
  ];
  const lista=nodo("ol","","fasesTrabajo");
  fasesTrabajo.forEach((nombre,i)=>{
    const li=nodo("li",nombre,i===fase?"actual":"pendiente");
    if(i===fase)li.setAttribute("aria-current","step");
    lista.append(li);
  });
  const inicio=Date.parse(t.fecha);
  const minutos=Number.isFinite(inicio)?Math.max(0,Math.floor((Date.now()-inicio)/60000)):null;
  const tiempo=minutos===null?"":minutos===0?"Ha pasado menos de un minuto.":"Tiempo transcurrido: "+minutos+(minutos===1?" minuto.":" minutos.");
  zona.replaceChildren(lista,nodo("p",mensajes[fase]),
    nodo("p",(t.vuelta?"Ronda de corrección "+t.vuelta+". ":"")+tiempo+" Puedes dejar esta página abierta y consultar el trabajo más tarde en Mis apuntes.","note"));
}
function mostrarTarea(t){
  const d=t.datos, r=d.revisor||d.proveedor;
  $("tituloTrabajo").textContent=d.titulo;
  const g=catalogo.grupos.find(x=>x.id===d.grupo);
  $("detalle").textContent=[g.materia,g.curso,catalogo.centros[d.centro],d.tema?"Catálogo":etiquetasIA[d.proveedor]||d.proveedor,"Revisión con "+(etiquetasIA[r]||r)].join(" · ");
  etapas(t.estado==="aprobado"?3:activo(t)&&!t.jueces.length?1:2);
  $("estado").textContent=t.paso;
  $("spinner").hidden=!activo(t);
  progresoTrabajo(t);
  $("avisos").replaceChildren();
  if(t.vuelta)$("avisos").append(nodo("p","Corrección "+t.vuelta+" de 3"));
  for(const msg of [...t.avisos,...(t.errores||[]).filter(s=>!s.startsWith("{"))])$("avisos").append(nodo("p",msg));
  calidadTrabajo(t);
  $("resultados").replaceChildren();
  if(t.comprobado){
    const estado=nodo("p","✓ Estructura y códigos curriculares comprobados.","control");
    $("resultados").append(estado);
  }
  for(const [nombre,min] of Object.entries(catalogo.jueces)){
    const j=t.jueces.find(j=>j.nombre===nombre);
    const fila=nodo("details","");
    const sum=nodo("summary",nombre);
    const estado=j?j.puntos+"/100 · "+(j.ok?"Superado":"Corregir"):activo(t)&&r!=="local"?"Pendiente":"Sin verificar";
    sum.append(nodo("span",estado,"badge "+(j?j.ok?"ok":"warn":"")));
    fila.append(sum,nodo("p","Mínimo "+min+"/100. "+(j?j.evidencia:r==="local"?"Selecciona una revisión completa para evaluar esta dimensión.":"Sin dictamen disponible.")));
    if(j){
      if(j.lecturas?.length){
        fila.append(nodo("p","Revisado por "+[...new Set(j.lecturas.map(x=>etiquetasIA[x.proveedor]||x.proveedor))].join(", ")+"."));
        if(j.desacuerdo)fila.append(nodo("p",j.lecturas.length===3?"Se pidió una tercera valoración.":"Hubo discrepancias. Se conserva el dictamen más exigente.","warn"));
        if(j.lecturas.length>1)for(const l of j.lecturas)fila.append(nodo("p",(etiquetasIA[l.proveedor]||l.proveedor)+" · "+l.puntos+"/100 · "+l.evidencia));
      }
      for(const p of j.problemas)fila.append(nodo("p",p.apartado+" · "+p.gravedad+" · "+p.evidencia+" "+p.correccion));
      if(!j.ok)fila.open=true;
    }
    $("resultados").append(fila);
  }
  $("fuentes").textContent=(t.fuentes?"Comparación literal con "+t.fuentes+" fuentes locales. ":"Sin corpus local. ")+
    (t.muestras?.length?"Muestras para el juez de originalidad: "+t.muestras.join(", "):"Sin muestras para la revisión semántica.");
  if(d.solo_recomendadas){
    $("fuentes").append(nodo("p","Páginas recomendadas consultadas"));
    if(!t.paginas_consultadas?.length)$("fuentes").append(nodo("span","Solo currículo disponible."));
    for(const f of t.paginas_consultadas||[])$("fuentes").append(externo(f.titulo+(f.solo_contraste?" · Solo contraste de originalidad":""),f.url));
  }
  $("avisoDoc").textContent=activo(t)?"Aquí aparecerán los documentos al terminar. Puedes consultar el progreso en Mis apuntes.":
    t.estado==="aprobado"?"Versión aprobada por el docente.":t.estado==="revision"?"Abre los borradores y comprueba el informe antes de aprobar.":
    t.estado==="borrador"?"Puedes descargar el borrador. La aprobación requiere completar las siete revisiones.":t.estado==="bloqueado"?"Hay observaciones pendientes. Puedes continuar corrigiendo o preparar los documentos como borrador para revisarlos tú.":"Corrige el contenido o revisa la configuración para continuar.";
  $("enlaces").replaceChildren();
  const etiquetas={"tema.docx":t.estado==="bloqueado"?"Descargar borrador Word":"Descargar Word","tema.pdf":t.estado==="bloqueado"?"Descargar borrador PDF":"Descargar PDF","tema.qmd":"Descargar fuente QMD"};
  if(!activo(t)){
    for(const f of ["tema.docx","tema.pdf","tema.qmd"])if(t.archivos.includes(f))$("enlaces").append(enlace(t,f,etiquetas[f]));
    $("enlaces").append(enlace(t,"informe.json","Descargar informe"));
  }
  $("generarBorrador").hidden=t.estado!=="bloqueado"||!t.archivos.includes("tema.qmd")||(t.archivos.includes("tema.docx")&&t.archivos.includes("tema.pdf"));
  $("generarBorrador").onclick=async()=>{
    try{await api("borrador",{id:t.id});abrir(t.id)}catch(e){aviso(e)}
  };
  $("continuarCorrecciones").hidden=t.estado!=="bloqueado"||!t.archivos.includes("tema.qmd")||!!d.tema||asistido(d.proveedor)||d.proveedor==="local";
  $("continuarCorrecciones").onclick=()=>{
    const aceptar=nodo("button","Iniciar más correcciones","primary");
    const permiso=nodo("label","","seguro"),check=nodo("input","");check.type="checkbox";
    permiso.append(check,"Autorizo el uso de servicios de pago para esta revisión");
    permiso.hidden=![d.proveedor,r,d.visual,...revisoresExtra(d)].some(pago);
    const error=nodo("p","","warn");
    aceptar.onclick=async()=>{
      aceptar.disabled=true;
      try{const nueva=await api("continuar",{id:t.id,sin_coste:!check.checked});$("modal").close();abrir(nueva.id)}
      catch(e){error.textContent=e.message;aceptar.disabled=false}
    };
    panel("Continuar corrigiendo",nodo("p","Se creará otra versión a partir del borrador y de las observaciones pendientes. Se harán hasta tres correcciones adicionales y se volverán a revisar. El uso de IA puede consumir cuota."),permiso,error,aceptar);
  };
  $("revisarGuardado").hidden=activo(t)||!t.archivos.includes("tema.qmd");
  $("revisarGuardado").onclick=()=>revisarGuardado(t);
  $("editar").hidden=activo(t)||!t.archivos.includes("tema.qmd");
  $("aprobar").hidden=t.estado!=="revision";
  $("reintentar").hidden=activo(t);
  $("reintentar").onclick=()=>configurar(d);
  $("editar").onclick=async()=>{
    try{
      const campo=nodo("textarea","");campo.id="editor";campo.setAttribute("aria-label","Texto del tema");
      campo.value=(await api("tareas/"+t.id+"/editar")).trim();
      const guardar=nodo("button","Guardar y volver a revisar","primary");
      const permiso=nodo("label","","seguro"), aceptar=nodo("input","");
      aceptar.type="checkbox";permiso.append(aceptar,"Autorizo el coste de esta revisión");
      permiso.hidden=![r,d.visual,...revisoresExtra(d)].some(pago);
      guardar.onclick=()=>crear({id:t.id,cuerpo:campo.value,sin_coste:!aceptar.checked});
      panel("Revisar el contenido",nodo("p","Se creará otra versión con la misma revisión. Conserva los títulos, las imágenes y el formato de los ejercicios."+(revisoresExtra(d).length?" También se enviará a "+revisoresExtra(d).map(p=>etiquetasIA[p]).join(", ")+".":"")+(["local","ollama"].includes(r)?"":" Se enviará a "+etiquetasIA[r]+" y se consumirá cuota.")+(d.visual&&d.visual!==r&&d.visual!=="local"?" Las páginas se enviarán a "+etiquetasIA[d.visual]+".":"")),campo,permiso,guardar);
    }catch(e){aviso(e)}
  };
  $("aprobar").onclick=()=>{
    const aceptar=nodo("button","Confirmar aprobación","primary");
    aceptar.onclick=async()=>{
      try{await api("aprobar",{id:t.id});$("modal").close();abrir(t.id)}
      catch(e){$("modal").close();aviso(e)}
    };
    panel("Aprobación docente",nodo("p","Confirma que has revisado los documentos, las soluciones y las observaciones del informe. Los archivos permanecerán en este equipo."),aceptar);
  };
}
function configurar(d){
  const seleccion=catalogo.grupos.find(g=>g.id===d.grupo);
  $("etapa").value=seleccion.etapa;materias(seleccion.materia);
  $("programacion").value=d.programacion||"";
  grupos(d.grupo);temas(d.tema);
  document.querySelector('input[value="'+(d.tema?"catalogo":"nuevo")+'"]').checked=true;
  $("titulo").value=d.tema?"":d.titulo;temario();
  $("centro").value=d.centro;$("sesiones").value=d.sesiones;
  $("soloRecomendadas").checked=d.solo_recomendadas===true;
  if(d.solo_recomendadas){
    for(const c of $("sitiosAprobados").querySelectorAll("input")){
      c.checked=d.sitios_recomendados.includes(c.value);
    }
  }
  manual=asistido(d.proveedor);$("seguro").checked=true;proveedores(true);
  $("proveedor").value=d.proveedor;$("revisor").value=d.revisor||"local";proveedores();
  const [enfoque,...resto]=d.contexto.split(". ");
  $("apoyo").value=enfoque||"Equilibrado";$("contexto").value=resto.join(". ");
  mostrar("inicio");refrescar();
  dimensiones().forEach((n,i)=>{
    const sel=$("juez"+i),p=d.panel?.[n];
    if(sel&&p&&Array.from(sel.options).some(o=>o.value===p))sel.value=p;
  });
  refrescar();
  for(const id of ["segundo","arbitro"]){
    if(d[id]&&Array.from($(id).options).some(o=>o.value===d[id])){$(id).value=d[id];refrescar()}
  }
  $("simultaneas").value=d.simultaneas||3;
  $("contrastarOriginalidad").checked=!!d.contrastar_originalidad;
  for(const s of $("limitesProveedor").querySelectorAll("select")){
    s.value=d.simultaneas_por_proveedor?.[s.dataset.proveedor]||"";
  }
  if(d.visual&&Array.from($("visual").options).some(o=>o.value===d.visual)){
    $("visual").value=d.visual;refrescar();
  }
}
function abrir(id){elegido=id;mostrar("trabajo");consultar()}
async function consultar(){
  clearTimeout(reloj);
  try{
    tareas=await api("tareas");
    if(vista==="trabajo"){
      const t=tareas.find(t=>t.id===elegido);
      mostrarTarea(t);
      if(activo(t))reloj=setTimeout(consultar,1500);
    }else if(vista==="anteriores"){
      mostrarCalidad(await api("calidad"));
      $("lista").replaceChildren();
      for(const t of tareas){
        const b=nodo("button","","item");
        const nombre=nodo("span",t.datos.titulo);
        nombre.append(nodo("small",new Date(t.fecha).toLocaleString("es-ES")+" · "+catalogo.centros[t.datos.centro]));
        b.append(nombre,nodo("span",nombres[t.estado],"badge"+(t.estado==="aprobado"?" ok":"")));
        b.onclick=()=>abrir(t.id);$("lista").append(b);
      }
      if(tareas.some(activo))reloj=setTimeout(consultar,2500);
    }
  }catch(e){aviso(e)}
}
async function iniciar(){
  catalogo=await api("catalogo");
  cargarSitios();await datosGuia();proveedores();
  $("cuentas").onclick=misCuentas;
  const retorno=Boolean(location.hash);
  $("modal").addEventListener("close",()=>{$("contenido").replaceChildren()});
  if(["#bienvenida","#fallo","#conectada"].includes(location.hash)){
    const fallo=location.hash==="#fallo";
    panel(fallo?"No se pudo conectar":"ChatGPT conectado",nodo("p",fallo?
      "Comprueba los permisos del plan e inténtalo otra vez desde Mis cuentas.":
      "Puedes cerrar esta pestaña. Las solicitudes que dirijas a ChatGPT usarán tu plan."),
      externo("Gestionar uso","https://chatgpt.com/settings/usage"));
    history.replaceState(null,"","/");
  }
  materias("Biología y Geología");
  $("etapa").onchange=()=>{materias();grupos();temas();refrescar()};
  grupos();temas("06-celula");opciones("centro",Object.entries(catalogo.centros));
  $("materia").onchange=()=>{grupos();temas();refrescar()};
  $("grupo").onchange=()=>{temas();refrescar()};
  $("cambiarModo").onclick=()=>{manual=!manual;proveedores(true);refrescar()};
  $("crearDesdeTema").onclick=()=>{
    const unidad=tema();
    document.querySelector('input[value="nuevo"]').checked=true;
    manual=false;proveedores(true);
    $("titulo").value=unidad.titulo;$("temario").value=unidad.titulo;
    $("sesiones").value=Math.min(30,unidad.sesiones);
    refrescar();$("titulo").focus();
  };
  $("activarRevision").onclick=()=>{
    const candidatos=Array.from($("visual").options).map(o=>o.value).filter(p=>p!=="local");
    if(!candidatos.length)return misCuentas();
    const motor=[$("proveedor").value,preferida()].find(p=>candidatos.includes(p))||candidatos[0];
    if($("revisor").value==="local")$("revisor").value=motor;
    $("visual").dataset.revisor=$("revisor").value;
    $("visual").value=motor;
    refrescar();$("revisor").focus();
  };
  $("temario").onchange=()=>{
    $("titulo").value=$("temario").value;
    if(!$("titulo").value)$("titulo").focus();
    refrescar();
  };
  $("formulario").oninput=e=>{
    if(e.target.id==="programacion")temario();
    if(e.target.id==="titulo"&&$("titulo").value!==$("temario").value)$("temario").value="";
    if(e.target.name==="modo"){manual=false;proveedores(true)}
    if(e.target.id==="seguro")proveedores();
    if(e.target.id==="soloRecomendadas"){manual=false;proveedores(true)}
    if(e.target.id==="proveedor"&&!manual){
      $("revisor").value=$("proveedor").value||"local";
      if(suscripciones.includes($("proveedor").value))recordar($("proveedor").value);
    }
    if(!["etapa","materia","grupo"].includes(e.target.id))refrescar();
  };
  $("formulario").onsubmit=e=>{e.preventDefault();
    if(!nuevo()&&!tema()){
      document.querySelector('input[value="nuevo"]').checked=true;
      proveedores(true);refrescar();$("titulo").focus();return;
    }
    const d=encargo();if(!d.proveedor)return misCuentas();if(asistido(d.proveedor))asistir(d);else crear(d)};
  $("crear").onclick=()=>mostrar("inicio");
  $("historial").disabled=false;
  $("historial").onclick=$("volver").onclick=()=>{mostrar("anteriores");consultar()};
  $("cerrar").onclick=cerrarGuia;
  $("modal").addEventListener("cancel",()=>{try{localStorage.setItem("aula.bienvenida","vista")}catch{}});
  $("ayuda").onclick=()=>panel("Cómo preparar un apunte",
    nodo("p","Elige un tema del catálogo para trabajar sobre una copia. En Nuevo con IA elige un tema del temario o escribe tu título. Elige la cuenta de revisión y comprueba el resumen antes de empezar."),
    nodo("p","En Mis cuentas puedes conectar tu suscripción o guardar una clave de API. La comprobación básica permite descargar un borrador. Si la IA elegida solo lee texto, selecciona otra cuenta para revisar las páginas."),
    nodo("p","En Mis apuntes puedes retomar una revisión, consultar sus evidencias y corregir el texto. Las revisiones automáticas pueden equivocarse. Comprueba las soluciones y la presentación antes de compartir."));
  etapas(0);refrescar();
  if(!retorno){
    try{if(!localStorage.getItem("aula.bienvenida"))inicioGuia(true)}
    catch{inicioGuia(true)}
  }
}
iniciar().catch(aviso);
