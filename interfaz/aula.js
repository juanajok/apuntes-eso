"use strict";
const $=id=>document.getElementById(id);
const nombres={cola:"En espera",trabajando:"En proceso",error:"Interrumpido",bloqueado:"Corregir",
  corregir:"Corrección docente",revision:"Por aprobar",borrador:"Borrador",aprobado:"Aprobado"};
let enviando=false, solicitud=0;
let catalogo, tareas=[], elegido="", reloj, vista="inicio";
let origenReintento=null, alCerrarModal=null, ultimoDisparador=null, avisoSinTemas="";
// Texto escrito por el docente que se perdería al recargar o cerrar la pestaña.
let formularioEscrito=false, textoSinGuardar=null;
const camposEscritos=["titulo","contexto","materiales","criteriosUnidad","programacion"];
const activo=t=>["trabajando","cola"].includes(t.estado);
const grupo=()=>catalogo.grupos.find(g=>g.id===$("grupo").value);
const tema=()=>grupo().temas.find(t=>t.id===$("tema").value);
const nuevo=()=>document.querySelector("input[name=modo]:checked").value==="nuevo";
const normalizar=s=>String(s||"").toLocaleLowerCase("es").normalize("NFD")
  .replace(/[\u0300-\u036f]/g,"").replace(/[ºª]/g,"").replace(/[^a-z0-9]+/g," ").trim();
const paginasNecesarias=()=>{
  const r=$("revisor").value;
  return r!=="local"&&$("visual").value==="local";
};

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
    body:JSON.stringify(datos)}:{}).catch(()=>{throw Error("Se perdió la conexión con Aula Clara. Comprueba que sigue abierta y consulta Mis apuntes antes de repetir el envío.")});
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
function mostrar(id,registrar=true){
  if(registrar&&(vista!==id||id==="trabajo")){
    history.pushState({vista:id,elegido:id==="trabajo"?elegido:""},"");
  }
  if(vista!==id)ultimoDisparador=null;
  clearTimeout(reloj);reloj=null;solicitud++;vista=id;
  for(const v of ["inicio","anteriores","trabajo"])$(v).hidden=id!==v;
  $("avisoLista").replaceChildren();
  $("avance").hidden=id==="anteriores";
  document.title=(id==="anteriores"?"Mis apuntes":"Preparar apuntes")+" · Aula Clara";
  $("error").hidden=true;
  if(id!=="trabajo"){
    $("crear").removeAttribute("aria-current");$("historial").removeAttribute("aria-current");
    $(id==="anteriores"?"historial":"crear").setAttribute("aria-current","page");
  }
  etapas(0);
  const titulo=$(id).querySelector("h1");
  titulo.tabIndex=-1;titulo.focus({preventScroll:true});window.scrollTo(0,0);
}
function panel(titulo,...contenido){
  const activo=document.activeElement;
  ultimoDisparador=activo&&activo!==document.body&&!activo.closest("dialog")?activo:null;
  alCerrarModal=null;textoSinGuardar=null;
  $("cabecera").textContent=titulo;
  $("contenido").replaceChildren(...contenido.filter(Boolean));
  $("modal").showModal();
  $("modal").scrollTop=0;
  $("cabecera").tabIndex=-1;$("cabecera").focus();
}
function cerrarModal(){
  if(alCerrarModal&&!alCerrarModal())return;
  $("modal").close();
}
function restaurarFoco(){
  const disparador=ultimoDisparador;ultimoDisparador=null;
  const pendiente=window.focoTrasCerrarGuia;window.focoTrasCerrarGuia=null;
  const destino=typeof pendiente==="string"?document.querySelector(pendiente):pendiente;
  if(destino&&destino.focus&&destino.isConnected){destino.focus({preventScroll:true});return}
  if(disparador&&disparador.isConnected&&!disparador.disabled&&!disparador.hidden){
    disparador.focus({preventScroll:true});
  }else if(!$("inicio").hidden){
    ($("empezar").disabled?$("crear"):$("empezar")).focus({preventScroll:true});
  }else if(!$("trabajo").hidden){
    $("tituloTrabajo").focus({preventScroll:true});
  }else if(!$("anteriores").hidden){
    $("buscar").focus({preventScroll:true});
  }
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
  const filtro=normalizar($("buscarTema").value);
  const anterior=s.value;
  s.replaceChildren(new Option("Escribir un tema propio o elegir de la lista",""));
  for(const [etiqueta,lista] of [["Unidades de este curso",unidades],[g.programacion?"Tu programación":"Contenidos del currículo",programa]]){
    const bloque=document.createElement("optgroup");bloque.label=etiqueta;
    for(const titulo of lista){
      if(titulos.has(titulo)||titulo.length>120||!normalizar(titulo).includes(filtro))continue;
      bloque.append(new Option(titulo,titulo));titulos.add(titulo);
    }
    if(bloque.childElementCount)s.append(bloque);
  }
  const n=titulos.size;
  s.disabled=!n;
  if(!n)s.options[0].text=filtro?"No hay temas con esas palabras":"Escribe un título o añade criterios de tu centro";
  else if(filtro&&!s.value)s.options[0].text=n===1?"1 propuesta encontrada · pulsa Intro para elegirla":n+" propuestas encontradas · abre la lista para elegir";
  s.value=titulos.has(anterior)?anterior:titulos.has($("titulo").value)?$("titulo").value:"";
  $("ayudaTema").textContent=filtro?(n?(n===1?"1 propuesta encontrada. Elige una o modifica el título.":n+" propuestas encontradas. Elige una o modifica el título."):"No hay temas con esas palabras. Prueba otra palabra o escribe tu propio título."):
    s.disabled?"Escribe el título o añade más abajo los criterios de tu programación para elegir uno.":
    "Puedes modificar el título. La IA creará un apunte nuevo para tu clase.";
}
function revisarGuardado(t){
  const cuenta=nodo("select","");cuenta.id="cuentaRevision";
  const campo=nodo("label","Cuenta para revisar el texto");campo.append(cuenta);
  const repetir=nodo("input",""),doble=nodo("label","","seguro");
  repetir.type="checkbox";
  doble.append(repetir,"Repetir notas a tres puntos o menos del mínimo. La misma cuenta podrá hacer hasta dos consultas adicionales por aspecto si hay discrepancias.");
  const visual=nodo("select","");visual.id="cuentaVisual";
  const campoVisual=nodo("label","¿Quién comprobará las páginas de Word y PDF?");campoVisual.append(visual);
  const permiso=nodo("label","","seguro"),aceptar=nodo("input","");
  aceptar.type="checkbox";
  permiso.append(aceptar,"Permitir servicios de pago para esta revisión");
  const disponibles=catalogo.proveedores.filter(p=>cuentas[p]
    &&(!t.datos.solo_recomendadas||catalogo.motores_recomendados.includes(p)));
  permiso.hidden=!disponibles.some(pago);
  const enviar=nodo("button","Iniciar los siete controles","primary"),nota=nodo("p","","note");
  const conectar=nodo("button","Configurar otra cuenta","link");
  conectar.onclick=()=>{$("modal").close();misCuentas()};
  const alerta=nodo("p","","warn");alerta.setAttribute("role","alert");
  const sinOriginalidad=t.jueces.some(j=>j.no_comprobada);
  const revisados=t.jueces.filter(j=>j.ok||j.no_comprobada).length, total=Object.keys(catalogo.jueces).length;
  const yaRevisado=revisados===total;
  const aviso=nodo("p",yaRevisado?(sinOriginalidad?"Esta versión ya tiene la revisión completa; Originalidad quedó no comprobada. Repetir la revisión crea una versión nueva y consume hasta siete consultas; el texto no cambia.":"Esta versión ya tiene los siete dictámenes. Repetir la revisión crea una versión nueva y consume hasta siete consultas; el texto no cambia."):"",yaRevisado?"warn":"");
  aviso.hidden=!yaRevisado;
  if(t.estado==="aprobado"){
    aviso.hidden=false;aviso.className="note";
    aviso.textContent="Esta versión ya está aprobada. La revisión creará una versión nueva y conservará la aprobada."+(yaRevisado?" Repetir la revisión consume hasta siete consultas.":"");
  }
  function actualizar(){
    const lista=disponibles.filter(p=>aceptar.checked||!pago(p));
    opciones("cuentaRevision",lista.map(p=>[p,etiquetasIA[p]]),cuenta.value||t.datos.revisor);
    const vistas=lista.filter(p=>!motores.texto.includes(p));
    const opcionesVisual=[...vistas.map(p=>[p,etiquetasIA[p]]),["local","Yo revisaré las páginas · Borrador"]];
    const preferido=[visual.value,t.datos.visual].find(v=>v==="local"||vistas.includes(v))||"local";
    opciones("cuentaVisual",opcionesVisual,preferido);
    enviar.disabled=!lista.length;
    campo.hidden=!lista.length;campoVisual.hidden=!lista.length;
    const local=visual.value==="local";
    nota.textContent=!lista.length?"Necesitas una cuenta para revisar el texto. Las páginas puedes revisarlas tú después; la revisión se guardará como borrador hasta que registres tu revisión de páginas.":
      local?"Se enviarán el texto, el currículo y fragmentos de las fuentes a "+etiquetasIA[cuenta.value]+". Las páginas de Word y PDF las revisarás tú; después podrás registrar tu revisión para completar el séptimo control. Se consumirá cuota y el coste total se desconoce.":
      "Se enviarán el texto, el currículo y fragmentos de las fuentes a "+etiquetasIA[cuenta.value]+". Las imágenes de las páginas se enviarán a "+etiquetasIA[visual.value]+". Se consumirá cuota y el coste total se desconoce.";
  }
  aceptar.onchange=cuenta.onchange=visual.onchange=actualizar;
  enviar.onclick=async()=>{
    enviar.disabled=true;
    try{
      const nueva=await api("revisar",{id:t.id,revisor:cuenta.value,visual:visual.value,sin_coste:!aceptar.checked,repetir_cerca:repetir.checked});
      $("seguro").checked=true;proveedores();
      $("modal").close();abrir(nueva.id);
    }catch(e){alerta.textContent=e.message;enviar.disabled=false}
  };
  panel(yaRevisado?(sinOriginalidad?"Repetir la revisión con IA":"Repetir los siete controles con IA"):"Revisar el apunte guardado",
    nodo("p","Se conservará el original. Revisaremos una copia con el mismo texto y las mismas fuentes permitidas, sin redactar de nuevo."),
    nodo("p",Object.keys(catalogo.jueces).join(" · "),"note"),aviso,campo,campoVisual,doble,permiso,nota,alerta,enviar,conectar);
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
function actualizarSitios(){
  const todas=Array.from($("sitiosAprobados").querySelectorAll("input[type=checkbox]"));
  const marcadas=todas.filter(c=>c.checked).length;
  const cuenta=$("cuentaSitios");
  if(cuenta)cuenta.textContent=marcadas?marcadas+" de "+todas.length+" sitios marcados":"Ningún sitio marcado: se usará solo el currículo";
  return marcadas;
}
function cargarSitios(){
  const bancos=catalogo.bancos_docentes;
  const docentes=nodo("fieldset","","tipoSitio"), apoyo=nodo("fieldset","","tipoSitio");
  docentes.append(nodo("legend","Bancos y materiales docentes"));
  apoyo.append(nodo("legend","Fuentes especializadas de apoyo"));
  const barra=nodo("div","","barraSitios");
  const todos=nodo("button","Marcar todos","link"),ninguno=nodo("button","Usar solo el currículo","link");
  todos.type=ninguno.type="button";
  todos.onclick=()=>{Array.from($("sitiosAprobados").querySelectorAll("input[type=checkbox]")).forEach(c=>c.checked=true);actualizarSitios();refrescar()};
  ninguno.onclick=()=>{Array.from($("sitiosAprobados").querySelectorAll("input[type=checkbox]")).forEach(c=>c.checked=false);actualizarSitios();refrescar()};
  const cuenta=nodo("span","","note");cuenta.id="cuentaSitios";cuenta.setAttribute("role","status");
  barra.append(todos,ninguno,cuenta);
  for(const [sitio,nombre] of Object.entries(catalogo.sitios_recomendados)){
    const etiqueta=nodo("label","","seguro"), casilla=nodo("input","");
    casilla.type="checkbox";casilla.value=sitio;casilla.checked=true;
    etiqueta.append(casilla,nombre);
    (bancos[sitio]?docentes:apoyo).append(etiqueta);
  }
  $("sitiosAprobados").append(barra,docentes,apoyo);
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
  $("sitiosAprobados").addEventListener("change",()=>{actualizarSitios();refrescar()});
  actualizarSitios();
}
function apisBloqueadas(){
  if(!$("seguro").checked)return [];
  return Object.keys(motores.servicios).filter(p=>cuentas[p]&&
    (!soloRecomendadas()||catalogo.motores_recomendados.includes(p)));
}
function mostrarApis(){
  const zona=$("apisGuardadas"),apis=apisBloqueadas();
  zona.hidden=!apis.length;
  zona.replaceChildren();
  if(!apis.length)return;
  const nombres=apis.map(p=>etiquetasIA[p]).join(", ");
  zona.append(nodo("strong",apis.length>1?"Tienes claves de pago guardadas, pero bloqueadas":"Tienes una clave de pago guardada, pero bloqueada"),
    nodo("p",nombres+". No se usará ni se cobrará nada hasta que lo permitas para este apunte."));
  for(const p of apis){
    const boton=accion("Permitir cargos y usar "+etiquetasIA[p],()=>{
      usarApi(p);
      $(nuevo()?"proveedor":"revisor").focus();
    },"link");
    zona.append(boton);
  }
}
function proveedores(reiniciar=false){
  mostrarApis();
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
  const detalle=nodo("label","Indica el apartado y la corrección. Obligatorio si hay algo que corregir. Evita datos personales.");detalle.append(nota);
  const check=nodo("input","");check.type="checkbox";check.id="independiente";
  const declaracion=nodo("label","","seguro");declaracion.append(check,"He evaluado la versión completa sin participar en su creación y sin consultar los dictámenes.");
  const guardar=nodo("button","Guardar revisión","primary"),mensaje=nodo("p","","warn");
  mensaje.setAttribute("role","alert");mensaje.tabIndex=-1;
  const version=t.version;
  const avisos=[];
  if(t.estado==="aprobado")avisos.push("Esta versión ya está aprobada. Si marcas «Hay que corregir un error importante», se retirará su aprobación.");
  if(version&&!version.representa_calidad)avisos.push("Esta no es la versión que representa al trabajo en Calidad: la revisión se guardará en la ficha, pero no se sumará a la tasa.");
  else if(version)avisos.push("Esta versión es la que representa al trabajo en «Calidad de los apuntes».");
  avisos.push("Solo cuenta en la tasa si marcas la declaración de independencia. Si no la marcas, la revisión quedará guardada como no independiente.");
  guardar.onclick=async()=>{
    if(!resultado.value){mensaje.textContent="Elige una opción.";resultado.focus();return}
    if(resultado.value!=="bien"&&!nota.value.trim()){mensaje.textContent="Indica qué has tenido que corregir y dónde.";nota.focus();return}
    guardar.disabled=true;
    try{
      await api("auditar",{id:t.id,resultado:resultado.value,nota:nota.value,independiente:check.checked});
      $("modal").close();abrir(t.id);
    }catch(e){mensaje.textContent=e.message;guardar.disabled=false;mensaje.focus()}
  };
  panel(version?"Revisión docente · Versión "+version.numero+" de "+version.total:"Revisión docente",
    nodo("p","Se guarda una sola vez por versión. Un error importante impide aprobarla; podrás corregirla creando otra versión."),
    ...avisos.map(a=>nodo("p",a,"note")),eleccion,detalle,declaracion,mensaje,guardar);
}
function calidadTrabajo(t){
  const c=t.controles,g=t.gasto,d=t.datos;
  $("auditar").hidden=!!t.auditoria||!["revision","aprobado"].includes(t.estado);
  $("auditar").onclick=()=>registrarRevision(t);
  const zona=$("calidadTrabajo");
  const firma=JSON.stringify([t.id,t.estado,t.auditoria,t.controles,t.gasto,t.tiempos,t.consumo?.length,t.vuelta,t.version]);
  if(zona.dataset.firma===firma)return;
  zona.dataset.firma=firma;zona.replaceChildren();
  if(t.auditoria){
    const ficha=t.auditoria;
    const independiente=ficha.independiente?"Independiente":"No independiente (no cuenta en la tasa de calidad)";
    const cuenta=t.version?(t.version.representa_calidad?(ficha.independiente?" · Cuenta en la tasa.":""):" · Esta versión no es la que cuenta en la tasa."):"";
    zona.append(nodo("p","Revisión docente · "+({bien:"Sin cambios",menor:"Cambios menores",grave:"Necesita corrección"})[ficha.resultado]+(ficha.nota?" "+ficha.nota:"")+" · "+independiente+cuenta,
      ficha.resultado==="grave"?"warn":"control"));
  }
  if(!g||activo(t))return;
  const info=nodo("details","");
  info.append(nodo("summary","Tiempo, consumo y legibilidad"));
  if(c?.legibilidad){
    info.append(nodo("p",c.calculos?"Expresiones revisadas automáticamente: "+c.calculos+".":"No se han identificado cálculos compatibles con la revisión automática."));
    if(c.omitidas)info.append(nodo("p","Igualdades que requieren revisión manual por su formato: "+c.omitidas+"."));
    if(c.legibilidad.palabras)info.append(nodo("p","Legibilidad orientativa · Fernández-Huerta "+c.legibilidad.fernandez_huerta+" · Szigriszt "+c.legibilidad.szigriszt+". Una puntuación mayor indica una lectura más sencilla."));
    if(c.similitud.length)info.append(nodo("p","Mayor similitud de vocabulario con las muestras: "+Math.max(...c.similitud).toLocaleString("es-ES")+" en una escala de 0 a 1. Por sí sola no demuestra copia."));
  }
  info.append(nodo("p",g.consultas+" consultas de IA · "+t.vuelta+" rondas de corrección · "+g.hallazgos+" observaciones acumuladas."));
  if(g.consultas){
    const euros=n=>n.toLocaleString("es-ES",{style:"currency",currency:"EUR",maximumFractionDigits:6});
    const pagos=[...new Set((t.consumo||[]).filter(f=>pago(f.proveedor)).map(f=>f.proveedor))];
    if(g.tokens>0)info.append(nodo("p",g.tokens+" unidades de texto (tokens) comunicadas en "+g.medidas+" de "+g.consultas+" consultas."));
    else info.append(nodo("p","El servicio no comunicó el número de tokens."));
    if(g.euros!==null)info.append(nodo("p","Coste estimado "+euros(g.euros)+(g.por_hallazgo===null?"":" · "+euros(g.por_hallazgo)+" por observación")+"."));
    else if(pagos.length)info.append(nodo("p","Coste desconocido. Faltan tarifas o datos de uso."));
    else info.append(nodo("p","Sin coste por consulta con tu plan o cuenta local; el consumo de cuota lo gestiona el proveedor."));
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
    const sinMedir=[];
    for(const [rol,uso] of Object.entries(g.roles||{})){
      if(uso.medidas)info.append(nodo("p",rol+" · "+uso.consultas+" consultas · "+uso.tokens+" tokens en "+uso.medidas+" consultas medidas"));
      else sinMedir.push(rol);
    }
    if(sinMedir.length)info.append(nodo("p","Sin medición de tokens: "+sinMedir.join(", ")+"."));
    for(const [juez,bloqueos] of Object.entries(g.bloqueos||{})){
      info.append(nodo("p",juez+" · "+bloqueos+" rondas bloqueadas"));
    }
  }
  zona.append(info);
}

function mostrarCalidad(datos){
  const zona=$("medicion"),r=datos.total;
  const firma=JSON.stringify(datos);
  if(zona.dataset.firma===firma)return;
  zona.dataset.firma=firma;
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
    nodo("p","Se cuenta la primera versión de cada trabajo que se aprueba o recibe una revisión docente; si la primera revisión llega en una versión posterior, se cuenta esa. Las revisiones posteriores no se suman. Solo las evaluaciones marcadas como independientes determinan el porcentaje. Una muestra pequeña o elegida a mano puede dar una impresión equivocada. El objetivo es alcanzar un 99 % sin errores importantes."),
    nodo("p","Para aportar una revisión, abre un apunte que haya superado los controles y pulsa «Registrar revisión docente». El diálogo indica si esa versión es la que cuenta para la tasa."));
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

function ocultarError(id){const e=$(id);if(e){e.hidden=true;e.textContent=""}}
function mostrarError(id,texto){const e=$(id);if(e){e.textContent=texto;e.hidden=false}}
function lineasProgramacionInvalidas(){
  return $("programacion").value.split("\n").map((linea,i)=>({n:i+1,t:linea.trim()}))
    .filter(x=>x.t&&!/^\s*\d+\.\d+\.?\s+\S/.test(x.t));
}
function revisarProgramacion(){
  if(!nuevo()||!grupo().programacion){ocultarError("errorProgramacion");return}
  const malas=lineasProgramacionInvalidas();
  if(!malas.length){ocultarError("errorProgramacion");return}
  const muestra=malas.slice(0,3).map(x=>"línea "+x.n+" («"+x.t.slice(0,60)+(x.t.length>60?"…":"")+"»)").join(", ");
  mostrarError("errorProgramacion","Revisa "+malas.length+(malas.length===1?" línea":" líneas")+": cada criterio debe empezar por su código y un espacio, por ejemplo «1.1 Describe…». "+muestra+".");
}
function limpiarErrores(){
  ocultarError("errorTitulo");ocultarError("errorProgramacion");ocultarError("errorSesiones");
  for(const id of ["titulo","programacion","sesiones"])$(id).removeAttribute("aria-invalid");
}
function validarFormulario(){
  limpiarErrores();$("error").hidden=true;
  let primero=null;
  if(nuevo()){
    const titulo=$("titulo").value.trim();
    if(!titulo){mostrarError("errorTitulo","Escribe un título o elige un tema de la lista.");primero=$("titulo")}
    else if(/[{}<>]/.test(titulo)){mostrarError("errorTitulo","Quita los signos { } < > del título.");primero=$("titulo")}
    if(grupo().programacion){
      if(!$("programacion").value.trim()){
        mostrarError("errorProgramacion","Añade al menos un criterio de tu programación con su código y texto en una línea.");
        if(!primero)primero=$("programacion");
      }else{
        revisarProgramacion();
        if(!$("errorProgramacion").hidden&&!primero)primero=$("programacion");
      }
    }
    const sesiones=Number($("sesiones").value);
    if(!Number.isInteger(sesiones)||sesiones<1||sesiones>30){
      mostrarError("errorSesiones","Escribe un número entero de sesiones, entre 1 y 30.");
      $("sesiones").setAttribute("aria-invalid","true");
      if(!primero)primero=$("sesiones");
    }
  }
  if(primero){primero.setAttribute("aria-invalid","true");primero.focus();return false}
  return true;
}
function aplicarGrupo(){
  if(!nuevo()&&!grupo().temas.length){
    document.querySelector('input[value="nuevo"]').checked=true;
    manual=false;proveedores(true);
    return true;
  }
  return false;
}
function cambiarGrupo(){
  $("buscarTema").value="";
  limpiarErrores();
  aplicarGrupo();refrescar();
}
function refrescar(){

  const ia=nuevo(), p=ia?$("proveedor").value:"local", r=$("revisor").value;
  const falta=ia&&!p, sinTema=!ia&&!tema();
  $("explicaModo").textContent=ia?((!grupo().temas.length?"No hay apuntes preparados para este curso. ":"")+"La IA redactará un tema nuevo con tus indicaciones."):"Trabajarás sobre una copia de unos apuntes ya preparados. Puedes revisarla y editarla.";
  $("sinTemas").hidden=!sinTema;
  $("usarManual").hidden=!falta||manual;
  // Sin claves de API no puede haber cargos: el bloqueo de pagos solo añadiría dudas.
  $("pagos").hidden=!Object.keys(motores.servicios).some(x=>cuentas[x]);
  const rellenos=["contexto","materiales","criteriosUnidad"].filter(x=>$(x).value.trim()).length;
  $("tituloRevision").textContent=ia?"2. Quién lo escribe y lo revisa":"2. Quién lo revisa";
  $("notaFuentes").hidden=soloRecomendadas();
  $("cuentaOpcionales").hidden=!rellenos;
  $("cuentaOpcionales").textContent=rellenos===1?"1 dato añadido":rellenos+" datos añadidos";
  $("crearDesdeTema").hidden=$("deLista").hidden=ia||sinTema;
  $("campoProgramacion").hidden=!ia||!grupo().programacion;
  $("programacion").required=!$("campoProgramacion").hidden;
  $("deIA").hidden=!ia;
  $("sitiosAprobados").hidden=$("ayudaSitios").hidden=!soloRecomendadas();
  if(soloRecomendadas()&&$("cuentaSitios"))actualizarSitios();
  $("tipoFlujo").hidden=$("cambiarModo").hidden=!ia;
  $("tipoFlujo").textContent=manual?"Redacción manual en otra pestaña":"Redacción automática";
  $("cambiarModo").hidden=!ia||soloRecomendadas();
  $("cambiarModo").textContent=manual?"Volver a la redacción automática":"Prefiero usar Gemini o Claude manualmente";
  $("redaccion").hidden=!ia||!$("proveedor").options.length;
  $("revisionIA").hidden=$("explica").hidden=falta;
  $("empezar").formNoValidate=$("empezarMovil").formNoValidate=falta||sinTema;
  const titulo=$("titulo").value;
  $("titulo").setCustomValidity(!ia?"":!titulo.trim()?"Escribe el título o elige un tema de la lista.":/[{}<>]/.test(titulo)?"Quita los signos { } < > del título.":"");
  $("programacion").setCustomValidity($("programacion").required&&!/^\s*\d+\.\d+\.?[ \t]+\S/m.test($("programacion").value)?"Escribe al menos un criterio con su código y texto en la misma línea.":"");
  $("titulo").required=ia;$("sesiones").disabled=!ia;
  $("nombre").textContent=ia?$("titulo").value.trim()||"Tu nuevo tema":tema()?.titulo||"Tu nuevo tema";
  const n=ia?Number($("sesiones").value):tema()?.sesiones;
  $("ficha").textContent=[grupo().materia,grupo().curso,
    n>0&&n<=30&&Number.isInteger(n)?n+(n===1?" sesión":" sesiones"):""].filter(Boolean).join(" · ");
  $("nombreCentro").textContent=catalogo.centros[$("centro").value];
  $("resumenMovil").textContent=$("nombre").textContent+" · "+grupo().curso;
  const anterior=$("visual").dataset.revisor;
  const visual=anterior===r?$("visual").value:r;
  const disponibles=Array.from($("revisor").options).filter(o=>!motores.texto.includes(o.value));
  opciones("visual",disponibles.map(o=>[o.value,o.value==="local"?"Yo revisaré las páginas · Borrador":o.text]),visual);
  $("visual").dataset.revisor=r;
  $("campoVisual").hidden=falta||r==="local";
  $("notaVisual").hidden=$("campoVisual").hidden||$("visual").value!=="local";
  $("notaVisual").textContent="Solo se ofrecen cuentas que pueden leer imágenes. Los servicios de solo texto (como DeepSeek) no aparecen aquí; si eliges «Yo revisaré las páginas» obtendrás un borrador.";
  $("rendimiento").hidden=falta||r==="local";
  const v=$("visual").value;
  mostrarReparto(r,falta);
  $("activarRevision").hidden=falta||sinTema||v!=="local";
  $("activarRevision").textContent=disponibles.length>1?"Activar los siete controles con IA":"Conectar una cuenta para la revisión completa";
  const servicios=[...new Set([p,r,v,...revisoresExtra(reparto())].filter(pago))];
  $("coste").hidden=!servicios.length||falta||sinTema;
  $("coste").textContent=$("coste").hidden?"":"Puede haber cargos por varias consultas con "+servicios.map(x=>etiquetasIA[x]).join(", ")+". El coste total se desconoce antes de empezar.";
  $("rutaIA").hidden=falta||sinTema;
  let resumenRevision=r==="local"?"Solo borrador. Puedes pasar los siete controles después desde Mis apuntes.":
    (v==="local"?"Revisión de texto. Falta elegir una cuenta para las páginas.":"Revisión automática de texto y páginas. ")+
    (v==="local"?"":Object.keys(catalogo.jueces).join(" · ")+".");
  if(soloRecomendadas()&&!sitiosMarcados().length)resumenRevision+=" Sin fuentes no se podrá comprobar la originalidad.";
  if(soloRecomendadas()&&sitiosMarcados().length){
    resumenRevision+=" Se buscarán páginas relacionadas en "+sitiosMarcados().length+" sitios marcados. Se consultarán hasta tres páginas en la primera búsqueda. Si hace falta contrastar algún dato, se podrán buscar más. Después podrás ver cuáles se utilizaron.";
  }
  if($("rutaIA").textContent!==resumenRevision)$("rutaIA").textContent=resumenRevision;
  $("coste").textContent=$("coste").hidden?"":"Puede haber cargos por varias consultas con "+servicios.map(x=>etiquetasIA[x]).join(", ")+". El coste total se desconoce antes de empezar.";
  $("origenVersion").hidden=!origenReintento;
  $("origenVersion").textContent=origenReintento?"Se creará una versión nueva de este trabajo; la versión anterior se conservará.":"";
  $("plan").hidden=![p,r,v,...revisoresExtra(reparto())].includes("chatgpt");
  const nombre=p==="gemini-web"?"Gemini":"Claude";
  $("guiaIA").hidden=!ia;
  const guardadas=falta&&apisBloqueadas().length>0;
  $("guiaIA").textContent=guardadas?"Puedes permitir el uso de tu clave guardada o elegir otra cuenta.":falta?
    (soloRecomendadas()?"Elige en Mis cuentas un servicio compatible con los sitios recomendados.":"Conecta una cuenta en Mis cuentas o usa Gemini o Claude en otra pestaña.")+
    (motores.guardados.length&&$("seguro").checked?" Para usar una clave guardada, permite los servicios de pago.":""):
    asistido(p)?
    "Aula Clara prepara el mensaje. Tú lo envías a "+nombre+" en otra pestaña y traes aquí la respuesta. Te guiaremos paso a paso.":
    "Aula Clara usará "+etiquetasIA[p]+" para diseñar la secuencia didáctica y redactar el apunte. Puede pedir hasta tres correcciones.";
  $("limite").hidden=!servicios.length;
  $("limite").textContent=servicios.length?
    "Cada consulta con una clave de pago puede generar un cargo. La revisión requiere varias consultas.":
    "No hay servicios de pago seleccionados. Tus cuentas personales mantienen sus límites de uso; Aula Clara no cobra por consulta.";

  $("explica").textContent=r==="local"?"Comprobamos la estructura y los criterios del curso. "+
    (catalogo.fuentes?"Buscamos frases repetidas en "+catalogo.fuentes+" documentos. ":"No hay documentos para comparar el texto. ")+
    "Descargarás un borrador. Tendrás que revisar el contenido y las soluciones.":
    "La IA revisará el texto, tus indicaciones, el currículo y fragmentos de otras fuentes. "+
    (v==="local"?"Sin revisión de páginas obtendrás un borrador.":"Se enviarán imágenes de las páginas a "+etiquetasIA[v]+".")+
    (catalogo.fuentes?"":" Sin fuentes para comparar, el resultado será un borrador.");
  $("pie").textContent=sinTema?"Elige un título y configura la redacción en el siguiente paso.":guardadas?"Tu clave sigue guardada. No se enviará nada hasta que inicies la redacción.":falta?"Tus datos de clase se conservarán mientras conectas tu cuenta.":
    ia&&!manual&&p===r&&r===v?"Redacción y revisión con "+etiquetasIA[p]+".":
    ia&&!manual&&r!=="local"?"Redacción con "+etiquetasIA[p]+". Revisión de texto con "+etiquetasIA[r]+(v==="local"?". Obtendrás un borrador.":". Páginas con "+etiquetasIA[v]+"."):
    asistido(p)?"Primero te mostraremos el mensaje para "+nombre+". Todavía no se enviará nada.":
    [p,r,v].every(x=>["local","ollama"].includes(x))?"El texto se procesa en este equipo.":"Evita datos personales. Cada consulta cuenta para el límite de tu cuenta.";
  if(!sinTema&&!falta&&!ia&&r!=="local"){
    $("pie").textContent="Revisión de texto con "+etiquetasIA[r]+(v==="local"?".":" y de páginas con "+etiquetasIA[v]+".");
  }else if(!falta&&ia&&!manual&&r==="local"){
    $("pie").textContent="Redacción con "+etiquetasIA[p]+". Comprobación local del borrador.";
  }
  if(!$("destinos").hidden)$("pie").textContent+=" "+$("destinos").textContent;
  $("empezar").disabled=$("empezarMovil").disabled=enviando;
  $("empezar").querySelector("span").textContent=enviando?"Preparando…":sinTema?"Crear un apunte nuevo":guardadas?"Ver mi clave guardada":falta?"Abrir Mis cuentas":
    asistido(p)?"Empezar con "+nombre:
    ia?(r==="local"?"Redactar borrador":v==="local"?"Redactar y revisar texto":"Redactar y revisar"):
    r==="local"?"Preparar apunte":v==="local"?"Revisar el texto":"Revisar apunte";
  $("empezarMovil").textContent=$("empezar").querySelector("span").textContent;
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
    textoSinGuardar=()=>Boolean(entrada.value.trim());
    alCerrarModal=()=>!entrada.value.trim()||window.confirm("Has pegado una respuesta que todavía no se ha guardado. ¿Quieres descartarla?");
  }catch(e){aviso(e)}
}
function encargo(){
  return {...reparto(),grupo:grupo().id,tema:nuevo()?"":tema().id,titulo:$("titulo").value,
    centro:$("centro").value,proveedor:nuevo()?$("proveedor").value:"local",revisor:$("revisor").value,visual:$("visual").value,sin_coste:$("seguro").checked,
    sesiones:nuevo()?Number($("sesiones").value):tema().sesiones,
    simultaneas:Number($("simultaneas").value),simultaneas_por_proveedor:limitesPorProveedor(),
    contrastar_originalidad:$("contrastarOriginalidad").checked,
    repetir_cerca:$("repetirCerca").checked,
    solo_recomendadas:soloRecomendadas(),sitios_recomendados:sitiosMarcados(),
    programacion:nuevo()&&grupo().programacion?$("programacion").value:"",
    criterios:nuevo()?$("criteriosUnidad").value.split(",").map(c=>c.trim()).filter(Boolean):[],
    materiales:nuevo()?$("materiales").value:"",
    contexto:nuevo()?$("apoyo").value+". "+$("contexto").value:"",
    anterior:origenReintento||undefined};
}
async function crear(datos){
  if(enviando)return;
  enviando=true;refrescar();
  const boton=$("modal").open?$("contenido").querySelector("button.primary:last-child"):null;
  if(boton)boton.disabled=true;
  try{
    const t=await api("crear",datos);
    origenReintento=null;
    if(!datos.cuerpo)formularioEscrito=false;
    if($("modal").open)$("modal").close();
    $("seguro").checked=true;proveedores();abrir(t.id);
  }catch(e){
    if($("modal").open && $("errorRespuesta")){
      const detalle=nodo("details","");
      detalle.append(nodo("summary","Ver el motivo"),nodo("p",e.message));
      $("errorRespuesta").replaceChildren(nodo("p","No hemos podido preparar el apunte. Comprueba que has pegado toda la respuesta, desde la primera hasta la última línea. Si sigue fallando, pide a la IA que repita la respuesta completa con el formato solicitado.","warn"),detalle);
      $("errorRespuesta").scrollIntoView({block:"center"});
    }else if($("modal").open && $("errorEditor")){
      const error=$("errorEditor");
      error.textContent=e.message;error.hidden=false;
      error.scrollIntoView({block:"nearest"});error.focus({preventScroll:true});
    }else if($("modal").open){
      const error=nodo("p",e.message,"warn");error.setAttribute("role","alert");error.tabIndex=-1;
      $("contenido").append(error);error.scrollIntoView({block:"nearest"});error.focus({preventScroll:true});
    }else aviso(e);
  }
  finally{enviando=false;if(boton)boton.disabled=false;refrescar()}
}
function enlace(t,archivo,texto){
  const a=nodo("a",texto);
  a.href="/tareas/"+t.id+"/"+archivo;
  a.download="";return a;
}
const fasesTrabajo=["Preparar fuentes","Diseñar la unidad","Redactar","Comprobar el texto","Revisar con IA","Preparar documentos","Revisar páginas"];
function progresoTrabajo(t){
  const zona=$("progresoTrabajo");zona.hidden=!activo(t);
  if(!activo(t))return;
  const paso=t.paso||"";
  const soloLocal=t.datos.revisor==="local";
  const redacta=!t.datos.tema&&!asistido(t.datos.proveedor);
  const fase=(paso.includes("páginas")||paso.includes("Inspeccionando"))?6:
    (paso.includes("Word")||paso.includes("documentos")||paso.includes("Integridad"))?5:
    (paso.includes("Revisando el contenido")||paso.includes("jueces"))?4:
    (paso.includes("Comprobando")||paso.includes("Comprobación"))?3:
    (paso.includes("Redactando")||paso.includes("Corrigiendo")||paso.includes("autoevaluación")||paso.includes("apoyos")||paso.includes("corrección completa")||paso.includes("Completando"))?2:
    (paso.includes("secuencia")||paso.includes("Diseñando"))?1:0;
  const mensajes=[
    "Estamos reuniendo el currículo y las fuentes disponibles para este tema.",
    "Estamos organizando los objetivos, las explicaciones y las actividades para tu grupo.",
    t.vuelta?"Estamos incorporando las correcciones propuestas antes de volver a revisar.":"Estamos preparando las explicaciones, los ejemplos y los ejercicios. Esta fase puede tardar varios minutos.",
    "Comprobamos la estructura, los criterios y las coincidencias de texto en este equipo.",
    "Estamos comprobando el temario, el rigor, la pedagogía, la originalidad, la accesibilidad y las actividades.",
    "Estamos preparando los archivos que podrás abrir, editar y compartir.",
    "Estamos comprobando la presentación de las páginas de Word y PDF."
  ];
  const lista=nodo("ol","","fasesTrabajo");
  fasesTrabajo.forEach((nombre,i)=>{
    if(i!==fase&&((i===1||i===2)&&!redacta||i===4&&soloLocal||i===6&&t.datos.visual==="local"))return;
    const li=nodo("li",i===3&&soloLocal?"Comprobación local":nombre,i===fase?"actual":i<fase?"completada":"pendiente");
    if(i===fase)li.setAttribute("aria-current","step");
    lista.append(li);
  });
  if(fase===4&&!soloLocal&&t.jueces.length)mensajes[4]+=" Comprobaciones terminadas: "+t.jueces.map(j=>j.nombre).join(", ")+".";
  const inicio=Date.parse(t.inicio_operacion||t.fecha);
  const minutos=Number.isFinite(inicio)?Math.max(0,Math.floor((Date.now()-inicio)/60000)):null;
  const tiempo=minutos===null?"":minutos===0?"Ha pasado menos de un minuto.":"Tiempo transcurrido: "+minutos+(minutos===1?" minuto.":" minutos.");
  const clave=[fase,t.vuelta,minutos,redacta,soloLocal,t.id,t.jueces.length].join("/");
  if(zona.dataset.clave===clave)return;
  zona.dataset.clave=clave;
  if(minutos>=3)mensajes[fase]+=" Algunas comprobaciones tardan varios minutos. Puedes seguir esperando o volver más tarde.";
  zona.replaceChildren(lista,nodo("p",mensajes[fase]),
    nodo("p",(t.vuelta?"Ronda de corrección "+t.vuelta+". ":"")+tiempo+" Puedes dejar esta página abierta y consultar el trabajo más tarde en Mis apuntes.","note"));
}
function unirSecciones(partes){
  return partes.map((parte,i)=>i===partes.length-1?parte:parte.replace(/\s*$/,"")+"\n\n").join("");
}
function tituloSeccion(parte,i){
  const encontrado=parte.match(/^## (.+)/);
  return encontrado?encontrado[1].trim():(i===0?"Inicio del documento":"Apartado "+(i+1));
}
function buscarApartado(partes,termino){
  const buscado=normalizar(termino).replace(/^apartado\s*/,"");
  if(!buscado)return null;
  const sinAcentos=s=>normalizar(s);
  const palabras=new RegExp("(^|\\s)"+buscado.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+"($|\\s)");
  const secciones=partes.map((parte,i)=>({
    i,titulo:sinAcentos(tituloSeccion(parte,i)),
    encabezados:[...parte.matchAll(/^(#{2,3})\s+(.+)$/gm)].map(m=>({titulo:sinAcentos(m[2]),posicion:m.index}))
  }));
  for(const s of secciones)if(s.titulo===buscado)return {indice:s.i};
  for(const s of secciones)for(const h of s.encabezados)if(h.titulo===buscado)return {indice:s.i};
  for(const s of secciones)if(palabras.test(s.titulo))return {indice:s.i};
  for(const s of secciones)for(const h of s.encabezados)if(palabras.test(h.titulo))return {indice:s.i};
  for(const s of secciones)if(palabras.test(sinAcentos(partes[s.i])))return {indice:s.i};
  return null;
}
function pintarPreRevision(t,sinDocumento){
  const caja=$("preRevision");
  const p=t.pre_revision;
  if(!p||sinDocumento){caja.hidden=true;caja.replaceChildren();caja.dataset.firma="";return}
  const firma=JSON.stringify(p);
  if(caja.dataset.firma===firma)return;
  caja.dataset.firma=firma;caja.hidden=false;caja.replaceChildren();
  caja.append(nodo("h3","Primera lectura de la IA"));
  caja.append(nodo("p","Se hizo antes de los siete controles para corregir fallos pronto. Sus observaciones no son notas; los controles evalúan la versión corregida de forma independiente.","note"));
  const estado={sin_hallazgos:"No encontró nada que corregir.",con_hallazgos:"Encontró fallos y pidió corregirlos antes de los controles.",corregida:"Los fallos se corrigieron antes de los controles.",sin_correccion:"No se pudo aplicar la corrección; se conserva la versión anterior.",error:"Esta lectura no se pudo completar."}[p.estado]||p.estado;
  caja.append(nodo("p",estado+" "+(p.motivo||""),"note"));
  if(p.hallazgos?.length){
    const lista=nodo("ul","");
    for(const h of p.hallazgos)lista.append(nodo("li",(h.dimension||"Pre-revisión")+" · "+(h.gravedad||"media")+" · "+(h.apartado||"")+" — "+(h.evidencia||"")+" "+(h.correccion||"")));
    caja.append(lista);
  }
}

function pintarComprobaciones(t,sinDocumento){
  const caja=$("comprobaciones");
  const c=t.comprobaciones;
  if(!c||sinDocumento){caja.hidden=true;caja.replaceChildren();caja.dataset.firma="";return}
  const firma=JSON.stringify(c);
  if(caja.dataset.firma===firma)return;
  caja.dataset.firma=firma;caja.hidden=false;caja.replaceChildren();
  caja.append(nodo("h3","Comprobaciones automáticas"));
  const l=c.limites||{},m=c.carga||{};
  if(l.actividades)caja.append(nodo("p","Límites: "+l.actividades+" actividades · "+(l.palabras_min?l.palabras_min+"–":"")+l.palabras+" palabras · "+l.minutos_sesion+" min por sesión. Carga: "+(m.actividades??"–")+" actividades · "+(m.palabras??"–")+" palabras · "+(m.actividades_plan??"sin")+" pasos de plan.","note"));
  if(t.programacion)caja.append(nodo("p","Criterios de esta unidad: "+((t.programacion.unidad||[]).join(", ")||"ninguno")+". Resto para otras unidades: "+((t.programacion.restantes||[]).join(", ")||"ninguno")+".","note"));
  if(t.programacion&&t.programacion.cobertura)caja.append(nodo("p","Evaluados en esta unidad: "+((t.programacion.evaluados||[]).join(", ")||"ninguno")+". Trabajados parcialmente: "+((t.programacion.parciales||[]).join(", ")||"ninguno")+". Pendientes en otras unidades: "+((t.programacion.pendientes||[]).join(", ")||"ninguno")+".","note"));
  for(const x of c.excedido||[])caja.append(nodo("p","Supera el presupuesto: "+x,"warn"));
  for(const x of c.bajo_minimo||[])caja.append(nodo("p","Por debajo del mínimo: "+x,"warn"));
  for(const x of c.incidencias||[])caja.append(nodo("p","Incidencia: "+x,"warn"));
  const ver=nodo("ul",""),pen=nodo("ul","");
  for(const x of c.verificadas||[])ver.append(nodo("li",x.nombre+": "+x.detalle));
  for(const x of c.pendientes||[])pen.append(nodo("li",x.nombre+": "+x.detalle));
  caja.append(nodo("p","Verificado por comprobaciones automáticas","dato"),ver);
  caja.append(nodo("p","Pendiente de valoración","dato"),pen);
}

const queMira={
  "Currículo":"¿Trabaja los contenidos y criterios del curso?",
  "Rigor":"¿Son correctos los datos, las fórmulas y los resultados?",
  "Pedagogía":"¿Se avanza paso a paso y con ayudas suficientes?",
  "Originalidad":"¿Se parece demasiado a los textos comparados?",
  "Accesibilidad":"¿Se entiende y ofrece apoyos para distintas necesidades?",
  "Evaluación":"¿Las preguntas son claras y las soluciones, correctas?",
  "Presentación":"¿Se ven bien las páginas de Word y PDF?"
};
// Devuelve [frase, pasos]. Solo menciona acciones que la página ofrece en ese estado.
function queHacer(t,{sinDocumento,recuperable,puedePaginas,puedeContinuar}){
  const conDocumentos=t.archivos.includes("tema.docx")&&t.archivos.includes("tema.pdf");
  const porCorregir=t.jueces.some(j=>!j.ok&&!j.no_comprobada);
  if(sinDocumento){
    if(recuperable&&puedeContinuar)return ["No se llegó a crear el apunte, pero se guardó parte del trabajo.",
      ["Pulsa «"+$("continuarCorrecciones").textContent+"» para aprovecharlo.","Si vuelve a fallar, pulsa «Reintentar con esta configuración» y prueba con otra cuenta."]];
    const motivo=(t.errores||[]).join(" ");
    const primero=/revisa la cuenta, el modelo|cuota|límites de tu plan/i.test(motivo)?"Comprueba si has agotado la cuota de tu cuenta. Si es así, espera a que se renueve o elige otra.":
      /sesión|suscripción|clave no es válida/i.test(motivo)?"Comprueba la cuenta en Mis cuentas y vuelve a conectarla si hace falta.":"Lee el motivo en el aviso.";
    return ["No se llegó a crear el apunte.",[primero,"Pulsa «Reintentar con esta configuración». Podrás cambiar la cuenta o las indicaciones antes de empezar."]];
  }
  if(t.estado==="aprobado")return ["Tu apunte está listo para clase.",["Descarga el Word o el PDF.","Si más adelante quieres cambiar algo, edítalo aquí: se creará otra versión y esta se conservará."]];
  if(t.estado==="revision")return ["Ha superado las revisiones. Falta tu visto bueno.",
    ["Descarga y abre el Word y el PDF.","Comprueba las explicaciones, los ejercicios y sus soluciones.","Si todo está bien, pulsa «Aprobar esta versión». Si no, pulsa «Revisar y editar texto»."]];
  if(puedePaginas)return ["Solo falta que revises cómo han quedado las páginas.",
    ["Descarga y abre el Word y el PDF.","Comprueba que nada esté cortado ni sea ilegible.","Pulsa «Registrar mi revisión de páginas». Después podrás aprobar el apunte."]];
  if(t.estado==="corregir")return ["Has señalado un error importante.",["Pulsa «Revisar y editar texto» y corrígelo.","Se guardará otra versión, que podrás revisar y aprobar."]];
  if(t.estado==="bloqueado"||porCorregir)return ["Hay cosas que corregir antes de aprobarlo.",
    [porCorregir?"Lee los controles marcados con «Corregir»: explican qué falla y dónde.":"Lee los motivos en el aviso.",
      puedeContinuar?"Pulsa «Continuar corrigiendo con IA», o corrígelo tú con «Revisar y editar texto».":"Pulsa «Revisar y editar texto» para corregirlo.",
      conDocumentos?"Si prefieres terminarlo en Word, descarga el borrador.":t.estado==="bloqueado"?"Si prefieres terminarlo en Word, pulsa «Preparar borrador Word y PDF».":""].filter(Boolean)];
  return ["Es un borrador: todavía no se ha revisado del todo.",
    ["Descárgalo y comprueba el contenido y las soluciones.","Para poder aprobarlo aquí, pulsa «Pasar los siete controles con IA». Necesitas una cuenta conectada."]];
}
function pintarSiguiente(t,datos){
  const zona=$("siguiente"),anterior=t.version&&!t.version.ultima;
  zona.hidden=activo(t)||anterior;
  if(zona.hidden){zona.dataset.firma="";return}
  const [frase,pasos]=queHacer(t,datos),firma=JSON.stringify([t.id,frase,pasos]);
  if(zona.dataset.firma===firma)return;
  zona.dataset.firma=firma;
  const titulo=nodo("h2","Qué hacer ahora"),lista=nodo("ol","");
  titulo.id="tituloSiguiente";
  lista.append(...pasos.map(x=>nodo("li",x)));
  const ir=accion("Ir a documentos y acciones ↓",()=>{
    $("documentos").focus({preventScroll:true});$("documentos").scrollIntoView({block:"start"});
  },"link salto");
  zona.replaceChildren(titulo,nodo("p",frase),lista,ir);
}
function mostrarTarea(t){
  const d=t.datos, r=d.revisor||d.proveedor;
  const servicio=p=>motores.servicios[p]?.nombre||(p==="ollama"?"Ollama":etiquetasIA[p]||p);
  $("tituloTrabajo").textContent=d.titulo;
  const g=catalogo.grupos.find(x=>x.id===d.grupo);
  const detalle=[g.materia,g.curso,catalogo.centros[d.centro]];
  if(d.tema)detalle.push("Copia del catálogo");else detalle.push(servicio(d.proveedor));
  if(d.programacion)detalle.push("Programación del centro");
  if(r==="local")detalle.push("Comprobación local");
  else if(d.tema||r!==d.proveedor)detalle.push("Revisión con "+servicio(r));
  $("detalle").textContent=detalle.join(" · ");
  const version=t.version;
  const contenido=t.jueces.filter(j=>j.nombre!=="Presentación");
  const presentacion=t.jueces.find(j=>j.nombre==="Presentación");
  const puedePaginas=!activo(t)&&["tema.qmd","tema.docx","tema.pdf"].every(f=>t.archivos.includes(f))
    &&!presentacion&&contenido.length===6&&contenido.every(j=>j.ok||j.no_comprobada);
  $("versionTrabajo").hidden=!version;
  $("versionTrabajo").textContent=version?("Versión "+version.numero+" de "+version.total+" · "+(version.ultima?"Más reciente":"Versión anterior")):"";
  etapas(t.estado==="aprobado"?3:activo(t)&&!t.jueces.length?1:2);
  if($("estado").textContent!==t.paso)$("estado").textContent=t.paso;
  document.title=d.titulo+" · "+nombres[t.estado]+" · Aula Clara";
  $("spinner").hidden=!activo(t);
  progresoTrabajo(t);
  const sinDocumento=(t.estado==="bloqueado"||t.estado==="error")&&!t.archivos.includes("tema.qmd");
  const recuperable=sinDocumento&&catalogo.recuperacion&&(t.respuesta_disponible||t.plan_disponible);
  $("avisos").replaceChildren();
  $("resultados").hidden=sinDocumento;
  $("fuentes").hidden=sinDocumento||activo(t);
  if(t.archivado)$("avisos").append(nodo("p","Este apunte está archivado. Para verlo de nuevo en la lista, pulsa «Recuperar este apunte».","indicacion"));
  if(version&&!version.ultima){
    const aviso=nodo("p","Esta es una versión anterior. Solo la última puede aprobarse.","warn");
    if(version.ultima_id){const b=nodo("button","Abrir la última versión","link");b.type="button";b.onclick=()=>abrir(version.ultima_id);aviso.append(" ",b)}
    $("avisos").append(aviso);
  }
  if(sinDocumento){
    $("estado").textContent=t.estado==="error"?"La generación se interrumpió antes de crear los documentos":"La redacción se detuvo antes de crear los documentos";
    $("avisos").append(nodo("p",t.estado==="error"?"No hay ninguna tarea en marcha para esta versión. Puedes reintentar con la misma configuración o revisar los cambios.":"El texto no superó la comprobación de formato. No hay ninguna tarea en marcha para esta versión."));
  }
  if(!sinDocumento&&t.estado==="bloqueado"&&t.paso.includes("persistentes"))$("avisos").append(nodo("p","Se ha detenido porque una observación se repitió. Abre los apartados marcados para ver qué revisar.","warn"));
  if(t.vuelta)$("avisos").append(nodo("p","Corrección "+t.vuelta+" de 3"));
  for(const msg of [...t.avisos,...(t.errores||[]).filter(s=>!s.startsWith("{"))]){
    $("avisos").append(nodo("p",msg==="Revisa objetivos y DUA."?
      "La ficha de la IA no tiene el formato esperado para los objetivos o los apoyos de aprendizaje.":msg));
  }
  calidadTrabajo(t);
  pintarPreRevision(t,sinDocumento);
  pintarComprobaciones(t,sinDocumento);
  $("detalleRevision").hidden=$("preRevision").hidden&&$("comprobaciones").hidden;
  $("avisoDetalle").hidden=!["excedido","bajo_minimo","incidencias"].some(x=>t.comprobaciones?.[x]?.length);
  const resultados=$("resultados");
  const firma=JSON.stringify([t.id,t.estado,t.comprobado,t.jueces,t.archivos,t.muestras,t.fuentes,t.avisos,t.errores,t.auditoria,t.version]);
  if(resultados.dataset.firma!==firma){
    const mismaTarea=resultados.dataset.id===t.id;
    const abiertos=mismaTarea?Array.from(resultados.querySelectorAll("details"),d=>d.open):[];
    const foco=mismaTarea?Array.from(resultados.querySelectorAll("summary")).indexOf(document.activeElement):-1;
    resultados.dataset.id=t.id;resultados.dataset.firma=firma;
    resultados.replaceChildren();
    resultados.append(nodo("h3","Los siete controles"));
    if(t.comprobado)resultados.append(nodo("p","✓ Estructura y códigos curriculares comprobados.","control"));
    for(const [nombre,min] of Object.entries(catalogo.jueces)){
      const j=t.jueces.find(j=>j.nombre===nombre);
      const fila=nodo("details","");
      const sum=nodo("summary",nombre);
      sum.setAttribute("aria-describedby","control-"+normalizar(nombre));
      const estado=j?(j.no_comprobada?"No comprobada":j.docente?"Revisión docente":j.puntos+"/100 · "+(j.ok?"Superado":"Corregir")):activo(t)&&r!=="local"?"Pendiente":"Sin verificar";
      sum.append(nodo("span",estado,"badge "+(j?(j.no_comprobada||!j.ok)?"warn":"ok":"")));
      const pregunta=nodo("small",queMira[nombre]||"");pregunta.id="control-"+normalizar(nombre);
      sum.append(pregunta);
      if(j?.no_comprobada){
        fila.append(sum,nodo("p",j.evidencia||"No comprobada · No había fuentes adecuadas para comparar.","warn"),nodo("p","No se ha asignado nota ni se ha marcado como superada. La aprobación no certifica la originalidad del texto.","note"));
      }else if(j?.docente){
        fila.append(sum,nodo("p","Revisión docente de páginas. La presentación la has comprobado tú; no es una valoración de IA.","note"),nodo("p",j.evidencia+(j.fecha?" · "+new Date(j.fecha).toLocaleString("es-ES"):"")));
      }else{
        fila.append(sum,nodo("p","Valoración de la IA. La nota expresa su juicio, no una probabilidad de acierto. Revisa las evidencias antes de utilizar el apunte.","note"),nodo("p","Mínimo "+min+"/100. "+(j?j.evidencia:r==="local"?"Selecciona una revisión completa para evaluar esta dimensión.":"Sin dictamen disponible.")));
      }
      if(j){
        if(j.lecturas?.length){
          if(j.estabilidad)fila.append(nodo("p","Las dos primeras lecturas difieren en "+j.estabilidad.rango+" puntos. "+(j.estabilidad.acuerdo?"Coinciden en el resultado.":"Una aprueba y otra pide cambios.")));
          fila.append(nodo("p","Revisado por "+[...new Set(j.lecturas.map(x=>servicio(x.proveedor)))].join(", ")+"."));
          if(j.desacuerdo)fila.append(nodo("p",j.lecturas.length===3?"Se pidió una tercera valoración.":"Hubo discrepancias. Se conserva el dictamen más exigente.","warn"));
          if(j.lecturas.length>1)for(const l of j.lecturas)fila.append(nodo("p",servicio(l.proveedor)+" · "+l.puntos+"/100 · "+l.evidencia));
        }
        for(const p of j.problemas){
          fila.append(nodo("p",(p.apartado||"Sin apartado")+" · Importancia "+(p.gravedad||"sin indicar"),"dato"),nodo("p",p.evidencia||""));
          if(p.correccion)fila.append(nodo("p","Propuesta: "+p.correccion));
          if(!activo(t)&&t.archivos.includes("tema.qmd")){
            const ir=nodo("button","Corregir este apartado","link");ir.type="button";
            ir.setAttribute("aria-label","Corregir este apartado: «"+p.apartado+"»");
            ir.onclick=()=>abrirEditor(p.apartado);
            fila.append(ir);
          }
        }
        if(!j.ok)fila.open=true;
      }
      if(activo(t)&&abiertos[resultados.querySelectorAll("details").length])fila.open=true;
      resultados.append(fila);
    }
    if(foco>=0)resultados.querySelectorAll("summary")[foco]?.focus({preventScroll:true});
  }
  if(!activo(t)){
    $("fuentes").replaceChildren();
    $("fuentes").append(nodo("p","Fuentes del tema: currículo oficial del curso"+(d.programacion?" y programación del centro aportada por el docente":"")+(d.solo_recomendadas?"; páginas recomendadas listadas abajo.":".")));
    const comparacion=(d.solo_recomendadas?"La comparación de originalidad usa los fragmentos de las páginas seleccionadas que se han podido consultar. ":t.fuentes?"La comparación de originalidad usa "+t.fuentes+" documentos guardados en este equipo. ":"No hay documentos guardados para comparar. ")+
      (t.muestras?.length?"Se comparó con fragmentos disponibles de: "+t.muestras.join(", ")+". No acredita la ausencia de copia de otras fuentes.":"No se dispone de fragmentos para comparar la originalidad.");
    $("fuentes").append(nodo("p",comparacion));
    if(d.solo_recomendadas){
      const seleccionados=d.sitios_recomendados||[];
      $("fuentes").append(nodo("p","Sitios elegidos · "+(seleccionados.map(x=>catalogo.sitios_recomendados[x]||x).join(", ")||"ninguno")));
      $("fuentes").append(nodo("p","Páginas consultadas para este tema"));
      if(!t.paginas_consultadas?.length)$("fuentes").append(nodo("span","Solo currículo disponible."));
      for(const f of t.paginas_consultadas||[])$("fuentes").append(externo(f.titulo+(f.solo_contraste?" · Solo contraste de originalidad":""),f.url));
      const usados=new Set((t.paginas_consultadas||[]).map(f=>new URL(f.url).hostname));
      const otros=seleccionados.filter(x=>!usados.has(x));
      if(otros.length)$("fuentes").append(nodo("p","Sin página consultada en esta búsqueda · "+otros.map(x=>catalogo.sitios_recomendados[x]||x).join(", ")+". Puede que no hubiera una página afín o disponible."));
    }
  }
  $("avisoDoc").textContent=activo(t)?"Aquí aparecerán los documentos al terminar. Puedes consultar el progreso en Mis apuntes.":
    t.estado==="aprobado"?"Versión aprobada por el docente.":t.estado==="revision"?"Abre los borradores y comprueba el informe antes de aprobar.":
    t.estado==="borrador"?(puedePaginas?"Puedes descargar el borrador. Para aprobarlo, abre Word y PDF, revisa las páginas y registra tu revisión de páginas.":"Puedes descargar el borrador. La aprobación requiere completar las siete revisiones."):
    t.estado==="bloqueado"?"Hay observaciones pendientes. Puedes continuar corrigiendo o preparar los documentos como borrador para revisarlos tú.":"Corrige el contenido o revisa la configuración para continuar.";
  $("avisoDoc").hidden=!sinDocumento&&!activo(t);
  const otrosAbiertos=$("enlaces").querySelector("details")?.open;
  $("enlaces").replaceChildren();
  if(sinDocumento){
    $("avisoDoc").textContent=recuperable?
      (t.respuesta_disponible?"Puedes recuperar el texto sin validar o pedir a la IA que lo corrija.":"Se guardó el plan de clase. Puedes descargarlo o usarlo para redactar otra versión."):
      "No se guardó un borrador utilizable. Puedes reintentar con la misma configuración o cambiar la cuenta y las indicaciones.";
  }
  if(["bloqueado","error"].includes(t.estado)){
    if(t.respuesta_disponible)$("enlaces").append(enlace(t,"respuesta.txt","Descargar texto sin validar"));
    if(t.plan_disponible)$("enlaces").append(enlace(t,"plan.json","Descargar plan de clase"));
  }
  const etiquetas={"tema.docx":t.estado!=="aprobado"?"Descargar borrador Word":"Descargar Word aprobado","tema.pdf":t.estado!=="aprobado"?"Descargar borrador PDF":"Descargar PDF aprobado","tema.qmd":"Descargar texto original (QMD)"};
  if(!activo(t)){
    for(const f of ["tema.docx","tema.pdf"])if(t.archivos.includes(f))$("enlaces").append(enlace(t,f,etiquetas[f]));
    const otros=nodo("details","");otros.open=Boolean(otrosAbiertos);
    otros.append(nodo("summary","Archivos técnicos"),nodo("p","No los necesitas para dar clase. Sirven para soporte o para reutilizar el texto en otros programas."));
    if(t.archivos.includes("tema.qmd"))otros.append(enlace(t,"tema.qmd",etiquetas["tema.qmd"]));
    otros.append(enlace(t,"informe.json","Descargar informe"));
    $("enlaces").append(otros);
  }
  $("generarBorrador").hidden=t.estado!=="bloqueado"||!t.archivos.includes("tema.qmd")||(t.archivos.includes("tema.docx")&&t.archivos.includes("tema.pdf"));
  $("generarBorrador").onclick=async()=>{
    try{await api("borrador",{id:t.id});abrir(t.id)}catch(e){aviso(e)}
  };
  const desdePlan=recuperable&&!t.respuesta_disponible;
  $("continuarCorrecciones").textContent=desdePlan?"Redactar desde el plan guardado":sinDocumento?"Reparar el texto con IA":"Continuar corrigiendo con IA";
  $("continuarCorrecciones").hidden=t.estado!=="bloqueado"||(sinDocumento&&!recuperable)||!!d.tema||asistido(d.proveedor)||d.proveedor==="local";
  $("continuarCorrecciones").onclick=()=>{
    const aceptar=nodo("button",desdePlan?"Redactar otra versión":"Iniciar más correcciones","primary");
    const permiso=nodo("label","","seguro"),check=nodo("input","");check.type="checkbox";
    permiso.append(check,"Autorizo el uso de servicios de pago para esta revisión");
    permiso.hidden=![d.proveedor,r,d.visual,...revisoresExtra(d)].some(pago);
    const necesitaPago=!permiso.hidden;
    const error=nodo("p","","warn");error.setAttribute("role","alert");
    aceptar.disabled=necesitaPago;
    check.onchange=()=>{aceptar.disabled=necesitaPago&&!check.checked};
    aceptar.onclick=async()=>{
      aceptar.disabled=true;
      try{const nueva=await api("continuar",{id:t.id,sin_coste:!check.checked});$("seguro").checked=true;proveedores();$("modal").close();abrir(nueva.id)}
      catch(e){error.textContent=e.message;aceptar.disabled=false}
    };
    const base=desdePlan?"Se reutilizará el plan guardado para redactar el tema.":"Se intentará reparar el texto guardado a partir de las observaciones pendientes.";
    panel($("continuarCorrecciones").textContent,nodo("p",base+" Se creará otra versión con "+servicio(d.proveedor)+" y se conservará la actual. Puede haber hasta tres rondas de corrección y nuevas revisiones. Se consumirá cuota y el coste total se desconoce."),permiso,error,aceptar);
  };
  const completos=Object.keys(catalogo.jueces).length;
  const sinOriginalidad=t.jueces.some(j=>j.no_comprobada);
  const yaRevisado=t.jueces.filter(j=>j.ok||j.no_comprobada).length===completos;
  $("revisarGuardado").textContent=yaRevisado?(sinOriginalidad?"Repetir la revisión con IA":"Repetir los siete controles con IA"):"Pasar los siete controles con IA";
  $("revisarGuardado").hidden=activo(t)||!t.archivos.includes("tema.qmd");
  $("revisarGuardado").onclick=()=>revisarGuardado(t);
  $("editar").hidden=activo(t)||!t.archivos.includes("tema.qmd");
  $("editar").onclick=()=>abrirEditor();
  $("registrarPaginas").hidden=!puedePaginas;
  $("ayudaPaginas").textContent="Comprueba en Word y PDF que no haya recortes, textos solapados, tablas o fórmulas ilegibles ni páginas vacías. Al registrarlo se completa el control de Presentación.";
  $("registrarPaginas").onclick=()=>registrarPaginas(t);
  $("archivar").hidden=!catalogo.archivo||activo(t);
  $("archivar").textContent=t.archivado?"Recuperar este apunte":"Archivar este apunte";
  $("ayudaArchivar").textContent=t.archivado?"Volverá a la lista con todas sus versiones.":"Deja de aparecer en la lista, con todas sus versiones. No se borra nada y puedes recuperarlo.";
  $("archivar").onclick=async()=>{$("archivar").disabled=true;await archivar(t,!t.archivado);$("archivar").disabled=false};
  document.querySelectorAll(".opcionesTrabajo").forEach(grupo=>{
    grupo.hidden=[...grupo.querySelectorAll("button")].every(b=>b.hidden);
  });
  $("aprobar").hidden=t.estado!=="revision"||(version&&!version.ultima);
  $("reintentar").textContent=sinDocumento?"Reintentar con esta configuración":"Crear una versión nueva con otra configuración";
  $("reintentar").hidden=activo(t);
  pintarSiguiente(t,{sinDocumento,recuperable,puedePaginas,puedeContinuar:!$("continuarCorrecciones").hidden});
  $("reintentar").onclick=()=>{origenReintento=t.id;configurar(d);$(nuevo()?"titulo":tema()?"tema":"etapa").focus()};
  async function abrirEditor(termino=""){
    try{
      const original=(await api("tareas/"+t.id+"/editar")).trim();
      const partes=original.split(/(?=^## )/m);
      const referencia=unirSecciones(original.split(/(?=^## )/m));
      const campo=nodo("textarea","");campo.id="editor";campo.setAttribute("aria-label","Texto del tema");campo.value=original;
      const selector=nodo("select","");selector.id="seccionEditor";
      const seccion=nodo("textarea","");seccion.rows=12;seccion.id="textoSeccion";
      const etiqueta=nodo("label","Apartado que quieres corregir");etiqueta.append(selector);
      const textoEtiqueta=nodo("label","Contenido del apartado");textoEtiqueta.append(seccion);
      const avanzado=nodo("details","");avanzado.append(nodo("summary","Ver y editar el texto completo"),campo);
      const notaApartado=nodo("p","","warn");notaApartado.id="notaApartado";notaApartado.setAttribute("role","status");notaApartado.hidden=true;
      const permiso=nodo("label","","seguro"),autorizar=nodo("input","");autorizar.type="checkbox";autorizar.id="permitirGastoEditor";
      permiso.append(autorizar,"Autorizo el coste de esta revisión");
      permiso.hidden=![r,d.visual,...revisoresExtra(d)].some(pago);
      const pagoNecesario=!permiso.hidden;
      const estadoEditor=nodo("p","","note");estadoEditor.id="estadoEditor";estadoEditor.setAttribute("role","status");
      const error=nodo("p","","warn");error.id="errorEditor";error.setAttribute("role","alert");error.tabIndex=-1;error.hidden=true;
      const guardar=nodo("button","Guardar y volver a revisar","primary");
      const cancelar=nodo("button","Cancelar","link");cancelar.type="button";cancelar.onclick=cerrarModal;
      function cuerpoActual(){return unirSecciones(partes)}
      function sinCambios(){return cuerpoActual().trim()===referencia.trim()}
      function opciones(){
        const actual=selector.selectedOptions[0]?.textContent||"";
        const antes=Number(selector.value)||0;
        selector.replaceChildren(...partes.map((v,i)=>new Option(tituloSeccion(v,i),String(i))));
        let idx=partes.findIndex((v,i)=>tituloSeccion(v,i)===actual);
        if(idx<0)idx=Math.min(antes,partes.length-1);
        selector.value=String(idx);
      }
      const guia=nodo("details","");guia.id="guiaSimbolos";
      const cuerpoGuia=nodo("div","");guia.append(nodo("summary","¿Qué significan los símbolos del texto?"),cuerpoGuia);
      function pintarGuia(){cuerpoGuia.replaceChildren(...guiaSimbolos(avanzado.open?campo.value:seccion.value))}
      avanzado.addEventListener("toggle",pintarGuia);
      function elegir(){seccion.value=partes[Number(selector.value)]||"";pintarGuia()}
      selector.onchange=elegir;
      function actualizarBoton(){
        const sin=sinCambios();
        guardar.disabled=sin||(pagoNecesario&&!autorizar.checked);
        pintarGuia();
        estadoEditor.textContent=sin?"No has modificado el texto.":(pagoNecesario&&!autorizar.checked?"Marca la casilla para autorizar el gasto de esta revisión.":"Se guardará como una versión nueva.");
      }
      seccion.oninput=()=>{
        partes[Number(selector.value)||0]=seccion.value;
        campo.value=cuerpoActual();
        opciones();
        actualizarBoton();
      };
      campo.oninput=()=>{
        const i=Number(selector.value)||0;
        partes.splice(0,partes.length,...campo.value.split(/(?=^## )/m));
        opciones();
        seccion.value=partes[Math.min(i,partes.length-1)]||"";
        actualizarBoton();
      };
      autorizar.onchange=actualizarBoton;
      guardar.onclick=async()=>{
        if(sinCambios()){
          notaApartado.hidden=false;notaApartado.textContent="No has modificado el texto. Cambia algo antes de guardar.";
          return;
        }
        guardar.disabled=true;error.hidden=true;
        await crear({id:t.id,cuerpo:cuerpoActual(),sin_coste:!autorizar.checked});
        guardar.disabled=false;actualizarBoton();
      };
      opciones();
      const encontrado=termino?buscarApartado(partes,termino):null;
      if(termino&&!encontrado){
        notaApartado.hidden=false;notaApartado.textContent="No se ha encontrado el apartado «"+termino+"». Se abre el texto completo para que lo localices.";
        avanzado.open=true;
      }else if(encontrado){
        selector.value=String(encontrado.indice);
      }
      elegir();actualizarBoton();
      const titulo=version?"Revisar el contenido · Versión "+version.numero+" de "+version.total:"Revisar el contenido";
      panel(titulo,
        nodo("p","Elige un apartado y cambia las palabras que necesites. Se creará otra versión y se conservará la actual."+(revisoresExtra(d).length?" También se enviará a "+revisoresExtra(d).map(p=>etiquetasIA[p]).join(", ")+".":"")+(["local","ollama"].includes(r)?"":" Se enviará a "+etiquetasIA[r]+" y se consumirá cuota.")+(d.visual&&d.visual!==r&&d.visual!=="local"?" Las páginas se enviarán a "+etiquetasIA[d.visual]+".":"")),
        notaApartado,etiqueta,textoEtiqueta,guia,avanzado,permiso,estadoEditor,error,guardar,cancelar);
      textoSinGuardar=()=>!sinCambios();
      alCerrarModal=()=>sinCambios()?true:window.confirm("Tienes cambios sin guardar en el editor. ¿Quieres descartarlos?");
      if(termino&&!encontrado)campo.focus();else if(termino)seccion.focus();else seccion.focus();
    }catch(e){aviso(e)}
  }
  function registrarPaginas(tarea){
    const resultado=nodo("select","");resultado.id="resultadoPaginas";
    resultado.append(new Option("Selecciona una opción",""),
      new Option("Sí, la presentación está correcta","ok"),
      new Option("No, hay defectos que corregir","defectos"));
    const eleccion=nodo("label","¿Qué has visto en las páginas de Word y PDF?");eleccion.append(resultado);
    const nota=nodo("textarea","");nota.rows=4;nota.maxLength=800;nota.id="notaPaginas";
    const detalle=nodo("label","Observaciones (obligatorias si hay defectos)");detalle.append(nota);
    const check=nodo("input","");check.type="checkbox";check.id="heRevisadoPaginas";
    const declaracion=nodo("label","","seguro");declaracion.append(check,"He abierto Word y PDF y he revisado las páginas: sin recortes, solapamientos, tablas o figuras ilegibles, fórmulas cortadas ni páginas vacías.");
    const guardar=nodo("button","Guardar revisión de páginas","primary");guardar.disabled=true;
    const mensaje=nodo("p","","warn");mensaje.setAttribute("role","alert");mensaje.tabIndex=-1;
    function actualizarBoton(){guardar.disabled=!resultado.value||!check.checked}
    resultado.onchange=check.onchange=actualizarBoton;
    guardar.onclick=async()=>{
      if(!resultado.value||!check.checked)return;
      if(resultado.value==="defectos"&&!nota.value.trim()){mensaje.textContent="Indica qué defectos has encontrado en las páginas.";nota.focus();return}
      guardar.disabled=true;
      try{
        await api("paginas",{id:tarea.id,ok:resultado.value==="ok",nota:nota.value});
        $("modal").close();abrir(tarea.id);
      }catch(e){mensaje.textContent=e.message;mensaje.focus({preventScroll:true});actualizarBoton()}
    };
    panel("Registrar mi revisión de páginas",
      nodo("p","Tu revisión cuenta como control de Presentación (el séptimo). Se guardará con la fecha de hoy. Si indicas defectos, la versión quedará bloqueada para que los corrijas; después podrás aprobar la versión."),
      nodo("p","Este control no lo puntúa una IA: lo registras tú con tu declaración.","note"),
      eleccion,detalle,declaracion,mensaje,guardar);
  }
  $("aprobar").onclick=()=>{
    const enlaces=nodo("div","","descargasAprobar");
    for(const [archivo,texto] of [["tema.pdf","Descargar PDF para abrir"],["tema.docx","Descargar Word para abrir"]])
      if(t.archivos.includes(archivo))enlaces.append(enlace(t,archivo,texto));
    const check=nodo("input","");check.type="checkbox";check.id="heComprobado";
    const noComprobada=t.jueces.find(j=>j.no_comprobada);
    const etiqueta=nodo("label","","seguro");etiqueta.append(check,"He abierto Word y PDF y comprobado las explicaciones, los ejercicios, sus soluciones, las fuentes y las páginas."+
      (noComprobada?" He leído que Originalidad no se ha comprobado (no había fuentes adecuadas para comparar) y que la aprobación no certifica la originalidad.":""));
    const superados=t.jueces.filter(j=>j.ok).length, total=Object.keys(catalogo.jueces).length;
    const revision=t.auditoria?("Revisión docente: "+({bien:"sin cambios",menor:"cambios menores",grave:"error importante"}[t.auditoria.resultado]||t.auditoria.resultado)+(t.auditoria.independiente?"":" (no independiente)")+"."):"Revisión docente: sin registrar (opcional).";
    const avisoOriginalidad=noComprobada?nodo("p","Originalidad: No comprobada · No había fuentes adecuadas para comparar. La aprobación no certifica que el texto sea original frente a otras fuentes.","warn"):null;
    const aceptar=nodo("button","Confirmar aprobación","primary");aceptar.disabled=true;
    check.onchange=()=>{aceptar.disabled=!check.checked};
    const cancelar=nodo("button","Cancelar","link");cancelar.type="button";cancelar.onclick=()=>$("modal").close();
    aceptar.onclick=async()=>{
      aceptar.disabled=true;
      try{await api("aprobar",{id:t.id});$("modal").close();abrir(t.id)}
      catch(e){
        $("modal").close();
        // Puede haberse aprobado o cambiado en otra pestaña: se muestra el estado real.
        const ahora=await api("tareas/"+t.id).catch(()=>null);
        if(ahora?.estado==="aprobado")return abrir(t.id,false);
        aviso(e);
      }
    };
    panel("Aprobación docente",nodo("p","Antes de aprobar, abre Word y PDF y comprueba las explicaciones, los ejercicios y sus soluciones, las fuentes y las observaciones de los revisores. Una nota favorable no garantiza que el contenido esté libre de errores."),nodo("p","Controles superados: "+superados+" de "+total+". "+revision,"note"),avisoOriginalidad,enlaces,etiqueta,aceptar,cancelar);
  };
}

function configurar(d){
  const seleccion=catalogo.grupos.find(g=>g.id===d.grupo);
  $("buscarTema").value="";avisoSinTemas="";
  ocultarError("errorTitulo");ocultarError("errorProgramacion");
  $("etapa").value=seleccion.etapa;materias(seleccion.materia);
  $("programacion").value=d.programacion||"";
  grupos(d.grupo);temas(d.tema);
  document.querySelector('input[value="'+(d.tema?"catalogo":"nuevo")+'"]').checked=true;
  $("titulo").value=d.tema?"":d.titulo;temario();
  $("criteriosUnidad").value=(d.criterios||[]).join(", ");
  $("materiales").value=d.materiales||"";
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
  $("opcionales").open=["contexto","materiales","criteriosUnidad"].some(x=>$(x).value.trim());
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
  $("repetirCerca").checked=!!d.repetir_cerca;
  for(const s of $("limitesProveedor").querySelectorAll("select")){
    s.value=d.simultaneas_por_proveedor?.[s.dataset.proveedor]||"";
  }
  if(d.visual&&Array.from($("visual").options).some(o=>o.value===d.visual)){
    $("visual").value=d.visual;refrescar();
  }
}
function abrir(id,registrar=true){
  elegido=id;origenReintento=null;ultimoDisparador=null;alCerrarModal=null;
  $("tituloTrabajo").textContent="Abriendo el apunte…";
  $("trabajo").querySelector(".grid").hidden=true;
  $("detalle").textContent="";
  mostrar("trabajo",registrar);consultar();
}
function irA(boton,titulo){
  cerrarModal();
  window.focoTrasCerrarGuia=titulo;
  $(boton).click();
}
function abrirAyuda(){
  const pregunta=(titulo,textos,boton)=>{
    const d=nodo("details","");
    d.append(nodo("summary",titulo),...textos.map(x=>nodo("p",x)));
    if(boton)d.append(boton);
    return d;
  };
  const crear=()=>accion("Ir a Crear apunte",()=>irA("crear","#inicio h1"),"link");
  const guardados=()=>accion("Abrir Mis apuntes",()=>irA("historial","#anteriores h1"),"link");
  const cuentasIA=()=>accion("Abrir Mis cuentas",()=>$("accesoIA").click(),"link");
  const preguntas=nodo("div","","preguntas");
  preguntas.append(
    pregunta("¿Por dónde empiezo?",["Elige la asignatura y el curso. «Del catálogo» prepara una copia de un tema ya escrito. «Nuevo con IA» redacta un tema a tu medida.","Antes de empezar, el resumen indica qué se va a hacer y con qué cuenta."],crear()),
    pregunta("¿Necesito una cuenta de IA?",["No para usar los temas ya preparados.","Para crear temas nuevos puedes conectar una cuenta. También puedes copiar el mensaje en Gemini o Claude y traer aquí la respuesta, sin instalar nada ni dar claves."],cuentasIA()),
    pregunta("¿Me puede costar dinero?",["Aula Clara no cobra. Con una cuenta personal se consume la cuota de tu plan.","Solo las claves de API pueden generar cargos. Están bloqueadas hasta que permitas su uso."]),
    pregunta("¿Puedo fiarme de lo que escribe la IA?",["No sin revisarlo. Los siete controles ayudan a encontrar fallos, pero también pueden equivocarse. Comprueba las explicaciones, las soluciones y las páginas antes de llevarlo a clase."]),
    pregunta("¿Qué diferencia hay entre borrador y aprobado?",["Un borrador se puede descargar, pero le falta alguna revisión. Está aprobado cuando ha pasado las revisiones y tú das el visto bueno."]),
    pregunta("¿Cómo corrijo un apunte?",["Ábrelo desde Mis apuntes y pulsa «Revisar y editar texto». Se guarda una versión nueva y se conserva la anterior."],guardados()),
    pregunta("¿Puedo quitar apuntes de la lista?",["Sí. Abre el apunte y pulsa «Archivar este apunte». No se borra: para recuperarlo, elige «Archivados» en el filtro de Mis apuntes."],guardados()),
    pregunta("¿Dónde se guardan mis apuntes y qué se envía?",["Los apuntes se guardan en este equipo.","Si usas IA, el servicio elegido puede recibir el texto, tus indicaciones, el currículo, fragmentos breves de otras fuentes e imágenes de las páginas. No escribas datos personales del alumnado."])
  );
  panel("Ayuda",nodo("p","Pulsa una pregunta para ver la respuesta."),preguntas);
}
// Cada regla: cómo reconocer el símbolo, ejemplo y explicación.
const simbolosTexto=[
  [/^#{2,}\s/m,"## Título","Título de un apartado. Cuantas más almohadillas, menor es el título. Cambia solo las palabras."],
  [/\*\*[^*\n]/,"**palabra**","Negrita."],
  [/(^|[^*])\*[^*\s][^*\n]*\*(?!\*)/m,"*palabra*","Cursiva."],
  [/^\s*[-*]\s/m,"- elemento","Lista con puntos. Usa una línea para cada elemento."],
  [/^\s*\d+\.\s/m,"1. elemento","Lista numerada."],
  [/^\s*\|/m,"| dato | dato |","Fila de una tabla. Las barras separan las columnas: conserva el mismo número en cada fila."],
  [/\$/,"$10^{-3}$","Fórmula. Cambia los números y conserva los signos $, las llaves y las barras."],
  [/^:::/m,"::: … :::","Recuadro. Escribe entre las dos líneas y no las borres."],
  [/!\[/,"![pie](archivo)","Imagen. Puedes cambiar el pie, entre corchetes. No cambies el resto."],
  [/\{#/,"{#nombre}","Marca interna para enlazar ejercicios y soluciones. No la cambies."]
];
function guiaSimbolos(texto){
  const usados=simbolosTexto.filter(([regla])=>regla.test(texto)),lista=nodo("dl","");
  for(const [,ejemplo,explicacion] of usados){
    const fila=nodo("div",""),muestra=nodo("dt","");
    muestra.append(nodo("code",ejemplo));fila.append(muestra,nodo("dd",explicacion));lista.append(fila);
  }
  return usados.length?[nodo("p","Estos son los que aparecen en el texto que estás viendo:"),lista]:[nodo("p","Este texto no contiene símbolos especiales.")];
}
async function archivar(t,archivado){
  try{
    await api("archivar",{id:t.id,archivado});
    if(!archivado){
      if(vista==="trabajo")return abrir(t.id,false);
      $("avisoLista").replaceChildren(nodo("p","«"+t.datos.titulo+"» vuelve a estar en la lista.","indicacion"));
      return consultar();
    }
    $("buscar").value=$("filtroEstado").value="";
    mostrar("anteriores");
    const nota=nodo("p","«"+t.datos.titulo+"» se ha archivado. ","indicacion");
    nota.append(accion("Deshacer",()=>archivar(t,false),"link"));
    $("avisoLista").replaceChildren(nota);
    consultar();
  }catch(e){aviso(e)}
}
function filtrarLista(){
  const sinApuntes=!tareas.length;
  $("filtrosLista").hidden=$("totalLista").hidden=$("medicion").hidden=sinApuntes;
  if(sinApuntes){
    if($("lista").querySelector(".vacio"))return;
    const caja=nodo("div","","vacio");
    caja.append(nodo("h2","Todavía no tienes apuntes"),nodo("p","Aquí aparecerán los que prepares, para descargarlos, corregirlos o retomarlos."),
      accion("Crear mi primer apunte",()=>$("crear").click(),"primary"));
    $("lista").replaceChildren(caja);return;
  }
  const consulta=normalizar($("buscar").value).split(" ").filter(Boolean),estado=$("filtroEstado").value;
  const foco=document.activeElement.dataset.tarea;
  const filas=[];
  const porId=new Map(tareas.map(t=>[t.id,t]));
  const raiz=t=>{const vistos=new Set();while(t.anterior&&porId.has(t.anterior)&&!vistos.has(t.id)){vistos.add(t.id);t=porId.get(t.anterior)}return t.id};
  const familias=new Map();
  for(const t of tareas){const id=raiz(t);if(!familias.has(id))familias.set(id,[]);familias.get(id).push(t)}
  const guardados=tareas.filter(t=>t.archivado).length,verArchivo=estado==="archivados";
  let enArchivo=0;
  $("filtroEstado").querySelector("[value=archivados]").textContent="Archivados ("+guardados+")";
  for(const t of [...familias.values()].flat()){
    const g=catalogo.grupos.find(x=>x.id===t.datos.grupo);
    const curso=g?g.materia+" · "+g.curso:t.datos.grupo;
    const texto=normalizar(t.datos.titulo+" "+curso);
    if(consulta.some(termino=>!texto.includes(termino)))continue;
    if(!verArchivo&&t.archivado){enArchivo++;continue}
    if(verArchivo?!t.archivado:estado==="activos"?!activo(t):estado&&t.estado!==estado)continue;
    const b=nodo("button","","item");
    b.dataset.tarea=t.id;
    const nombre=nodo("span",t.datos.titulo);
    const familia=familias.get(raiz(t));
    const orden=[...familia].sort((a,b)=>a.fecha.localeCompare(b.fecha));
    const posicion=orden.findIndex(v=>v.id===t.id)+1;
    nombre.append(nodo("small",curso+" · "+new Date(t.fecha).toLocaleString("es-ES")+" · "+catalogo.centros[t.datos.centro]+(familia.length>1?" · Versión "+posicion+" de "+familia.length+(posicion===familia.length?" · Más reciente":" · Versión anterior"):"")+(t.jueces.some(j=>j.no_comprobada)?" · Originalidad no comprobada":"")));
    const claseBadge="badge"+(t.estado==="aprobado"?" ok":["bloqueado","corregir","error"].includes(t.estado)?" warn":"");
    b.append(nombre,nodo("span",nombres[t.estado],claseBadge));
    b.onclick=()=>abrir(t.id);filas.push(b);
  }
  const total=verArchivo?guardados:tareas.length-guardados;
  $("totalLista").textContent=filas.length+" de "+total+" versiones"+(verArchivo?" archivadas":"");
  if(!filas.length){
    const todoArchivado=!verArchivo&&!estado&&!consulta.length;
    if(todoArchivado)filas.push(nodo("p","Todos tus apuntes están archivados."));
    else filas.push(accion(estado==="activos"?"No hay trabajos en curso. Ver todos los apuntes":verArchivo&&!guardados?"No hay apuntes archivados. Ver todos los apuntes":"Sin resultados. Quitar filtros",()=>{
      $("buscar").value=$("filtroEstado").value="";filtrarLista();$("buscar").focus();
    },"link"));
  }
  // Una búsqueda no debe dar por perdido un apunte que está archivado.
  if(enArchivo&&!estado&&(consulta.length||total===0))filas.push(accion(
    consulta.length?"Ver también en Archivados ("+enArchivo+")":"Ver los archivados",()=>{
      $("filtroEstado").value="archivados";filtrarLista();$("filtroEstado").focus();
    },"link"));
  $("lista").replaceChildren(...filas);
  if(foco)filas.find(b=>b.dataset.tarea===foco)?.focus({preventScroll:true});
}
let activos=[], revisionActividad=0;
function indicarActividad(ids){
  revisionActividad++;
  activos=ids;
  const texto="En curso · "+ids.length;
  if($("actividad").textContent!==texto)$("actividad").textContent=texto;
  // El nombre accesible empieza por el texto visible para que funcione el control por voz.
  const etiqueta=texto+(ids.length===0?". Sin trabajos en curso":ids.length===1?". Ver el trabajo en curso":". Ver los trabajos en curso");
  $("enCurso").setAttribute("aria-label",etiqueta);
  $("enCurso").classList.toggle("conActividad",ids.length>0);
  $("enCurso").disabled=ids.length===0;
}
async function comprobarActividad(){
  const revision=++revisionActividad;
  try{
    const ids=catalogo.actividad?await api("actividad"):(await api("tareas")).filter(activo).map(t=>t.id);
    if(revision===revisionActividad)indicarActividad(ids);
  }catch{
    if(revision!==revisionActividad)return;
    $("actividad").textContent="En curso · ?";
    $("enCurso").setAttribute("aria-label","En curso · ?. Comprobar trabajos en curso");
    $("enCurso").disabled=false;
  }
}
function verActivos(){
  if(activos.length===1)return abrir(activos[0]);
  $("buscar").value="";
  $("filtroEstado").value=activos.length?"activos":"";
  mostrar("anteriores");consultar();
}

async function consultar(){
  const turno=++solicitud;
  clearTimeout(reloj);reloj=null;
  try{
    // Los servidores anteriores al detalle por ID siguen sirviendo la interfaz nueva.
    const detalle=vista==="trabajo"&&catalogo.actividad;
    const datos=await api(detalle?"tareas/"+elegido:"tareas");
    if(turno!==solicitud)return;
    if(!detalle)indicarActividad(datos.filter(activo).map(t=>t.id));
    $("error").hidden=true;
    if(vista==="trabajo"){
      const t=detalle?datos:datos.find(t=>t.id===elegido);
      if(detalle&&t&&activo(t))indicarActividad([t.id]);
      else if(detalle&&activos.includes(elegido))comprobarActividad();
      if(!t)throw Error("No se encuentra esta versión. Vuelve a Mis apuntes.");
      mostrarTarea(t);
      $("trabajo").querySelector(".grid").hidden=false;
      if(activo(t))reloj=setTimeout(consultar,1500);
    }else if(vista==="anteriores"){
      tareas=datos;filtrarLista();
      const calidad=await api("calidad");
      if(turno!==solicitud)return;
      if(!$("medicion").querySelector("details[open]"))mostrarCalidad(calidad);
      if(tareas.some(activo))reloj=setTimeout(consultar,2500);
    }
  }catch(e){
    if(turno!==solicitud)return;
    const sinConexion=e.message.startsWith("Se perdió la conexión");
    // Al reintentar no se repite el aviso ni se mueve la página.
    if($("error").hidden||!$("error").textContent.startsWith(e.message)){
      aviso(e);
      $("error").append(accion("Volver a consultar",consultar,"link"));
    }
    if(sinConexion)reloj=setTimeout(consultar,5000);
  }
}
async function iniciar(){
  [catalogo]=await Promise.all([api("catalogo"),datosGuia()]);
  cargarSitios();proveedores();
  $("irResumen").onclick=()=>{
    $("nombre").focus({preventScroll:true});
    document.querySelector(".resumen").scrollIntoView({block:"start"});
  };
  $("irDatos").onclick=()=>$(nuevo()?"titulo":tema()?"tema":"etapa").focus();
  $("accesoIA").disabled=false;$("accesoIA").onclick=misCuentas;
  $("buscar").oninput=$("filtroEstado").onchange=filtrarLista;
  $("filtroEstado").add(new Option("En curso y en espera","activos"));
  $("filtroEstado").add(new Option("Archivados","archivados"));
  $("enCurso").onclick=verActivos;
  comprobarActividad();
  setInterval(()=>{
    if(!document.hidden&&!reloj)comprobarActividad();
  },5000);
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)comprobarActividad()});
  for(const [id,nombre] of Object.entries(nombres))$("filtroEstado").add(new Option(nombre,id));
  $("cuentas").onclick=misCuentas;
  const retorno=Boolean(location.hash);
  $("cerrar").addEventListener("click",e=>{
    if(alCerrarModal&&!alCerrarModal()){e.preventDefault();e.stopImmediatePropagation()}
  },true);
  $("modal").addEventListener("close",()=>{
    if(!$("modal").open)$("contenido").replaceChildren();
    alCerrarModal=null;textoSinGuardar=null;restaurarFoco();
  });
  $("formulario").addEventListener("input",e=>{if(camposEscritos.includes(e.target.id))formularioEscrito=true});
  window.addEventListener("beforeunload",e=>{
    if(textoSinGuardar?.()||(formularioEscrito&&nuevo()&&camposEscritos.some(id=>$(id).value.trim())))e.preventDefault();
  });
  $("modal").addEventListener("cancel",e=>{
    try{localStorage.setItem("aula.bienvenida","vista")}catch{}
    if(alCerrarModal&&!alCerrarModal())e.preventDefault();
  });
  $("modal").addEventListener("keydown",e=>{
    if(e.key!=="Tab")return;
    const foco=Array.from($("modal").querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),summary,[tabindex]:not([tabindex="-1"])'))
      .filter(n=>!n.hidden&&n.getClientRects().length);
    if(!foco.length)return;
    const primero=foco[0],ultimo=foco[foco.length-1];
    if(e.shiftKey&&(document.activeElement===primero||document.activeElement===$("cabecera"))){e.preventDefault();ultimo.focus()}
    else if(!e.shiftKey&&document.activeElement===ultimo){e.preventDefault();primero.focus()}
  });
  if(["#bienvenida","#fallo","#conectada"].includes(location.hash)){
    const fallo=location.hash==="#fallo";
    panel(fallo?"No se pudo conectar":"ChatGPT conectado",nodo("p",fallo?
      "Comprueba los permisos del plan e inténtalo otra vez desde Mis cuentas.":
      "Puedes cerrar esta pestaña. Las solicitudes que dirijas a ChatGPT usarán tu plan."),
      externo("Gestionar uso","https://chatgpt.com/settings/usage"));
    history.replaceState(null,"","/");
  }
  materias("Biología y Geología");
  $("etapa").onchange=()=>{materias();grupos();temas();cambiarGrupo()};
  grupos();temas("06-celula");opciones("centro",Object.entries(catalogo.centros));
  $("materia").onchange=()=>{grupos();temas();cambiarGrupo()};
  $("grupo").onchange=()=>{temas();cambiarGrupo()};
  $("cambiarModo").onclick=()=>{manual=!manual;proveedores(true);avisoSinTemas="";refrescar()};
  $("usarManual").onclick=()=>{
    if(typeof preferirManual==="function"){preferirManual();return}
    document.querySelector('input[value="nuevo"]').checked=true;
    manual=true;proveedores(true);avisoSinTemas="";
    $("proveedor").value="gemini-web";refrescar();cerrarGuia();$("titulo").focus();
  };
  $("crearDesdeTema").onclick=()=>{
    const unidad=tema();
    document.querySelector('input[value="nuevo"]').checked=true;
    manual=false;proveedores(true);avisoSinTemas="";$("buscarTema").value="";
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
  $("buscarTema").oninput=()=>temario();
  $("buscarTema").onkeydown=e=>{
    if(e.key!=="Enter")return;
    const opciones=Array.from($("temario").options).filter(o=>o.value);
    if(opciones.length===1){e.preventDefault();$("temario").value=opciones[0].value;$("temario").dispatchEvent(new Event("change"))}
    else if(opciones.length){e.preventDefault();$("temario").focus()}
  };
  $("temario").onchange=()=>{
    $("titulo").value=$("temario").value;
    ocultarError("errorTitulo");$("titulo").removeAttribute("aria-invalid");
    if(!$("titulo").value)$("titulo").focus();
    refrescar();
  };
  $("programacion").addEventListener("blur",revisarProgramacion);
  $("formulario").oninput=e=>{
    $("error").hidden=true;
    const id=e.target.id;
    if(id==="titulo"){ocultarError("errorTitulo");e.target.removeAttribute("aria-invalid");if($("titulo").value!==$("temario").value)$("temario").value=""}
    if(id==="programacion"){ocultarError("errorProgramacion");e.target.removeAttribute("aria-invalid");temario()}
    if(e.target.name==="modo"){manual=false;proveedores(true);avisoSinTemas="";aplicarGrupo()}
    if(id==="seguro")proveedores();
    if(id==="soloRecomendadas"){manual=false;proveedores(true);avisoSinTemas=""}
    if(id==="proveedor"&&!manual){
      $("revisor").value=$("proveedor").value||"local";
      if(suscripciones.includes($("proveedor").value))recordar($("proveedor").value);
    }
    if(!["etapa","materia","grupo"].includes(id))refrescar();
  };
  $("formulario").onsubmit=e=>{e.preventDefault();
    if(enviando)return;
    if(!nuevo()&&!tema()){
      document.querySelector('input[value="nuevo"]').checked=true;
      manual=false;proveedores(true);avisoSinTemas="No hay apuntes preparados para este curso. Puedes crear uno nuevo con IA.";
      refrescar();$("titulo").focus();return;
    }
    // Sin cuenta, el botón dice «Abrir Mis cuentas»: debe abrirlas aunque falte el título.
    if(nuevo()&&!$("proveedor").value){
      const boton=$("apisGuardadas").querySelector("button");
      if(boton){boton.focus();return}
      return misCuentas();
    }
    if(!validarFormulario())return;
    const d=encargo();
    if(asistido(d.proveedor)){
      enviando=true;refrescar();
      asistir(d).finally(()=>{enviando=false;refrescar()});
    }else crear(d);
  };
  $("crear").onclick=()=>{origenReintento=null;avisoSinTemas="";mostrar("inicio");refrescar()};
  $("historial").disabled=false;
  $("historial").onclick=()=>{origenReintento=null;mostrar("anteriores");consultar()};
  $("volver").onclick=()=>{origenReintento=null;mostrar("anteriores");consultar()};
  $("cerrar").onclick=cerrarGuia;
  $("ayuda").onclick=abrirAyuda;
  etapas(0);refrescar();$("cargando").hidden=true;$("inicio").hidden=false;
  function restaurar(estado){
    if($("modal").open)$("modal").close();
    if(estado?.vista==="trabajo"&&/^[a-f0-9]{32}$/.test(estado.elegido))abrir(estado.elegido,false);
    else if(estado?.vista==="anteriores"){mostrar("anteriores",false);consultar()}
    else mostrar("inicio",false);
  }
  window.addEventListener("popstate",e=>restaurar(e.state));
  if(!retorno&&history.state?.vista)restaurar(history.state);
  else if(!retorno){
    try{if(!localStorage.getItem("aula.bienvenida"))inicioGuia(true)}
    catch{inicioGuia(true)}
  }
}

iniciar().catch(e=>{
  $("cargando").hidden=true;aviso(e);
  $("error").append(accion("Volver a cargar",()=>location.reload(),"link"));
});
