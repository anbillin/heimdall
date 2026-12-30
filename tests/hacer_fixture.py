#!/usr/bin/env python3
"""Genera una fixture pequeña y sin datos personales a partir de un export de Cloud Logging.

Uso: python3 -I tests/hacer_fixture.py <export.json> <sessionId> <salida.json>

Conserva solo las entradas de esa sesión y, de cada evento, los campos de estado
necesarios para las pruebas. Elimina contacto, direcciones, IP y user agent.
"""
import json
import re
import sys

CAMPOS = [
    "id", "identifier", "status", "paidStatus", "isPaid", "paidAmount",
    "totalAmountFromPayments", "version", "updatedAt", "amount", "method", "type",
]
RE_EVENTO = re.compile(r"^(.*?EMIT EVENT \S+ \[reqId\]: \S+ \[-\] )(\{.*)$", re.S)
RE_HTTP = re.compile(r"^(.*?\[\d{3}\] )(\{.*)$", re.S)


def reducir(entidad):
    if not isinstance(entidad, dict):
        return entidad
    reducida = {campo: entidad[campo] for campo in CAMPOS if campo in entidad}
    totales = entidad.get("totals")
    if isinstance(totales, dict):
        reducida["totals"] = {k: totales.get(k) for k in ("paidAmount", "amountDue", "total")}
    return reducida


def limpiar(texto):
    evento = RE_EVENTO.match(texto)
    if evento:
        carga, fin = json.JSONDecoder().raw_decode(evento.group(2))
        cola = evento.group(2)[fin:]
        nueva = {}
        for clave in ("originalEntity", "entity"):
            if clave in carga:
                nueva[clave] = reducir(carga[clave])
        if "changes" in carga:
            nueva["changes"] = {k: v for k, v in carga["changes"].items() if k in CAMPOS}
        sesion = re.findall(r"\[sessionId\]: \S+", cola)
        return evento.group(1) + json.dumps(nueva) + "  " + " ".join(sesion)
    http = RE_HTTP.match(texto)
    if http:
        datos, fin = json.JSONDecoder().raw_decode(http.group(2))
        for clave in ("ip", "userAgent", "referer", "origin"):
            datos.pop(clave, None)
        return http.group(1) + json.dumps(datos) + http.group(2)[fin:]
    return texto


def main(origen, sesion, destino):
    with open(origen, encoding="utf-8") as fichero:
        entradas = json.load(fichero)
    salida = []
    for entrada in sorted(entradas, key=lambda e: e["timestamp"]):
        texto = entrada.get("textPayload", "")
        if sesion not in texto:
            continue
        salida.append({
            "textPayload": limpiar(texto),
            "timestamp": entrada["timestamp"],
            "severity": entrada.get("severity", "INFO"),
            "resource": {"type": "k8s_container", "labels": {
                "container_name": "tortilla",
                "pod_name": entrada["resource"]["labels"]["pod_name"],
            }},
        })
    with open(destino, "w", encoding="utf-8") as fichero:
        json.dump(salida, fichero, indent=1, ensure_ascii=False)
    print("%d entradas -> %s" % (len(salida), destino))


if __name__ == "__main__":
    main(*sys.argv[1:4])
