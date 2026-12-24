#!/usr/bin/env python3
"""Cuenta términos colombianos. Solo biblioteca estándar, sin conexión.

El programa cuenta; no decide cuál es el término, desde qué hecho corre ni si
hubo cierres. El resultado siempre lo revisa una persona.

Fuentes de cada regla: ../references/fuentes.md
"""
import argparse
import calendar
import contextlib
import io
import sys
from datetime import date, timedelta

DIA = timedelta(days=1)
NOMBRES_DIA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
ANIO_MIN, ANIO_MAX = 1984, 2100  # Ley 51 de 1983 rige desde su sanción (22-dic-1983)

AVISOS_FIJOS = [
    "CONFIRME los cierres extraordinarios, paros, suspensiones de términos (acuerdos del "
    "Consejo Superior o seccional de la Judicatura, actos de la entidad) y el horario del "
    "despacho: el programa solo conoce los que usted indique con --cierre.",
    "REVISIÓN HUMANA OBLIGATORIA: verifique el término, el hecho que lo inicia, la forma de "
    "notificación y la fecha resultante antes de confiar en ella. No deje el acto para el último día.",
]

# Suspensión de términos judiciales por el terremoto del 10-ago-2026 (ver ../references/calendario-judicial.md)
TERREMOTO_INICIO = date(2026, 8, 10)
TERREMOTO_VENTANA_FIN = date(2026, 10, 12)
_ANTES = ("OJO: es la fecha de reanudación MÁS TARDÍA posible. Los consejos seccionales podían reincorporar "
          "despachos antes; si el suyo volvió antes, el término vence ANTES de lo calculado. Confirme en el "
          "despacho; si volvió antes, repita sin --terremoto y con --cierre 2026-08-10:DÍA-ANTERIOR-A-LA-VUELTA.")
_NO_PRORROGA = "Suspensión hasta el 11-sep según PCSJA26-12567, sin nueva prórroga en PCSJA26-12589. " + _ANTES
_RISARALDA = ("Fecha de reanudación NO confirmada en fuente oficial (CSJRIA26-0082 y 0083): confirmar en el despacho. "
              "El PCSJA26-12589 había prorrogado hasta el 11-oct y dejó al seccional la reincorporación gradual.")
TERRITORIOS = {  # nombre: (primer día en que vuelven a correr, advertencia sobre su grado de verificación)
    "caldas": (date(2026, 9, 14), _NO_PRORROGA),
    "quindio": (date(2026, 9, 14), _NO_PRORROGA),
    "valle": (date(2026, 9, 14), _NO_PRORROGA),
    "risaralda-penal-laboral-administrativo": (date(2026, 9, 21), _RISARALDA),
    "risaralda-civil-familia": (date(2026, 9, 28), _RISARALDA),
    "choco": (date(2026, 10, 13), "Suspensión hasta el 11-oct según PCSJA26-12589; el 12 fue festivo. " + _ANTES),
    "tolima-cauca": (date(2026, 8, 14), "El PCSJA26-12589 confirma que el PCSJA26-12568 levantó la suspensión; la fecha "
                     "de reanudación (14-ago) NO está confirmada en fuente oficial: confirmar en el despacho."),
}


class EntradaInvalida(Exception):
    pass


# ---------------------------------------------------------------- calendario
def pascua(anio):
    """Domingo de Pascua (calendario gregoriano, algoritmo de Meeus/Jones/Butcher)."""
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return date(anio, mes, dia + 1)


def al_lunes(d):
    return d + timedelta(days=(7 - d.weekday()) % 7)


def festivos(anio, chiquinquira=True):
    """Festivos nacionales: {fecha: nombre}."""
    res = {}

    def poner(d, nombre):
        res[d] = f"{res[d]} y {nombre}" if d in res else nombre

    for m, d, n in [(1, 1, "Año Nuevo"), (5, 1, "1 de mayo"), (7, 20, "20 de julio"),
                    (8, 7, "7 de agosto"), (12, 8, "8 de diciembre"), (12, 25, "Navidad")]:
        poner(date(anio, m, d), n)
    trasladables = [(1, 6, "6 de enero"), (3, 19, "19 de marzo"), (6, 29, "29 de junio"),
                    (8, 15, "15 de agosto"), (10, 12, "12 de octubre"),
                    (11, 1, "1 de noviembre"), (11, 11, "11 de noviembre")]
    if chiquinquira and anio >= 2026:  # Ley 2578 de 2026, art. 6
        trasladables.append((7, 9, "Virgen de Chiquinquirá (Ley 2578 de 2026)"))
    for m, d, n in trasladables:
        original = date(anio, m, d)
        nuevo = al_lunes(original)
        poner(nuevo, n if nuevo == original else f"{n} (trasladado del {original:%d/%m})")
    p = pascua(anio)
    poner(p - 3 * DIA, "Jueves Santo")
    poner(p - 2 * DIA, "Viernes Santo")
    # Se calculan sobre la Pascua y ya caen en lunes (traslado de la Ley 51, art. 1 num. 2)
    poner(p + 43 * DIA, "Ascensión del Señor")
    poner(p + 64 * DIA, "Corpus Christi")
    poner(p + 71 * DIA, "Sagrado Corazón")
    return res


class Calendario:
    def __init__(self, modo="judicial", cierres=(), sabado_habil=False,
                 sin_vacancia=False, chiquinquira=True, terremoto=None):
        self.terremoto = terremoto
        self.modo = modo
        self.cierres = set(cierres)
        self.sabado_habil = sabado_habil
        self.sin_vacancia = sin_vacancia
        self.chiquinquira = chiquinquira
        self._cache = {}

    def motivo(self, d):
        """Por qué el día es inhábil, o None si es hábil."""
        if self.terremoto and TERREMOTO_INICIO <= d < TERRITORIOS[self.terremoto][0]:
            return f"suspensión de términos por el terremoto ({self.terremoto})"
        if d in self.cierres:
            return "cierre o suspensión indicados por el usuario"
        if self.modo == "garantias":  # Ley 906 art. 157: todos los días son hábiles
            return None
        if d.year not in self._cache:
            self._cache[d.year] = festivos(d.year, self.chiquinquira)
        motivos = []
        if d in self._cache[d.year]:
            motivos.append(f"festivo: {self._cache[d.year][d]}")
        if d.weekday() == 6:
            motivos.append("domingo")
        if d.weekday() == 5 and not self.sabado_habil:
            motivos.append("sábado sin atención")
        if self.modo == "judicial" and not self.sin_vacancia:
            if (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 10):
                motivos.append("vacancia judicial (20 dic a 10 ene)")
            p = pascua(d.year)
            if p - 6 * DIA <= d <= p:
                motivos.append("vacancia de Semana Santa")
        return "; ".join(motivos) or None

    def habil(self, d):
        return self.motivo(d) is None

    def siguiente_habil(self, d, excluidos=None):
        """Primer día hábil posterior a d."""
        for _ in range(800):
            d += DIA
            m = self.motivo(d)
            if m is None:
                return d
            if excluidos is not None:
                excluidos[d] = m
        raise EntradaInvalida("No hay días hábiles en más de dos años: revise los cierres indicados.")

    def prorrogar(self, d, excluidos=None):
        """d si es hábil; si no, el primer hábil siguiente."""
        m = self.motivo(d)
        if m is None:
            return d
        if excluidos is not None:
            excluidos[d] = m
        return self.siguiente_habil(d, excluidos)

    def anterior_habil(self, d):
        for _ in range(800):
            if self.habil(d):
                return d
            d -= DIA
        raise EntradaInvalida("No se encontró un día hábil anterior: revise los cierres.")


# ---------------------------------------------------------------- cómputo
def sumar_meses(d, meses):
    """Mismo día del mes de destino; si no existe, el último día de ese mes."""
    total = d.year * 12 + d.month - 1 + meses
    anio, mes = divmod(total, 12)
    mes += 1
    return date(anio, mes, min(d.day, calendar.monthrange(anio, mes)[1]))


def inicios(fecha, notificacion, cal):
    """Posibles primeros días: lista [(primer_dia, explicación, excluidos, surtido)].

    surtido es el día en que queda hecha la notificación: desde el siguiente
    corren los días calendario, los meses y los años. El primero de la lista es el conservador (el que vence antes).
    """
    ex = {}
    if notificacion in ("personal", "estado", "estrados", "conducta", "evento"):
        return [(cal.siguiente_habil(fecha, ex), f"hecho o notificación del {fecha:%d/%m/%Y}", ex, fecha)]
    if notificacion == "aviso":
        ex2 = {}
        a = cal.siguiente_habil(fecha + DIA, ex)
        n = cal.siguiente_habil(fecha, ex2)
        b = cal.siguiente_habil(n, ex2)
        res = [(a, f"aviso surtido al finalizar el {fecha + DIA:%d/%m/%Y} (día siguiente calendario)", ex, fecha + DIA)]
        if b != a:
            res.append((b, f"aviso surtido al finalizar el {n:%d/%m/%Y} (día siguiente hábil)", ex2, n))
        return res
    if notificacion == "mensaje-datos":
        d1 = cal.siguiente_habil(fecha, ex)
        d2 = cal.siguiente_habil(d1, ex)
        d3 = cal.siguiente_habil(d2, ex)
        ex2 = dict(ex)
        d4 = cal.siguiente_habil(d3, ex2)
        base = f"envío {fecha:%d/%m/%Y}; transcurren los días hábiles {d1:%d/%m/%Y} y {d2:%d/%m/%Y}"
        return [(d3, base + "; el término empieza al día hábil siguiente", ex, d2),
                (d4, base + f"; otra lectura: notificado el {d3:%d/%m/%Y}, el término empieza después", ex2, d3)]
    raise EntradaInvalida(f"Forma de notificación desconocida: {notificacion}")


def contar_dias_habiles(primer_dia, n, cal, excluidos):
    d = primer_dia
    cuenta = 1
    while cuenta < n:
        d = cal.siguiente_habil(d, excluidos)
        cuenta += 1
    return d


def calcular(fecha, unidad, n, cal, notificacion="evento", conciliacion=None, contencioso=False,
             prorroga=False, terremoto=None, tutela=False):
    """Devuelve dict con vence (principal), temprana, alternativas, excluidos, notas.

    Entre dos lecturas jurídicas la principal es la que vence antes, salvo en meses y
    años, donde sigue el texto del CGP art. 118; "temprana" es siempre la menor de todas.
    """
    limites = {"dias": 1000, "calendario": 3660, "meses": 600, "anios": 50}
    if unidad not in limites:
        raise EntradaInvalida("Unidad desconocida.")
    if not isinstance(n, int) or n < 1 or n > limites[unidad]:
        raise EntradaInvalida(f"La cantidad de {unidad} debe ser un entero entre 1 y {limites[unidad]}; llegó {n}.")
    if not ANIO_MIN <= fecha.year <= ANIO_MAX:
        raise EntradaInvalida(f"Año {fecha.year} fuera del rango admitido ({ANIO_MIN}-{ANIO_MAX}).")
    if conciliacion and unidad not in ("meses", "anios"):
        raise EntradaInvalida("La suspensión por conciliación solo se calcula en términos de meses o años.")
    if prorroga and not conciliacion:
        raise EntradaInvalida("--prorroga solo se usa junto con --conciliacion.")
    if notificacion == "mensaje-datos" and cal.modo == "administrativo":
        raise EntradaInvalida(
            "En sede administrativa no se suman los dos días de la Ley 2213: la notificación electrónica "
            "queda surtida cuando el interesado accede (CPACA art. 56). Use --notificacion personal con la "
            "fecha certificada del acceso, o revise la norma especial (por ejemplo, la tributaria).")
    if terremoto:
        if terremoto not in TERRITORIOS:
            raise EntradaInvalida(f"Territorio desconocido: {terremoto}. Use: {', '.join(TERRITORIOS)}.")
        if tutela:
            raise EntradaInvalida("La suspensión por el terremoto no se aplicó a tutela ni a hábeas corpus: "
                                  "quite --terremoto.")
        if cal.modo == "garantias":
            raise EntradaInvalida("La suspensión por el terremoto no se aplicó a control de garantías: quite --terremoto.")
        if cal.modo == "administrativo":
            raise EntradaInvalida("--terremoto es solo para términos judiciales. En sede administrativa revise el acto "
                                  "de la entidad y el Decreto Legislativo 1384 de 2026, art. 2; si la entidad suspendió "
                                  "términos, indique esos días con --cierre.")
    # La suspensión solo se descuenta de términos de días hábiles (CGP art. 118)
    cal_base = cal
    if terremoto and unidad == "dias":
        cal = Calendario(cal.modo, cal.cierres, cal.sabado_habil, cal.sin_vacancia, cal.chiquinquira, terremoto)
    notas, opciones = [], []  # opciones: (fecha, explicación, primer día, excluidos, rango)
    bases = inicios(fecha, notificacion, cal)

    for primer_dia, explicacion, ex, surtido in bases:
        ex = dict(ex)
        if unidad == "dias":
            v = contar_dias_habiles(primer_dia, n, cal, ex)
            opciones.append((v, explicacion, primer_dia, ex, 0))
        elif unidad == "calendario":
            # Corren desde el día siguiente a la notificación, sea hábil o no
            arranque = surtido + DIA
            v = arranque + timedelta(days=n - 1)
            opciones.append((v, explicacion, arranque, {k: m for k, m in ex.items() if k <= surtido}, 0))
        else:
            meses = n * (12 if unidad == "anios" else 1)
            arranque = surtido + DIA
            origen = "del hecho" if notificacion == "evento" else "de la notificación"
            base = f"hecho del {fecha:%d/%m/%Y}" if notificacion == "evento" else explicacion
            for ref, como, rango in [
                    (arranque, "mismo día en que empezó a correr (tenor del CGP art. 118)", 0),
                    (surtido, f"mismo número de día {origen} (otra lectura, más estricta)", 1)]:
                opciones.append((sumar_meses(ref, meses), f"{base}; {como}", arranque, {}, rango))

    if conciliacion:
        ini, fin = conciliacion
        if fin < ini:
            raise EntradaInvalida("La fecha final de la conciliación es anterior a la solicitud.")
        if ini <= fecha:
            raise EntradaInvalida("La solicitud de conciliación no puede ser anterior o igual al hecho que inicia el término.")
        tope = sumar_meses(ini, 3)
        fines = [(min(fin, tope), 0, "")]
        if contencioso:
            if fin > tope:
                notas.append(f"La suspensión se cortó el {tope:%d/%m/%Y}: tres meses (Ley 2220, art. 96).")
            if prorroga:
                notas.append("En conciliación ante el Ministerio Público la prórroga no suspende "
                             "(Ley 2220, art. 96): --prorroga no cambia el resultado.")
        elif prorroga:
            largo = min(fin, sumar_meses(ini, 6))
            if largo > fines[0][0]:
                fines.append((largo, 2, "; contando la prórroga del art. 60"))
            notas.append("Prórroga: el art. 56 de la Ley 2220 la menciona y a la vez dice que la suspensión es "
                         "improrrogable. La fecha principal cuenta máximo tres meses; la de la prórroga (hasta "
                         "tres más, art. 60) va como otra lectura.")
        elif fin > tope:
            notas.append(f"La suspensión se cortó el {tope:%d/%m/%Y}: tres meses (Ley 2220, art. 56, que además "
                         "la declara improrrogable). Si hubo prórroga escrita (art. 60), repita con --prorroga "
                         "para ver esa otra lectura.")
        nuevas, vencidas = [], []
        for v, como, arranque, ex, rango in opciones:
            # La solicitud presentada a tiempo puede ser en el último día, incluso prorrogado
            if ini > cal.prorrogar(v):
                vencidas.append(cal.prorrogar(v))
                continue
            resto = max((v - ini).days, 0)
            for hasta, extra, texto in fines:
                nuevas.append((hasta + timedelta(days=resto),
                               como + f"; faltaban {resto} días al pedir la conciliación" + texto,
                               arranque, ex, rango + extra))
                nuevas.append((hasta + timedelta(days=resto + 1),
                               como + f"; contando también el día de la solicitud ({resto + 1})" + texto,
                               arranque, ex, rango + extra))
        if not nuevas:
            raise EntradaInvalida("El término ya había vencido cuando se pidió la conciliación: no hay qué suspender.")
        if vencidas:
            notas.insert(0, f"ALERTA: en la lectura más estricta el término YA había vencido el "
                            f"{min(vencidas):%d/%m/%Y}, antes de pedir la conciliación. La fecha mostrada depende "
                            "de una lectura más amplia: evalúe la caducidad o prescripción antes de confiar en ella.")
        opciones = nuevas
        notas.append("La ley dice cuándo se suspende, no cómo contar lo que faltaba: aquí se cuentan días "
                     "calendario y, entre incluir o no el día de la solicitud, la principal es la más temprana.")

    finales = []
    for v, como, arranque, ex, rango in opciones:
        ex = dict(ex)
        nominal = v
        if unidad in ("meses", "anios"):
            v = cal.prorrogar(v, ex)
        finales.append((v, nominal, como, arranque, ex, rango))
    finales.sort(key=lambda x: (x[5], x[0], x[1]))
    v, nominal, como, arranque, ex, _ = finales[0]
    if max(x[0] for x in finales).year > ANIO_MAX:
        raise EntradaInvalida(f"El vencimiento cae después de {ANIO_MAX}, fuera del rango admitido.")
    temprana = min(x[0] for x in finales)
    alternativas = []
    for otra in sorted(finales[1:], key=lambda x: (x[0], x[5], x[1])):
        if otra[0] != v and otra[0] not in [a[0] for a in alternativas]:
            alternativas.append((otra[0], otra[2]))

    if unidad in ("meses", "anios"):
        notas.append("Meses y años: la fecha principal sigue el texto del CGP art. 118 (vencen el mismo día que "
                     "empezó a correr, o sea el siguiente al hecho o notificación, del mes o año que corresponda). "
                     "Hay quien toma el número del día del hecho o notificación, que vence antes. No hay aquí "
                     "jurisprudencia verificada que lo defina.")
    if unidad == "calendario" and not cal.habil(v):
        notas.append(f"El último día calendario ({v:%d/%m/%Y}) es inhábil ({cal.motivo(v)}). Si el término "
                     f"admite prórroga iría al {cal.prorrogar(v):%d/%m/%Y}; para no depender de eso, actúe "
                     f"a más tardar el {cal.anterior_habil(v):%d/%m/%Y}.")
    if notificacion == "mensaje-datos":
        notas.append("Mensaje de datos: el conteo supone acuse de recibo o acceso comprobado a más tardar al "
                     "cumplirse los dos días (Ley 2213, art. 8). Si fue después, repita con --notificacion "
                     "personal y --fecha del acuse o acceso. Si no consta, no use este resultado.")
    if notificacion == "aviso":
        notas.append("Aviso: compruebe la fecha de entrega en la constancia.")
    if notificacion in ("aviso", "conducta"):
        notas.append("Si el traslado de la demanda exige retirar copias (CGP art. 91), el término empieza "
                     "más tarde: no está incluido aquí.")
    if cal.modo == "judicial":
        d = date(arranque.year, 12, 17)
        if arranque <= d <= v:
            notas.append("El rango incluye un 17 de diciembre: confirme si el despacho cierra ese día "
                         "y, si cierra, agréguelo con --cierre.")
        if cal.sin_vacancia:
            notas.append("Se contó SIN vacancia colectiva (Ley 270, art. 146): confirme que su despacho "
                         "es de los exceptuados y si atiende en Semana Santa.")
    if cal.modo == "garantias":
        notas.append("Control de garantías: todos los días son hábiles (Ley 906, art. 157).")
    motivos = [m for x in finales for m in x[4].values()]
    if unidad == "calendario":
        motivos.append(cal.motivo(v) or "")
    if any("Chiquinquirá" in m for m in motivos):
        otro = Calendario(cal_base.modo, cal.cierres, cal.sabado_habil, cal.sin_vacancia, False)
        sin = calcular(fecha, unidad, n, otro, notificacion, conciliacion, contencioso, prorroga,
                       terremoto, tutela)["vence"]
        efecto = f"Sin ese festivo vencería el {sin:%d/%m/%Y}." if sin != v else "La fecha no cambia sin él."
        notas.append("El cálculo toca el festivo de la Virgen de Chiquinquirá (Ley 2578 de 2026), demandado "
                     f"ante la Corte Constitucional: confirme que sigue vigente. {efecto} Ante la duda, actúe "
                     "con la fecha más temprana.")
    ultima = max(x[0] for x in finales)
    toca = fecha <= TERREMOTO_VENTANA_FIN and ultima >= TERREMOTO_INICIO
    if terremoto:
        reanuda, advertencia = TERRITORIOS[terremoto]
        if unidad == "dias" and toca:
            notas.append(f"Terremoto ({terremoto}): no se contaron los días del {TERREMOTO_INICIO:%d/%m/%Y} al "
                         f"{reanuda - DIA:%d/%m/%Y}; vuelven a correr el {reanuda:%d/%m/%Y}. {advertencia}")
            if TERREMOTO_INICIO <= fecha < reanuda:
                notas.append("El hecho o la notificación cae dentro de la suspensión: confirme con el despacho "
                             "que se surtió válidamente y desde cuándo cuenta.")
        elif unidad != "dias" and toca:
            dentro = (" ALERTA DE FECHA: el vencimiento cae dentro de la suspensión y aquí NO se corrió."
                      if TERREMOTO_INICIO <= temprana < reanuda else "")
            notas.append(f"Terremoto ({terremoto}): NO se restó ningún día a este término ({unidad}). Verifique el "
                         "efecto de la suspensión en el acuerdo y con el despacho (CGP art. 118) y entretanto "
                         f"actúe con la fecha calculada o antes.{dentro} {advertencia}")
        notas.append("La suspensión no se aplicó a tutela, hábeas corpus, control de garantías, audiencias con "
                     "personas privadas de la libertad ni actos urgentes de investigación con control de legalidad.")
    elif toca and not tutela and cal.modo == "judicial":
        notas.append("ALERTA TERREMOTO: el cálculo toca el periodo del 10/08/2026 al 12/10/2026 y no se descontó ninguna "
                     "suspensión. ¿En qué municipio o despacho cursa? Si es en Caldas, Quindío, Valle, Risaralda, "
                     "Chocó, Tolima o Cauca (o en Puerto Boyacá o Puerto Salgar), revise "
                     "references/calendario-judicial.md y repita con --terremoto TERRITORIO.")
    elif toca and cal.modo == "administrativo":
        notas.append("TERREMOTO: si la entidad o el interesado resultaron afectados, revise la suspensión o "
                     "ampliación de términos (Decreto Legislativo 1384 de 2026, art. 2).")
    return {"vence": v, "temprana": temprana, "nominal": nominal, "primer_dia": arranque, "como": como,
            "excluidos": ex, "alternativas": alternativas, "notas": notas}


# ---------------------------------------------------------------- salida
def f(d):
    return f"{NOMBRES_DIA[d.weekday()]} {d:%d/%m/%Y} ({d.isoformat()})"


def imprimir(r, cal, unidad, n, hoy=None):
    hoy = hoy or date.today()
    faltan = (r["temprana"] - hoy).days  # la urgencia se mide con la lectura más temprana
    for nota in r["notas"]:
        if nota.startswith("ALERTA"):
            print(nota)
    if r["vence"] < hoy:
        print(f"ALERTA: según este cálculo el término YA VENCIÓ (hace {(hoy - r['vence']).days} días).")
    elif faltan < 0:
        print(f"ALERTA: según la lectura más estricta el término YA VENCIÓ (hace {-faltan} días).")
    elif faltan < 15:
        print(f"ALERTA URGENTE: vence en {faltan} días calendario.")
    if r["temprana"] < r["vence"]:
        print(f"ACTÚE A MÁS TARDAR: {f(r['temprana'])}, al terminar el horario del despacho o de la entidad "
              "(lectura más estricta).")
        print(f"Por el texto del CGP art. 118 vencería el {f(r['vence'])}: no agote el plazo hasta esa fecha.")
    elif unidad == "calendario" and not cal.habil(r["vence"]):
        print(f"ACTÚE A MÁS TARDAR: {f(cal.anterior_habil(r['vence']))}, al terminar el horario del despacho "
              "o de la entidad.")
        print(f"El último día calendario es inhábil: {f(r['vence'])}.")
    else:
        print(f"VENCE: {f(r['vence'])}, al terminar el horario del despacho o de la entidad.")
    etiqueta = {"dias": "días hábiles", "calendario": "días calendario", "meses": "meses", "anios": "años"}[unidad]
    print(f"Término: {n} {etiqueta}. Modo: {cal.modo}. Primer día del término: {f(r['primer_dia'])}.")
    print(f"Base: {r['como']}.")
    if r["nominal"] != r["vence"]:
        print(f"Fecha del calendario {f(r['nominal'])}, inhábil: se corrió al primer hábil siguiente.")
    for v, como in r["alternativas"]:
        consejo = "más estricta" if v < r["vence"] else "no se apoye en ella sin verificar"
        print(f"Otra lectura ({consejo}): {f(v)} - {como}.")
    if r["excluidos"]:
        if unidad in ("meses", "anios"):
            print("Días inhábiles que corrieron el vencimiento:")
        elif unidad == "calendario":
            print("Días inhábiles anteriores al inicio:")
        else:
            print("Días excluidos:")
        for d in sorted(r["excluidos"]):
            print(f"  - {f(d)}: {r['excluidos'][d]}")
    for nota in r["notas"]:
        if not nota.startswith("ALERTA"):
            print(f"NOTA: {nota}")
    for a in AVISOS_FIJOS:
        print(f"AVISO: {a}")


def leer_fecha(texto):
    try:
        partes = texto.split("-")
        if len(partes) != 3 or len(partes[0]) != 4:
            raise ValueError
        d = date(*map(int, partes))
    except ValueError:
        raise EntradaInvalida(f"Fecha inválida: '{texto}'. Use AAAA-MM-DD con un día que exista.")
    if not ANIO_MIN <= d.year <= ANIO_MAX:
        raise EntradaInvalida(f"Año {d.year} fuera del rango admitido ({ANIO_MIN}-{ANIO_MAX}).")
    return d


def leer_rango(texto):
    partes = texto.split(":")
    if len(partes) > 2:
        raise EntradaInvalida(f"Rango inválido: '{texto}'. Use FECHA o INICIO:FIN.")
    ini, fin = leer_fecha(partes[0]), leer_fecha(partes[-1])
    if fin < ini or (fin - ini).days > 730:
        raise EntradaInvalida(f"Rango inválido: '{texto}' (fin anterior al inicio o más de dos años).")
    return ini, fin


# ---------------------------------------------------------------- autotest
def autotest():
    fallos = []
    total = [0]

    def ok(nombre, obtenido, esperado):
        total[0] += 1
        if obtenido != esperado:
            fallos.append(f"{nombre}: obtenido {obtenido}, esperado {esperado}")

    d = date.fromisoformat

    def lista(anio):
        return sorted(x.strftime("%m-%d") for x in festivos(anio))

    ok("Pascua 2026", pascua(2026), d("2026-04-05"))
    ok("Pascua 2027", pascua(2027), d("2027-03-28"))
    ok("festivos 2026", lista(2026), "01-01 01-12 03-23 04-02 04-03 05-01 05-18 06-08 06-15 06-29 07-13 "
       "07-20 08-07 08-17 10-12 11-02 11-16 12-08 12-25".split())
    ok("festivos 2027", lista(2027), "01-01 01-11 03-22 03-25 03-26 05-01 05-10 05-31 06-07 07-05 07-12 "
       "07-20 08-07 08-16 10-18 11-01 11-15 12-08 12-25".split())
    ok("domingo 29-jun-2025 pasa a lunes", d("2025-06-30") in festivos(2025), True)
    ok("domingo 1-nov-2026 pasa a lunes", d("2026-11-02") in festivos(2026), True)
    ok("sin Chiquinquirá antes de 2026", d("2025-07-14") in festivos(2025), False)

    j, a, g = Calendario(), Calendario("administrativo"), Calendario("garantias")

    def v(fecha, unidad, n, cal=j, **kw):
        return calcular(d(fecha), unidad, n, cal, **kw)["vence"]

    # Vacancia 2026-2027: 10 días desde estado del jue 10-dic-2026.
    # 11,14,15,16,17,18 dic (6) + 12,13,14,15 ene (4)
    ok("vacancia", v("2026-12-10", "dias", 10, notificacion="estado"), d("2027-01-15"))
    ok("mismo caso en sede administrativa", v("2026-12-10", "dias", 10, a, notificacion="estado"), d("2026-12-24"))
    ok("cierre el 17-dic", v("2026-12-10", "dias", 10, Calendario(cierres=[d("2026-12-17")]), notificacion="estado"),
       d("2027-01-18"))
    # Semana Santa 2027: envío vie 19-mar; lun 22 festivo; semana 22-28 sin término
    ok("mensaje de datos Semana Santa 2027", v("2027-03-19", "dias", 3, notificacion="mensaje-datos"), d("2027-04-02"))
    # Semana Santa 2026
    ok("mensaje Semana Santa 2026 judicial",
       calcular(d("2026-03-30"), "dias", 1, j, "mensaje-datos")["primer_dia"], d("2026-04-08"))
    # C3: en sede administrativa la notificación electrónica se surte al acceder (CPACA art. 56)
    ok("acceso electrónico en sede administrativa", v("2026-03-30", "dias", 5, a, notificacion="personal"),
       d("2026-04-08"))
    ok("garantías cuenta todo", v("2026-12-24", "dias", 5, g, notificacion="estrados"), d("2026-12-29"))
    ok("estado antes de Semana Santa 2026", v("2026-03-26", "dias", 3, notificacion="estado"), d("2026-04-07"))
    # Aviso entregado vie 5-feb-2027: conservador surtido sáb 6, término desde lun 8
    ok("aviso", v("2027-02-05", "dias", 3, notificacion="aviso"), d("2027-02-10"))
    # Meses y años
    ok("fin de febrero", v("2027-01-30", "meses", 1), d("2027-03-01"))
    ok("febrero bisiesto", v("2028-01-30", "meses", 1), d("2028-02-29"))
    ok("31 de mes", v("2026-03-30", "meses", 1), d("2026-04-30"))
    ok("sumar_meses 31", sumar_meses(d("2026-08-31"), 6), d("2027-02-28"))
    ok("cuatro meses vencen en festivo", v("2026-09-10", "meses", 4), d("2027-01-12"))
    ok("vencimiento en vacancia", v("2026-08-27", "meses", 4), d("2027-01-12"))
    ok("mismo en sede administrativa", v("2026-08-27", "meses", 4, a), d("2026-12-28"))
    ok("tres años desde 29-feb", v("2024-02-29", "anios", 3), d("2027-03-01"))
    ok("30 días calendario", v("2027-03-01", "calendario", 30), d("2027-03-31"))
    # Conciliación: 4 meses desde 10-feb-2026; solicitud 11-may, constancia 6-jul
    r = calcular(d("2026-02-10"), "meses", 4, j, conciliacion=(d("2026-05-11"), d("2026-07-06")))
    ok("conciliación principal (art. 118)", r["vence"], d("2026-08-06"))
    ok("conciliación más temprana", r["temprana"], d("2026-08-05"))
    ok("conciliación alternativas", [x for x, _ in r["alternativas"]], [d("2026-08-05"), d("2026-08-10")])
    r = calcular(d("2026-02-10"), "meses", 4, j, conciliacion=(d("2026-05-11"), d("2026-10-30")), contencioso=True)
    ok("conciliación contencioso tope 3 meses", (r["vence"], r["temprana"]), (d("2026-09-11"), d("2026-09-10")))

    def imprimido(res, hoy, unidad="meses", cant=4, cal=j):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            imprimir(res, cal, unidad, cant, d(hoy))
        return salida.getvalue()

    # C1: meses y años corren desde el día siguiente a la notificación, hábil o no
    ok("meses desde notificación antes de vacancia", v("2026-12-18", "meses", 4, notificacion="personal"),
       d("2027-04-19"))
    ok("meses desde estado en viernes", v("2026-09-11", "meses", 4, notificacion="estado"), d("2027-01-12"))
    ok("meses: primer día del término",
       calcular(d("2026-12-18"), "meses", 4, j, "personal")["primer_dia"], d("2026-12-19"))
    r = calcular(d("2026-02-10"), "meses", 4, j)
    ok("art. 118 principal y otra lectura antes", (r["vence"], r["temprana"]), (d("2026-06-11"), d("2026-06-10")))
    ok("la salida manda actuar en la temprana", "ACTÚE A MÁS TARDAR: miércoles 10/06/2026"
       in imprimido(r, "2026-03-01"), True)
    ok("sin VENCE suelto si hay lectura anterior", "\nVENCE:" in "\n" + imprimido(r, "2026-03-01"), False)
    ok("vencida la temprana se alerta", imprimido(r, "2026-06-11").startswith("ALERTA: según la lectura"), True)
    ok("explica la duda del art. 118", any("art. 118" in x for x in r["notas"]), True)
    # C2: días calendario desde que queda surtida la notificación
    ok("calendario desde aviso en vacancia", v("2027-12-17", "calendario", 10, notificacion="aviso"),
       d("2027-12-28"))
    ok("calendario desde mensaje de datos en vacancia",
       v("2026-12-15", "calendario", 10, notificacion="mensaje-datos"), d("2026-12-27"))
    # C4: tres meses, improrrogable; la prórroga solo como otra lectura
    caso = dict(conciliacion=(d("2026-05-11"), d("2026-10-30")))
    r = calcular(d("2026-02-10"), "meses", 4, j, **caso)
    ok("conciliación no contenciosa se corta", (r["vence"], r["temprana"]), (d("2026-09-11"), d("2026-09-10")))
    ok("dice que es improrrogable", any("improrrogable" in x for x in r["notas"]), True)
    r2 = calcular(d("2026-02-10"), "meses", 4, j, prorroga=True, **caso)
    ok("con prórroga la principal no cambia", (r2["vence"], r2["temprana"]), (r["vence"], r["temprana"]))
    ok("con prórroga se muestra la otra", d("2026-11-30") in [x for x, _ in r2["alternativas"]], True)
    r2 = calcular(d("2026-02-10"), "meses", 4, j, contencioso=True, prorroga=True, **caso)
    ok("contencioso ignora la prórroga", max(x for x, _ in r2["alternativas"]) < d("2026-10-01"), True)
    # M1: la lectura estricta ya había vencido al pedir la conciliación
    r = calcular(d("2026-02-09"), "meses", 4, j, conciliacion=(d("2026-06-10"), d("2026-07-06")))
    ok("alerta de vencido en primera línea",
       imprimido(r, "2026-06-15").startswith("ALERTA: en la lectura más estricta el término YA había vencido el 09/06/2026"),
       True)
    # M2: términos en horas
    with contextlib.redirect_stderr(io.StringIO()) as err:
        ok("horas rechazadas", main(["--fecha", "2026-12-18", "--horas", "48"]), 2)
    ok("horas: remite a Ley 4 art. 60", "art. 60" in err.getvalue(), True)
    # m1: el festivo del 9 de julio se avisa aunque quede antes del primer día
    r = calcular(d("2026-07-10"), "dias", 1, j, "estado")
    ok("aviso Chiquinquirá antes del primer día", any("Sin ese festivo vencería el 13/07/2026" in x for x in r["notas"]), True)
    r = calcular(d("2026-07-03"), "calendario", 10, j)
    ok("aviso Chiquinquirá en calendario", any("Chiquinquirá" in x for x in r["notas"]), True)
    # m2: acuse tardío
    r = calcular(d("2027-03-19"), "dias", 3, j, "mensaje-datos")
    ok("indica cómo contar un acuse tardío", any("--notificacion personal" in x for x in r["notas"]), True)
    # m6: retiro de copias
    for forma in ("aviso", "conducta"):
        r = calcular(d("2026-03-02"), "dias", 3, j, forma)
        ok(f"retiro de copias con {forma}", any("art. 91" in x for x in r["notas"]), True)

    # Terremoto 2026: estado del mar 4-ago; corren 5 y 6 (el 7 es festivo) y faltan 8 días hábiles
    def t(territorio, fecha="2026-08-04", n=10, forma="estado"):
        return v(fecha, "dias", n, notificacion=forma, terremoto=territorio)

    ok("sin suspensión", t(None), d("2026-08-20"))
    ok("Pereira civil: corre el 28-sep", t("risaralda-civil-familia"), d("2026-10-07"))
    ok("Pereira laboral: corre el 21-sep", t("risaralda-penal-laboral-administrativo"), d("2026-09-30"))
    ok("Caldas: corre el 14-sep", t("caldas"), d("2026-09-23"))
    ok("Chocó: corre el 13-oct", t("choco"), d("2026-10-22"))
    ok("Tolima y Cauca: corre el 14-ago", t("tolima-cauca"), d("2026-08-26"))
    ok("Valle: estado durante la suspensión", t("valle", "2026-08-31", 3), d("2026-09-16"))
    ok("Quindío: mensaje de datos al reanudar", t("quindio", "2026-09-10", 3, "mensaje-datos"), d("2026-09-18"))
    r = calcular(d("2026-05-05"), "meses", 4, j, terremoto="caldas")
    ok("meses: no resta días", (r["vence"], r["temprana"]), (d("2026-09-07"), d("2026-09-07")))
    ok("meses: avisa que se verifique", any("NO se restó" in x and "art. 118" in x and "ALERTA DE FECHA" in x
                                             for x in r["notas"]), True)

    def pregunta(**kw):
        cal = kw.pop("cal", j)
        return any("¿En qué municipio" in x for x in calcular(d("2026-08-04"), "dias", 10, cal, "estado", **kw)["notas"])

    ok("sin la opción pregunta el territorio", pregunta(), True)
    ok("con la opción no pregunta", pregunta(terremoto="caldas"), False)
    ok("tutela: no pregunta", pregunta(tutela=True), False)
    ok("garantías: no pregunta", pregunta(cal=g), False)
    ok("fuera del periodo no pregunta",
       any("TERREMOTO" in x for x in calcular(d("2026-11-03"), "dias", 5, j, "estado")["notas"]), False)

    for nombre, llamada in [
        ("terremoto en tutela", lambda: v("2026-08-04", "dias", 3, terremoto="caldas", tutela=True)),
        ("terremoto en garantías", lambda: v("2026-08-04", "dias", 3, g, terremoto="caldas")),
        ("terremoto en sede administrativa", lambda: v("2026-08-04", "dias", 3, a, terremoto="caldas")),
        ("territorio desconocido", lambda: v("2026-08-04", "dias", 3, terremoto="pereira")),
        ("fecha que no existe", lambda: leer_fecha("2027-02-29")),
        ("formato", lambda: leer_fecha("10/01/2027")),
        ("año absurdo", lambda: leer_fecha("1700-01-01")),
        ("cero días", lambda: v("2027-01-01", "dias", 0)),
        ("días negativos", lambda: v("2027-01-01", "dias", -3)),
        ("días desmesurados", lambda: v("2027-01-01", "dias", 100000)),
        ("conciliación tardía", lambda: v("2026-01-10", "meses", 1, conciliacion=(d("2026-05-01"), d("2026-06-01")))),
        ("rango invertido", lambda: leer_rango("2027-02-10:2027-02-01")),
        ("mensaje de datos administrativo", lambda: v("2026-03-30", "dias", 5, a, notificacion="mensaje-datos")),
        ("prórroga sin conciliación", lambda: v("2026-03-30", "meses", 4, prorroga=True)),
        ("resultado en años posteriores a 2100", lambda: v("2100-12-31", "anios", 50)),
        ("resultado en días posteriores a 2100", lambda: v("2100-12-28", "dias", 30)),
    ]:
        total[0] += 1
        try:
            llamada()
            fallos.append(f"{nombre}: debió rechazarse")
        except EntradaInvalida:
            pass

    for x in fallos:
        print("FALLA", x)
    print(f"Autotest: {total[0] - len(fallos)}/{total[0]} comprobaciones correctas.")
    return 1 if fallos else 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Cuenta términos en Colombia (sin conexión).")
    p.add_argument("--fecha", help="AAAA-MM-DD: notificación, hecho, envío del mensaje o entrega del aviso")
    u = p.add_mutually_exclusive_group()
    u.add_argument("--dias", type=int, help="días hábiles")
    u.add_argument("--dias-calendario", type=int, help="días calendario")
    u.add_argument("--meses", type=int)
    u.add_argument("--anios", type=int)
    u.add_argument("--horas", type=int, help="no se calculan: el programa solo lo explica")
    p.add_argument("--notificacion", default="evento",
                   choices=["evento", "personal", "estado", "estrados", "aviso", "mensaje-datos", "conducta"],
                   help="'evento' = hecho sin notificación (caducidad, prescripción)")
    p.add_argument("--modo", default="judicial", choices=["judicial", "administrativo", "garantias"])
    p.add_argument("--cierre", action="append", default=[], help="FECHA o INICIO:FIN; repetible")
    p.add_argument("--sabado-habil", action="store_true", help="la entidad o despacho atiende sábados")
    p.add_argument("--sin-vacancia", action="store_true", help="despacho sin vacaciones colectivas")
    p.add_argument("--sin-chiquinquira", action="store_true", help="si la Ley 2578 de 2026 dejó de regir")
    p.add_argument("--terremoto", choices=list(TERRITORIOS), metavar="TERRITORIO",
                   help="suspensión de términos judiciales por el terremoto del 10-ago-2026: " + ", ".join(TERRITORIOS))
    p.add_argument("--tutela", action="store_true",
                   help="tutela o hábeas corpus: la suspensión por el terremoto no aplica")
    p.add_argument("--conciliacion", help="SOLICITUD:FIN (constancia, acta o ejecutoria de la improbación)")
    p.add_argument("--contencioso", action="store_true", help="conciliación ante el Ministerio Público (tope 3 meses)")
    p.add_argument("--prorroga", action="store_true",
                   help="las partes prorrogaron por escrito la conciliación (Ley 2220 art. 60)")
    p.add_argument("--festivos", type=int, metavar="AÑO", help="listar los festivos de un año")
    p.add_argument("--autotest", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.autotest:
            return autotest()
        if args.festivos is not None:
            leer_fecha(f"{args.festivos:04d}-01-01")
            for d, n in sorted(festivos(args.festivos, not args.sin_chiquinquira).items()):
                print(f"{f(d)}: {n}")
            return 0
        if args.horas is not None:
            raise EntradaInvalida("El programa no calcula términos en horas ni los convierte a días. Cuéntelos desde "
                                  "el momento exacto (Ley 4 de 1913, art. 60) y revise la norma especial.")
        unidades = [("dias", args.dias), ("calendario", args.dias_calendario),
                    ("meses", args.meses), ("anios", args.anios)]
        elegidas = [(k, val) for k, val in unidades if val is not None]
        if not args.fecha or not elegidas:
            raise EntradaInvalida("Faltan datos: --fecha y uno de --dias, --dias-calendario, --meses o --anios.")
        unidad, n = elegidas[0]
        cierres = []
        for t in args.cierre:
            ini, fin = leer_rango(t)
            cierres += [ini + timedelta(days=i) for i in range((fin - ini).days + 1)]
        conc = None
        if args.conciliacion:
            if ":" not in args.conciliacion:
                raise EntradaInvalida("--conciliacion necesita SOLICITUD:FIN.")
            conc = leer_rango(args.conciliacion)
        cal = Calendario(args.modo, cierres, args.sabado_habil, args.sin_vacancia, not args.sin_chiquinquira)
        r = calcular(leer_fecha(args.fecha), unidad, n, cal, args.notificacion, conc, args.contencioso,
                     args.prorroga, args.terremoto, args.tutela)
        imprimir(r, cal, unidad, n)
        return 0
    except EntradaInvalida as e:
        print(f"ENTRADA RECHAZADA: {e}", file=sys.stderr)
        return 2
    except (OverflowError, ValueError):
        print("ENTRADA RECHAZADA: el cálculo se sale del calendario admitido.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
