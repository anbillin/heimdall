#!/usr/bin/env python3
"""Lee logs de tortilla en Google Cloud Logging y los resume para una investigación.

Cada evento de tortilla ocupa 12-17 KB; este script los reduce a una línea y,
para los eventos *_UPDATED, compara originalEntity -> entity con `changes`.
`changes` es lo que el UPDATE escribió de verdad; `entity` es el estado en
memoria al terminar el flush. Si un campo cambia en memoria y no está en
`changes`, ese cambio no llegó a la base de datos.

Solo lectura: lo único que ejecuta es `gcloud logging read`.

Ejemplos:
  logs.py --ids <negocio> <documento> --desde 2026-12-03T10:15Z --hasta 2026-12-03T10:25Z
  logs.py --sesion <sessionId> --desde ... --hasta ...
  logs.py --fichero export.json --ids <documento>
"""
import argparse
import collections
import datetime as dt
import json
import re
import subprocess
import sys

PROYECTO = "billin-pro"
CONTENEDOR = "tortilla"
VENTANA_MAXIMA_HORAS = 24

RE_HTTP = re.compile(
    r"\]\s+(GET|POST|PUT|PATCH|DELETE)\s+(\S+)\s+\[(\d{3})\]\s*(\{.*)?", re.S
)
RE_EVENTO = re.compile(r"EMIT EVENT (\S+) \[reqId\]: (\S+) \[-\]\s*(\{.*)", re.S)
RE_SESION = re.compile(r"\[sessionId\]: ([0-9a-f-]{36})")
RE_CABECERA = re.compile(r"^\[(\w+)\] \d{4}-\d\d-\d\d \d\d:\d\d:\d\d\s*")
RE_CONTEXTO = re.compile(r"^\[([^\]]+)\]\s*")
RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
RE_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

# Claves cuyo valor identifica a una persona: no se imprimen nunca.
CLAVES_PERSONALES = {
    "email", "additionalemails", "billingemail", "uploademail", "name", "surname",
    "fiscalname", "tradename", "vatnumber", "phone", "phonenumber", "postaladdress",
    "address", "iban", "comments", "website", "webpage", "ip", "useragent",
    "contact", "ownercontact", "naturalperson",
}
# Ruido de la línea de acceso HTTP.
CLAVES_HTTP_RUIDO = {"ip", "useragent", "referer", "origin", "contenttype"}


def a_rfc3339(texto):
    """Acepta 2026-12-03T10:15Z, con segundos o sin zona (se asume UTC)."""
    valor = texto.strip().replace(" ", "T")
    if valor.endswith("Z"):
        valor = valor[:-1] + "+00:00"
    if re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d([+-]\d\d:\d\d)?", valor):
        valor = valor[:16] + ":00" + valor[16:]
    try:
        momento = dt.datetime.fromisoformat(valor)
    except ValueError:
        raise SystemExit("Fecha no válida: %r (usa 2026-12-03T10:15Z)" % texto)
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=dt.timezone.utc)
    return momento.astimezone(dt.timezone.utc)


def construir_filtro(contenedor, desde, hasta, ids, sesion, textos):
    partes = [
        'resource.type="k8s_container"',
        'resource.labels.container_name="%s"' % contenedor,
        'timestamp>="%s"' % desde.strftime("%Y-%m-%dT%H:%M:%SZ"),
        'timestamp<="%s"' % hasta.strftime("%Y-%m-%dT%H:%M:%SZ"),
    ]
    terminos = list(ids) + list(textos)
    if sesion:
        terminos.append(sesion)
    if terminos:
        for termino in terminos:
            if '"' in termino or "\\" in termino:
                raise SystemExit("Término de búsqueda no admitido: %r" % termino)
        partes.append(
            "(" + " OR ".join('textPayload:"%s"' % t for t in terminos) + ")"
        )
    return " AND ".join(partes)


def leer_gcloud(filtro, proyecto, limite):
    orden = [
        "gcloud", "logging", "read", filtro,
        "--project=%s" % proyecto,
        "--limit=%d" % limite,
        "--order=asc",
        "--format=json",
    ]
    try:
        salida = subprocess.run(orden, capture_output=True, text=True, timeout=180)
    except FileNotFoundError:
        raise SystemExit("No encuentro `gcloud` en el PATH.")
    except subprocess.TimeoutExpired:
        raise SystemExit("gcloud tardó más de 180 s: acota la ventana o los ids.")
    if salida.returncode != 0:
        raise SystemExit("gcloud falló:\n" + salida.stderr.strip())
    return json.loads(salida.stdout or "[]")


def texto_de(entrada):
    if "textPayload" in entrada:
        return entrada["textPayload"]
    if "jsonPayload" in entrada:
        return json.dumps(entrada["jsonPayload"], ensure_ascii=False)
    return ""


def primer_json(texto):
    inicio = texto.find("{")
    if inicio < 0:
        return None
    try:
        return json.JSONDecoder().raw_decode(texto[inicio:])[0]
    except ValueError:
        return None


def es_personal(clave):
    return clave.lower() in CLAVES_PERSONALES


def corto(valor, maximo=70):
    if isinstance(valor, str):
        texto = RE_EMAIL.sub("<email>", valor)
    else:
        texto = json.dumps(valor, ensure_ascii=False, separators=(",", ":"))
        texto = RE_EMAIL.sub("<email>", texto)
    return texto if len(texto) <= maximo else texto[: maximo - 1] + "…"


def normalizar(valor):
    """Una relación puede venir como id o como objeto con id: se comparan por id."""
    if isinstance(valor, dict) and isinstance(valor.get("id"), str):
        return valor["id"]
    return valor


def aplanar(valor, prefijo="", nivel=0):
    """Diccionario plano ruta -> valor, sin entrar en claves personales."""
    plano = {}
    if isinstance(valor, dict) and nivel < 3:
        for clave, hijo in valor.items():
            if es_personal(clave):
                continue
            ruta = "%s.%s" % (prefijo, clave) if prefijo else clave
            hijo = normalizar(hijo)
            if isinstance(hijo, dict):
                plano.update(aplanar(hijo, ruta, nivel + 1))
            else:
                plano[ruta] = hijo
    else:
        plano[prefijo] = valor
    return plano


def equivalentes(antes, despues):
    """Igualdad tolerante: `entity` es toJSON() y añade campos calculados que
    `originalEntity` no tiene (p. ej. subtotal en cada concepto). Solo cuentan
    las claves presentes en ambos lados."""
    antes, despues = normalizar(antes), normalizar(despues)
    if isinstance(antes, dict) and isinstance(despues, dict):
        return all(
            equivalentes(antes[clave], despues[clave])
            for clave in set(antes) & set(despues)
        )
    if isinstance(antes, list) and isinstance(despues, list):
        return len(antes) == len(despues) and all(
            equivalentes(a, d) for a, d in zip(antes, despues)
        )
    return antes == despues


def resumir_cambios(cambios):
    """`changes` en una línea: escalares completos, listas y objetos plegados."""
    partes = []
    for clave, valor in cambios.items():
        if es_personal(clave):
            continue
        if isinstance(valor, list):
            partes.append("%s=[%d elem.]" % (clave, len(valor)))
        elif isinstance(valor, dict):
            partes.append("%s={…}" % clave)
        else:
            partes.append("%s=%s" % (clave, corto(valor, 60)))
    return ", ".join(partes)


def comparar_evento(carga):
    """Para eventos con originalEntity/entity/changes.

    Devuelve (diferencias, cambios, no_escritos):
      diferencias  ruta -> (antes, después) entre originalEntity y entity
      cambios      contenido de `changes` (lo que escribió el UPDATE)
      no_escritos  claves de primer nivel que cambian en memoria y no están en `changes`
    """
    antes = aplanar(carga.get("originalEntity") or {})
    despues = aplanar(carga.get("entity") or {})
    diferencias = collections.OrderedDict()
    for ruta in sorted(set(antes) | set(despues)):
        if ruta not in antes or ruta not in despues:
            continue  # representaciones distintas del mismo dato: no es un cambio
        if not equivalentes(antes[ruta], despues[ruta]):
            diferencias[ruta] = (antes[ruta], despues[ruta])
    cambios = carga.get("changes")
    cambios = cambios if isinstance(cambios, dict) else {}
    no_escritos = sorted(
        {ruta.split(".")[0] for ruta in diferencias} - set(cambios.keys())
    )
    return diferencias, cambios, no_escritos


def resumen_entidad(entidad):
    """Campos escalares cortos de una entidad, sin datos personales."""
    partes = []
    for clave, valor in (entidad or {}).items():
        if es_personal(clave) or clave in ("createdAt", "updatedAt", "deletedAt"):
            continue
        valor = normalizar(valor)
        if isinstance(valor, (dict, list)) or valor is None:
            continue
        partes.append("%s=%s" % (clave, corto(valor, 40)))
    return " ".join(partes[:14])


def analizar(entrada):
    """Convierte una entrada de Cloud Logging en un registro resumido."""
    texto = texto_de(entrada)
    sesion = RE_SESION.findall(texto)
    registro = {
        "hora": entrada.get("timestamp", ""),
        "pod": (entrada.get("resource", {}).get("labels", {}).get("pod_name", ""))[-5:],
        "severidad": entrada.get("severity", ""),
        "sesion": sesion[-1] if sesion else None,
        "tipo": "LOG",
        "lineas": [],
        "no_escritos": [],
    }
    cuerpo = RE_CABECERA.sub("", texto, count=1)

    evento = RE_EVENTO.search(cuerpo)
    if evento:
        registro["tipo"] = "EVENTO"
        nombre = evento.group(1).split(".")[-1]
        carga = primer_json(evento.group(3)) or {}
        entidad = carga.get("entity") or {}
        etiqueta = entidad.get("identifier") or ""
        cabecera = "EVENTO %s id=%s %s" % (nombre, entidad.get("id", "?"), etiqueta)
        registro["lineas"].append(cabecera.rstrip())
        if "originalEntity" in carga:
            diferencias, cambios, no_escritos = comparar_evento(carga)
            registro["no_escritos"] = no_escritos
            for ruta, (antes, despues) in diferencias.items():
                registro["lineas"].append(
                    "    memoria  %s: %s -> %s" % (ruta, corto(antes, 40), corto(despues, 40))
                )
            registro["lineas"].append(
                "    changes  %s" % (resumir_cambios(cambios) or "(vacío)")
            )
            sin_efecto = sorted(
                clave for clave in cambios
                if clave != "updatedAt"
                and clave not in {ruta.split(".")[0] for ruta in diferencias}
            )
            if sin_efecto:
                registro["lineas"].append(
                    "    (en changes sin cambio real de valor: %s)" % ", ".join(sin_efecto)
                )
            if no_escritos:
                registro["lineas"].append(
                    "    !! NO ESCRITO en BBDD: %s (cambia en memoria y falta en changes)"
                    % ", ".join(no_escritos)
                )
        else:
            registro["lineas"].append("    " + resumen_entidad(entidad))
        return registro

    http = RE_HTTP.search(cuerpo)
    if http:
        registro["tipo"] = "HTTP"
        metodo, url, estado, resto = http.groups()
        ruta, _, consulta = url.partition("?")
        datos = primer_json(resto or "") or {}
        linea = "HTTP %s %s [%s] %s" % (metodo, ruta, estado, datos.get("duration", ""))
        registro["lineas"].append(linea.rstrip())
        registro["estado"] = int(estado)
        if metodo != "GET":
            cuerpo_peticion = {
                k: v for k, v in datos.items()
                if k.lower() not in CLAVES_HTTP_RUIDO
                and k not in ("duration", "contentLength")
                and not es_personal(k)
            }
            if cuerpo_peticion:
                registro["lineas"].append("    cuerpo  " + corto(cuerpo_peticion, 400))
        elif consulta:
            registro["lineas"].append("    query   " + corto(consulta, 160))
        return registro

    contexto = RE_CONTEXTO.match(cuerpo)
    mensaje = RE_SESION.sub("", cuerpo).replace("[sessionId]:", "").strip()
    json_inicio = mensaje.find(" {")
    if json_inicio > 0:
        mensaje = mensaje[:json_inicio] + " {…}"
    registro["contexto"] = contexto.group(1) if contexto else None
    registro["lineas"].append("LOG  " + corto(mensaje, 400))
    return registro


def filtrar_local(entradas, ids, sesion, textos, desde, hasta):
    terminos = list(ids) + list(textos) + ([sesion] if sesion else [])
    resultado = []
    for entrada in entradas:
        texto = texto_de(entrada)
        if terminos and not any(t in texto for t in terminos):
            continue
        marca = entrada.get("timestamp", "")
        if desde and marca and marca < desde.strftime("%Y-%m-%dT%H:%M:%S"):
            continue
        if hasta and marca and marca[:19] > hasta.strftime("%Y-%m-%dT%H:%M:%S"):
            continue
        resultado.append(entrada)
    return resultado


def informe(registros, filtro=None):
    lineas = []
    if filtro:
        lineas.append("# filtro: " + filtro)
    for registro in registros:
        hora = registro["hora"][11:23]
        sesion = (" ses=" + registro["sesion"][:8]) if registro["sesion"] else ""
        severidad = "" if registro["severidad"] in ("INFO", "") else " " + registro["severidad"]
        lineas.append(
            "%s %s%s%s  %s" % (hora, registro["pod"], severidad, sesion, registro["lineas"][0])
        )
        lineas.extend(registro["lineas"][1:])
    tipos = collections.Counter(r["tipo"] for r in registros)
    sesiones = collections.Counter(r["sesion"] for r in registros if r["sesion"])
    fallos = [r for r in registros if r.get("estado", 0) >= 400]
    graves = [r for r in registros if r["severidad"] in ("ERROR", "CRITICAL", "ALERT")]
    no_escritos = [r for r in registros if r["no_escritos"]]
    lineas.append("")
    lineas.append(
        "# resumen: %d entradas (%s)"
        % (len(registros), ", ".join("%s %d" % par for par in sorted(tipos.items())))
    )
    if registros:
        lineas.append("# ventana: %s .. %s (UTC)" % (registros[0]["hora"], registros[-1]["hora"]))
    for sesion, veces in sesiones.most_common(5):
        lineas.append("# sesión %s: %d entradas" % (sesion, veces))
    lineas.append("# respuestas HTTP >=400: %d · severidad ERROR o superior: %d" % (len(fallos), len(graves)))
    lineas.append("# eventos con cambios NO ESCRITOS en BBDD: %d" % len(no_escritos))
    return "\n".join(lineas)


def parsear(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ids", nargs="*", default=[], help="uuids de negocio, documento, pago…")
    parser.add_argument("--sesion", help="sessionId: trae toda la sesión del usuario")
    parser.add_argument("--texto", nargs="*", default=[], help="texto literal (p. ej. CreateMultiplePaymentsUseCase)")
    parser.add_argument("--desde", help="inicio UTC, p. ej. 2026-12-03T10:15Z")
    parser.add_argument("--hasta", help="fin UTC")
    parser.add_argument("--contenedor", default=CONTENEDOR)
    parser.add_argument("--proyecto", default=PROYECTO)
    parser.add_argument("--limit", type=int, default=300)
    parser.add_argument("--fichero", help="export JSON de Cloud Logging en lugar de consultar")
    parser.add_argument("--json", action="store_true", help="salida en JSON")
    args = parser.parse_args(argv)
    if not (args.ids or args.sesion or args.texto):
        parser.error("indica al menos --ids, --sesion o --texto")
    if not args.fichero and not (args.desde and args.hasta):
        parser.error("--desde y --hasta son obligatorios al consultar Cloud Logging")
    return args


def main(argv=None):
    args = parsear(sys.argv[1:] if argv is None else argv)
    desde = a_rfc3339(args.desde) if args.desde else None
    hasta = a_rfc3339(args.hasta) if args.hasta else None
    filtro = None
    if args.fichero:
        with open(args.fichero, encoding="utf-8") as fichero:
            entradas = json.load(fichero)
        entradas = filtrar_local(entradas, args.ids, args.sesion, args.texto, desde, hasta)
    else:
        if hasta <= desde:
            raise SystemExit("--hasta debe ser posterior a --desde")
        if (hasta - desde) > dt.timedelta(hours=VENTANA_MAXIMA_HORAS):
            raise SystemExit("Ventana de más de %d h: acótala." % VENTANA_MAXIMA_HORAS)
        filtro = construir_filtro(args.contenedor, desde, hasta, args.ids, args.sesion, args.texto)
        entradas = leer_gcloud(filtro, args.proyecto, args.limit)
    entradas.sort(key=lambda e: e.get("timestamp", ""))
    registros = [analizar(entrada) for entrada in entradas]
    if args.json:
        print(json.dumps(registros, ensure_ascii=False, indent=1))
    else:
        print(informe(registros, filtro))
        if not args.fichero and len(registros) >= args.limit:
            print("# AVISO: se alcanzó --limit=%d; puede haber más entradas." % args.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
