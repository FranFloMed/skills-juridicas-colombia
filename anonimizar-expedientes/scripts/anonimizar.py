#!/usr/bin/env python3
"""Anonimiza (en rigor: seudonimiza) texto plano o .docx sin conexión a internet.

Solo biblioteca estándar. De un .docx lee el texto del XML y entrega TEXTO PLANO:
no modifica el Word, no ejecuta macros ni abre objetos incrustados.

En pantalla muestra solo etiquetas, conteos y números de línea. Los valores reales
quedan únicamente en la tabla de equivalencias.

Uso:
  anonimizar.py ENTRADA --nombres nombres.txt [--salida S] [--tabla T]
  anonimizar.py ENTRADA --persona "Nombre Apellido=DEMANDANTE" --termino "Empresa X=EMPRESA"
  anonimizar.py --revertir TEXTO --tabla T --salida S
  anonimizar.py --autotest

nombres.txt: una línea por persona, "Nombre completo=ETIQUETA". Para frases que solo
deben reemplazarse completas (empresa, cargo único, barrio): "~Frase=ETIQUETA".
"""
import argparse
import difflib
import json
import os
import re
import sys
import tempfile
import unicodedata
import zipfile
import zlib
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
MAX_XML = 30 * 1024 * 1024
MAX_TOTAL = 60 * 1024 * 1024
GUIONES = r"\-\u2010-\u2015\u2212"
INVISIBLES = r"[\u00ad\u034f\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]"
PARTICULAS = {"de", "del", "la", "las", "los", "da", "do", "san", "santa", "van", "von"}
ROLES = {"demandante", "demandado", "demandada", "accionante", "accionado", "victima", "cliente", "testigo",
         "empleador", "trabajador", "denunciante", "denunciado", "procesado"}

# Se imprime SIEMPRE: son fugas que el programa no puede ver.
NO_DETECTA = [
    "nombres, empresas o lugares que no escribiste en la lista (tampoco municipios ni departamentos)",
    "apodos, usuarios de redes o diminutivos que no se parezcan al nombre (escríbelos en la lista)",
    "cédulas, cuentas u otros números cortos sin su palabra clave, incluido el segundo de una lista",
    "números, correos o nombres escritos en letras o disfrazados («punto com», símbolos raros)",
    "datos indirectos: cargo, parentesco, profesión, fechas, cifras, hechos conocidos",
    "lo que esté en imágenes, firmas, sellos, fotos o escaneos",
]

NUM_DOC = r"\d{1,3}(?:[.,'’\s]\d{3}){1,3}|\d{5,11}"
NO = r"(?:\s*(?:n[úu]mero|n[úu]m\.?|nro\.?|no\.?|n\.\s?[°º]|n[º°]|№|[°º#:]))*\s*"
SEP = r"[\s./\-\u2010-\u2015\u2212]*"
NUM_VIA = r"\d{1,3}\s?[A-Za-z]?(?:\s?bis)?(?:\s(?:sur|norte|este|oeste))?"

# (tipo, patrón, grupo que se reemplaza). El orden importa: lo más específico primero.
PATRONES = [
    ("CORREO", r"[\w.%+\-]+@[\w.\-]+\.[^\W\d_]{2,}", 0),
    ("RADICADO", r"(?<!\d)\d{5}" + SEP + r"\d{2}" + SEP + r"\d{2}" + SEP + r"\d{3}" + SEP + r"\d{4}" + SEP + r"\d{5}" + SEP + r"\d{2}(?!\d)", 0),
    ("RADICADO", r"\b(?:rad\.|radicado|radicaci[óo]n)" + NO + r"(?!\d{4}-\d{2}-\d{2}\b)(\d[\d .\-\u2010-\u2015]{4,35}\d)", 1),
    ("NIT", r"\bNIT\b\.?" + NO + r"(\d{1,3}(?:[.,\s]?\d{3}){2,3}(?:\s?-\s?\d)?)", 1),
    ("NIT", r"(?<![\d.$])\d{3}\.\d{3}\.\d{3}\s?-\s?\d(?!\d)", 0),
    ("TARJETA_PROFESIONAL", r"(?:\bT\.\s?P\b\.?|\bTP\b\.?|\btarjeta profesional)" + NO + r"(\d[\d.]{3,8}\d)", 1),
    ("MATRICULA", r"(?:\b(?:matr[íi]culas?(?:\s+inmobiliarias?)?|folio(?:\s+de\s+matr[íi]cula(?:\s+inmobiliaria)?)?|FMI)\b|\bM\.\s?I\.)" + NO + r"(\d{2,3}[A-Za-z]?\s?-\s?\d{2,9})", 1),
    ("CUENTA", r"\bcuenta(?:\s+(?:bancaria|de ahorros?|corriente))?(?:\s+(?:de|del)\s+(?:banco\s+)?\w+|\s+[^\W\d_]+){0,2}" + NO + r"(\d[\d\- ]{4,22}\d)", 1),
    ("HISTORIA_CLINICA", r"\b(?:historia cl[íi]nica|HC\b)" + NO + r"([A-Za-z]{0,3}-?\d[\d.\-]{3,14}\d)", 1),
    ("DOCUMENTO", r"(?:\bC\.\s?C\.|\bCC\b|\bC\.\s?de\s?C\.|\bT\.\s?I\.|\bC\.\s?E\.|\bNUIP\b|\bc[ée]dulas?(?:\s+de\s+(?:ciudadan[íi]a|extranjer[íi]a))?|\btarjeta de identidad|\bdocumento(?:\s+de\s+identidad)?|\bregistro civil)" + NO + r"(" + NUM_DOC + r")(?![\d])", 1),
    ("DOCUMENTO", r"\bidentificad[oa]s?\s+con(?:\s+(?:el|la))?" + NO + r"(" + NUM_DOC + r")(?![\d])", 1),
    ("DOCUMENTO", r"\bpasaporte" + NO + r"([A-Z]{0,3}\d{5,10})", 1),
    ("PLACA", r"\bplacas?" + NO + r"([A-Za-z]{3}[\s\-]?\d{2}[0-9A-Za-z])\b", 1),
    ("DIRECCION", r"\b(?:calle|cll?\.?|carrera|cra\.?|cr\.?|kra?\.?|avenida|av\.?|diagonal|diag\.?|dg\.?|transversal|trans\.?|trv\.?|tv\.?|circular)\s*(?:" + NUM_VIA + r"(?:\s*(?:#|No\.?|N[º°]|n\.\s?[°º]|n[úu]mero)|\s)|#)\s*" + NUM_VIA + r"\s*[-–]\s*\d{1,3}(?:\s(?:sur|norte|este|oeste))?(?:,?\s*(?:apto?\.?|apartamento|oficina|of\.|interior|int\.|torre|casa|bloque)\s*[0-9A-Za-z\-]{1,6})*", 0),
    ("DIRECCION", r"\b(?:avenida|av\.?)(?:\s+[^\W\d_]+){1,3}\s*(?:#|No\.?|N[º°]|n[úu]mero)\s*" + NUM_VIA + r"\s*[-–]\s*\d{1,3}", 0),
    ("TELEFONO", r"(?<![\d.$\-])(?:\+57[\s\-]?)?(?:\(?(?:3\d{2}|60[1-8])\)?)[\s.\-]?\d{3}[\s.\-]?\d{4}(?![\d])(?!\.\d)", 0),
    ("TELEFONO", r"\b(?:tel[ée]fonos?|tel|celular|cel|m[óo]vil|whatsapp)\b(?:\s+fijo\b)?\.?" + NO + r"(\(?\+?\d[\d\s().\-]{5,18}\d)", 1),
]

# Se señalan para revisión humana; no se reemplazan.
DUDOSOS = [
    ("secuencia larga de dígitos sin reemplazar (documento, teléfono, cuenta, radicado o matrícula)", r"(?<![\d$])(?<!\$ )(?!\d{4}-\d{2}-\d{2}\b)\(?\+?\d(?:[ \t\n().,'’*·_\-\u2010-\u2015]{0,3}\d){6,}"),
    ("posible radicado", r"\b(?:19|20)\d{2}\s?[-–]\s?\d{3,6}\b"),
    ("correo o usuario de red sin reemplazar", r"(?i)\S*[ \t]?(?:@|＠|\barroba\b|\(at\)|\[at\])[ \t]*\n?[ \t]*\S+|\w+\(a\)\w+\.[a-z]{2,}"),
    ("dirección web o de red social", r"(?i)\b(?:https?://|www\.)\S+"),
    ("número de expediente, póliza, contrato, resolución, escritura o similar",
     r"(?i)\b(?:expediente|proceso|p[óo]liza|contrato|resoluci[óo]n|escritura(?:\s+p[úu]blica)?|chasis|motor|factura|ficha|extensi[óo]n|ext\.|PPT|pasaporte)\s*(?:No\.?|n[úu]mero|N[º°]|#|:)?\s*(?:[A-Z]{1,3}\s?)?\d[\dA-Za-z\-/.]{2,}"),
    ("posible número de serie (chasis, motor u otro)", r"\b(?=[A-Z0-9]*\d{3})(?=[A-Z0-9]*[A-Z]{2})[A-Z0-9]{11,}\b"),
    ("letras de otro alfabeto dentro de una palabra: un nombre puede pasar sin reemplazarse",
     r"\w*(?:[A-Za-z][\u0370-\u04ff]|[\u0370-\u04ff][A-Za-z])\w*"),
    ("número de casa o predio sin reemplazar", r"#\s?\d{1,3}\s?[A-Za-z]?\s?[-–]\s?\d{1,3}"),
    ("posible placa", r"\b(?:[A-Z]{3}[\s\-·]?\d{2}[0-9A-Z][A-Z]?|[A-Za-z]{3}-?\d{2}[0-9a-z])\b"),
    ("posible dirección o lugar", r"(?i)\b(?:calle|cll|cl|carrera|cra|kra|ak|ac|avenida|autopista|manzana|mz|vereda|predio|barrio|finca|conjunto|edificio|urbanizaci[óo]n|kil[óo]metro|km)\b\.?\s+[\wÁÉÍÓÚÑáéíóúñ]+"),
    ("fecha de nacimiento o edad", r"(?i)\bnaci(?:d[oa]|miento|ó)\b|\b\d{1,2}\s+años de edad\b|\b(?:de|tiene|con)\s+\d{1,3}\s+años\b"),
    ("dato de salud u otro dato sensible", r"(?i)\b(?:diagn[óo]stic\w*|VIH|embaraz\w*|discapacidad|incapacidad|psiqui[áa]tric\w*|sindica\w*|ind[íi]gena|abuso sexual|violencia|c[áa]ncer|enfermedad|paciente|religi[óo]n|orientaci[óo]n sexual)\b"),
    ("menor de edad", r"(?i)\b(?:menor|niñ[oa]s?|adolescente|hij[oa])\b"),
    ("cargo que puede identificar", r"(?i)\b(?:alcalde(?:sa)?|gerente general|rector[a]?|director[a]?|presidente|personer[oa]|notari[oa] [úu]nic[oa])\b"),
    ("posible nombre propio no indicado", r"\b(?:señora?|sr\.|sra\.|doctora?|dr\.|dra\.|joven|niñ[oa]|don|doña|profesor[a]?|ingenier[oa]|abogad[oa]|testigo)\s+[A-ZÁÉÍÓÚÑ][A-Za-záéíóúñÁÉÍÓÚÑ]+"),
]


def plegar(texto):
    """Minúsculas y sin tildes, un carácter por cada carácter (conserva posiciones)."""
    salida = []
    for c in texto:
        if c in "’‘´`ʼ":
            salida.append("'")
            continue
        base = unicodedata.normalize("NFD", c)[0].lower()
        salida.append(base if len(base) == 1 else c)
    return "".join(salida)


def leer_xml(z, nombre):
    if z.getinfo(nombre).file_size > MAX_XML:
        raise ValueError("Parte del documento demasiado grande: " + nombre)
    datos = z.read(nombre)
    if b"<!DOCTYPE" in datos or b"<!ENTITY" in datos or b"\x00" in datos:
        raise ValueError("XML con declaraciones no admitidas: " + nombre)
    return ET.fromstring(datos)


def texto_parte(raiz, avisos):
    parrafos, actual = [], []

    def recorrer(e):
        if e.tag in (W + "del", W + "moveFrom"):
            avisos.add("Hay control de cambios: el texto eliminado NO se incluyó. Bórralo también del original antes de compartirlo.")
            return
        if e.tag == MC + "Fallback":
            return
        if e.tag == W + "txbxContent":  # el cuadro de texto no parte el párrafo que lo ancla
            guardado = actual[:]
            actual.clear()
            for hijo in e:
                recorrer(hijo)
            actual[:] = guardado
            return
        if e.tag == W + "t":
            actual.append(e.text or "")
        elif e.tag in (W + "tab", W + "ptab"):
            actual.append("\t")
        elif e.tag in (W + "br", W + "cr"):
            actual.append("\n")
        elif e.tag == W + "noBreakHyphen":
            actual.append("-")
        for hijo in e:
            recorrer(hijo)
        if e.tag == W + "p" and e.find(W + "pPr/" + W + "rPr/" + W + "del") is None:
            parrafos.append("".join(actual))
            actual.clear()

    recorrer(raiz)
    if actual:
        parrafos.append("".join(actual))
    return "\n".join(parrafos)


def leer_docx(ruta):
    avisos = {"Salida en texto plano: el formato del Word no se conserva. El .docx original sigue intacto y con todos sus datos."}
    bloques = []
    with zipfile.ZipFile(ruta) as z:
        nombres = z.namelist()
        if "word/document.xml" not in nombres:
            raise ValueError("No parece un .docx (falta word/document.xml).")
        partes = ["word/document.xml"] + sorted(
            n for n in nombres if re.fullmatch(r"word/(header\d*|footer\d*|footnotes|endnotes|comments)\.xml", n))
        if sum(z.getinfo(n).file_size for n in partes) > MAX_TOTAL:
            raise ValueError("El documento es demasiado grande.")
        if leer_xml(z, "word/document.xml").tag != W + "document":
            raise ValueError("Formato de Word no admitido (¿Strict Open XML?). Guárdalo como .docx normal.")
        for n in partes:
            t = texto_parte(leer_xml(z, n), avisos)
            if t.strip():
                if n != "word/document.xml":
                    t = "--- %s ---\n%s" % (n[5:-4], t)
                bloques.append(t)
        if any(n.startswith("word/media/") for n in nombres):
            avisos.add("El Word tiene imágenes (firmas, sellos, fotos, escaneos): NO se leyeron. Revísalas a ojo.")
        if any(n.startswith(("word/embeddings/", "word/charts/", "word/diagrams/")) or n.endswith("vbaProject.bin") for n in nombres):
            avisos.add("El Word tiene objetos incrustados, gráficos, diagramas o macros: NO se leyeron ni se ejecutaron.")
        if any(n.startswith("docProps/") or n.startswith("customXml/") for n in nombres):
            avisos.add("El .docx original guarda propiedades y metadatos (autor, empresa, título). No pasan al texto, pero siguen en el original.")
    return "\n".join(bloques), avisos


def leer(ruta):
    ext = os.path.splitext(ruta)[1].lower()
    if ext == ".docx":
        return leer_docx(ruta)
    if ext not in ("", ".txt", ".md", ".docx"):
        raise ValueError("Formato no admitido (%s). Pásalo a texto plano o .docx y revisa el resultado." % ext)
    with open(ruta, "rb") as f:
        datos = f.read()
    if b"\x00" in datos:
        raise ValueError("El archivo no es texto plano.")
    try:
        return datos.decode("utf-8-sig"), set()
    except UnicodeDecodeError:
        return datos.decode("cp1252"), {"El archivo no estaba en UTF-8: se leyó como Windows-1252. Revisa tildes y eñes."}


class Tabla:
    def __init__(self):
        self.originales = {}   # etiqueta -> valor original
        self.claves = {}       # (tipo, clave normalizada) -> etiqueta
        self.contadores = {}
        self.conteo = {}

    def fija(self, etiqueta, original):
        marca = "[%s]" % etiqueta
        if marca in self.originales and plegar(self.originales[marca]) != plegar(original):
            raise ValueError("Dos entradas usan la etiqueta %s. Usa una distinta para cada persona o término." % marca)
        self.originales[marca] = original
        return marca

    def para(self, tipo, valor):
        clave = re.sub(r"[\s.\-]", "", plegar(valor))
        if (tipo, clave) not in self.claves:
            while True:
                self.contadores[tipo] = self.contadores.get(tipo, 0) + 1
                marca = "[%s_%d]" % (tipo, self.contadores[tipo])
                if marca not in self.originales:
                    break
            self.originales[marca] = valor
            self.claves[(tipo, clave)] = marca
        return self.claves[(tipo, clave)]


def parsear_entradas(lineas):
    personas, terminos = [], []
    n = 0
    for num, linea in enumerate(lineas, 1):
        linea = unicodedata.normalize("NFC", linea.strip())
        if not linea or linea.startswith("#"):
            continue
        frase = linea.startswith("~")
        nombre, _, etiqueta = linea.lstrip("~").partition("=")
        nombre = " ".join(nombre.split())
        etiqueta = etiqueta.strip()
        # Los mensajes NO repiten la línea: puede contener datos reales.
        if etiqueta and not re.fullmatch(r"[A-ZÁÉÍÓÚÑ0-9_]+", etiqueta):
            raise ValueError("Entrada %d: la etiqueta va después del «=», en MAYÚSCULAS y sin espacios "
                             "(Nombre completo=DEMANDANTE). ¿La escribiste al revés?" % num)
        if not frase and re.search(r"[:;()\[\]|/\"«»]", nombre):
            raise ValueError("Entrada %d: usa «=» para la etiqueta; el apodo o alias va en otra línea, "
                             "con su propia etiqueta." % num)
        if len(nombre) < 3:
            raise ValueError("Hay una entrada de nombre o término demasiado corta.")
        partes_nombre = {plegar(t) for t in re.split(r"\W+", nombre) if len(t) >= 3} - PARTICULAS
        if not frase and (plegar(nombre) in ROLES or partes_nombre & set(re.split(r"[\W_]+", plegar(etiqueta)))):
            raise ValueError("Entrada %d: la etiqueta debe ser un rol (DEMANDANTE), no el nombre; el orden es "
                             "Nombre completo=ETIQUETA." % num)
        n += 1
        etiqueta = re.sub(r"[^A-Z0-9_]", "_", plegar(etiqueta).upper()) or ("TERMINO_%d" % n if frase else "PERSONA_%d" % n)
        (terminos if frase else personas).append((nombre, etiqueta))
    return personas, terminos


def patron_frase(tokens):
    corte = r"(?:-[ \t]*\n[ \t]*)?"          # palabra partida al final de la línea
    union = r"[\s_" + GUIONES + r"]+"
    palabras = [corte.join(re.escape(c) for c in plegar(t)) for t in tokens]
    return r"(?<![^\W_])" + union.join(palabras) + r"(?![^\W_])"


def variantes(personas, terminos, tabla):
    """Devuelve lista de (patrón, marca, es_parcial_de_una_palabra), de más larga a más corta."""
    lista, parciales = [], {}
    for frase, etq in terminos:
        lista.append((patron_frase(frase.split()), tabla.fija(etq, frase), False))
    for nombre, etq in personas:
        marca = tabla.fija(etq, nombre)
        tokens = [t for t in re.split(r"[\s," + GUIONES + r"]+", nombre) if t]
        utiles = [t for t in tokens if plegar(t) not in PARTICULAS and len(t.strip(".")) >= 2]
        cadenas = {tuple(tokens)}
        for i in range(len(tokens)):
            for j in range(i + 2, len(tokens) + 1):
                sub = tokens[i:j]
                if sum(t in utiles for t in sub) >= 2:
                    cadenas.add(tuple(sub))
        for i, a in enumerate(utiles):          # nombre + apellido no contiguos y orden inverso
            for b in utiles[i + 1:]:
                cadenas.add((a, b))
                cadenas.add((b, a))
        cadenas.update((t,) for t in utiles)
        for c in cadenas:
            parciales.setdefault(tuple(plegar(t) for t in c), set()).add(marca)
    compartidos = 0
    for clave, marcas in parciales.items():
        if len(marcas) > 1:
            compartidos += 1
            marca = "[NOMBRE_COMPARTIDO_%d]" % compartidos
            tabla.originales[marca] = " ".join(clave)
        else:
            marca = next(iter(marcas))
        lista.append((patron_frase(clave), marca, len(clave) == 1))
    lista.sort(key=lambda x: (-x[0].count("]+"), -len(x[0])))
    return lista


def restos(texto, ocupado, personas, terminos):
    """Avisa de lo que se parece a un nombre indicado y quedó sin reemplazar. No reemplaza nada."""
    claves, iniciales = set(), []
    for nombre, _ in personas + terminos:
        partes = [t for t in re.split(r"\W+", plegar(nombre)) if t and t not in PARTICULAS]
        claves.update(t for t in partes if len(t) >= 3)
        iniciales.append("".join(t[0] for t in partes))
    libre = "".join("\n" if c == "\n" else " " if ocupado[i] else c for i, c in enumerate(plegar(texto)))
    hallados = []

    largas = [k for k in claves if len(k) >= 4]
    vistas = {}                                        # cada palabra distinta se compara una sola vez
    for m in re.finditer(r"[^\W\d_]{4,}", libre):
        palabra = m.group()
        if palabra not in vistas:
            vistas[palabra] = any(k in palabra or palabra[:4] == k[:4]
                                  or difflib.SequenceMatcher(None, palabra, k).ratio() >= 0.8 for k in largas)
        if vistas[palabra]:
            hallados.append((m.start(), "parecido a un nombre indicado (error de escritura, diminutivo o "
                             "palabras pegadas)", texto[m.start():m.end()]))

    for linea in re.finditer(r"[^\n]+", libre):      # nombre partido por espacios o símbolos
        sin_marcas = re.sub(r"<[^<>\n]{0,20}>", lambda m: " " * len(m.group()), linea.group())
        letras = [(linea.start() + i, c) for i, c in enumerate(sin_marcas) if c.isalnum()]
        junto = "".join(c for _, c in letras)
        for k in claves:
            for hallazgo in re.finditer(re.escape(k), junto) if len(k) >= 5 else ():
                i = hallazgo.start()
                ini, fin = letras[i][0], letras[i + len(k) - 1][0] + 1
                if fin - ini > len(k):
                    hallados.append((ini, "nombre indicado partido por espacios o símbolos", texto[ini:fin]))

    for m in re.finditer(r"(?<![^\W_])(?:[A-ZÁÉÍÓÚÑ]\.[ \t]?){2,}", texto):
        sigla = re.sub(r"[^a-z]", "", plegar(m.group()))
        if not any(ocupado[m.start():m.end()]) and any(sigla in i for i in iniciales):
            hallados.append((m.start(), "iniciales de un nombre indicado", m.group().strip()))
    return hallados


def anonimizar(texto, personas, terminos):
    texto = re.sub(INVISIBLES, "", unicodedata.normalize("NFC", texto))
    tabla = Tabla()
    nombres = variantes(personas, terminos, tabla)
    ocupado = bytearray(len(texto))
    cambios = []

    def tomar(ini, fin, marca):
        if not any(ocupado[ini:fin]):
            ocupado[ini:fin] = b"\x01" * (fin - ini)
            cambios.append((ini, fin, marca))
            return True
        return False

    doblado = plegar(texto)
    for frase, etq in terminos:
        for m in re.finditer(patron_frase(frase.split()), doblado):
            tomar(*m.span(), tabla.fija(etq, frase))

    for tipo, patron, grupo in PATRONES:
        for m in re.finditer(patron, texto, re.IGNORECASE):
            ini, fin = m.span(grupo)
            if any(ocupado[ini:fin]) or re.search(r"\$\s*$", texto[max(0, ini - 3):ini]) \
                    or re.match(r"\s*(?:pesos|COP\b|M/CTE)", texto[fin:fin + 10], re.IGNORECASE):
                continue
            tomar(ini, fin, tabla.para(tipo, texto[ini:fin]))

    dudosos = []
    for patron, marca, una in nombres:
        for m in re.finditer(patron, doblado):
            ini, fin = m.span()
            if una and not texto[ini].isupper():
                dudosos.append((ini, "palabra igual a parte de un nombre, escrita en minúscula", texto[ini:fin]))
                continue
            tomar(ini, fin, marca)

    # Lo ya reemplazado se tapa antes de buscar: así un aviso no se pierde por tocar el dato vecino.
    visible = "".join("\x00" if ocupado[i] and c != "\n" else c for i, c in enumerate(texto))
    for motivo, patron in DUDOSOS:
        for m in re.finditer(patron, visible):
            if not all(ocupado[m.start():m.end()]):
                dudosos.append((m.start(), motivo, texto[m.start():m.end()]))

    dudosos += restos(texto, ocupado, personas, terminos)

    partes, ultimo = [], 0
    for ini, fin, marca in sorted(cambios):
        partes += [texto[ultimo:ini], marca]
        ultimo = fin
        tabla.conteo[marca] = tabla.conteo.get(marca, 0) + 1
    partes.append(texto[ultimo:])

    vistos, informe = set(), []
    for pos, motivo, valor in sorted(dudosos):
        if not all(ocupado[pos:pos + len(valor)]) and (pos, motivo) not in vistos:
            vistos.add((pos, motivo))
            informe.append({"linea": texto.count("\n", 0, pos) + 1, "motivo": motivo, "texto": valor})
    for nombre, etq in personas + terminos:
        if "[%s]" % etq not in tabla.conteo:
            informe.append({"linea": 0, "motivo": "la entrada [%s] no apareció completa ni en parte con esa etiqueta: revisa la grafía" % etq, "texto": nombre})
    return "".join(partes), tabla, informe


def escribir(ruta, contenido, sobrescribir):
    banderas = os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if sobrescribir else os.O_EXCL)
    banderas |= getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(ruta, banderas, 0o600)
    try:
        os.chmod(ruta, 0o600)
    except OSError:
        pass
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(contenido)


def revertir(texto, originales):
    return re.sub(r"\[[A-Z0-9_]+\]", lambda m: originales.get(m.group(), m.group()), texto)


def ejecutar(a):
    if a.revertir:
        if not a.tabla or not a.salida:
            raise ValueError("Para revertir se necesitan --tabla y --salida.")
        if os.path.exists(a.salida) and any(os.path.samefile(a.salida, r) for r in (a.revertir, a.tabla)):
            raise ValueError("La salida no puede ser el texto de entrada ni la tabla.")
        texto, _ = leer(a.revertir)
        with open(a.tabla, encoding="utf-8") as f:
            originales = json.load(f)["equivalencias"]
        escribir(a.salida, revertir(texto, originales), a.sobrescribir)
        faltan = sorted(set(re.findall(r"\[[A-Z0-9_]+\]", texto)) - set(originales))
        print("Texto revertido guardado. Etiquetas sin equivalencia: %s" % (", ".join(faltan) or "ninguna"))
        print("Se restituye una sola forma de cada dato (p. ej. el nombre completo donde decía solo el apellido): revisa.")
        return
    if not a.entrada:
        raise ValueError("Falta el archivo de entrada.")
    lineas = list(a.persona) + ["~" + t for t in a.termino]
    if a.nombres:
        with open(a.nombres, encoding="utf-8-sig") as f:
            lineas += f.read().splitlines()
    personas, terminos = parsear_entradas(lineas)
    texto, avisos = leer(a.entrada)
    carpeta = os.path.dirname(os.path.abspath(a.entrada))
    salida = a.salida or os.path.join(carpeta, "anonimizado.txt")
    ruta_tabla = a.tabla or os.path.join(carpeta, "equivalencias-NO-COMPARTIR.json")
    rutas = [os.path.realpath(r) for r in (a.entrada, salida, ruta_tabla)]
    if len(set(rutas)) != 3:
        raise ValueError("Entrada, salida y tabla deben ser archivos distintos.")
    for r in (salida, ruta_tabla):
        if os.path.exists(r) and any(os.path.samefile(r, x) for x in (a.entrada, a.nombres) if x):
            raise ValueError("No se puede escribir sobre la entrada ni sobre la lista de nombres.")
    if not a.sobrescribir:
        for r in (salida, ruta_tabla):
            if os.path.lexists(r):
                raise ValueError("Ya existe un archivo de salida. Usa otras rutas o --sobrescribir: " + r)
    nuevo, tabla, informe = anonimizar(texto, personas, terminos)
    escribir(ruta_tabla, json.dumps({
        "aviso": "Contiene datos reales. No lo envíes a ninguna IA ni junto al texto anonimizado.",
        "equivalencias": tabla.originales, "revisar": informe}, ensure_ascii=False, indent=2), a.sobrescribir)
    escribir(salida, nuevo, a.sobrescribir)
    print("Texto:  " + salida)
    print("Tabla (datos reales, NO compartir): " + ruta_tabla)
    print("\nReemplazos:")
    for marca, n in sorted(tabla.conteo.items()):
        print("  %-28s %d" % (marca, n))
    if not tabla.conteo:
        print("  ninguno")
    if not personas:
        print("\nATENCIÓN: no indicaste nombres. Los nombres de personas NO se reemplazaron.")
    print("\nPara revisar (el texto exacto está en la tabla, campo 'revisar'):")
    for d in informe:
        print("  línea %s: %s" % (d["linea"] or "-", d["motivo"]))
    for av in sorted(avisos):
        print("AVISO: " + av)
    print("\nEL PROGRAMA NO DETECTA:")
    for punto in NO_DETECTA:
        print("  - " + punto)
    print("\nEsto NO garantiza el anonimato. Una persona debe leer el texto COMPLETO antes de subirlo a una IA "
          "o compartirlo, aunque la lista «revisar» salga vacía.")


def autotest():
    fallos = []

    def check(cond, que):
        if not cond:
            fallos.append(que)

    texto = (
        "La señora ZUTANA PRUEBA DE EJEMPLO, C.C. No. 1.000.000.000, vive en la Carrera 0 # 00-00, apto 101.\n"
        "Zutana Prueba, zutaná prueba y la señora Ejemplo. Correo: zutana@ejemplo.invalid. Cel. 300 000 0000.\n"
        "Radicado 00000-00-00-000-0000-00000-00 y 00000000000000000000000. NIT 900.000.000-0.\n"
        "Matrícula inmobiliaria No. 000-000000. Placa AAA000. Cuenta de ahorros No. 0000000000.\n"
        "Historia clínica 0000000. T.P. 000000.\n"
        "La Ley 1581 de 2012, artículo 5, y la Ley 1123 de 2007 art. 34. Sentencia T-323 de 2024.\n"
        "Fecha: 24 de diciembre de 2026 (24/12/2026). Valor: $ 3.000.000.000 y 1.500.000 pesos.\n"
        "Decreto 2591 de 1991. Cuantía $1.000.000.000, saldo 2.000.000.000 COP.\n")
    p, t = parsear_entradas(["Zutana Prueba de Ejemplo=DEMANDANTE"])
    nuevo, tabla, informe = anonimizar(texto, p, t)
    for dato in ("ZUTANA", "Zutana", "zutaná", "Ejemplo.", "No. 1.000.000.000", "Carrera 0", "apto 101", "@ejemplo", "300 000 0000",
                 "00000-00-00", "00000000000000000000000", "900.000.000", "000-000000", "AAA000", "0000000000.", "0000000.", "T.P. 000000"):
        check(dato not in nuevo, "quedó sin reemplazar: " + dato)
    for intacto in ("Ley 1581 de 2012, artículo 5", "Ley 1123 de 2007 art. 34", "T-323 de 2024", "24 de diciembre de 2026",
                    "24/12/2026", "$ 3.000.000.000", "1.500.000 pesos", "Decreto 2591 de 1991", "$1.000.000.000", "2.000.000.000 COP"):
        check(intacto in nuevo, "falso positivo: " + intacto)
    check(nuevo.count("[DEMANDANTE]") >= 4, "etiqueta de persona no consistente")
    check("[RADICADO_1]" in nuevo and "[RADICADO_2]" not in nuevo, "mismo radicado, distinta etiqueta")
    check("ZUTANA" not in revertir("x", tabla.originales), "reversión alteró texto")
    check(revertir("[DOCUMENTO_1]", tabla.originales) == "1.000.000.000", "reversión de documento")
    p2, _ = parsear_entradas(["Ana Ficticia Comun=A", "Beto Ficticio Comun=B"])
    n2 = anonimizar("Comun firmó. Ana Ficticia Comun también.", p2, [])[0]
    check("[NOMBRE_COMPARTIDO_1]" in n2 and "[A]" in n2, "apellido compartido")
    p3, t3 = parsear_entradas(["Zutana Gómez-Ejemplo=D"])
    for caso in ("Zutana Gomez Ejemplo", "Gómez–Ejemplo", "Ejem-\nplo", "Zutana_Ejemplo.pdf", "Ejem\u00adplo",
                 "cédula No. 1'000.000.000", "Tel: (300) 000-0000", "Kra. 0 # 00-00", "FMI 50C-000000"):
        check(anonimizar(caso, p3, t3)[0] != caso, "fuga: " + caso)
    for caso in ("900000000-0", "00000–00–00–000", "juan @ ejemplo.invalid"):
        check(any(d["linea"] for d in anonimizar(caso, p3, t3)[2]), "fuga sin aviso: " + caso)
    for caso in ("Circular 002-2024", "AC 1234-2025", "salario fijo: 1.423.500"):
        check(anonimizar(caso, p3, t3)[0] == caso, "falso positivo: " + caso)
    try:
        parsear_entradas(["DEMANDANTE=Zutana Ejemplo"])
        check(False, "aceptó una entrada al revés")
    except ValueError:
        pass
    for caso in ("C.C. 1.000.000.000\n20.000.000", "NIT 900.000.000-0 900000000-0", "cel 300 000 0000 @zuti99",
                 "C.C. 1.000.000.000 - 20000000", "Zutana Gómez @ ejemplo.invalid", "juan@\nejemplo.invalid"):
        check(any(d["linea"] for d in anonimizar(caso, p3, t3)[2]), "fuga sin aviso junto a un reemplazo: " + caso)
    for mala in ("Zutana Ejemplo: DEMANDANTE", "Zutana Ejemplo (alias Zuti)=D", "Zutana Ejemplo=ZUTANA_EJEMPLO"):
        try:
            parsear_entradas([mala])
            check(False, "aceptó una entrada mal escrita")
        except ValueError:
            pass
    for caso in ("Zutanita firmó", "Zuta na firmó", "Zutama firmó", "Z. G. E. firmó", "Zutаna", "fulano[at]ejemplo.invalid",
                 "póliza 0000-0", "placa AAA·000"):
        check(any(d["linea"] for d in anonimizar(caso, p3, t3)[2]), "sin aviso: " + caso)
    with tempfile.TemporaryDirectory() as d:
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        ruta = os.path.join(d, "c8.docx")
        with zipfile.ZipFile(ruta, "w") as z:
            z.writestr("word/document.xml", "<w:document %s><w:body>"
                       "<w:p><w:r><w:t>Zuta</w:t></w:r><w:r><w:txbxContent><w:p><w:r><w:t>caja</w:t></w:r></w:p></w:txbxContent></w:r>"
                       "<w:r><w:t>na</w:t></w:r></w:p>"
                       "<w:p><w:pPr><w:rPr><w:del/></w:rPr></w:pPr><w:r><w:t>Ejem</w:t></w:r></w:p><w:p><w:r><w:t>plo</w:t></w:r></w:p>"
                       "<w:p><w:r><w:t>Perencejo</w:t></w:r><w:r><w:ptab/></w:r><w:r><w:t>Inventado</w:t></w:r></w:p>"
                       "</w:body></w:document>" % ns)
        txt, _ = leer(ruta)
        for dato in ("Zutana", "Ejemplo", "Perencejo\tInventado"):
            check(dato in txt, "docx partió el texto: " + dato)
    with tempfile.TemporaryDirectory() as d:
        ruta = os.path.join(d, "p.docx")
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        with zipfile.ZipFile(ruta, "w") as z:
            z.writestr("word/document.xml", "<w:document %s><w:body><w:p><w:r><w:t>Zuta</w:t></w:r><w:r><w:t>na Prueba</w:t></w:r>"
                       "<w:del><w:r><w:delText>BORRADO</w:delText></w:r></w:del></w:p></w:body></w:document>" % ns)
            z.writestr("word/header1.xml", "<w:hdr %s><w:p><w:r><w:t>C.C. 1000000000</w:t></w:r></w:p></w:hdr>" % ns)
        txt, _ = leer(ruta)
        check("Zutana Prueba" in txt and "1000000000" in txt and "BORRADO" not in txt, "lectura de docx")
        with zipfile.ZipFile(ruta, "w") as z:
            z.writestr("word/document.xml", '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>')
        try:
            leer(ruta)
            check(False, "aceptó XML con DOCTYPE")
        except ValueError:
            pass
        s = os.path.join(d, "s.txt")
        escribir(s, "x", False)
        if os.name == "posix":
            check(os.stat(s).st_mode & 0o777 == 0o600, "permisos")
        try:
            escribir(s, "y", False)
            check(False, "sobrescribió sin permiso")
        except FileExistsError:
            pass
    if fallos:
        print("AUTOTEST FALLÓ:\n  " + "\n  ".join(fallos))
        return 1
    print("AUTOTEST correcto.")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Reemplaza datos identificadores por etiquetas, sin internet.")
    ap.add_argument("entrada", nargs="?")
    ap.add_argument("--nombres", help="archivo con una entrada por línea")
    ap.add_argument("--persona", action="append", default=[], help="'Nombre completo=ETIQUETA'")
    ap.add_argument("--termino", action="append", default=[], help="'Frase exacta=ETIQUETA'")
    ap.add_argument("--salida")
    ap.add_argument("--tabla")
    ap.add_argument("--revertir", metavar="TEXTO")
    ap.add_argument("--sobrescribir", action="store_true")
    ap.add_argument("--autotest", action="store_true")
    a = ap.parse_args()
    if a.autotest:
        return autotest()
    try:
        ejecutar(a)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError, zlib.error,
            zipfile.BadZipFile, ET.ParseError, RuntimeError, MemoryError) as e:
        print("Error: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
