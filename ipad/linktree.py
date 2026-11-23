#!/usr/bin/env python3
"""Lee el Linktree del Hub (linktr.ee/EL_HUB) y deja los links en un JSON
para la pantalla del iPad.

    python3 linktree.py links.json

El Linktree sigue siendo donde se cargan los links: esto solo lo copia. Lo
corre GitHub Actions cada hora en el espejo hub-equipo (ver workflow.yml), asi
que un cambio en el Linktree aparece solo en el iPad, sin tocar nada aca.

Si algo falla (Linktree caido, cambio su pagina) sale con error y NO pisa el
archivo: el iPad sigue mostrando la ultima copia buena.

Solo usa la libreria estandar de Python.
"""
import json
import re
import sys
import urllib.request

URL = "https://linktr.ee/EL_HUB"


def bajar():
    pedido = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (pantalla del Hub)"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return r.read().decode("utf-8")


def extraer(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise SystemExit("No encuentro los datos en la pagina del Linktree")
    cuenta = json.loads(m.group(1))["props"]["pageProps"]["account"]

    links = []
    for l in sorted(cuenta.get("links", []), key=lambda x: x.get("position", 0)):
        if l.get("locked") or l.get("type") in ("HEADER",):
            continue
        # Los links "EXTENSION" abren una ventanita en el Linktree con un texto
        # y un boton: el destino real esta en ese boton. Aca vamos directo.
        extra = {}
        try:
            extra = json.loads((l.get("context") or {}).get("data") or "{}")
        except (ValueError, TypeError):
            pass
        url = l.get("url") or extra.get("buttonUrl") or ""
        # Sin link y sin texto no hay nada que mostrar. Sin link pero con
        # texto (ej. "Juntos en Oración") queda como tarjeta informativa.
        if not url and not extra.get("description"):
            continue
        # "Enlazados | Sábado 26 de noviembre, 19 hs" -> titulo + cuando
        partes = [p.strip() for p in (l.get("title") or "").split("|", 1)]
        links.append({
            "titulo": partes[0],
            "cuando": partes[1] if len(partes) > 1 else "",
            "texto": (extra.get("description") or "").strip(),
            "boton": (extra.get("buttonTitle") or "").strip(),
            "url": url,
            "imagen": (l.get("modifiers") or {}).get("thumbnailUrl") or "",
        })

    redes = [{"red": s.get("type", "").lower(), "url": s.get("url")}
             for s in cuenta.get("socialLinks", []) if s.get("url")]

    if not links:
        raise SystemExit("El Linktree vino sin links: no piso la copia anterior")
    return {"links": links, "redes": redes}


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else "links.json"
    datos = extraer(bajar())
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print(f"{len(datos['links'])} links -> {destino}")
