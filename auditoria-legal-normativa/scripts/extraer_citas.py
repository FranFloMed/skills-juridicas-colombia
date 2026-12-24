#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extractor de citas normativas, jurisprudenciales, cifras y fechas de un escrito jurídico.

PARA QUÉ
--------
La auditoría empieza por saber QUÉ hay que verificar. Leer el documento "con cuidado" no
es un método: se salta citas, sobre todo las que aparecen una sola vez en un pie de página.
Este script produce un inventario deduplicado, con número de línea, para que nada de lo que
encuentra quede sin resolver. Es un apoyo, no reemplaza la lectura completa: no ve imágenes,
citas sin número («la sentencia de unificación de 2017») ni formas de citar inusuales.

Lo que el script NO hace: decir si la cita es verdadera. Eso exige abrir la fuente oficial.
El script entrega la lista de trabajo; el trabajo lo haces tú.

FORMATOS
--------
.txt, .md y .docx (cuerpo, tablas, notas al pie, notas finales, encabezados y pies). Un PDF se
convierte antes a texto. Sin dependencias: solo la biblioteca estándar. No se conecta a internet.

USO
---
  python3 extraer_citas.py --archivo demanda.md
  python3 extraer_citas.py --archivo concepto.docx --csv inventario.csv --json inventario.json
  python3 extraer_citas.py --autotest
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import zipfile
from collections import OrderedDict
from xml.etree import ElementTree

# --------------------------------------------------------------------------
# Patrones. Se escriben anchos a propósito: un falso positivo cuesta 10 segundos
# de descarte; un falso negativo cuesta una cita falsa radicada.
# --------------------------------------------------------------------------

MES = (r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|se[pt]+iembre|octubre|noviembre|diciembre"
       r"|(?:ene|feb|mar|abr|may|jun|jul|ago|sep|sept|oct|nov|dic)\b\.?)")
DIA = r"\d{1,2}\s*[°º]?"
# «9 de agosto de 2001», «agosto 9 de 2001», «10 may. 2023»
FECHA = rf"(?:{DIA}\s*(?:de\s+)?{MES}|{MES}\s+{DIA})\s*,?\s*(?:(?:de|del)\s+)?(?:año\s+)?\d{{4}}\b"
# Lo que une un número con su año: «/17», «-2023», «(2001)», «, 2001», «de 2020», «del año 1993»,
# «del 25 de junio de 2025».
ANIO = (rf"(?:\s*/\s*\d{{2,4}}\b|\s*-\s*\d{{4}}\b|\s*\(\s*\d{{4}}\s*\)|\s*,\s*\d{{4}}\b"
        rf"|\s*,?\s+(?:de|del)\s+(?:fecha\s+|año\s+)?(?:{FECHA}|\d{{4}}\b|\d{{2}}\b(?!\s+de)))")
NRO = r"(?:n[uú]mero\s+|N[o°º.]+\s*)?"
N = r"(?:\d{1,2}\.\d{3}|\d{1,4})\b"
LISTA = rf"{N}(?:\s*(?:,|y|e)\s*{N}(?!\s*(?:°|º)))*"      # «2663 y 3743 de 1950»
MAS = rf"(?:\s*(?:,|y|e)\s*(?:la\s+|el\s+)?{N}{ANIO})*"      # «100 de 1993 y 797 de 2003»
ART = r"\d{1,4}(?:\.\d{1,3}){0,6}[°º]?(?:\s?[A-Z]\b(?!\.))?"
I = re.IGNORECASE

# El orden importa: lo ya capturado no vuelve a capturarse. Decreto va antes que ley para que
# «Decreto Ley 2663» no se lea como «Ley 2663».
PATRONES = OrderedDict([
    # Radicado judicial de 23 dígitos: 5-2-2-3-4-5-2, con o sin separadores.
    ("radicado",
     re.compile(r"\b\d{5}[-\s]?\d{2}[-\s]?\d{2}[-\s]?\d{3}[-\s]?\d{4}[-\s]?\d{5}(?:[-\s]?\d{2})?\b")),

    ("sentencia_corte_constitucional",
     re.compile(rf"\b(?:(?:C|SU|T|A)\s*-\s*|SU\.?\s*|(?<=sentencia )[CT]\s*|Auto\s+(?:A\s*-?\s*)?)\d{{1,4}}[A-Z]?"
                rf"(?:{ANIO}|-\d{{2}}\b(?!-))"
                r"|\b(?:C|SU|T)\s*-\s*\d{3,4}[A-Z]?\b", I)),

    ("providencia_corte_suprema",
     re.compile(rf"\b(?:SL|SC|SP|STL|STC|STP|AL|AC|AP|APL|AHL)\s*-?\s*(?:\d{{1,2}}\.\d{{3}}|\d{{1,5}})"
                rf"(?:{ANIO}|\s*,\s*{FECHA})(?:\s*(?:,|y)\s*\d{{3,5}}-\d{{4}}\b)*"
                r"|\b(?:SL|SC|SP|STL|STC|STP)\d{3,5}\b", I)),

    # Unificaciones del Consejo de Estado (CE-SUJ-...) y la mención expresa de la corporación.
    ("consejo_de_estado", re.compile(r"\bCE-SUJ[-\w]*|\bConsejo de Estado\b", I)),

    ("radicado_casacion",
     re.compile(r"\b(?:rad(?:icado|icación|\.)?|exp(?:ediente|\.)?)\s*(?:n[.°º]*\s*|No\.\s*)?"
                r"(?:[DTR]-?\s?)?\d[\d.]{3,9}\b(?!-)", I)),

    ("decreto",
     re.compile(r"\b(?:Decretos?(?:[\s-]+(?:Ley|Legislativo|Único(?:\s+Reglamentario)?|Reglamentario))?"
                rf"|D\.?\s?L\.?|Dto\.?|DUR)\s+{NRO}{LISTA}{ANIO}{MAS}|\bD\.\s*{N}\s*/\s*\d{{2,4}}\b", I)),

    ("ley",
     re.compile(rf"\bLey(?:es)?\s+(?:Estatutaria\s+|Orgánica\s+)?{NRO}{LISTA}{ANIO}{MAS}"
                rf"|\bL\.\s*{N}\s*(?:/\s*\d{{2,4}}\b|de\s+\d{{4}}\b)", I)),

    ("acto_legislativo", re.compile(rf"\bActo\s+Legislativo\s+{NRO}\d{{1,2}}{ANIO}", I)),

    ("resolucion_circular_acuerdo",
     re.compile(r"\b(?:Resoluci[óo]n(?:es)?|Circular|Acuerdo|Concepto)\s+(?:(?:Externa|Interna|Conjunta|Unificada)\s+)?"
                rf"{NRO}(?:[A-Z]{{2,6}}\d{{2}}-)?\d{{1,6}}{ANIO}", I)),

    # Sin ignorar mayúsculas: el sufijo «26A» es mayúscula; una «y» o una «a» son conectores.
    ("articulo",
     re.compile(rf"(?i:\b(?:art[íi]culos?|arts?\.))\s*{ART}"
                rf"(?:\s*(?:[-,]|\by\b|\be\b|\bal?\b)\s*(?:el\s+)?{ART}(?!\s+de\s+\d)(?![\d%])(?!\s+(?:d[íi]as?|mes(?:es)?|a[ñn]os?|semanas?|horas?|salarios?)\b))*")),

    ("codigo",
     re.compile(r"\b(?:CST|CGP|CPACA|CPTSS|C\.?\s?S\.?\s?T\.?|C[óo]digo\s+"
                r"(?:Sustantivo\s+del\s+Trabajo|General\s+del\s+Proceso|Civil|de\s+Comercio|Penal))\b", I)),

    ("cifra_pesos",
     re.compile(r"(?:\$|\bCOP)\s?\d+(?:[.,']\d+)*(?:\s*(?:millones|mil|M)\b)?"
                r"|\b\d{1,3}(?:[.']\d{3})+(?:\s*(?:de\s+)?(?:pesos|COP)\b)?"
                r"|\b(?:[a-záéíóú]+\s+){1,4}(?:mil|mill[óo]n(?:es)?)\s+(?:[a-záéíóú]+\s+){0,6}pesos\b", I)),

    ("porcentaje", re.compile(r"\b\d{1,3}(?:[.,]\d{1,4})?\s?%|\b\d{1,3}(?:[.,]\d+)?\s+por\s+ciento\b", I)),

    ("fecha", re.compile(rf"\b{FECHA}|\b\d{{1,2}}\s*[-/]\s*\d{{1,2}}\s*[-/]\s*\d{{2,4}}\b|\b\d{{4}}-\d{{2}}-\d{{2}}\b", I)),

    ("plazo", re.compile(r"\b\d{1,4}\s*(?:\)\s*)?(?:días|meses|años|semanas|horas)\b", I)),
])

ETIQUETAS = {
    "sentencia_corte_constitucional": "Sentencia Corte Constitucional",
    "providencia_corte_suprema": "Providencia Corte Suprema",
    "consejo_de_estado": "Consejo de Estado",
    "radicado_casacion": "Radicado corto (casación, expediente)",
    "ley": "Ley",
    "decreto": "Decreto",
    "acto_legislativo": "Acto Legislativo",
    "resolucion_circular_acuerdo": "Resolución / Circular / Concepto",
    "articulo": "Artículo",
    "codigo": "Código",
    "radicado": "Radicado / expediente",
    "cifra_pesos": "Cifra en pesos",
    "porcentaje": "Porcentaje",
    "fecha": "Fecha",
    "plazo": "Plazo o cantidad de tiempo",
}

# Qué exige verificación externa obligatoria (lo demás es control interno)
EXIGE_FUENTE = {
    "sentencia_corte_constitucional", "providencia_corte_suprema", "consejo_de_estado",
    "ley", "decreto", "acto_legislativo", "resolucion_circular_acuerdo",
}


# Guiones tipográficos que Word y los PDF ponen en lugar del guion común.
GUIONES = {ord(c): "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"}


def normalizar_clave(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip().lower()


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SIGNOS = {W + "tab": " ", W + "br": " ", W + "noBreakHyphen": "-"}
PARTES_DOCX = re.compile(r"word/(document|footnotes|endnotes|comments|header\d*|footer\d*)\.xml$")


def leer_docx(ruta: str) -> list[str]:
    """Párrafos de todas las partes del Word. Las citas falsas suelen estar en las notas al pie."""
    lineas = []
    with zipfile.ZipFile(ruta) as z:
        partes = [n for n in z.namelist() if PARTES_DOCX.match(n)]
        for parte in sorted(partes, key=lambda n: (n != "word/document.xml", n)):
            raiz = ElementTree.fromstring(z.read(parte))
            # Word guarda dos veces los cuadros de texto; la segunda copia (Fallback) se descarta.
            for nodo in list(raiz.iter()):
                for hijo in [h for h in nodo if h.tag.endswith("}Fallback")]:
                    nodo.remove(hijo)
            for parrafo in raiz.iter(W + "p"):
                # El guion de no separación es una etiqueta, no un carácter: sin él «T-195» sería «T195».
                texto = "".join(t.text or "" if t.tag == W + "t" else SIGNOS[t.tag]
                                for t in parrafo.iter() if t.tag == W + "t" or t.tag in SIGNOS)
                if texto.strip():
                    lineas.append(texto)
    return lineas


def quitar_marcas_md(texto: str) -> str:
    """Quita la negrita y la cursiva de Markdown: «la Ley **361** de 1997» también es una cita."""
    return re.sub(r"(?<!\d)\*{1,3}|\*{1,3}(?!\d)|(?<!\w)_{1,3}|_{1,3}(?!\w)", "", texto)


def leer_documento(ruta: str) -> list[str]:
    if ruta.lower().endswith(".pdf"):
        raise ValueError("No leo PDF directamente. Conviértelo a texto (por ejemplo: pdftotext -layout "
                         "archivo.pdf) y revisa que no sea una imagen escaneada.")
    if ruta.lower().endswith(".docx"):
        return leer_docx(ruta)
    if not ruta.lower().endswith((".txt", ".md")):
        raise ValueError("Formato no admitido. Guarda el documento como .docx, .txt o .md.")
    with open(ruta, "r", encoding="utf-8", errors="replace") as fh:
        texto = fh.read()
    if "\ufffd" in texto:
        print("AVISO: el archivo no está en UTF-8 y algunas letras se perdieron («artículo» puede no verse). "
              "Guárdalo como .docx o como texto UTF-8 y vuelve a correrlo.", file=sys.stderr)
    return (quitar_marcas_md(texto) if ruta.lower().endswith(".md") else texto).splitlines()


def unir_cortes(lineas: list[str]) -> list[str]:
    """
    Devuelve una segunda lectura con cada línea pegada al comienzo de la siguiente, para detectar
    citas partidas por el salto de línea («Ley 361 de» / «1997»), frecuentes en textos de PDF.
    """
    return [a.rstrip() + " " + b.lstrip()[:40] if a.strip() and b.strip() else ""
            for a, b in zip(lineas, lineas[1:] + [""])]


def extraer(lineas: list[str]) -> list[dict]:
    """
    Recorre los patrones en el orden declarado y enmascara los tramos ya consumidos,
    de modo que un patrón posterior no vuelva a capturar un pedazo de una cita que ya
    fue clasificada. Sin esto, 'fecha' encuentra '31-05-012' dentro de un radicado y
    el inventario se llena de ruido que el auditor tiene que descartar a mano.
    """
    hallazgos: "OrderedDict[tuple[str, str], dict]" = OrderedDict()
    lineas = [x.translate(GUIONES) for x in lineas]
    pares = [(n, x, None) for n, x in enumerate(lineas, start=1)]
    pares += [(n, x, len(lineas[n - 1].rstrip())) for n, x in enumerate(unir_cortes(lineas), start=1) if x]
    for n, linea, corte in pares:
        consumido = [False] * len(linea)
        for tipo, patron in PATRONES.items():
            for m in patron.finditer(linea):
                ini, fin = m.span()
                if any(consumido[ini:fin]):
                    continue
                for k in range(ini, fin):
                    consumido[k] = True
                # En la segunda lectura solo interesan las citas que cruzan el corte.
                if corte is not None and not (ini < corte < fin):
                    continue
                texto = m.group(0).strip()
                clave = (tipo, normalizar_clave(texto))
                if clave in hallazgos:
                    hallazgos[clave]["ocurrencias"] += 1
                    if n not in hallazgos[clave]["lineas"]:
                        hallazgos[clave]["lineas"].append(n)
                else:
                    hallazgos[clave] = {
                        "tipo": tipo,
                        "etiqueta": ETIQUETAS[tipo],
                        "cita": texto,
                        "ocurrencias": 1,
                        "lineas": [n],
                        "exige_fuente_oficial": tipo in EXIGE_FUENTE,
                        "existe": "",
                        "vigente": "",
                        "dice_lo_que_se_le_atribuye": "",
                        "ratio_u_obiter": "",
                        "enlace": "",
                        "semaforo": "⚠️",
                    }
    return list(hallazgos.values())


def informe(hallazgos: list[dict]) -> str:
    por_tipo: "OrderedDict[str, list[dict]]" = OrderedDict()
    for h in hallazgos:
        por_tipo.setdefault(h["etiqueta"], []).append(h)

    lineas = ["=" * 78, "INVENTARIO DE CITAS Y DATOS A VERIFICAR", "=" * 78]
    pendientes = 0
    for etiqueta, items in por_tipo.items():
        marca = " [VERIFICACIÓN EXTERNA OBLIGATORIA]" if items[0]["exige_fuente_oficial"] else ""
        lineas.append(f"\n{etiqueta} ({len(items)}){marca}")
        lineas.append("-" * 78)
        for h in items:
            ubic = ", ".join(str(x) for x in h["lineas"][:8])
            extra = "…" if len(h["lineas"]) > 8 else ""
            lineas.append(f"  • {h['cita']}   (×{h['ocurrencias']}, línea {ubic}{extra})")
            if h["exige_fuente_oficial"]:
                pendientes += 1

    total = len(hallazgos)
    lineas += [
        "",
        "-" * 78,
        f"Entradas únicas: {total} | Que exigen fuente oficial: {pendientes}",
        "",
        "SIGUIENTE PASO: resolver una por una las entradas marcadas como verificación externa.",
        "Lee además el documento completo: el inventario no ve imágenes ni citas sin número.",
        "Ninguna puede quedar ⚠️ si el documento se va a radicar.",
        "Las cifras y fechas no exigen fuente externa, pero sí verificación aritmética y de",
        "consistencia cruzada entre cuerpo, tablas, anexos y pretensiones.",
    ]
    return "\n".join(lineas)


def autotest() -> int:
    """Muestra ficticia: combina formas de citar, no describe ningún caso."""
    muestra = [
        "Conforme al artículo 26 de la Ley 361 de 1997 y al art. 64 CST,",
        "según la sentencia SU-049/17, la T-195/22 y la SU449 de 2020, reiteradas en C-836/01.",
        "La Sala Laboral en SL1152-2023 y SL 2303 de 2025 fijó el estándar (rad. 90116).",
        "El Decreto Único Reglamentario 1072 de 2015, art. 2.2.1.1.7, y la Resolución 2646 de 2008.",
        "Se reclaman $12.345.000 y 1.000.000 pesos, el 100 % de lo debido,",
        "liquidados al 30 de junio de 2020, rad. 99999-99-99-999-2020-00001-00.",
        "Se reitera la Ley 361 de 1997 y la Ley 100/93, y también la Ley 1010",
        "de 2006. El Consejo de Estado coincide.",
    ]
    h = extraer(muestra)
    citas = {t: [x["cita"] for x in h if x["tipo"] == t] for t in PATRONES}
    fallas = []

    def igual(nombre, obtenido, esperado):
        bien = obtenido == esperado
        print(f"[{'OK' if bien else 'FALLA'}] {nombre}: {obtenido}")
        if not bien:
            print(f"        esperado: {esperado}")
            fallas.append(nombre)

    igual("Corte Constitucional", citas["sentencia_corte_constitucional"],
          ["SU-049/17", "T-195/22", "SU449 de 2020", "C-836/01"])
    igual("Corte Suprema", citas["providencia_corte_suprema"], ["SL1152-2023", "SL 2303 de 2025"])
    igual("Leyes, con forma corta y cita partida entre líneas", citas["ley"],
          ["Ley 361 de 1997", "Ley 100/93", "Ley 1010 de 2006"])
    igual("Repetición de la Ley 361", [x["ocurrencias"] for x in h if "361" in x["cita"]], [2])
    igual("Decreto con apellido", citas["decreto"], ["Decreto Único Reglamentario 1072 de 2015"])
    igual("Artículo con puntos", "art. 2.2.1.1.7" in citas["articulo"], True)
    igual("Cifras con y sin signo", citas["cifra_pesos"], ["$12.345.000", "1.000.000 pesos"])
    igual("Radicado completo", citas["radicado"], ["99999-99-99-999-2020-00001-00"])
    igual("Radicado corto", citas["radicado_casacion"], ["rad. 90116"])
    igual("Fechas, sin trozos de radicado", citas["fecha"], ["30 de junio de 2020"])
    # Formas de citar que una versión anterior omitía o cortaba.
    formas = [
        ("sentencia_corte_constitucional", "C-836 del 9 de agosto de 2001", None),
        ("sentencia_corte_constitucional", "C-836 (2001)", None), ("sentencia_corte_constitucional", "C-836, 2001", None),
        ("sentencia_corte_constitucional", "SU-049 del año 2017", None),
        ("sentencia_corte_constitucional", "T-001, T-002 y T-003 de 2020", ["T-001", "T-002", "T-003 de 2020"]),
        ("sentencia_corte_constitucional", "T\u2011195 de 2022", ["T-195 de 2022"]),
        ("providencia_corte_suprema", "SL 1152 del 10 de mayo de 2023", None),
        ("providencia_corte_suprema", "SL1152/2023", None), ("providencia_corte_suprema", "SL1.152-2023", None),
        ("providencia_corte_suprema", "STC-14.228-2021", None), ("providencia_corte_suprema", "APL2642-2017", None),
        ("providencia_corte_suprema", "SL1360-2018 y 1152-2023", None),
        ("sentencia_corte_constitucional", "C-836-01", None), ("sentencia_corte_constitucional", "SU.049 de 2017", None),
        ("sentencia_corte_constitucional", "Auto 004 de 2009", None),
        ("providencia_corte_suprema", "CSJ SL1360, 11 abr. 2018", ["SL1360, 11 abr. 2018"]),
        ("providencia_corte_suprema", "SL1360 y SL2303 de 2025", ["SL1360", "SL2303 de 2025"]),
        ("providencia_corte_suprema", "AHL1234-2020", None),
        ("decreto", "Decreto número 1072 de 2015", None), ("decreto", "Decretos 2663 y 3743 de 1950", None),
        ("decreto", "D. 1072/15", None), ("decreto", "Decreto-Ley 2663 de 1950", None),
        ("decreto", "Decreto 1072 del 26 de mayo de 2015", None),
        ("ley", "L. 361/97", None), ("ley", "Ley 100 del año 1993", None),
        ("ley", "Leyes 100 de 1993 y 797 de 2003", None), ("ley", "Ley 1437 de enero 18 de 2011", None),
        ("ley", "Ley 2466 del 25 de junio de 2025", None),
        ("resolucion_circular_acuerdo", "Resolución número 2646 del 17 de julio de 2008", None),
        ("resolucion_circular_acuerdo", "Acuerdo PSAA16-10554 de 2016", None),
        ("articulo", "artículos 64 y 65", None), ("articulo", "arts. 249 a 258", None),
        ("articulo", "artículo 26A", None), ("articulo", "artículos 1º, 2º y 3º", None),
        ("cifra_pesos", "$2000000", None), ("cifra_pesos", "COP 3.500.000", None),
        ("cifra_pesos", "3'500.000", None), ("cifra_pesos", "3.500.000", None),
        ("fecha", "1° de mayo de 2023", None), ("fecha", "agosto 9 de 2001", None), ("fecha", "10 may. 2023", None),
        ("plazo", "180 días", None),
    ]
    for tipo, texto, esperado in formas:
        obtenido = [(x["tipo"], x["cita"]) for x in extraer([f"Según lo dicho en {texto} por la entidad."])]
        igual(f"Forma «{texto}»", obtenido, [(tipo, x) for x in (esperado or [texto])])
    igual("Artículo seguido de «a favor»", [x["cita"] for x in extraer(["el artículo 26 a favor del trabajador"])],
          ["artículo 26"])

    igual("Artículo seguido de un plazo", [x["cita"] for x in extraer(["el artículo 64, 30 días de salario"])],
          ["artículo 64", "30 días"])

    for con_marcas in ("_Ley 361 de 1997_", "**Ley 361** de 1997", "la Ley **361** de 1997"):
        igual(f"Markdown «{con_marcas}»", [x["cita"] for x in extraer([quitar_marcas_md(con_marcas)])],
              ["Ley 361 de 1997"])

    igual("Markdown: el asterisco de multiplicar se conserva", quitar_marcas_md("$1.000.000*12"), "$1.000.000*12")
    igual("Consejo de Estado", citas["consejo_de_estado"], ["Consejo de Estado"])
    print("\nAutotest:", "OK" if not fallas else "FALLAS: " + " | ".join(fallas))
    return 1 if fallas else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Inventario de citas de un escrito jurídico.")
    ap.add_argument("--archivo", help="Documento a auditar (.md, .txt o .docx).")
    ap.add_argument("--csv", help="Ruta de salida CSV (plantilla de verificación).")
    ap.add_argument("--json", help="Ruta de salida JSON.")
    ap.add_argument("--autotest", action="store_true")
    args = ap.parse_args()

    if args.autotest:
        return autotest()
    if not args.archivo:
        ap.error("Falta --archivo.")

    try:
        lineas = leer_documento(args.archivo)
    except (OSError, ValueError, zipfile.BadZipFile, KeyError) as e:
        print(f"No se pudo leer {args.archivo}: {e}", file=sys.stderr)
        return 2
    if not lineas:
        print("No se pudo leer contenido del documento.", file=sys.stderr)
        return 2

    hallazgos = extraer(lineas)
    if not hallazgos:
        print("No se encontró ninguna cita ni cifra. Desconfía: revisa que el archivo tenga texto y no "
              "imágenes, y léelo completo antes de concluir que no cita nada.", file=sys.stderr)
    print(informe(hallazgos))

    if args.csv:
        campos = ["etiqueta", "cita", "ocurrencias", "lineas", "exige_fuente_oficial",
                  "existe", "vigente", "dice_lo_que_se_le_atribuye", "ratio_u_obiter",
                  "enlace", "semaforo"]
        with open(args.csv, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=campos, extrasaction="ignore")
            w.writeheader()
            for h in hallazgos:
                fila = dict(h)
                fila["lineas"] = ", ".join(str(x) for x in h["lineas"])
                w.writerow(fila)
        print(f"\nCSV de verificación guardado en: {args.csv}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(hallazgos, fh, indent=2, ensure_ascii=False)
        print(f"JSON guardado en: {args.json}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
