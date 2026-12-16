"use strict";
const $=id=>document.getElementById(id);
const nombres={cola:"En espera",trabajando:"En proceso",error:"Interrumpido",bloqueado:"Corregir",
  revision:"Por aprobar",borrador:"Borrador",aprobado:"Aprobado"};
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
function grupos(id){
  opciones("grupo",catalogo.grupos.filter(g=>g.materia===$("materia").value).map(g=>[g.id,g.curso]),id);
}
function temas(id){
  opciones("tema",grupo().temas.map(t=>[t.id,t.titulo]),id);
}
function refrescar(){
  const ia=nuevo();
  $("deIA").hidden=!ia;$("deLista").hidden=ia;
  $("titulo").required=ia;$("sesiones").disabled=!ia;
  const opts=$("proveedor").options;
  opts[0].disabled=ia;
  for(const opt of Array.from(opts).slice(1))opt.disabled=!catalogo.proveedores.includes(opt.value);
  if(ia && $("proveedor").value==="local")$("proveedor").value=catalogo.proveedores[0]||"local";
  const local=$("proveedor").value==="local";
  const falta=ia && !catalogo.proveedores.length;
  $("nombre").textContent=ia?$("titulo").value.trim()||"Tu nuevo tema":tema().titulo;
  const n=ia?Number($("sesiones").value):tema().sesiones;
  $("ficha").textContent=[grupo().materia,grupo().curso,n+(n===1?" sesión":" sesiones")].join(" · ");
  $("nombreCentro").textContent=catalogo.centros[$("centro").value];
  $("explica").textContent=falta?"Para redactar temas nuevos necesitas Codex o Claude Code instalado y con sesión iniciada. Puedes preparar uno del catálogo.":
    local?"Comprueba la estructura y "+(catalogo.fuentes?"busca coincidencias literales en "+catalogo.fuentes+" fuentes locales.":"avisa de que faltan fuentes locales.")+" Genera un borrador sin enviar datos.":
    "Siete revisiones con tu cuenta. Se enviarán el material, las indicaciones, extractos de fuentes y páginas al proveedor. Evita datos personales. Varias consultas pueden consumir saldo."+
    (ia?" Hasta tres rondas de corrección.":"")+(catalogo.fuentes?"":" Sin fuentes locales quedará como borrador.");
  $("pie").textContent=local?"Podrás revisar y descargar el borrador.":
    "Se enviarán el texto, extractos y páginas a "+($("proveedor").value==="codex"?"Codex":"Claude Code")+". Se usará tu cuota.";
  $("empezar").disabled=falta;
  $("empezar").querySelector("span").textContent=ia?"Redactar y revisar":local?"Preparar apunte":"Revisar apunte";
}
function encargo(){
  return {grupo:grupo().id,tema:nuevo()?"":tema().id,titulo:$("titulo").value,
    centro:$("centro").value,proveedor:$("proveedor").value,
    sesiones:nuevo()?Number($("sesiones").value):tema().sesiones,
    contexto:nuevo()?$("apoyo").value+". "+$("contexto").value:""};
}
async function crear(datos){
  $("empezar").disabled=true;
  try{
    const t=await api("crear",datos);
    if($("modal").open)$("modal").close();
    abrir(t.id);
  }catch(e){if($("modal").open)$("contenido").append(nodo("p",e.message,"warn"));else aviso(e)}
  finally{refrescar()}
}
function enlace(t,archivo,texto){
  const a=nodo("a",texto);
  a.href="/tareas/"+t.id+"/"+archivo;
  a.download="";return a;
}
function mostrarTarea(t){
  const d=t.datos;
  $("tituloTrabajo").textContent=d.titulo;
  const g=catalogo.grupos.find(x=>x.id===d.grupo);
  $("detalle").textContent=[g.materia,g.curso,catalogo.centros[d.centro],d.proveedor==="local"?"Revisión local":d.proveedor].join(" · ");
  etapas(t.estado==="aprobado"?3:activo(t)&&!t.jueces.length?1:2);
  $("estado").textContent=t.paso;
  $("spinner").hidden=!activo(t);
  $("avisos").replaceChildren();
  if(t.vuelta)$("avisos").append(nodo("p","Corrección "+t.vuelta+" de 3"));
  for(const msg of [...t.avisos,...(t.errores||[]).filter(s=>!s.startsWith("{"))])$("avisos").append(nodo("p",msg));
  $("resultados").replaceChildren();
  if(t.comprobado){
    const estado=nodo("p","✓ Estructura y códigos curriculares comprobados.","control");
    $("resultados").append(estado);
  }
  for(const [nombre,min] of Object.entries(catalogo.jueces)){
    const j=t.jueces.find(j=>j.nombre===nombre);
    const fila=nodo("details","");
    const sum=nodo("summary",nombre);
    const estado=j?j.puntos+"/100 · "+(j.ok?"Superado":"Corregir"):activo(t)&&d.proveedor!=="local"?"Pendiente":"Sin verificar";
    sum.append(nodo("span",estado,"badge "+(j?j.ok?"ok":"warn":"")));
    fila.append(sum,nodo("p","Mínimo "+min+"/100. "+(j?j.evidencia:d.proveedor==="local"?"Selecciona una revisión completa para evaluar esta dimensión.":"Sin dictamen disponible.")));
    if(j){
      for(const p of j.problemas)fila.append(nodo("p",p.apartado+" · "+p.gravedad+" · "+p.evidencia+" "+p.correccion));
      if(!j.ok)fila.open=true;
    }
    $("resultados").append(fila);
  }
  $("fuentes").textContent=t.fuentes? "Comparación literal con "+t.fuentes+" fuentes. "+(t.muestras?.length?"Muestras para el juez de originalidad: "+t.muestras.join(", "):""):"Sin comparación disponible.";
  $("avisoDoc").textContent=activo(t)?"Aquí aparecerán los documentos al terminar. Puedes consultar el progreso en Mis apuntes.":
    t.estado==="aprobado"?"Versión aprobada por el docente.":t.estado==="revision"?"Abre los borradores y comprueba el informe antes de aprobar.":
    t.estado==="borrador"?"Puedes descargar el borrador. La aprobación requiere completar las siete revisiones.":"Corrige el contenido o revisa la configuración para continuar.";
  $("enlaces").replaceChildren();
  const etiquetas={"tema.docx":"Descargar Word","tema.pdf":"Descargar PDF","tema.qmd":"Descargar fuente QMD"};
  if(!activo(t)){
    for(const f of ["tema.docx","tema.pdf","tema.qmd"])if(t.archivos.includes(f))$("enlaces").append(enlace(t,f,etiquetas[f]));
    $("enlaces").append(enlace(t,"informe.json","Descargar informe"));
  }
  $("editar").hidden=activo(t)||!t.archivos.includes("tema.qmd");
  $("aprobar").hidden=t.estado!=="revision";
  $("reintentar").hidden=activo(t);
  $("reintentar").onclick=()=>configurar(d);
  $("editar").onclick=async()=>{
    try{
      const campo=nodo("textarea","");campo.id="editor";campo.setAttribute("aria-label","Texto del tema");
      campo.value=(await api("tareas/"+t.id+"/editar")).trim();
      const guardar=nodo("button","Guardar y volver a revisar","primary");
      guardar.onclick=()=>crear({id:t.id,cuerpo:campo.value});
      panel("Revisar el contenido",nodo("p","Se creará otra versión con la misma revisión. Conserva los títulos, las imágenes y el formato de los ejercicios."+(d.proveedor==="local"?"":" Se enviará a "+d.proveedor+" y se consumirá cuota.")),campo,guardar);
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
  $("materia").value=catalogo.grupos.find(g=>g.id===d.grupo).materia;
  grupos(d.grupo);temas(d.tema);
  document.querySelector('input[value="'+(d.tema?"catalogo":"nuevo")+'"]').checked=true;
  $("titulo").value=d.tema?"":d.titulo;
  $("centro").value=d.centro;$("sesiones").value=d.sesiones;
  $("proveedor").value=d.proveedor;
  const [enfoque,...resto]=d.contexto.split(". ");
  $("apoyo").value=enfoque||"Equilibrado";$("contexto").value=resto.join(". ");
  mostrar("inicio");refrescar();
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
  opciones("materia",[...new Set(catalogo.grupos.map(g=>g.materia))].map(m=>[m,m]));
  grupos();temas("06-celula");opciones("centro",Object.entries(catalogo.centros));
  $("materia").onchange=()=>{grupos();temas();refrescar()};
  $("grupo").onchange=()=>{temas();refrescar()};
  $("formulario").oninput=e=>{if(e.target.name==="modo" && !nuevo())$("proveedor").value="local";if(!["materia","grupo"].includes(e.target.id))refrescar()};
  $("formulario").onsubmit=e=>{e.preventDefault();crear(encargo())};
  $("crear").onclick=()=>mostrar("inicio");
  $("historial").onclick=$("volver").onclick=()=>{mostrar("anteriores");consultar()};
  $("cerrar").onclick=()=>$("modal").close();
  $("ayuda").onclick=()=>panel("Cómo preparar un apunte",
    nodo("p","Elige un tema del catálogo para trabajar sobre una copia. Para redactar uno nuevo indica el título, las sesiones y el apoyo que necesita tu grupo."),
    nodo("p","Con la revisión local puedes descargar borradores sin conexión. Para la revisión completa inicia sesión en Codex o Claude Code en este equipo."),
    nodo("p","En Mis apuntes puedes retomar una revisión, consultar sus evidencias y corregir el texto. Las revisiones automáticas pueden equivocarse. Comprueba las soluciones y la presentación antes de compartir."));
  etapas(0);refrescar();
}
iniciar().catch(aviso);
