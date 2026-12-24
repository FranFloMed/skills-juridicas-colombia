#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verificador literal de citas textuales contra el texto de una providencia.

PARA QUÉ
--------
Una frase entrecomillada en un escrito judicial afirma que esas palabras exactas están
en el fallo. Este script lo comprueba. Normaliza tildes, comillas tipográficas, guiones
y espacios, porque la mayoría de los "no aparece" son en realidad diferencias de formato
—y la mayoría de los "sí aparece" por aproximación son autoengaño.

Si una frase no aparece literalmente:
  - NO la entrecomilles.
  - Parafrasea la idea y señala dónde está, o retira la cita.
El script además busca la coincidencia parcial más larga, para que sepas si la frase fue
alterada (y cómo) o si sencillamente no está.

CÓMO SE USA
-----------
1) Consigue el TEXTO ORIGINAL de la providencia: el archivo oficial descargado, o la página copiada
   completa desde el navegador. Lee .txt, .md, .htm, .html y .docx (un PDF se convierte antes a texto).
   No sirve lo que responde un asistente cuando «lee» una página: suele ser un resumen, y verificar
   contra un resumen puede dar por textual una frase que el fallo no trae.
2) Pon las frases a verificar en un archivo, una por línea, o pásalas por argumento.

  python3 verificar_frases.py --texto su-111-25.txt --frase "prohibición tajante de desvincular"
  python3 verificar_frases.py --texto fallo.txt --frases citas.txt --json informe.json
  python3 verificar_frases.py --autotest

Sin dependencias ni conexión a internet.

SALIDA
------
Por cada frase: ENCONTRADA / NO ENCONTRADA, posición, contexto, y la coincidencia parcial
más larga cuando no aparece completa. Un «NO ENCONTRADA» se confirma a mano en el original: el formato
(notas al pie, tablas, imágenes) puede romper una frase que sí está.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import unicodedata
import zipfile
from xml.etree import ElementTree

# Comillas, guiones y espacios que varían entre fuentes y rompen la comparación literal
TRADUCCIONES = {
    "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "‘": "'", "’": "'", "‚": "'",
    "–": "-", "—": "-", "−": "-", "‐": "-", "‑": "-",
    " ": " ", " ": " ", " ": " ", "​": "",
    "…": "...", "\ufeff": "",
    "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl",
}


CORTE_DE_LINEA = re.compile(r"[-\u00ad][ \t]*\r?\n\s*(?=[a-záéíóúñü])")
ELISION = re.compile(r"\s*[\[(]?\s*(?:\.\.\.|…)\s*[\])]?\s*")


def sin_tildes(texto: str) -> str:
    """Quita tildes y diéresis, pero conserva la ñ: «año» y «ano» son palabras distintas."""
    texto = unicodedata.normalize("NFD", texto)
    texto = re.sub("n\u0303", "ñ", texto)
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def normalizar(texto: str, quitar_tildes: bool = True) -> str:
    """Minúsculas, signos unificados, espacios colapsados y (opcional) sin tildes."""
    for origen, destino in TRADUCCIONES.items():
        texto = texto.replace(origen, destino)
    texto = texto.replace("\u00ad", "").lower()
    if quitar_tildes:
        texto = sin_tildes(texto)
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def mapa_posiciones(original: str) -> tuple[str, list[int]]:
    """
    Normaliza carácter a carácter guardando, para cada carácter del texto normalizado,
    el índice correspondiente en el texto original. Permite mostrar el contexto real.
    """
    original = unicodedata.normalize("NFC", original)
    salida: list[str] = []
    indices: list[int] = []
    espacio_pendiente = False

    saltar_hasta = 0
    for i, ch in enumerate(original):
        if i < saltar_hasta:
            continue
        # Palabra partida por guion al final de la línea ("reinte-\\ngro"), típica de los PDF.
        corte = CORTE_DE_LINEA.match(original, i) if ch in "-\u00ad" else None
        if corte:
            saltar_hasta = corte.end()
            continue
        c = TRADUCCIONES.get(ch, ch)
        if c == "" or c == "\u00ad":
            continue
        if c.isspace():
            espacio_pendiente = True
            continue
        if espacio_pendiente and salida:
            salida.append(" ")
            indices.append(i)
        espacio_pendiente = False
        c = c.lower()
        d = sin_tildes(c)
        if not d:
            continue
        for sub in d:
            salida.append(sub)
            indices.append(i)
    return "".join(salida), indices


def decodificar(datos: bytes) -> str:
    """UTF-8, UTF-16 (Bloc de notas) o Windows-1252: leer mal las tildes daría falsos «no está»."""
    if datos[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return datos.decode("utf-16")
    try:
        return datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        return datos.decode("cp1252", errors="replace")


def quitar_html(texto: str) -> str:
    """Deja solo el texto visible: sin estilos, programas ni etiquetas, con las entidades resueltas."""
    texto = re.sub(r"(?is)<!--.*?-->|<(script|style|head)\b.*?</\1\s*>", " ", texto)
    texto = re.sub(r"(?i)</?(p|div|br|tr|td|th|li|h[1-6]|table|blockquote)\b[^>]*>", "\n", texto)
    # Las demás etiquetas (span, b, i) pueden partir una palabra: se quitan sin dejar espacio.
    return html.unescape(re.sub(r"<[^>]+>", "", texto))


SOLO_NUMERO = re.compile(r"\s*(?:p[áa]gina\s*)?\d{1,4}(?:\s*(?:de|/)\s*\d{1,4})?\s*", re.I)
MARCA_DE_PAGINA = re.compile(r"\s*(?:SCL[A-Z]{3,5}-\d+\s*V\.?\s*\d+|Radicaci[óo]n\s+n\.?\s*[°º]?\s*[\d-]+)\s*\d{0,4}\s*", re.I)


def quitar_saltos_de_pagina(texto: str) -> str:
    """
    Quita encabezados, pies y números de página de un PDF convertido: quedan en medio de las frases que
    cruzan de una página a otra. Solo mira las primeras y las últimas líneas de cada página.
    """
    paginas = [p.split("\n") for p in texto.replace("\r\n", "\n").split("\f")]
    if len(paginas) < 2:
        return texto

    def orillas(lineas: list[str]) -> list[int]:
        llenas = [i for i, ln in enumerate(lineas) if ln.strip()]
        return sorted(set(llenas[:3] + llenas[-3:]))

    def clave(linea: str) -> str:
        return re.sub(r"\d+", "#", normalizar(linea))

    veces: dict[str, int] = {}
    for lineas in paginas:
        for k in {clave(lineas[i]) for i in orillas(lineas)}:
            veces[k] = veces.get(k, 0) + 1
    minimo = max(3, len(paginas) // 3)
    for lineas in paginas:
        for i in orillas(lineas):
            if (SOLO_NUMERO.fullmatch(lineas[i]) or MARCA_DE_PAGINA.fullmatch(lineas[i])
                    or veces[clave(lineas[i])] >= minimo):
                lineas[i] = ""
    return "\n".join("\n".join(lineas) for lineas in paginas)


def leer_providencia(ruta: str) -> str:
    """Texto de un .txt, .md, .htm o .docx. Un PDF o un .doc se convierten antes."""
    with open(ruta, "rb") as fh:
        datos = fh.read()
    if datos[:4] == b"%PDF":
        raise ValueError("es un PDF: conviértelo primero a texto (por ejemplo: pdftotext archivo.pdf)")
    if datos[:4] == b"\xd0\xcf\x11\xe0" or datos[:5] == b"{\\rtf" or ruta.lower().endswith((".odt", ".rtf")):
        raise ValueError("ábrelo en el procesador de texto y guárdalo como .docx o como texto (.txt)")
    if datos[:2] == b"PK":
        w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        signos = {w + "tab": " ", w + "br": " ", w + "noBreakHyphen": "-"}
        parrafos = []
        with zipfile.ZipFile(io.BytesIO(datos)) as z:
            for parte in ("word/document.xml", "word/footnotes.xml"):
                if parte in z.namelist():
                    for par in ElementTree.fromstring(z.read(parte)).iter(w + "p"):
                        parrafos.append("".join(t.text or "" if t.tag == w + "t" else signos[t.tag]
                                                for t in par.iter() if t.tag == w + "t" or t.tag in signos))
        return "\n".join(parrafos)
    texto = decodificar(datos)
    if ruta.lower().endswith((".htm", ".html", ".doc")) or re.search(r"(?i)<html|<!doctype html", texto[:3000]):
        return quitar_html(texto)
    return quitar_saltos_de_pagina(texto)


def limpiar_extremos(frase: str) -> str:
    """Quita lo que es de quien cita y no del fallo: comillas, elisión y puntuación en los extremos."""
    frase = re.sub(r"^[\s\"'“”„«»‘’]+|[\s\"'“”„«»‘’]+$", "", frase)
    frase = re.sub(r"^(?:[\[(]?\s*(?:\.\.\.|…)\s*[\])]?\s*)+|(?:\s*[\[(]?\s*(?:\.\.\.|…)\s*[\])]?)+$", "", frase)
    return re.sub(r"^[\s\"'“”„«»‘’]+|[\s\"'“”„«»‘’.,;:]+$", "", frase)


def quitar_cortes(texto: str) -> str:
    return CORTE_DE_LINEA.sub("", texto)


def buscar(norm_texto: str, frase: str) -> list[tuple[int, int]]:
    """Apariciones de la frase entera: «el plazo es de 1» no aparece en «el plazo es de 15 días»."""
    n = normalizar(limpiar_extremos(frase))
    if not n:
        return []
    antes = r"(?<!\w)(?<!\d[.,])" if n[0].isdigit() else r"(?<!\w)" if n[0].isalnum() else ""
    despues = r"(?!\w)(?![.,]\d)(?!\s?%)" if n[-1].isdigit() else r"(?!\w)" if n[-1].isalnum() else ""
    return [m.span() for m in re.finditer(antes + re.escape(n) + despues, norm_texto)]


NEGACION_ANTES = re.compile(r"\b(no|nunca|jamas|tampoco|ni|sin|salvo|excepto)\b[^.;:]{0,45}$")
EXCEPCION_DESPUES = re.compile(r"^[\s,;.]*(salvo|excepto|a no ser que|con tal que|siempre que|siempre y cuando|a menos que|sin embargo|pero)\b")
# Título de un voto particular: en línea propia y en mayúsculas o como encabezado.
VOTO_PARTICULAR = re.compile(r"(?m)^[ \t#*]*(SALVAMENTO|ACLARACI[ÓO]N)(?: PARCIAL)?(?: Y (?:SALVAMENTO|ACLARACI[ÓO]N)(?: PARCIAL)?)?\s+DE\s+VOTO|"
                             r"^[ \t#*]*(Salvamento|Aclaraci[óo]n)(?: parcial)? de voto[^.\n]{0,80}$")
CAMBIA_SENTIDO = re.compile(r"\b(no|nunca|jamas|tampoco|ni|sin|salvo|excepto|salvamento|aclaracion de voto)\b")
MAXIMO_OMITIDO = 1500


def verificar(texto_original: str, frase: str, contexto: int = 180) -> dict:
    """Busca la frase. Si trae una elisión [...], los fragmentos deben ir en orden y cerca."""
    norm, indices = mapa_posiciones(texto_original)
    fragmentos = [x for x in ELISION.split(limpiar_extremos(frase)) if limpiar_extremos(x)]
    if not fragmentos:
        return {"frase": frase, "encontrada": False, "motivo": "frase vacía"}

    halladas = [buscar(norm, x) for x in fragmentos]
    for x, h in zip(fragmentos, halladas):
        if not h:
            return {"frase": frase, "encontrada": False, **donde_se_desvia(norm, x)}

    # Para cada inicio posible se toma el siguiente fragmento más próximo; gana el tramo más corto.
    cadenas = []
    for inicio in halladas[0]:
        cadena = [inicio]
        for h in halladas[1:]:
            sigue = next((s for s in h if s[0] >= cadena[-1][1]), None)
            if sigue is None:
                break
            cadena.append(sigue)
        if len(cadena) == len(fragmentos):
            cadenas.append(cadena)
    if not cadenas:
        return {"frase": frase, "encontrada": False,
                "motivo": "los fragmentos existen, pero en otro orden"}
    cadena = min(cadenas, key=lambda c: c[-1][1] - c[0][0])
    omitidos = [norm[a[1]:b[0]].strip() for a, b in zip(cadena, cadena[1:])]
    if any(len(o) > MAXIMO_OMITIDO for o in omitidos):
        return {"frase": frase, "encontrada": False,
                "motivo": f"los fragmentos están separados por más de {MAXIMO_OMITIDO} caracteres: "
                          "no son una misma cita, verifícalos por aparte"}

    avisos = []
    if NEGACION_ANTES.search(norm[max(0, cadena[0][0] - 60):cadena[0][0]]):
        avisos.append("Justo antes de la frase hay una negación o una excepción: lee el contexto, "
                      "el fallo puede decir lo contrario.")
    if EXCEPCION_DESPUES.search(norm[cadena[-1][1]:cadena[-1][1] + 60]):
        avisos.append("Justo después de la frase viene una condición o una excepción: cítala también.")
    for o in omitidos:
        avisos.append(f"Omitiste: «{o}»")
        if CAMBIA_SENTIDO.search(o):
            avisos.append("Lo omitido trae una negación, una excepción o un voto particular: "
                          "la cita puede cambiar el sentido.")
    if len(normalizar(limpiar_extremos(frase)).split()) < 4:
        avisos.append("Frase muy corta: que aparezca prueba poco.")
    ini, fin = indices[cadena[0][0]], indices[cadena[-1][1] - 1]
    texto_original = unicodedata.normalize("NFC", texto_original)
    # El índice de la relatoría también nombra los votos: solo cuentan los títulos de la segunda mitad.
    votos = [m.start() for m in VOTO_PARTICULAR.finditer(texto_original) if m.start() > len(texto_original) / 2]
    if votos and ini > votos[0]:
        avisos.append("El pasaje está después de un título de salvamento o aclaración de voto: puede no ser "
                      "la posición de la Corte. Confírmalo en el original.")
    con_tildes = normalizar(quitar_cortes(texto_original), quitar_tildes=False)
    if any(normalizar(unicodedata.normalize("NFC", limpiar_extremos(x)), quitar_tildes=False) not in con_tildes
           for x in fragmentos):
        avisos.append("Coincide solo si no se miran las tildes: copia la frase tal como está en el original.")
    if len(cadenas) > 1:
        avisos.append(f"Aparece {len(cadenas)} veces y aquí se muestra una: revisa las demás.")
    return {"frase": frase, "encontrada": True, "ocurrencias": len(cadenas),
            "contexto": re.sub(r"\s+", " ", texto_original[max(0, ini - contexto):fin + contexto + 1]).strip(),
            "avisos": avisos}


def donde_se_desvia(norm_texto: str, frase: str) -> dict:
    """Mayor comienzo de la frase, en palabras completas, que sí está en el texto."""
    palabras = normalizar(limpiar_extremos(frase)).split()
    n = 0
    while n < len(palabras) and buscar(norm_texto, " ".join(palabras[:n + 1])):
        n += 1
    return {"coincidencia_parcial": " ".join(palabras[:n]), "palabras_coincidentes": n,
            "palabras_totales": len(palabras),
            "primera_palabra_divergente": palabras[n] if n < len(palabras) else None}


def informe(resultados: list[dict]) -> str:
    lineas = ["=" * 78, "VERIFICACIÓN LITERAL DE CITAS", "=" * 78]
    ok = 0
    for r in resultados:
        if r.get("encontrada"):
            ok += 1
            lineas.append(f"✅ ENCONTRADA ({r['ocurrencias']} vez/veces): «{r['frase']}»")
            lineas.append(f"   Contexto: …{r['contexto']}…")
            lineas += [f"   AVISO: {a}" for a in r["avisos"]]
        else:
            lineas.append(f"❌ NO ENCONTRADA: «{r['frase']}»")
            if r.get("coincidencia_parcial"):
                lineas.append(
                    f"   Coincide hasta: «{r['coincidencia_parcial']}» "
                    f"({r['palabras_coincidentes']}/{r['palabras_totales']} palabras)"
                )
                if r.get("primera_palabra_divergente"):
                    lineas.append(f"   Se desvía en: «{r['primera_palabra_divergente']}»")
            elif r.get("motivo"):
                lineas.append(f"   Motivo: {r['motivo']}.")
            else:
                lineas.append("   Ninguna parte de la frase aparece en el texto.")
            lineas.append("   → No la entrecomilles todavía. Búscala a mano en el original: una nota al pie, una")
            lineas.append("     tabla o el formato pueden partirla. Si tampoco está, parafrasea o retira la cita.")
        lineas.append("")
    lineas.append("-" * 78)
    lineas.append(f"Verificadas: {len(resultados)} | Encontradas: {ok} | "
                  f"No encontradas: {len(resultados) - ok}")
    if ok < len(resultados):
        lineas.append("Las no encontradas NO van entre comillas en un escrito mientras no aparezcan en el original.")
    return "\n".join(lineas)


def autotest() -> int:
    texto = (
        "La Corte reitera que  la estabilidad ocupacional reforzada es aplicable\n"
        "a quienes se encuentran en situación de debilidad manifiesta —aun sin "
        "calificación de pérdida de capacidad laboral—, y “no se requiere” un "
        "porcentaje determinado. Procede el reinte-\ngro del trabajador. El plazo es de 15 días "
        "cada año, según el artículo 26. El juez no podrá apartarse sin motivo."
    )
    casos = [
        ("la estabilidad ocupacional reforzada es aplicable", True),
        ("LA  ESTABILIDAD   OCUPACIONAL REFORZADA", True),          # espacios y mayúsculas
        ("situacion de debilidad manifiesta", True),                # sin tilde
        ('"no se requiere"', True),                                 # comillas tipográficas
        ("aun sin calificacion de perdida de capacidad laboral", True),
        ("prohibición tajante de desvincular", False),              # la cita falsa típica
        ("procede el reintegro del trabajador", True),              # palabra partida por guion
        ("La Corte reitera [...] debilidad manifiesta", True),      # elisión en orden
        ("debilidad manifiesta [...] La Corte reitera", False),     # elisión en orden inverso
        ("", False),
        ("«la estabilidad ocupacional reforzada es aplicable.»", True),   # comillas y punto de quien cita
        ("[...] no se requiere un porcentaje [...]", False),              # las comillas internas sí cuentan
        ("la estabilidad ocupacional reforzada es aplic", False),         # palabra cortada
        ("a quienes se encuentran", True),
        ("El plazo es de 1", False),                                      # 15 no es 1
        ("El plazo es de 15 días", True),
        ("el artículo 2", False),                                         # 26 no es 2
        ("cada ano", False),                                              # la ñ se respeta
    ]
    fallos = 0
    for frase, esperado in casos:
        r = verificar(texto, frase)
        obtenido = bool(r.get("encontrada"))
        marca = "ok " if obtenido == esperado else "FALLA"
        if obtenido != esperado:
            fallos += 1
        print(f"[{marca}] esperado={esperado} obtenido={obtenido} :: «{frase}»")
    for nombre, frase, palabra in [("negación omitida", "El juez [...] podrá apartarse", "cambiar el sentido"),
                                   ("negación anterior", "podrá apartarse sin motivo", "negación")]:
        r = verificar(texto, frase)
        bien = r["encontrada"] and any(palabra in a for a in r["avisos"])
        fallos += not bien
        print(f"[{'ok ' if bien else 'FALLA'}] avisa: {nombre}")
    lejos = verificar("La regla es esta. " + "relleno " * 400 + "Fin del fallo.", "La regla es esta [...] Fin del fallo")
    fallos += lejos["encontrada"]
    print(f"[{'FALLA' if lejos['encontrada'] else 'ok '}] rechaza fragmentos muy separados")
    def revisar(nombre: str, bien: bool) -> None:
        nonlocal fallos
        fallos += not bien
        print(f"[{'ok ' if bien else 'FALLA'}] {nombre}")

    def avisa(cuerpo: str, frase: str, palabra: str) -> bool:
        return any(palabra in a for a in verificar(cuerpo, frase).get("avisos", []))

    relleno = "Consideraciones de la Sala sobre el caso concreto que se decide.\n" * 30
    revisar("avisa: negación lejana", avisa("No es, por tanto, procedente el reintegro pedido aquí.",
                                             "procedente el reintegro pedido", "negación"))
    revisar("avisa: excepción posterior", avisa("Procede el reintegro del trabajador, salvo que exista permiso.",
                                                 "Procede el reintegro del trabajador", "después"))
    voto = relleno + "Procede el reintegro del trabajador.\nSALVAMENTO DE VOTO\nDebió negarse el reintegro pedido."
    revisar("avisa: voto particular", avisa(voto, "Debió negarse el reintegro pedido", "salvamento"))
    revisar("no avisa voto en el cuerpo", not avisa(voto, "Procede el reintegro del trabajador", "salvamento"))
    revisar("avisa: solo coincide sin tildes", avisa(texto, "situacion de debilidad manifiesta", "tildes"))
    revisar("no avisa tildes si coinciden", not avisa(texto, "situación de debilidad manifiesta", "tildes"))
    pagina = "SCLAJPT-10 V.00\n{n}\n\fRadicación n.° 12345\n\n"
    pdf = ("Texto uno.\n" + pagina.format(n=1) + "La Sala reitera que el empleador debe\n"
           + pagina.format(n=2) + "probar la causa objetiva del despido.\n" + pagina.format(n=3) + "Fin.\n")
    revisar("frase que cruza de página", verificar(quitar_saltos_de_pagina(pdf),
            "el empleador debe probar la causa objetiva")["encontrada"])
    corto = "La Sala reitera que el empleador debe\n\nSCLAJPT-10 V.00\n\n4\n\n\fRadicación n.° 08001-31-05-007\n\nprobar la causa."
    revisar("extracto de dos páginas", verificar(quitar_saltos_de_pagina(corto), "el empleador debe probar la causa")["encontrada"])
    pagina_web = ("<html><head><title>x</title></head><body><p>La <b>estabi</b>lidad&nbsp;ocupacional es "
                  "aplicaci&oacute;n directa</p></body></html>")
    revisar("página .htm", verificar(quitar_html(pagina_web), "estabilidad ocupacional es aplicación directa")["encontrada"])
    for codigo in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):
        revisar(f"codificación {codigo}", decodificar("aplicación año".encode(codigo)) == "aplicación año")
    revisar("guion suave y ligadura", verificar("La ﬁnali\u00addad de la norma es clara", "finalidad de la norma")["encontrada"])
    print("\nAutotest:", "OK" if fallos == 0 else f"{fallos} FALLAS")
    return 0 if fallos == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Verifica citas textuales contra el texto del fallo.")
    ap.add_argument("--texto", help="Archivo con el texto de la providencia.")
    ap.add_argument("--frase", action="append", default=[], help="Frase a verificar (repetible).")
    ap.add_argument("--frases", help="Archivo con una frase por línea.")
    ap.add_argument("--json", help="Ruta para guardar el informe en JSON.")
    ap.add_argument("--autotest", action="store_true", help="Corre las pruebas internas.")
    args = ap.parse_args()
    for salida in (sys.stdout, sys.stderr):   # en Windows, la salida redirigida no admite todos los signos
        if hasattr(salida, "reconfigure"):
            salida.reconfigure(encoding="utf-8")

    if args.autotest:
        return autotest()

    if not args.texto:
        ap.error("Falta --texto (archivo con el texto de la providencia).")

    try:
        texto = leer_providencia(args.texto)
    except (OSError, ValueError, zipfile.BadZipFile, ElementTree.ParseError) as e:
        print(f"No se pudo leer {args.texto}: {e}", file=sys.stderr)
        return 2
    if len(texto) < 2000:
        print("AVISO: el texto es muy corto para ser un fallo completo. ¿Se guardó entero?", file=sys.stderr)

    frases = list(args.frase)
    if args.frases:
        try:
            with open(args.frases, "rb") as fh:
                frases += [ln.strip() for ln in decodificar(fh.read()).splitlines() if ln.strip()]
        except OSError as e:
            print(f"No se pudo leer {args.frases}: {e}", file=sys.stderr)
            return 2

    if not frases:
        ap.error("No hay frases que verificar: usa --frase o --frases.")

    resultados = [verificar(texto, f) for f in frases]
    print(informe(resultados))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(resultados, fh, indent=2, ensure_ascii=False)
        print(f"\nJSON guardado en: {args.json}")

    return 0 if all(r.get("encontrada") for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
