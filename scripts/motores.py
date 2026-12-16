"""Registro de destinos fijos y configuración de API por usuario de Linux."""
import calidad
import json
import os
from pathlib import Path
import re
import tempfile
import threading

RUTA = Path.home()/".config/aula-clara/motores.json"
LOCK = threading.Lock()
# Nombre, URL de servicio y página oficial para gestionar las claves.
SERVICIOS = {
    "openai": ("OpenAI · GPT y Codex", "https://api.openai.com/v1", "https://platform.openai.com/api-keys"),
    "anthropic": ("Anthropic · Claude", "https://api.anthropic.com/v1", "https://platform.claude.com/settings/keys"),
    "gemini": ("Google · Gemini", "https://generativelanguage.googleapis.com/v1beta", "https://aistudio.google.com/apikey"),
    "xai": ("xAI · Grok", "https://api.x.ai/v1", "https://console.x.ai/"),
    "deepseek": ("DeepSeek", "https://api.deepseek.com", "https://platform.deepseek.com/api_keys"),
    "mistral": ("Mistral", "https://api.mistral.ai/v1", "https://console.mistral.ai/"),
    "groq": ("Groq", "https://api.groq.com/openai/v1", "https://console.groq.com/keys"),
    "openrouter": ("OpenRouter", "https://openrouter.ai/api/v1", "https://openrouter.ai/settings/keys"),
    "moonshot": ("Moonshot · Kimi", "https://api.moonshot.ai/v1", "https://platform.moonshot.ai/console/api-keys"),
    "zai": ("Z.ai · GLM", "https://api.z.ai/api/paas/v4", "https://z.ai/manage-apikey/apikey-list"),
    "fireworks": ("Fireworks AI", "https://api.fireworks.ai/inference/v1", "https://fireworks.ai/account/api-keys"),
    "together": ("Together AI", "https://api.together.ai/v1", "https://api.together.ai/settings/api-keys"),
}
TEXTO = ("deepseek", "agy", "grok")


def servicio(p):
    if not isinstance(p, str) or p not in SERVICIOS:
        raise ValueError("Elige un servicio de la lista.")
    return SERVICIOS[p]


def leer():
    try:
        return json.loads(RUTA.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def cambiar(p, valor):
    servicio(p)
    with LOCK:
        datos = leer()
        if valor is None:
            datos.pop(p, None)
        else:
            datos[p] = valor
        RUTA.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=RUTA.parent, mode="w", delete=False) as f:
            json.dump(datos, f)
        os.replace(f.name, RUTA)


def borrar(p):
    cambiar(p, None)


def credenciales(p):
    servicio(p)
    datos = leer().get(p)
    if datos:
        return datos["clave"], datos["modelo"]
    return os.getenv(p.upper()+"_API_KEY", ""), os.getenv("AULA_"+p.upper()+"_MODEL", "")


def valido(m):
    return isinstance(m, str) and re.fullmatch(r"[a-zA-Z0-9._:/-]{1,200}", m) and ".." not in m


def cabecera(p, clave):
    if p == "gemini":
        return {"x-goog-api-key": clave}
    if p == "anthropic":
        return {"x-api-key": clave, "anthropic-version": "2023-06-01"}
    return {"Authorization": "Bearer "+clave}


def modelos(p, clave):
    import cuentas
    _, base, _ = servicio(p)
    if not isinstance(clave, str) or not re.fullmatch(r"[!-~]{1,4096}", clave):
        raise ValueError("Pega la clave de acceso completa, sin espacios.")
    cab = cabecera(p, clave)
    if p == "openrouter":
        cuentas.pedir(base+"/key", headers=cab, espera=20)
    res = cuentas.pedir(base+"/models", headers=cab, espera=20)
    if not isinstance(res, dict):
        raise ValueError("El proveedor no ha devuelto su lista de modelos.")
    lista = []
    for item in res.get("models" if p == "gemini" else "data", []):
        if not isinstance(item, dict):
            continue
        if p == "gemini" and "generateContent" not in item.get("supportedGenerationMethods", []):
            continue
        m = item.get("name" if p == "gemini" else "id", "")
        if not valido(m):
            continue
        m = m.removeprefix("models/")
        if p == "openai" and not m.startswith(("gpt-", "o1", "o3", "o4", "codex")):
            continue
        if re.search(r"embed|moderation|transcribe|realtime|audio|tts|whisper|image-gen|gpt-image|rerank|speech|^imagen-|^veo-",m,re.I):
            continue
        lista.append(m)
    if not lista:
        raise ValueError("No encontramos modelos de texto. Comprueba los permisos de la clave.")
    return sorted(set(lista))


def configurar(p, clave, modelo):
    if modelo not in modelos(p, clave):
        raise ValueError("Este modelo no está disponible para tu cuenta.")
    cambiar(p, dict(clave=clave, modelo=modelo))


def consultar(p, clave, modelo, prompt, fotos):
    import cuentas
    base = servicio(p)[1]
    cab = cabecera(p, clave)
    if p in ("openai", "xai"):
        contenido = [dict(type="input_text", text=prompt)]
        contenido.extend(dict(type="input_image", image_url="data:image/jpeg;base64,"+f) for f in fotos)
        res = cuentas.pedir(base+"/responses", dict(model=modelo, store=False,
                            input=[dict(role="user",content=contenido)]), cab)
        calidad.registrar(res)
        if res.get("status") == "completed":
            texto = "".join(c["text"] for item in res["output"] if item.get("type") == "message"
                            for c in item.get("content",[]) if c.get("type") == "output_text")
            if texto.strip():
                return texto
    else:
        contenido = prompt
        if fotos:
            contenido = [dict(type="text",text=prompt)]
            contenido.extend(dict(type="image_url",image_url=dict(url="data:image/jpeg;base64,"+f)) for f in fotos)
        res = cuentas.pedir(base+"/chat/completions", dict(model=modelo,
                            messages=[dict(role="user",content=contenido)]), cab)
        calidad.registrar(res)
        for opcion in res.get("choices", []):
            texto = opcion.get("message",{}).get("content")
            if opcion.get("finish_reason") == "stop" and isinstance(texto,str) and texto.strip():
                return texto
    raise RuntimeError("Respuesta incompleta. Revisa el modelo y su límite de texto.")
