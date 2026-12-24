"""Conexiones del servicio local. Las claves se mantienen fuera del formulario de apuntes."""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request
import uuid

import calidad
import clientes
import motores

AUTH = "https://auth.openai.com"
OAUTH = AUTH + "/api/accounts/oauth/"
API = "https://api.openai.com/v1"
LOCAL = "http://127.0.0.1:11434/api/"
ARCHIVO = Path.home() / ".config/aula-clara/cuenta.json"
PAGO = tuple(motores.SERVICIOS)
MANUAL = ("gemini-web", "claude-web")
CLIENTES = tuple(clientes.PROGRAMAS)
AUTO = ("chatgpt", "ollama") + CLIENTES + PAGO
CERROJO = threading.RLock()
pendiente = {}


class SinRedireccion(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def stream(res):
    partes = []
    for linea in res:
        if not linea.startswith(b"data:"):
            continue
        evento = json.loads(linea[5:])
        tipo = evento.get("type")
        if tipo == "response.output_text.delta":
            partes.append(evento["delta"])
        if tipo == "response.completed" and partes:
            calidad.registrar(evento.get("response"))
            return "".join(partes)
        if tipo in ("error", "response.failed", "response.incomplete"):
            break
    raise ValueError("ChatGPT no completó la respuesta. Comprueba los límites de tu plan.")


def pedir(url, datos=None, headers=None, *, formulario=False, espera=180, lector=json.load):
    cab = dict(headers or {})
    cuerpo = None
    if datos is not None:
        cab["Content-Type"] = "application/x-www-form-urlencoded" if formulario else "application/json"
        cuerpo = (urlencode(datos) if formulario else json.dumps(datos)).encode()
    cliente = build_opener(ProxyHandler({}), SinRedireccion())
    try:
        with cliente.open(Request(url, cuerpo, cab), timeout=espera) as res:
            return lector(res)
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise ValueError("La clave no es válida o ha caducado. Vuelve a copiarla desde la web del proveedor.") from None
        raise ValueError(f"El servicio rechazó la petición ({exc.code}). Revisa la cuenta, el modelo y la cuota.") from None
    except (OSError, json.JSONDecodeError):
        raise ValueError("No se pudo leer la respuesta. Comprueba la conexión y el servicio seleccionado.") from None


def leer():
    try:
        return json.loads(ARCHIVO.read_text())
    except FileNotFoundError:
        return {}


def guardar(datos):
    ARCHIVO.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=ARCHIVO.parent, mode="w", delete=False) as f:
        json.dump(datos, f)
    os.replace(f.name, ARCHIVO)


def iniciar(puerto):
    import jwt
    if not jwt.algorithms.has_crypto:
        raise ValueError("Instala PyJWT con criptografía.")
    with CERROJO:
        cuenta = leer()
        if "host" not in cuenta:
            cuenta["host"] = uuid.uuid4().urn
            guardar(cuenta)
        pendiente.clear()
        pendiente.update(state=secrets.token_urlsafe(32), nonce=secrets.token_urlsafe(32),
                         verifier=secrets.token_urlsafe(64), fin=time.monotonic()+600,
                         uri=f"http://127.0.0.1:{puerto}/auth/callback")
        reto = hashlib.sha256(pendiente["verifier"].encode()).digest()
        params = dict(client_id=cuenta.get("client_id", "dynamic_agent_client"),
                      ext_agent_host_id=cuenta["host"], response_type="code",
                      redirect_uri=pendiente["uri"], resource=API,
                      scope="openid profile email offline_access resource.invoke chatgpt.tokens.use.direct",
                      state=pendiente["state"], nonce=pendiente["nonce"], code_challenge_method="S256",
                      code_challenge=base64.urlsafe_b64encode(reto).decode().rstrip("="))
        if "client_id" not in cuenta:
            params["agent_name_hint"] = "Aula Clara"
        return AUTH + "/api/accounts/authorize?" + urlencode(params)


def actualizar(cuenta, tokens):
    scopes = tokens["scope"].split() if "scope" in tokens else cuenta.get("scopes", [])
    if not {"chatgpt.tokens.use.direct", "resource.invoke"}.issubset(scopes):
        raise ValueError("Falta permiso para usar el plan de ChatGPT.")
    if not tokens.get("access_token") or not (tokens.get("refresh_token") or cuenta.get("refresh_token")):
        raise ValueError("Sesión incompleta.")
    cuenta.update(access_token=tokens["access_token"], scopes=scopes,
                  refresh_token=tokens.get("refresh_token") or cuenta.get("refresh_token"),
                  expires=time.time()+int(tokens["expires_in"]))
    guardar(cuenta)


def completar(query):
    import jwt
    with CERROJO:
        if not pendiente or not secrets.compare_digest(pendiente["state"], query.get("state", "")):
            raise ValueError("Solicitud desconocida.")
        intento = pendiente.copy()
        pendiente.clear()
        if "error" in query or intento["fin"] < time.monotonic():
            raise ValueError("Inicio cancelado o caducado.")
        cuenta = leer()
        cliente = cuenta.get("client_id") or query.get("client_id")
        if not cliente or cliente == "dynamic_agent_client" or query.get("client_id", cliente) != cliente:
            raise ValueError("Registro incompleto.")
        tokens = pedir(OAUTH+"token", dict(grant_type="authorization_code", client_id=cliente,
                       code=query["code"], code_verifier=intento["verifier"],
                       redirect_uri=intento["uri"], resource=API), formulario=True)
        token = tokens["id_token"]
        claves = pedir(AUTH+"/.well-known/jwks.json")
        kid = jwt.get_unverified_header(token)["kid"]
        clave = next(k for k in claves["keys"] if k["kid"] == kid and k["kty"] == "RSA")
        identidad = jwt.decode(token, jwt.algorithms.RSAAlgorithm.from_jwk(clave),
                              algorithms=["RS256"], audience=cliente, issuer=AUTH,
                              options={"require": ["exp", "sub", "nonce"]})
        if identidad["nonce"] != intento["nonce"] or cuenta.get("sub", identidad["sub"]) != identidad["sub"]:
            raise ValueError("Identidad incorrecta.")
        primera = "sub" not in cuenta
        nueva = dict(host=cuenta["host"], sub=identidad["sub"], client_id=cliente, id_token=token)
        actualizar(nueva, tokens)
        return primera


def desconectar():
    with CERROJO:
        pendiente.clear()
        cuenta = leer()
        if "refresh_token" in cuenta:
            try:
                pedir(OAUTH+"revoke", dict(token=cuenta["refresh_token"], token_type_hint="refresh_token",
                      client_id=cuenta["client_id"]), formulario=True, lector=lambda r: r.read())
            finally:
                guardar(dict(host=cuenta["host"]))


def chatgpt(prompt, fotos, solo_recomendadas=False):
    with CERROJO:
        cuenta = leer()
        if not cuenta.get("access_token"):
            raise ValueError("Conecta ChatGPT en Mis cuentas.")
        if cuenta["expires"] < time.time()+90:
            tokens = pedir(OAUTH+"token", dict(grant_type="refresh_token", client_id=cuenta["client_id"],
                           refresh_token=cuenta["refresh_token"], resource=API), formulario=True)
            actualizar(cuenta, tokens)
        cab = {"Authorization": "Bearer "+cuenta["access_token"]}
        if not cuenta.get("modelo"):
            lista = pedir(API+"/models", headers=cab)["models"]
            modelo = next((m for m in lista if m.get("visibility") == "list"), None)
            if not modelo:
                raise ValueError("Tu plan no ofrece modelos disponibles.")
            cuenta["modelo"] = modelo["slug"]
            guardar(cuenta)
    calidad.registrar({"model":cuenta["modelo"]})
    if solo_recomendadas:
        sin_busqueda(cuenta["modelo"])
    partes = [dict(type="input_text", text=prompt)]
    partes.extend(dict(type="input_image", image_url="data:image/jpeg;base64,"+f) for f in fotos)
    return pedir(API+"/responses", dict(model=cuenta["modelo"], store=False, stream=True,
                 input=[dict(role="user", content=partes)]), cab, lector=stream)


def modelo(p):
    valor = os.getenv("AULA_"+p.upper()+"_MODEL", "")
    return valor if re.fullmatch(r"[a-zA-Z0-9._:/-]+", valor) and ".." not in valor else ""


def sesion(cliente):
    """Pregunta al cliente oficial por su sesión sin leer sus archivos de acceso."""
    if cliente in ("agy","grok"):
        return clientes.sesion(cliente)
    if cliente not in CLIENTES or not shutil.which(cliente):
        return False
    variables = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
                 "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY",
                 "CLAUDE_CODE_OAUTH_TOKEN") if cliente == "claude" else (
                 "CODEX_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL", "CODEX_ACCESS_TOKEN")
    if any(os.getenv(k) for k in variables):
        return False
    comando = ["claude", "auth", "status", "--json"] if cliente == "claude" else ["codex", "login", "status"]
    try:
        with tempfile.TemporaryDirectory() as carpeta:
            r = subprocess.run(comando, cwd=carpeta, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=6)
        if r.returncode:
            return False
        if cliente == "codex":
            return "Logged in using ChatGPT" in (r.stdout+r.stderr).splitlines()
        info = json.loads(r.stdout)
        return (isinstance(info, dict) and info.get("loggedIn") is True
                and info.get("authMethod") == "claude.ai" and info.get("apiProvider") == "firstParty"
                and not info.get("apiKeySource"))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def estado():
    modelos = {}
    for p in PAGO:
        clave, m = motores.credenciales(p)
        modelos[p] = m if clave and motores.valido(m) else ""
    with ThreadPoolExecutor(max_workers=len(CLIENTES)) as pool:
        sesiones = dict(zip(CLIENTES, pool.map(sesion, CLIENTES)))
    return dict(chatgpt=bool(leer().get("access_token")), ollama=modelo("ollama"),
                **sesiones, **modelos)


def sin_busqueda(modelo):
    if re.search(r"search|grounding|deep-research|:online", modelo, re.I):
        raise RuntimeError("Elige un modelo sin búsqueda integrada.")


def consultar(args, prompt, imagenes):
    p = args.proveedor
    if p in PAGO and getattr(args, "sin_coste", True) is not False:
        raise ValueError("Las API de pago están bloqueadas.")
    fotos = [base64.b64encode(Path(f).read_bytes()).decode() for f in imagenes]
    solo_recomendadas = getattr(args, "solo_recomendadas", False)
    if p == "chatgpt":
        return chatgpt(prompt, fotos, True) if solo_recomendadas else chatgpt(prompt, fotos)
    if fotos and p in motores.TEXTO:
        raise RuntimeError("Elige otro servicio para revisar las páginas.")
    if p in ("agy","grok"):
        return clientes.consultar(p, prompt)
    clave, m = ("", modelo(p)) if p == "ollama" else motores.credenciales(p)
    if solo_recomendadas:
        sin_busqueda(m)
    if not motores.valido(m) or (p in PAGO and not clave):
        raise ValueError("Falta configurar el modelo o la clave del centro.")
    calidad.registrar({"model":m})
    if p == "ollama":
        if "cloud" in m.lower():
            raise ValueError("Selecciona un modelo local de Ollama.")
        info = pedir(LOCAL+"show", dict(model=m))
        if info.get("remote_model") or info.get("remote_host") or not info.get("model_info"):
            raise ValueError("No se pudo verificar el modelo local.")
        if fotos and "vision" not in info.get("capabilities", []):
            raise ValueError("La revisión de páginas requiere un modelo con visión.")
        msg = dict(role="user", content=prompt, images=fotos)
        res = pedir(LOCAL+"chat", dict(model=m, stream=False, messages=[msg]))
        calidad.registrar(res)
        if res.get("done") and res.get("done_reason") != "length":
            return res["message"]["content"]
    if p == "gemini":
        partes = [dict(text=prompt)] + [dict(inline_data=dict(mime_type="image/jpeg", data=f)) for f in fotos]
        res = pedir("https://generativelanguage.googleapis.com/v1beta/models/"+m+":generateContent",
                    dict(contents=[dict(parts=partes)]), {"x-goog-api-key": clave})
        calidad.registrar(res)
        for item in res.get("candidates", []):
            if item.get("finishReason") == "STOP":
                return "".join(x.get("text", "") for x in item["content"]["parts"] if not x.get("thought"))
    if p == "anthropic":
        partes = [dict(type="text", text=prompt)]
        partes.extend(dict(type="image", source=dict(type="base64", media_type="image/jpeg", data=f)) for f in fotos)
        res = pedir("https://api.anthropic.com/v1/messages", dict(model=m, max_tokens=16000,
                    messages=[dict(role="user", content=partes)]),
                    {"x-api-key": clave, "anthropic-version": "2023-06-01"})
        calidad.registrar(res)
        if res.get("stop_reason") == "end_turn":
            return "".join(x["text"] for x in res["content"] if x["type"] == "text")
    if p in PAGO and p not in ("anthropic","gemini"):
        return motores.consultar(p, clave, m, prompt, fotos)
    raise RuntimeError("Respuesta incompleta. Revisa el modelo y sus límites.")
