#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Motor de liquidación laboral colombiana con verificación por doble método.

DISEÑO
------
- Sin constantes anuales en el código. SMLMV y auxilio de transporte se leen de
  assets/constantes-anuales.json (cada año con su decreto y enlace) o los entrega el
  usuario. Si falta el año, el script se detiene: no estima.
- Todo concepto se calcula dos veces por caminos estructuralmente distintos:
  (A) fórmula cerrada sobre el total de días; (B) acumulación mes a mes.
  B recorre tramos y detecta errores de conteo y de divisor. Los dos comparten la
  convención de días y la base: un error ahí no lo detecta el cruce, lo detectan los
  casos resueltos a mano del --autotest. Si A y B difieren más de $1, es ERROR.
- Dinero en Decimal, nunca float, y conversión desde cadena.

CONVENCIÓN DECLARADA
--------------------
Base 30/360: todo mes vale 30 días, el año 360. Terminar el último día del mes
equivale a llegar al día 30, aunque el mes tenga 28, 29 o 31. El día final se
incluye (el último día laborado se paga); se puede invertir con --excluir-dia-final
para correr el escenario de la contraparte. Lo posterior al contrato (salarios del
reintegro, mora) empieza a contar el día SIGUIENTE a la terminación.

Sin dependencias: solo la biblioteca estándar de Python 3.9 o posterior. No se conecta
a internet y solo escribe los archivos que se le pidan con --memoria y --json.

USO
---
  python3 liquidador.py --plantilla > caso.json
  python3 liquidador.py --demo
  python3 liquidador.py --entrada caso.json --memoria memoria.md --json salida.json
  python3 liquidador.py --autotest
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP, getcontext
from pathlib import Path

getcontext().prec = 28
TOLERANCIA = Decimal("1")
ARCHIVO_CONSTANTES = Path(__file__).resolve().parent.parent / "assets" / "constantes-anuales.json"


# ---------------------------------------------------------------------------
# Básicos
# ---------------------------------------------------------------------------

def D(v) -> Decimal:
    return v if isinstance(v, Decimal) else Decimal(str(v))


def pesos(v) -> Decimal:
    return D(v).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def f(v) -> date:
    return date.fromisoformat(v)


def constantes_del_anio(anio: int) -> dict:
    """Valores del año con su decreto. Falla con un mensaje claro si el año no está."""
    datos = json.loads(ARCHIVO_CONSTANTES.read_text(encoding="utf-8"))
    if str(anio) not in datos["anios"]:
        raise ValueError(
            f"No hay salario mínimo verificado para {anio} en {ARCHIVO_CONSTANTES.name}. "
            f"Consulta el decreto oficial. Si es el año de terminación, informa 'smlmv_anio' y "
            f"'fuente_smlmv'; si pediste el auxilio «legal», informa el de ese año en 'auxilio_por_anio'.")
    return datos["anios"][str(anio)]


def fin_de_mes(anio: int, mes: int) -> date:
    return date(anio, 12, 31) if mes == 12 else date(anio, mes + 1, 1) - timedelta(days=1)


def dias_formula(inicio: date, fin: date, incluir_final: bool = True) -> int:
    """Método A: fórmula cerrada sobre el total."""
    if fin < inicio:
        raise ValueError(f"Fecha final {fin} anterior a la inicial {inicio}.")
    d1 = min(inicio.day, 30)
    d2 = 30 if fin == fin_de_mes(fin.year, fin.month) else min(fin.day, 30)
    dias = (fin.year - inicio.year) * 360 + (fin.month - inicio.month) * 30 + (d2 - d1)
    return dias + 1 if incluir_final else dias


def dia_siguiente(d: date) -> date:
    """
    Día que sigue en base 30/360, donde el 31 no existe: después de un día 30 (o del último de
    febrero) viene el 1 del mes siguiente. Sin esto, terminar un 30 de enero suma un día de más.
    """
    fin = fin_de_mes(d.year, d.month)
    return fin + timedelta(days=1) if d.day >= 30 or d == fin else d + timedelta(days=1)


def tramos(inicio: date, fin: date):
    """[(anio, mes, dias)] recorriendo mes a mes, conteo inclusivo dentro del tramo."""
    if fin < inicio:
        raise ValueError(f"Fecha final {fin} anterior a la inicial {inicio}.")
    out, anio, mes = [], inicio.year, inicio.month
    while (anio, mes) <= (fin.year, fin.month):
        primero, ultimo = date(anio, mes, 1), fin_de_mes(anio, mes)
        desde, hasta = max(inicio, primero), min(fin, ultimo)
        a = min(desde.day, 30)
        b = 30 if hasta == ultimo else min(hasta.day, 30)
        out.append((anio, mes, max(0, b - a + 1)))
        anio, mes = (anio + 1, 1) if mes == 12 else (anio, mes + 1)
    return out


def dias_tramos(inicio: date, fin: date, incluir_final: bool = True) -> int:
    """Método B: acumulación mes a mes."""
    t = sum(d for _, _, d in tramos(inicio, fin))
    return t if incluir_final else t - 1


def devengado_tramos(base: Decimal, inicio: date, fin: date, divisor: int,
                     incluir_final: bool = True) -> Decimal:
    """Método B para conceptos prestacionales: acumula base*dias_mes/divisor."""
    lista = [d for _, _, d in tramos(inicio, fin)]
    if not incluir_final:
        lista[-1] -= 1
    return sum((D(base) * D(d) / D(divisor) for d in lista), Decimal(0))


# ---------------------------------------------------------------------------
# Concepto
# ---------------------------------------------------------------------------

@dataclass
class Concepto:
    nombre: str
    fundamento: str
    base_usada: str
    dias: int
    valor_a: Decimal
    valor_b: Decimal
    formula: str = ""
    advertencia: str = ""
    detalle: dict = field(default_factory=dict)
    desde: str = ""
    hasta: str = ""
    base_valor: Decimal = Decimal(0)
    grupo: str = ""   # "reintegro" o "despido": pretensiones que se excluyen entre sí

    @property
    def diferencia(self) -> Decimal:
        return abs(self.valor_a - self.valor_b)

    @property
    def cuadra(self) -> bool:
        return self.diferencia <= TOLERANCIA

    @property
    def valor(self) -> Decimal:
        return pesos(self.valor_a)

    def dic(self) -> dict:
        return {
            "concepto": self.nombre, "fundamento": self.fundamento,
            "base_usada": self.base_usada, "base_valor": int(pesos(self.base_valor)), "formula": self.formula, "dias": self.dias,
            "valor": int(self.valor), "metodo_a": int(pesos(self.valor_a)),
            "metodo_b": int(pesos(self.valor_b)), "diferencia": int(pesos(self.diferencia)),
            "cuadra": self.cuadra, "advertencia": self.advertencia,
            "desde": self.desde, "hasta": self.hasta,
            "detalle": {k: str(v) for k, v in self.detalle.items()},
        }


# ---------------------------------------------------------------------------
# Conceptos prestacionales
# ---------------------------------------------------------------------------

def _prestacional(nombre, fundamento, base_txt, base, ini, fin, divisor, incluir_final,
                  advertencia="") -> Concepto:
    da = dias_formula(ini, fin, incluir_final)
    return Concepto(
        nombre=nombre, fundamento=fundamento, base_usada=base_txt, dias=da,
        valor_a=D(base) * D(da) / D(divisor),
        valor_b=devengado_tramos(base, ini, fin, divisor, incluir_final),
        formula=f"base × {da} días ÷ {divisor}",
        advertencia=advertencia,
        detalle={"dias_metodo_a": da, "dias_metodo_b": dias_tramos(ini, fin, incluir_final)},
        desde=str(ini), hasta=str(fin), base_valor=D(base),
    )


def cesantias(base, ini, fin, incluir_final=True) -> Concepto:
    return _prestacional(
        f"Cesantías {ini.year}", "CST arts. 249 y 253; Ley 50 de 1990 art. 99",
        "último salario si no varió en los 3 últimos meses; si varió, promedio del último año. Con auxilio de transporte si aplica",
        base, ini, fin, 360, incluir_final,
        "Si el salario fue variable o cambió en los últimos meses, la base debe ser el promedio. "
        "Declara cuál usaste.")


def intereses_cesantias(valor_cesantias, dias, anio) -> Concepto:
    c, tasa = D(valor_cesantias), D("0.12")
    diario = c * tasa / D(360)
    return Concepto(
        f"Intereses a las cesantías {anio}", "Ley 52 de 1975 art. 1; Ley 50 de 1990 art. 99 num. 2",
        "cesantías del período × 12 % anual proporcional", dias,
        c * D(dias) * tasa / D(360),
        sum((diario for _ in range(dias)), Decimal(0)),
        formula=f"cesantías × {dias} días × 12 % ÷ 360", base_valor=c,
        advertencia="Si no se pagaron a tiempo, la Ley 52 de 1975 (art. 1 num. 3) ordena pagar por una sola "
                    "vez un valor adicional igual a los intereses causados: súmalo aparte si procede.")


def prima(base, ini, fin, incluir_final=True) -> Concepto:
    return _prestacional(
        f"Prima de servicios {ini.year}", "CST art. 306",
        "salario del semestre (promedio si varió). Con auxilio de transporte si aplica",
        base, ini, fin, 360, incluir_final)


def vacaciones(base, ini, fin, incluir_final=True) -> Concepto:
    return _prestacional(
        "Vacaciones (compensación)", "CST arts. 186, 189 y 192; Ley 995 de 2005 art. 1",
        "último salario, sin horas extras, descanso obligatorio ni auxilio de transporte; promedio del año si es variable",
        base, ini, fin, 720, incluir_final)


def salarios_dejados_percibir(base, ini, fin, incluir_final=True) -> Concepto:
    return _prestacional(
        f"Salarios dejados de percibir {ini.year}", "Consecuencia del reintegro — verificar fundamento",
        "salario mensual de ese año (el de la terminación, si no se informó otro)",
        base, ini, fin, 30, incluir_final,
        "Corre hasta el reintegro efectivo: informa el valor mensual adicional por cada mes que pase.")


def aportes_seguridad_social(ibc_mensual, ini, fin, porcentajes: dict,
                             incluir_final=True) -> Concepto:
    total_pct = sum(D(v) for v in porcentajes.values())
    c = _prestacional(
        f"Aportes a seguridad social {ini.year}", "Ley 100 de 1993 y Ley 797 de 2003 — VERIFICAR tarifas vigentes",
        f"IBC mensual × {total_pct}% ({', '.join(f'{k} {v}%' for k, v in porcentajes.items())})",
        D(ibc_mensual) * total_pct / D(100), ini, fin, 30, incluir_final,
        "El IBC no es el salario sin más: verifica topes y límite de pagos no salariales. Declara si la "
        "tarifa es la total o solo la parte del empleador.")
    c.formula = f"IBC × {total_pct}% × {c.dias} días ÷ 30"
    c.base_valor = D(ibc_mensual)
    return c


# ---------------------------------------------------------------------------
# Indemnizaciones y sanciones
# ---------------------------------------------------------------------------

def indemnizacion_art64(base, ini, fin, smlmv, incluir_final=True) -> Concepto:
    """
    CST art. 64 (Ley 789 de 2002, art. 28), contrato a término indefinido:
      salario <  10 SMLMV : 30 días si el servicio no pasa de 1 año; si pasa, 20 días más por
                            cada año siguiente al primero "y proporcionalmente por fracción".
      salario >= 10 SMLMV : 20 días y 15 días, con la misma estructura.
    El primer año NO se reduce en proporción: quien sirvió 6 meses recibe los 30 (o 20) días.
    """
    b, sm = D(base), D(smlmv)
    dt = dias_formula(ini, fin, incluir_final)
    primero, adicional = (D(30), D(20)) if b < sm * 10 else (D(20), D(15))
    diario = b / D(30)

    # A: fórmula cerrada. El máximo con cero deja intacto el primer año.
    dias_a = primero + adicional * max(D(dt) - D(360), D(0)) / D(360)

    # B: recorrido año por año.
    dias_b, resto = primero, dt - 360
    while resto > 0:
        dias_b += adicional * D(min(resto, 360)) / D(360)
        resto -= 360

    return Concepto(
        "Indemnización por despido sin justa causa",
        "CST art. 64 (Ley 789 de 2002 art. 28)",
        "salario < 10 SMLMV: 30 días + 20 por año adicional" if b < sm * 10
        else "salario >= 10 SMLMV: 20 días + 15 por año adicional",
        int(dias_a.quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
        diario * dias_a, diario * dias_b,
        formula=f"(salario ÷ 30) × {dias_a:.4f} días, por {dt} días de servicio",
        advertencia="Solo contrato a término indefinido. Excluye el auxilio de transporte. Quien tenía "
                    "10 años o más de servicio al entrar en vigor la Ley 789 de 2002 conserva la tabla "
                    "anterior (parágrafo transitorio): el script no la calcula.",
        detalle={"dias_servidos": dt, "dias_exactos": dias_a, "smlmv_usado": sm},
        desde=str(ini), hasta=str(fin), base_valor=b, grupo="despido")


def indemnizacion_tiempo_restante(base, fin, vence: date, obra: bool) -> Concepto:
    """CST art. 64: contrato a término fijo o por obra. Salarios del tiempo que faltaba."""
    if vence < fin:
        raise ValueError(f"El vencimiento o fin de la obra ({vence}) es anterior a la terminación ({fin}): "
                         "revisa las fechas o la prórroga.")
    desde = dia_siguiente(fin)
    faltan = dias_formula(desde, vence) if vence >= desde else 0
    por_tramos = dias_tramos(desde, vence) if vence >= desde else 0
    minimo = 15 if obra else 0
    diario = D(base) / D(30)
    return Concepto(
        "Indemnización por despido sin justa causa",
        "CST art. 64 (Ley 789 de 2002 art. 28)",
        "obra o labor: tiempo que faltaba, mínimo 15 días" if obra
        else "término fijo: salarios del tiempo que faltaba para el vencimiento",
        max(faltan, minimo),
        diario * D(max(faltan, minimo)), D(base) * D(max(por_tramos, minimo)) / D(30),
        formula=f"(salario ÷ 30) × {max(faltan, minimo)} días",
        advertencia="El mínimo de 15 días es solo para obra o labor. La fecha de fin de la obra es un "
                    "hecho que se prueba." if obra else
                    "Confirma si el contrato ya se había prorrogado: cambia la fecha de vencimiento.",
        detalle={"dias_faltantes": faltan, "vencimiento": vence}, desde=str(desde), hasta=str(vence),
        base_valor=D(base), grupo="despido")


def indemnizacion_dias(base, dias: int, nombre: str, fundamento: str) -> Concepto:
    """Indemnización tarifada en días de salario (p. ej. 180 días)."""
    diario = D(base) / D(30)
    return Concepto(
        nombre, fundamento, f"{dias} días del salario informado", dias,
        diario * D(dias), sum((diario for _ in range(dias)), Decimal(0)),
        formula=f"(salario ÷ 30) × {dias} días",
        advertencia="Define expresamente qué entra en 'salario': si incluye los pagos en discusión, "
                    "el resultado cambia. Presenta ambos escenarios.", base_valor=D(base))


def sancion_moratoria(base, terminacion: date, hasta: date, smlmv,
                      demanda_en_24_meses=None) -> Concepto:
    """
    CST art. 65 (Ley 789 de 2002, art. 29, y C-781 de 2003). Cuenta desde el día siguiente a la
    terminación hasta el día del pago o del corte, en base 30/360 (salario ÷ 30).
      Salario de 1 SMLMV o menos : un día de salario por día de mora, sin tope (parágrafo 2).
      Salario superior           : lo mismo hasta 24 meses (720 días); desde el mes 25, intereses.
      Superior y sin demanda en los 24 meses: solo intereses (CSJ SL2338-2023), y el valor es 0.
    """
    b, sm = D(base), D(smlmv)
    desde = dia_siguiente(terminacion)
    mora = dias_formula(desde, hasta) if hasta >= desde else 0
    por_tramos = dias_tramos(desde, hasta) if hasta >= desde else 0
    con_tope = b > sm
    # Antes de cumplirse los 24 meses todavía se puede demandar: la respuesta «no» aún no decide nada.
    solo_intereses = con_tope and demanda_en_24_meses is False and mora > 720
    tope = 0 if solo_intereses else (720 if con_tope else None)
    dias = mora if tope is None else min(mora, tope)
    dias_b = por_tramos if tope is None else min(por_tramos, tope)
    avisos = ["NO es automática: se discute si el empleador prueba razones atendibles, serias y "
              "demostradas para no pagar."]
    if tope is None:
        regla = "1 día de salario por día de mora, sin tope (salario de 1 SMLMV o menos)"
    elif solo_intereses:
        regla = "sin día de salario: la demanda no se presentó en los 24 meses"
        avisos.append("Solo proceden intereses moratorios a la tasa máxima de libre asignación desde la "
                      "terminación, sobre salarios y prestaciones debidos. Calcúlalos aparte.")
    else:
        regla = "1 día de salario por día de mora, hasta 24 meses (salario superior a 1 SMLMV)"
        if demanda_en_24_meses is False:
            avisos.append("A la fecha de corte no han pasado 24 meses: este valor supone que la demanda se "
                          "presentará dentro de ese plazo. Si no, solo habrá intereses moratorios.")
        if demanda_en_24_meses is None:
            avisos.append("Falta informar 'demanda_en_24_meses': si no se demandó en ese plazo, solo hay "
                          "intereses moratorios y este valor no se debe.")
        if mora > 720:
            avisos.append("Desde el mes 25 corren intereses moratorios sobre salarios y prestaciones "
                          "debidos (no sobre vacaciones ni indemnizaciones). Calcúlalos aparte.")
    return Concepto(
        "Sanción moratoria", "CST art. 65 (Ley 789 de 2002 art. 29; C-781 de 2003)", regla,
        dias, b / D(30) * D(dias), b * D(dias_b) / D(30),
        formula=f"(salario ÷ 30) × {dias} días de mora", advertencia=" ".join(avisos),
        detalle={"dias_mora": mora, "dias_calendario": max((hasta - terminacion).days, 0)},
        desde=str(desde), hasta=str(hasta), base_valor=b, grupo="despido")


def indexacion(valor, ipc_inicial, ipc_final) -> Concepto:
    """Devuelve el INCREMENTO por indexación, para sumarlo al total sin contar dos veces el capital."""
    v, ii, i_f = D(valor), D(ipc_inicial), D(ipc_final)
    if ii <= 0 or i_f <= 0:
        raise ValueError("Los índices del IPC deben ser mayores que cero.")
    return Concepto(
        "Indexación (incremento)", "Indexación por IPC del DANE — registrar serie, base y meses",
        f"${pesos(v):,} con IPC inicial {ii} e IPC final {i_f}", 0,
        v * i_f / ii - v, v * ((i_f - ii) / ii),
        formula="valor × (IPC final ÷ IPC inicial) − valor",
        advertencia="Excluye la sanción moratoria y, si se pide moratoria, también los salarios y "
                    "prestaciones que la causan: la Corte las considera incompatibles porque la sanción "
                    "ya cubre la devaluación (CSJ SL17025-2016). Usa un solo IPC inicial: si las sumas se "
                    "hicieron exigibles en meses distintos, corre un archivo por cada fecha.",
        base_valor=v,
        detalle={"valor_indexado": pesos(v * i_f / ii)})


# ---------------------------------------------------------------------------
# Orquestación
# ---------------------------------------------------------------------------

PRESTACIONES_CON_MORA = ("Cesantías", "Intereses a las cesantías", "Prima de servicios")
CLAVES_BASE = {"cesantias", "prima", "vacaciones", "indemnizacion", "moratoria", "salarios"}
# Un campo mal escrito no se ignora: cambiaría el resultado sin que nadie lo note.
CAMPOS = {
    "caso": {"caso", "fecha_calculo", "fecha_inicio", "fecha_terminacion", "excluir_dia_final", "smlmv_anio",
             "fuente_smlmv", "smlmv_demanda", "auxilio_transporte_mensual", "auxilio_por_anio",
             "salario_integral", "escenarios", "periodos", "indemnizaciones", "reintegro",
             "sancion_moratoria", "indexacion", "compensacion"},
    "escenarios": {"etiqueta", "base_mensual", "bases", "salario_integral", "ibc_mensual",
                   "cesantias_base_por_anio", "prima_base_por_anio", "salario_reintegro_por_anio"},
    "periodos": {"cesantias_desde", "cesantias_base_por_anio", "prima_desde", "prima_base_por_anio",
                 "vacaciones_desde"},
    "indemnizaciones": {"art64", "termino_fijo_vence", "obra_termina", "tarifadas"},
    "reintegro": {"hasta", "ibc_mensual", "porcentajes_aportes", "prestaciones", "vacaciones"},
    "sancion_moratoria": {"hasta", "demanda_en_24_meses"},
    "indexacion": {"ipc_inicial", "ipc_final"},
    "compensacion": {"monto", "imputacion"},
    "tarifadas": {"nombre", "dias", "fundamento", "base"},
}
SI_O_NO = {"excluir_dia_final", "salario_integral", "art64", "prestaciones", "vacaciones", "demanda_en_24_meses"}


def revisar_campos(caso: dict) -> None:
    grupos = [("caso", caso)] + [(k, caso.get(k)) for k in CAMPOS if k not in ("caso", "escenarios", "tarifadas")]
    grupos += [("escenarios", e) for e in caso["escenarios"]]
    grupos += [("tarifadas", t) for t in (caso.get("indemnizaciones") or {}).get("tarifadas") or []]
    for nombre, datos in grupos:
        if datos is None:
            continue
        if not isinstance(datos, dict):
            raise ValueError(f"«{nombre}» debe tener campos con nombre, como en --plantilla.")
        extranos = sorted(k for k in datos if k not in CAMPOS[nombre] and not k.startswith("_"))
        if extranos:
            raise ValueError(f"Campo no reconocido en «{nombre}»: {', '.join(extranos)}. "
                             f"Los válidos son: {', '.join(sorted(CAMPOS[nombre]))}.")
        for k in SI_O_NO & set(datos):
            if datos[k] not in (True, False, None) or isinstance(datos[k], (int, float)) and not isinstance(datos[k], bool):
                raise ValueError(f"«{k}» se responde con true o false, sin comillas.")


def es_integral(caso: dict, esc: dict) -> bool:
    """La marca del escenario manda; si no la trae, la del caso."""
    propia = esc.get("salario_integral")
    return bool(caso.get("salario_integral") if propia is None else propia)


def auxilio_del_anio(caso: dict, anio: int) -> Decimal:
    """El informado para ese año, el legal de ese año si se pidió «legal», o la cifra única informada."""
    propios = {int(k): v for k, v in (caso.get("auxilio_por_anio") or {}).items()}
    if anio in propios:
        return D(propios[anio])
    pedido = caso.get("auxilio_transporte_mensual") or 0
    return D(constantes_del_anio(anio)["auxilio_transporte"]) if pedido == "legal" else D(pedido)


def tramos_por_anio(ini: date, fin: date):
    """Las cesantías se liquidan a 31 de diciembre de cada año (Ley 50 de 1990, art. 99)."""
    for anio in range(ini.year, fin.year + 1):
        yield max(ini, date(anio, 1, 1)), min(fin, date(anio, 12, 31))


def liquidar_escenario(caso: dict, esc: dict) -> dict:
    inc = not caso.get("excluir_dia_final", False)
    ini, fin = f(caso["fecha_inicio"]), f(caso["fecha_terminacion"])
    if fin < ini:
        raise ValueError("La fecha de terminación es anterior a la de inicio.")
    smlmv = D(caso["smlmv_anio"])
    b = D(esc["base_mensual"])
    if b <= 0:
        raise ValueError(f"La base mensual del escenario «{esc['etiqueta']}» debe ser mayor que cero.")
    integral = es_integral(caso, esc)

    def auxilio(anio: int) -> Decimal:
        return Decimal(0) if integral else auxilio_del_anio(caso, anio)

    aux = auxilio(fin.year)
    propias = esc.get("bases", {})
    if set(propias) - CLAVES_BASE:
        raise ValueError(f"Bases no reconocidas: {sorted(set(propias) - CLAVES_BASE)}. "
                         f"Usa: {sorted(CLAVES_BASE)}.")

    r = caso.get("reintegro") or {}
    hasta = f(r["hasta"]) if r.get("hasta") else None
    if hasta and hasta < dia_siguiente(fin):
        raise ValueError(f"El reintegro ({hasta}) debe ser posterior a la terminación ({fin}).")
    informados = {int(k): D(v) for k, v in (esc.get("salario_reintegro_por_anio") or {}).items()}
    if informados and not hasta:
        raise ValueError("'salario_reintegro_por_anio' solo se usa con la fecha del reintegro ('hasta').")
    vacias = sorted(k for k, v in propias.items() if v is None)
    if vacias:
        raise ValueError(f"Bases sin valor: {vacias}. Escribe la cifra o quita el campo.")
    if any(v <= 0 for v in list(informados.values()) + [D(x) for x in propias.values()]):
        raise ValueError("Los salarios y bases informados deben ser mayores que cero.")
    fuera = sorted(a for a in informados if not fin.year <= a <= hasta.year)
    if fuera:
        raise ValueError(f"'salario_reintegro_por_anio' trae años fuera del reintegro: {fuera}.")

    def minimo_del_anio(anio: int) -> Decimal | None:
        try:
            return D(constantes_del_anio(anio)["smlmv"])
        except ValueError:
            return None

    def con_auxilio(clave: str, sueldo: Decimal, anio: int) -> Decimal:
        return sueldo + auxilio(anio) if clave in ("cesantias", "prima") else sueldo

    def base(clave: str, anio: int = fin.year) -> Decimal:
        """Hasta el retiro: la base propia si se informó; si no, el salario (más auxilio en cesantías y prima)."""
        return D(propias[clave]) if clave in propias else con_auxilio(clave, b, anio)

    def informado(anio: int) -> Decimal | None:
        """El salario informado para ese año del reintegro o, si falta, el del último año informado."""
        previos = [a for a in informados if a <= anio]
        return informados[max(previos)] if previos else None

    def base_reintegro(clave: str, anio: int) -> Decimal:
        """
        Después del retiro: el salario informado; si no, la última base. En los años siguientes nunca menos
        del mínimo de ese año (CST art. 148), que en el salario integral son 13 SMLMV (CST art. 132).
        """
        dado = informado(anio)
        valor = con_auxilio(clave, dado, anio) if dado is not None else base(clave, anio)
        minimo = minimo_del_anio(anio) if anio > fin.year else None
        if minimo and integral and b >= smlmv * 13:
            minimo *= 13
        elif b < smlmv:   # jornada parcial u otra situación: no se sube solo, se avisa abajo
            minimo = None
        return max(valor, con_auxilio(clave, minimo, anio)) if minimo else valor

    cs: list[Concepto] = []
    avisos = []
    p = caso.get("periodos") or {}
    for clave in ("cesantias_desde", "prima_desde", "vacaciones_desde"):
        if p.get(clave):
            if f(p[clave]) < ini:
                raise ValueError(f"«{clave}» ({p[clave]}) es anterior al ingreso ({ini}).")
            if dias_formula(f(p[clave]), fin) > 1080:
                avisos.append(f"«{clave}» abarca más de tres años: revisa la prescripción (CST art. 488).")
    def propio(clave: str, donde: dict):
        """Dato que depende del salario: con varios escenarios se informa dentro de cada uno."""
        if donde.get(clave) and len(caso["escenarios"]) > 1:
            raise ValueError(f"Con varios escenarios, escribe '{clave}' dentro de cada uno: "
                             "un valor común borraría la diferencia que se quiere medir.")
        return esc.get(clave) or donde.get(clave)

    bases_anio = {}
    for clave in ("cesantias", "prima"):
        bases_anio[clave] = {int(k): D(v) for k, v in (propio(f"{clave}_base_por_anio", p) or {}).items()}
        fuera = sorted(a for a in bases_anio[clave] if not ini.year <= a <= (hasta or fin).year)
        if fuera:
            raise ValueError(f"'{clave}_base_por_anio' trae años fuera del caso: {fuera}.")

    def base_del_anio(clave: str, anio: int, despues: bool = False) -> Decimal:
        """La informada para ese año; en el reintegro manda el salario informado para el reintegro."""
        if anio in bases_anio.get(clave, {}) and not (despues and informado(anio) is not None):
            return bases_anio[clave][anio]
        return base_reintegro(clave, anio) if despues else base(clave, anio)

    def por_anios(concepto, clave: str, d_ini: date, d_fin: date, incluir: bool,
                  despues: bool = False) -> list[Concepto]:
        """Parte el período por años: cada uno con su salario y su auxilio de transporte."""
        partes, salida = list(tramos_por_anio(d_ini, d_fin)), []
        for n, (d1, d2) in enumerate(partes):
            c = concepto(base_del_anio(clave, d1.year, despues), d1, d2,
                         incluir if n == len(partes) - 1 else True)
            if d1.year < fin.year and d1.year not in bases_anio[clave]:
                c.advertencia += (f" ATENCIÓN: {d1.year} se liquidó con el salario actual; informa la base de "
                                  f"ese año en '{clave}_base_por_anio'.")
            salida.append(c)
        return salida

    if integral:
        if b < smlmv * 13:
            avisos.append("El salario integral no puede ser inferior a 13 SMLMV (10 más el 30 % de factor "
                          "prestacional, CST art. 132). Si es menor, revisa si el pacto es válido.")
        avisos.append("Salario integral: no se liquidan cesantías, intereses ni prima. Las vacaciones sí.")
    if p.get("cesantias_desde") and not integral:
        for c in por_anios(cesantias, "cesantias", f(p["cesantias_desde"]), fin, inc):
            anio = f(c.desde).year
            cs += [c, intereses_cesantias(c.valor_a, c.dias, anio)]
            if anio < fin.year:
                avisos.append(f"Cesantías de {anio}: debían consignarse en el fondo antes del 15 de febrero de "
                              f"{anio + 1}. Si no se hizo, hay una sanción de un día de salario por día de "
                              "retardo (Ley 50 de 1990 art. 99 num. 3) que este script no calcula.")
    if p.get("prima_desde") and not integral:
        cs += por_anios(prima, "prima", f(p["prima_desde"]), fin, inc)
    if p.get("vacaciones_desde"):
        cs.append(vacaciones(base("vacaciones"), f(p["vacaciones_desde"]), fin, inc))

    mensual_adicional = None
    if hasta:
        desde = dia_siguiente(fin)
        partes = list(tramos_por_anio(desde, hasta))
        nuevos = [salarios_dejados_percibir(base_reintegro("salarios", d1.year), d1, d2) for d1, d2 in partes]
        mensual_adicional = base_reintegro("salarios", hasta.year)
        for anio in range(fin.year + 1, hasta.year + 1):
            if anio in informados:
                if minimo_del_anio(anio) and base_reintegro("salarios", anio) > informados[anio]:
                    avisos.append(f"Reintegro, {anio}: el salario informado es inferior al mínimo legal y se subió "
                                  f"a ${pesos(base_reintegro('salarios', anio)):,}.")
                continue
            previo = informado(anio) or base("salarios")
            if minimo_del_anio(anio) is None:
                avisos.append(f"Reintegro, {anio}: no hay salario mínimo verificado de ese año. Informa el salario "
                              "en 'salario_reintegro_por_anio'.")
            elif base_reintegro("salarios", anio) > previo:
                avisos.append(f"Reintegro, {anio}: el último salario quedaba por debajo del mínimo legal y se "
                              f"subió a ${pesos(base_reintegro('salarios', anio)):,} (CST art. "
                              f"{'132: 13 SMLMV en el integral' if integral else '148'}).")
            else:
                avisos.append(f"Reintegro, {anio}: se usó el último salario sin incrementos. Si hubo aumento legal, "
                              "convencional o general, infórmalo en 'salario_reintegro_por_anio'.")
        if r.get("porcentajes_aportes"):
            topado = False
            for d1, d2 in partes:
                sal = base_reintegro("salarios", d1.year)   # el IBC sigue al salario que se liquida ese año
                ibc = D(propio("ibc_mensual", r) or (sal * D("0.70") if integral else sal))
                if ibc <= 0:
                    raise ValueError("'ibc_mensual' debe ser mayor que cero.")
                tope = (smlmv if d1.year == fin.year else minimo_del_anio(d1.year) or smlmv) * 25
                topado, ibc = topado or ibc > tope, min(ibc, tope)
                nuevos.append(aportes_seguridad_social(ibc, d1, d2, r["porcentajes_aportes"]))
            if propio("ibc_mensual", r) and len(partes) > 1:
                avisos.append("Se usó el mismo 'ibc_mensual' en todos los años del reintegro: si el salario subió, "
                              "quítalo o corre un archivo por año.")
            if topado:
                avisos.append("El IBC se limitó a 25 SMLMV (Ley 100 de 1993 art. 18, modificado por la "
                              "Ley 797 de 2003 art. 5), con el salario mínimo de cada año.")
            mensual_adicional += ibc * sum(D(v) for v in r["porcentajes_aportes"].values()) / D(100)
        else:
            avisos.append("El reintegro se calculó sin aportes a seguridad social: informa "
                          "'porcentajes_aportes' para incluirlos.")
        if r.get("prestaciones") is not False and not integral:
            for c in por_anios(cesantias, "cesantias", desde, hasta, True, despues=True):
                nuevos += [c, intereses_cesantias(c.valor_a, c.dias, f(c.desde).year)]
            nuevos += por_anios(prima, "prima", desde, hasta, True, despues=True)
            # Promedio de un año completo: 1/12 de cesantías, 1/12 de prima y 12 % de las cesantías.
            mensual_adicional += (base_del_anio("cesantias", hasta.year, True) * D("1.12")
                                  + base_del_anio("prima", hasta.year, True)) / D(12)
        elif not integral:
            avisos.append("El reintegro se calculó sin cesantías, intereses ni prima del período, como pediste.")
        if r.get("vacaciones"):
            nuevos += por_anios(vacaciones, "vacaciones", desde, hasta, True, despues=True)
            mensual_adicional += base_reintegro("vacaciones", hasta.year) / D(24)
        else:
            avisos.append("Las vacaciones del período del reintegro no están incluidas: si se deben se discute, "
                          "porque no hubo servicio. Para sumarlas, escribe \"vacaciones\": true en 'reintegro'.")
        for c in nuevos:
            c.grupo = "reintegro"
            if c.nombre.startswith(("Cesantías", "Intereses", "Prima", "Vacaciones")):
                c.nombre += (f" {f(c.desde).year}" if c.nombre.startswith("Vacaciones") else "") \
                    + " — período del reintegro"
        cs += nuevos

    ind = caso.get("indemnizaciones") or {}
    pedidas = [k for k in ("art64", "termino_fijo_vence", "obra_termina") if ind.get(k)]
    if len(pedidas) > 1:
        raise ValueError(f"Elige una sola indemnización del art. 64 según el contrato: {pedidas}.")
    if ind.get("art64"):
        cs.append(indemnizacion_art64(base("indemnizacion"), ini, fin, smlmv, inc))
    elif pedidas:
        cs.append(indemnizacion_tiempo_restante(base("indemnizacion"), fin, f(ind[pedidas[0]]),
                                                pedidas[0] == "obra_termina"))
    for extra in ind.get("tarifadas") or []:
        cs.append(indemnizacion_dias(
            D(extra.get("base", base("indemnizacion"))), int(extra["dias"]), extra["nombre"],
            extra.get("fundamento", "VERIFICAR fundamento")))

    s = caso.get("sancion_moratoria") or {}
    if s.get("hasta"):
        if f(s["hasta"]) < fin:
            raise ValueError(f"La fecha de corte de la moratoria ({s['hasta']}) es anterior a la terminación ({fin}).")
        cs.append(sancion_moratoria(base("moratoria"), fin, f(s["hasta"]), smlmv,
                                    s.get("demanda_en_24_meses")))

    choque = bool(r.get("hasta") and (pedidas or s.get("hasta")))
    idx = caso.get("indexacion")
    if idx and choque:
        raise ValueError("Con reintegro (principal) y despido o moratoria (subsidiarias) a la vez, la "
                         "indexación se calcula en archivos separados, uno por grupo de pretensiones.")
    if idx:
        hay_mora = any(c.nombre == "Sanción moratoria" for c in cs)
        indexables = [c for c in cs if c.nombre != "Sanción moratoria"
                      and c.grupo != "reintegro"
                      and not (hay_mora and c.nombre.startswith(PRESTACIONES_CON_MORA))]
        if r.get("hasta"):
            avisos.append("La indexación no incluye los salarios y prestaciones del reintegro (se indexan mes a "
                          "mes, cada uno con su IPC) ni los aportes (causan intereses de mora propios).")
        ci = indexacion(sum((c.valor for c in indexables), Decimal(0)),
                        idx["ipc_inicial"], idx["ipc_final"])
        ci.detalle["conceptos_indexados"] = "; ".join(c.nombre for c in indexables)
        cs.append(ci)

    if b < smlmv:
        avisos.append("El salario es inferior al mínimo legal: solo es válido si la jornada es parcial. Compruébalo; "
                      "el script no lo sube, tampoco en los años del reintegro.")
    if pedidas and r.get("hasta"):
        avisos.append("Se calcularon a la vez reintegro e indemnización por despido: se excluyen entre sí. "
                      "Preséntalas como pretensión principal y subsidiaria, no las sumes.")
    if s.get("hasta") and r.get("hasta"):
        avisos.append("Con reintegro el contrato no se entiende terminado: la moratoria del art. 65 no se "
                      "acumula. Preséntalas como principal y subsidiaria.")
    sube = any(auxilio(a) and base_reintegro("salarios", a) > (minimo_del_anio(a) or smlmv) * 2
               for a in range(fin.year, hasta.year + 1)) if hasta and r.get("prestaciones") is not False else False
    if aux and b > smlmv * 2 or sube:
        avisos.append("Informaste auxilio de transporte con un salario superior a 2 SMLMV: confirma que "
                      "corresponda.")

    def suma(excluido) -> int:
        return int(sum((c.valor for c in cs if not excluido or c.grupo != excluido), Decimal(0)))

    return {
        "etiqueta": esc["etiqueta"],
        "base_mensual": int(pesos(b)),
        "conceptos": [c.dic() for c in cs],
        # Principal con reintegro: sin despido ni moratoria. Subsidiaria: sin lo propio del reintegro.
        "total": suma("despido" if choque else None),
        "total_subsidiario": suma("reintegro") if choque else None,
        "mensual_adicional_reintegro": None if mensual_adicional is None else int(pesos(mensual_adicional)),
        "avisos": avisos,
        "descuadres": [c.nombre for c in cs if not c.cuadra],
    }


def texto_auxilio(caso: dict) -> str:
    pedido = caso.get("auxilio_transporte_mensual") or 0
    propios = {int(k): v for k, v in (caso.get("auxilio_por_anio") or {}).items()}
    if all(es_integral(caso, e) for e in caso["escenarios"]) or not (pedido or propios):
        return "no incluido"
    p, r = caso.get("periodos") or {}, caso.get("reintegro") or {}
    fin = f(caso["fecha_terminacion"]).year
    primero = min([fin] + [f(p[k]).year for k in ("cesantias_desde", "prima_desde") if p.get(k)])
    ultimo = max(fin, f(r["hasta"]).year) if r.get("hasta") and r.get("prestaciones") is not False else fin

    def de(anio: int) -> str:
        if anio in propios or pedido != "legal":
            return f"{anio}: ${pesos(auxilio_del_anio(caso, anio)):,} (informado por el usuario)"
        k = constantes_del_anio(anio)
        return f"{anio}: ${k['auxilio_transporte']:,} ({k['norma_auxilio']}, {k['enlace_auxilio']})"

    return "; ".join(de(a) for a in range(primero, ultimo + 1))


def texto_integral(caso: dict) -> str:
    marcas = [es_integral(caso, e) for e in caso["escenarios"]]
    if len(set(marcas)) == 1:
        return "sí" if marcas[0] else "no"
    return "; ".join(f"{e['etiqueta']}: {'sí' if m else 'no'}" for e, m in zip(caso["escenarios"], marcas))


def liquidar(caso: dict) -> dict:
    caso = dict(caso)
    if not caso.get("escenarios"):
        raise ValueError("Falta 'escenarios': al menos uno, con 'etiqueta' y 'base_mensual'.")
    revisar_campos(caso)
    if not caso.get("smlmv_anio"):
        k = constantes_del_anio(f(caso["fecha_terminacion"]).year)
        caso["smlmv_anio"] = k["smlmv"]
        caso["fuente_smlmv"] = f"{k['norma_smlmv']} ({k['enlace_smlmv']}, consultado {k['consultado']})"
    escenarios = [liquidar_escenario(caso, e) for e in caso["escenarios"]]

    comp = caso.get("compensacion") or {}
    compensacion = D(comp.get("monto") or 0)
    smlmv = D(caso["smlmv_anio"])
    # La cuantía se mide con el salario mínimo del año en que se presenta la demanda.
    if caso.get("smlmv_demanda"):
        smlmv_demanda, origen = D(caso["smlmv_demanda"]), "informado por el usuario"
    else:
        anio = f(caso["fecha_calculo"]).year if caso.get("fecha_calculo") else f(caso["fecha_terminacion"]).year
        try:
            smlmv_demanda = D(constantes_del_anio(anio)["smlmv"])
            origen = f"el de {anio}, " + ("año de la fecha de cálculo" if caso.get("fecha_calculo") else
                                          "año de terminación: informa 'smlmv_demanda' si demandas en otro año")
        except ValueError:
            smlmv_demanda = smlmv
            origen = f"NO HAY DATO DE {anio}: se usó el del contrato. Informa 'smlmv_demanda'"
    umbral = smlmv_demanda * 40

    for e in escenarios:
        e["neto_tras_compensacion"] = int(pesos(D(e["total"]) - compensacion))
        e["supera_40_smlmv"] = D(e["total"]) > umbral
        otro = e["total_subsidiario"]
        e["neto_subsidiario"] = None if otro is None else int(pesos(D(otro) - compensacion))
        e["subsidiaria_supera_40_smlmv"] = None if otro is None else D(otro) > umbral
        if otro is not None and e["subsidiaria_supera_40_smlmv"] != e["supera_40_smlmv"]:
            e["avisos"].append(
                "CUANTÍA: la pretensión principal y la subsidiaria quedan a lados distintos del umbral de 40 SMLMV. "
                "Define y sustenta cuál fija la competencia antes de radicar (Ley 2452 de 2025 arts. 13 y 14).")

    delta = None
    if len(escenarios) >= 2:
        base_, pret = escenarios[0], escenarios[-1]
        por_concepto = {}
        for signo, e in ((1, pret), (-1, base_)):   # también lo que solo está en el escenario base
            for c in e["conceptos"]:
                por_concepto[c["concepto"]] = por_concepto.get(c["concepto"], 0) + signo * c["valor"]
        delta = {
            "entre": [base_["etiqueta"], pret["etiqueta"]],
            "por_concepto": por_concepto,
            "total": pret["total"] - base_["total"],
        }

    descuadres = sorted({d for e in escenarios for d in e["descuadres"]})
    return {
        "caso": caso.get("caso", "(sin identificar)"),
        "fecha_calculo": caso.get("fecha_calculo", "(no declarada)"),
        "convencion": {
            "base_tiempo": "30/360",
            "dia_final": "excluido" if caso.get("excluir_dia_final") else "incluido",
            "redondeo": "peso entero, ROUND_HALF_UP",
        },
        "constantes": {
            "smlmv": int(smlmv),
            "fuente_smlmv": caso.get("fuente_smlmv", "NO INFORMADA — verificar y registrar"),
            "smlmv_demanda": int(smlmv_demanda),
            "origen_smlmv_demanda": origen,
            "umbral_40_smlmv": int(pesos(umbral)),
        },
        "insumos": {
            "Ingreso": caso["fecha_inicio"], "Terminación": caso["fecha_terminacion"],
            "Salario integral": texto_integral(caso),
            "Auxilio de transporte": texto_auxilio(caso),
        },
        "escenarios": escenarios,
        "delta_entre_escenarios": delta,
        "compensacion": {
            "monto": int(pesos(compensacion)),
            "imputacion": comp.get("imputacion") or "NO DECLARADA — propón una y justifícala",
        },
        "auditoria": {
            "conceptos_con_descuadre": descuadres,
            "doble_metodo_superado": not descuadres,
            "tolerancia_pesos": str(TOLERANCIA),
        },
    }


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def memoria_markdown(r: dict) -> str:
    c, k = r["convencion"], r["constantes"]
    L = [f"# Memoria de cálculo — {r['caso']}", "",
         f"**Fecha de cálculo:** {r['fecha_calculo']}", "",
         "## Convención declarada", "",
         f"- Base de tiempo: **{c['base_tiempo']}** (todo mes vale 30 días, el año 360).",
         f"- Día final: **{c['dia_final']}**.",
         f"- Redondeo: {c['redondeo']}.", "",
         "## Insumos", ""] + [f"- {a}: {v}" for a, v in r["insumos"].items()] + ["",
         "## Constantes", "",
         f"- SMLMV usado: **${k['smlmv']:,}** — fuente: {k['fuente_smlmv']}",
         f"- Umbral de 40 SMLMV: ${k['umbral_40_smlmv']:,} (con SMLMV de ${k['smlmv_demanda']:,}: "
         f"{k['origen_smlmv_demanda']}). La cuantía usa el salario mínimo del año de la demanda.", ""]

    for e in r["escenarios"]:
        L += [f"## Escenario: {e['etiqueta']}", "",
              f"Base salarial mensual: **${e['base_mensual']:,}**", "",
              "| Concepto | Desde | Hasta | Base en pesos | Qué es la base | Días | Fórmula | Valor | Verificación |",
              "|---|---|---|---:|---|---:|---|---:|:--:|"]
        for x in e["conceptos"]:
            ok = "OK" if x["cuadra"] else f"ERROR Δ${x['diferencia']:,}"
            L.append(f"| {x['concepto']} | {x['desde']} | {x['hasta']} | "
                     f"${x['base_valor']:,} | {x['base_usada']} | {x['dias']} | {x['formula']} | "
                     f"${x['valor']:,} | {ok} |")
        if e["total_subsidiario"] is not None:
            L += ["", "Hay pretensiones que se excluyen: el total es el de la **principal** (reintegro). "
                  f"Total de la **subsidiaria** (despido o moratoria, sin reintegro): "
                  f"**${e['total_subsidiario']:,}** (neto ${e['neto_subsidiario']:,}; ¿supera 40 SMLMV?: "
                  f"{'Sí' if e['subsidiaria_supera_40_smlmv'] else 'No'})"]
        L += ["", f"**Total: ${e['total']:,}**",
              f" · Neto tras compensación: ${e['neto_tras_compensacion']:,}",
              f" · ¿Supera 40 SMLMV?: {'Sí' if e['supera_40_smlmv'] else 'No'}", ""]
        if e["mensual_adicional_reintegro"] is not None:
            L += [f"Por cada mes que pase hasta el reintegro se suman **${e['mensual_adicional_reintegro']:,}** "
                  "(salario, aportes informados y promedio mensual de las prestaciones incluidas).", ""]
        if e["avisos"]:
            L += ["Avisos del escenario:"] + [f"- {a}" for a in e["avisos"]] + [""]
        adv = [x for x in e["conceptos"] if x["advertencia"]]
        if adv:
            L.append("Advertencias:")
            L += [f"- *{x['concepto']}*: {x['advertencia']}" for x in adv]
            L.append("")

    d = r["delta_entre_escenarios"]
    if d:
        L += [f"## Diferencia entre «{d['entre'][0]}» y «{d['entre'][1]}»", "",
              "Es el valor económico de la discusión de fondo.", "",
              "| Concepto | Diferencia |", "|---|---:|"]
        L += [f"| {kk} | ${vv:,} |" for kk, vv in d["por_concepto"].items()]
        L += ["", f"**Diferencia total: ${d['total']:,}**", ""]

    comp = r["compensacion"]
    L += ["## Compensación", "",
          f"- Monto recibido: ${comp['monto']:,}",
          f"- Imputación: {comp['imputacion']}", "",
          "## Auditoría", ""]
    a = r["auditoria"]
    if a["doble_metodo_superado"]:
        L.append("- Doble método superado en todos los conceptos (diferencia ≤ $1).")
    else:
        L.append(f"- **FALLA**: descuadre en {', '.join(a['conceptos_con_descuadre'])}. "
                 "No entregar hasta corregir.")
    L += ["- El doble método detecta errores de cuenta, no de derecho: que cada concepto proceda y que la "
          "base sea la correcta lo revisa el abogado que firma.",
          "- Confirma cada constante en su fuente oficial antes de radicar.", ""]
    return "\n".join(L)


def informe_consola(r: dict) -> str:
    L = ["=" * 78, f"LIQUIDACIÓN — {r['caso']}", "=" * 78,
         f"Convención: {r['convencion']['base_tiempo']}, día final "
         f"{r['convencion']['dia_final']} | SMLMV ${r['constantes']['smlmv']:,}",
         f"Fuente SMLMV: {r['constantes']['fuente_smlmv']}",
         f"40 SMLMV: ${r['constantes']['umbral_40_smlmv']:,} (salario mínimo de la demanda: "
         f"{r['constantes']['origen_smlmv_demanda']})", ""]
    for e in r["escenarios"]:
        L.append(f"--- {e['etiqueta']} (base ${e['base_mensual']:,}) ---")
        for x in e["conceptos"]:
            marca = "OK " if x["cuadra"] else "ERR"
            L.append(f"  [{marca}] {x['concepto']:<55} ${x['valor']:>15,}")
        L.append(f"  {'TOTAL':<61} ${e['total']:>15,}")
        if e["total_subsidiario"] is not None:
            L.append(f"  {'TOTAL SUBSIDIARIO (sin reintegro)':<61} ${e['total_subsidiario']:>15,}")
            L.append(f"  {'Neto de la subsidiaria':<61} ${e['neto_subsidiario']:>15,}")
            L.append(f"  ¿La subsidiaria supera 40 SMLMV? {'Sí' if e['subsidiaria_supera_40_smlmv'] else 'No'}")
        L.append(f"  {'Neto tras compensación':<61} ${e['neto_tras_compensacion']:>15,}")
        L.append(f"  ¿Supera 40 SMLMV? {'Sí' if e['supera_40_smlmv'] else 'No'}")
        if e["mensual_adicional_reintegro"] is not None:
            L.append(f"  Cada mes adicional hasta el reintegro: ${e['mensual_adicional_reintegro']:,}")
        L += [f"  AVISO: {a}" for a in e["avisos"]]
        L += [f"  Nota ({x['concepto']}): {x['advertencia']}" for x in e["conceptos"] if x["advertencia"]]
        L.append("")
    d = r["delta_entre_escenarios"]
    if d:
        L.append(f"DIFERENCIA «{d['entre'][0]}» vs «{d['entre'][1]}»: ${d['total']:,}")
        L.append("  (es el valor económico de la discusión de fondo)")
        L.append("")
    a = r["auditoria"]
    L.append("AUDITORÍA: doble método superado." if a["doble_metodo_superado"]
             else f"AUDITORÍA FALLIDA en: {', '.join(a['conceptos_con_descuadre'])}")
    L.append("El doble método detecta errores de cuenta, no de derecho. Confirma bases y constantes.")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Plantilla y pruebas
# ---------------------------------------------------------------------------

def plantilla() -> dict:
    """Caso ficticio. Los campos en None no se calculan."""
    return {
        "caso": "EJEMPLO FICTICIO — reliquidación por pago discutido",
        "fecha_calculo": "2026-12-01",
        "fecha_inicio": "2024-03-01",
        "fecha_terminacion": "2026-08-20",
        "excluir_dia_final": False,
        "smlmv_anio": None,
        "fuente_smlmv": None,
        "smlmv_demanda": None,
        "auxilio_transporte_mensual": 0,
        "salario_integral": False,
        "escenarios": [
            {"etiqueta": "Base — como liquidó el empleador", "base_mensual": 3000000},
            {"etiqueta": "Pretendido — con el pago discutido", "base_mensual": 4000000,
             "bases": {"vacaciones": 4000000}}
        ],
        "periodos": {
            "cesantias_desde": "2026-01-01",
            "prima_desde": "2026-07-01",
            "vacaciones_desde": "2026-03-01"
        },
        "indemnizaciones": {
            "art64": False,
            "termino_fijo_vence": None,
            "obra_termina": None,
            "tarifadas": [
                {"nombre": "Indemnización de 180 días", "dias": 180,
                 "fundamento": "Ley 361 de 1997 art. 26"}
            ]
        },
        "reintegro": {"hasta": None, "prestaciones": True, "vacaciones": False,
                      "porcentajes_aportes": {"pension": 16, "salud": 12.5}},
        "sancion_moratoria": {"hasta": None, "demanda_en_24_meses": None},
        "indexacion": None,
        "compensacion": {"monto": 10000000,
                         "imputacion": "declarar a qué concepto se imputa y con qué criterio"}
    }


def autotest() -> int:
    """Casos resueltos a mano a partir de la norma. Cada línea dice de dónde sale lo esperado."""
    import random
    fallas, corridas = [], 0
    SM = Decimal("1750905")

    def igual(nombre, obtenido, esperado):
        nonlocal corridas
        corridas += 1
        bien = obtenido == esperado
        print(f"[{'OK' if bien else 'FALLA'}] {nombre}: {obtenido} (esperado {esperado})")
        if not bien:
            fallas.append(nombre)

    # Conteo de días: dos métodos sobre 8.000 pares, y anclas de calendario.
    random.seed(13)
    pares = [(a, a + timedelta(days=random.randint(0, 2500)))
             for a in (date(2018, 1, 1) + timedelta(days=random.randint(0, 3600)) for _ in range(8000))]
    igual("Conteo de días, discrepancias entre métodos",
          sum(dias_formula(a, b) != dias_tramos(a, b) for a, b in pares), 0)
    for a, b, esp in [(date(2025, 1, 1), date(2025, 12, 31), 360), (date(2026, 1, 1), date(2026, 6, 30), 180),
                      (date(2024, 2, 1), date(2024, 2, 29), 30), (date(2026, 4, 15), date(2026, 4, 15), 1)]:
        igual(f"Días {a} a {b}", dias_formula(a, b), esp)

    # Prestaciones de un año completo.
    anio = (date(2025, 1, 1), date(2025, 12, 31))
    c = cesantias(3000000, *anio)
    igual("Cesantías: un mes de salario por año (art. 249)", pesos(c.valor_a), Decimal(3000000))
    igual("Intereses: 12 % de las cesantías (Ley 52/75)",
          pesos(intereses_cesantias(c.valor_a, c.dias, 2025).valor_a), Decimal(360000))
    igual("Vacaciones: 15 días por año (art. 186)", pesos(vacaciones(3000000, *anio).valor_a), Decimal(1500000))
    alt = prima(3000000, date(2026, 1, 1), date(2026, 1, 31), False)
    igual("Excluir el día final: 29 días de prima", pesos(alt.valor_a), Decimal(241667))
    igual("Excluir el día final: los métodos cuadran", alt.cuadra, True)

    # Art. 64, indefinido. Salario inferior a 10 SMLMV.
    def a64(sal, d1, d2):
        x = indemnizacion_art64(sal, d1, d2, SM)
        igual(f"  cuadre art. 64 {d1} a {d2}", x.cuadra, True)
        return pesos(x.valor_a)
    igual("Art. 64: 6 meses = 30 días completos", a64(3000000, date(2026, 1, 1), date(2026, 6, 30)), Decimal(3000000))
    igual("Art. 64: 1 día de servicio = 30 días", a64(3000000, date(2026, 1, 1), date(2026, 1, 1)), Decimal(3000000))
    igual("Art. 64: 1 año exacto = 30 días", a64(3000000, date(2025, 1, 1), date(2025, 12, 31)), Decimal(3000000))
    igual("Art. 64: 2 años y medio = 30+20+10 = 60 días", a64(3000000, date(2024, 1, 1), date(2026, 6, 30)), Decimal(6000000))
    igual("Art. 64: salario alto, 6 meses = 20 días", a64(30000000, date(2026, 1, 1), date(2026, 6, 30)), Decimal(20000000))
    igual("Art. 64: salario alto, 3 años = 20+15+15 = 50 días", a64(30000000, date(2023, 1, 1), date(2025, 12, 31)), Decimal(50000000))
    igual("Art. 64: 10 SMLMV exactos usa la tabla alta (20 días)",
          a64(SM * 10, date(2026, 1, 1), date(2026, 6, 30)), pesos(SM * 10 * 20 / 30))
    igual("Término fijo: faltaban 3 meses", pesos(indemnizacion_tiempo_restante(
        3000000, date(2026, 3, 31), date(2026, 6, 30), False).valor_a), Decimal(9000000))
    igual("Obra: faltaban 5 días, mínimo 15", pesos(indemnizacion_tiempo_restante(
        3000000, date(2026, 3, 31), date(2026, 4, 5), True).valor_a), Decimal(1500000))

    # Art. 65.
    fin = date(2023, 12, 31)
    igual("Moratoria: 10 días de mora", sancion_moratoria(3000000, fin, date(2024, 1, 10), SM).dias, 10)
    igual("Moratoria: salario superior al mínimo, 3 años de mora, tope 720",
          sancion_moratoria(3000000, fin, date(2026, 12, 31), SM, True).dias, 720)
    igual("Moratoria: salario mínimo, 3 años de mora, sin tope",
          sancion_moratoria(SM, fin, date(2026, 12, 31), SM, True).dias, 1080)
    igual("Moratoria: superior al mínimo y sin demanda en 24 meses, 0 días",
          sancion_moratoria(3000000, fin, date(2026, 12, 31), SM, False).dias, 0)

    igual("180 días sobre 3.000.000", pesos(indemnizacion_dias(3000000, 180, "X", "Y").valor_a), Decimal(18000000))
    igual("Aportes: un mes, IBC 1.000.000 al 28,5 %", pesos(aportes_seguridad_social(
        1000000, date(2026, 1, 1), date(2026, 1, 31), {"pension": 16, "salud": 12.5}).valor_a), Decimal(285000))
    igual("Indexación 100 a 110: incremento", pesos(indexacion(10000000, 100, 110).valor_a), Decimal(1000000))

    # Caso completo: reintegro desde el día siguiente, auxilio solo en cesantías y prima, sin doble capital.
    caso = {"caso": "prueba", "fecha_inicio": "2026-01-01", "fecha_terminacion": "2026-06-30",
            "auxilio_transporte_mensual": 200000,
            "escenarios": [{"etiqueta": "único", "base_mensual": 2800000}],
            "periodos": {"cesantias_desde": "2026-01-01", "vacaciones_desde": "2026-01-01"},
            "reintegro": {"hasta": "2026-07-31"}, "indexacion": {"ipc_inicial": 100, "ipc_final": 110}}
    r = liquidar(caso)["escenarios"][0]
    v = {x["concepto"]: x["valor"] for x in r["conceptos"]}
    igual("Caso: cesantías con auxilio (3.000.000 / 2)", v["Cesantías 2026"], 1500000)
    igual("Caso: vacaciones sin auxilio (2.800.000 / 4)", v["Vacaciones (compensación)"], 700000)
    igual("Caso: reintegro, un mes exacto", v["Salarios dejados de percibir 2026"], 2800000)
    # Un mes de prestaciones del reintegro: 250.000 de cesantías, 2.500 de intereses y 250.000 de prima.
    igual("Caso: total = 5.592.500 más 10 % de lo indexable (2.290.000)", r["total"], 5821500)
    # 2.800.000 + (3.000.000 × 1,12 + 3.000.000) / 12
    igual("Caso: valor de cada mes adicional", r["mensual_adicional_reintegro"], 3330000)
    igual("Caso: el salario mínimo sale del archivo con su decreto",
          "Decreto 1469 de 2025" in liquidar(caso)["constantes"]["fuente_smlmv"], True)

    # El 31 no existe en 30/360: terminar un día 30 no puede sumar un día.
    igual("Mora del 30-ene al 28-feb: 30 días",
          sancion_moratoria(3600000, date(2026, 1, 30), date(2026, 2, 28), SM).dias, 30)
    igual("Mora del 31-ene al 28-feb: también 30 días",
          sancion_moratoria(3600000, date(2026, 1, 31), date(2026, 2, 28), SM).dias, 30)
    igual("Término fijo: termina 30-mar y vence 30-jun, 9.000.000", pesos(indemnizacion_tiempo_restante(
        3000000, date(2026, 3, 30), date(2026, 6, 30), False).valor_a), Decimal(9000000))

    # Salario integral de 13 SMLMV (22.761.765): vacaciones de medio año y aportes sobre el 70 %.
    integral = {"fecha_inicio": "2026-01-01", "fecha_terminacion": "2026-06-30", "salario_integral": True,
                "escenarios": [{"etiqueta": "integral", "base_mensual": 22761765}],
                "periodos": {"cesantias_desde": "2026-01-01", "prima_desde": "2026-01-01",
                             "vacaciones_desde": "2026-01-01"},
                "reintegro": {"hasta": "2026-07-31", "porcentajes_aportes": {"pension": 16}}}
    v = {x["concepto"]: x["valor"] for x in liquidar(integral)["escenarios"][0]["conceptos"]}
    igual("Integral: solo vacaciones, salarios y aportes", sorted(v),
          ["Aportes a seguridad social 2026", "Salarios dejados de percibir 2026", "Vacaciones (compensación)"])
    igual("Integral: vacaciones 22.761.765 / 4", v["Vacaciones (compensación)"], 5690441)
    igual("Integral: aportes 22.761.765 × 70 % × 16 %", v["Aportes a seguridad social 2026"], 2549318)

    # Auxilio legal leído del archivo: (2.400.000 + 249.095) / 2.
    legal = {"fecha_inicio": "2026-01-01", "fecha_terminacion": "2026-06-30", "fecha_calculo": "2026-12-01",
             "auxilio_transporte_mensual": "legal", "compensacion": None,
             "escenarios": [{"etiqueta": "legal", "base_mensual": 2400000}],
             "periodos": {"cesantias_desde": "2026-01-01"}}
    igual("Auxilio legal de 2026 en cesantías", liquidar(legal)["escenarios"][0]["conceptos"][0]["valor"], 1324548)

    # Reintegro y despido a la vez: totales separados. 2.400.000 de un mes y 2.400.000 de 30 días.
    ambos = dict(legal, periodos=None, reintegro={"hasta": "2026-07-31"}, indemnizaciones={"art64": True})
    e = liquidar(ambos)["escenarios"][0]
    # Principal: 2.400.000 + 220.758 (cesantías) + 2.208 (intereses) + 220.758 (prima).
    igual("Principal y subsidiaria no se suman", (e["total"], e["total_subsidiario"]), (2843724, 2400000))
    viejo = dict(legal, fecha_inicio="2023-01-01", fecha_terminacion="2023-06-30", periodos=None)
    igual("Umbral de 40 SMLMV con el año de la demanda (2026)",
          liquidar(viejo)["constantes"]["umbral_40_smlmv"], 70036200)
    alto = dict(legal, periodos=None, escenarios=[{"etiqueta": "alto", "base_mensual": 100000000}],
                reintegro={"hasta": "2026-07-31", "porcentajes_aportes": {"pension": 16}})
    igual("Aportes con tope de 25 SMLMV (43.772.625 × 16 %)",
          liquidar(alto)["escenarios"][0]["conceptos"][1]["valor"], 7003620)

    # Un año de reintegro con 3.000.000: 36.000.000 + 3.000.000 + 3.000.000 y los intereses de cada año.
    largo = {"fecha_inicio": "2025-01-01", "fecha_terminacion": "2026-06-30",
             "escenarios": [{"etiqueta": "único", "base_mensual": 3000000}], "reintegro": {"hasta": "2027-06-30"}}
    e = liquidar(largo)["escenarios"][0]
    igual("Reintegro de un año con prestaciones (dos tramos de 1.500.000 al 6 %)", e["total"], 42180000)
    igual("Reintegro sin prestaciones, si se pide", liquidar(dict(
        largo, reintegro={"hasta": "2027-06-30", "prestaciones": False}))["escenarios"][0]["total"], 36000000)

    # Salario mínimo de 2023: 2024 × 12, 2025 × 12 y 2026 por 11 meses y 24 días (11,8).
    minimo = {"fecha_inicio": "2023-01-01", "fecha_terminacion": "2023-12-31",
              "escenarios": [{"etiqueta": "mínimo", "base_mensual": 1160000}],
              "reintegro": {"hasta": "2026-12-24", "prestaciones": False}}
    e = liquidar(minimo)["escenarios"][0]
    igual("Reintegro de varios años: nunca menos del mínimo de cada uno", e["total"],
          1300000 * 12 + 1423500 * 12 + 1750905 * 118 // 10)
    propio = dict(largo, reintegro={"hasta": "2027-06-30", "prestaciones": False},
                  escenarios=[{"etiqueta": "x", "base_mensual": 3000000,
                               "salario_reintegro_por_anio": {"2027": 3300000}}])
    igual("Reintegro con incremento informado: 18.000.000 + 19.800.000",
          liquidar(propio)["escenarios"][0]["total"], 37800000)
    # Lo informado para el reintegro no toca lo causado antes del retiro, tampoco en el mismo año.
    mismo = {"fecha_inicio": "2025-01-01", "fecha_terminacion": "2026-06-30", "indemnizaciones": {"art64": True},
             "sancion_moratoria": {"hasta": "2026-12-24"}, "reintegro": {"hasta": "2026-12-24"},
             "escenarios": [{"etiqueta": "x", "base_mensual": 3000000}]}
    subido = dict(mismo, escenarios=[dict(mismo["escenarios"][0], salario_reintegro_por_anio={"2026": 4000000})])
    e, e2 = liquidar(mismo)["escenarios"][0], liquidar(subido)["escenarios"][0]
    igual("Aumento del año del retiro: la subsidiaria no cambia (4.000.000 + 17.400.000)",
          (e["total_subsidiario"], e2["total_subsidiario"]), (21400000, 21400000))
    igual("Aumento del año del retiro: los salarios sí (4.000.000 × 5,8)", e2["conceptos"][0]["valor"], 23200000)
    vac = {"fecha_inicio": "2023-01-01", "fecha_terminacion": "2023-12-31",
           "reintegro": {"hasta": "2026-12-24", "prestaciones": False, "vacaciones": True}}

    def solo_vacaciones(escenario: dict) -> int:
        return sum(c["valor"] for c in liquidar(dict(vac, escenarios=[escenario]))["escenarios"][0]["conceptos"]
                   if c["concepto"].startswith("Vacaciones"))
    igual("Vacaciones del reintegro con el salario de cada año (4, 5 y 6 millones)", solo_vacaciones(
        {"etiqueta": "x", "base_mensual": 3000000,
         "salario_reintegro_por_anio": {"2024": 4000000, "2025": 5000000, "2026": 6000000}}), 7450000)
    igual("Vacaciones del reintegro con el mínimo de cada año",
          solo_vacaciones({"etiqueta": "x", "base_mensual": 1160000}), 2222612)
    integro = dict(vac, reintegro={"hasta": "2026-12-24"},
                   escenarios=[{"etiqueta": "x", "base_mensual": 15080000, "salario_integral": True}])
    igual("Integral en el mínimo: 13 SMLMV de cada año del reintegro", liquidar(integro)["escenarios"][0]["total"],
          pesos(13 * (Decimal(1300000 + 1423500) * 12 + Decimal(1750905) * Decimal("11.8"))))
    igual("Un salario informado se conserva en los años siguientes", liquidar(dict(
        vac, reintegro={"hasta": "2025-12-31", "prestaciones": False},
        escenarios=[{"etiqueta": "x", "base_mensual": 3000000, "salario_reintegro_por_anio": {"2024": 3500000}}]
        ))["escenarios"][0]["total"], 84000000)
    def aportes(base_mensual: int, bases: dict) -> int:
        return sum(c["valor"] for c in liquidar({
            "fecha_inicio": "2023-01-01", "fecha_terminacion": "2023-12-31",
            "escenarios": [{"etiqueta": "x", "base_mensual": base_mensual, "bases": bases}],
            "reintegro": {"hasta": "2026-12-30", "porcentajes_aportes": {"pension": 16}}})["escenarios"][0]["conceptos"]
            if c["concepto"].startswith("Aportes"))
    # 16 % de 1.300.000 × 12, 1.423.500 × 12 y 1.750.905 × 12, redondeado por año.
    igual("Aportes con el mínimo de cada año", aportes(1160000, {"salarios": 1160000}), 2496000 + 2733120 + 3361738)
    igual("Aportes sobre la base propia de salarios (4.000.000 × 36 × 16 %)",
          aportes(3000000, {"salarios": 4000000}), 23040000)
    lados = {"fecha_inicio": "2000-01-01", "fecha_terminacion": "2026-06-30", "indemnizaciones": {"art64": True},
             "escenarios": [{"etiqueta": "x", "base_mensual": 5000000}], "reintegro": {"hasta": "2026-07-10"}}
    e = liquidar(lados)["escenarios"][0]
    igual("Cuantía: avisa si principal y subsidiaria caen a lados distintos",
          (e["supera_40_smlmv"], e["subsidiaria_supera_40_smlmv"], any("CUANTÍA" in a for a in e["avisos"])),
          (False, True, True))

    # Prima de varios años con el auxilio de cada uno: 1.962.000 + 2.000.000 + 1.024.548 (2.049.095 / 2).
    varios = dict(legal, fecha_inicio="2024-01-01", periodos={"prima_desde": "2024-01-01"},
                  escenarios=[{"etiqueta": "mínimo", "base_mensual": 1800000}])
    igual("Prima de 2024 a 2026 con el auxilio de cada año",
          liquidar(varios)["escenarios"][0]["total"], 4986548)
    igual("La memoria muestra la base en pesos", "$2,049,095" in memoria_markdown(liquidar(varios)), True)

    # Integral contra ordinario: la marca va en el escenario. Medio año de 24.000.000.
    mixto = {"fecha_inicio": "2026-01-01", "fecha_terminacion": "2026-06-30",
             "escenarios": [{"etiqueta": "integral", "base_mensual": 24000000, "salario_integral": True},
                            {"etiqueta": "ordinario", "base_mensual": 24000000}],
             "periodos": {"cesantias_desde": "2026-01-01", "prima_desde": "2026-01-01"}}
    r = liquidar(mixto)
    igual("Integral contra ordinario: 12.000.000 + 720.000 + 12.000.000",
          (r["escenarios"][0]["total"], r["delta_entre_escenarios"]["total"]), (0, 24720000))
    dos_ibc = dict(largo, escenarios=[{"etiqueta": "a", "base_mensual": 5000000, "ibc_mensual": 3000000},
                                      {"etiqueta": "b", "base_mensual": 5000000}],
                   reintegro={"hasta": "2026-07-31", "porcentajes_aportes": {"pension": 16}})
    igual("IBC propio de cada escenario", [next(c["valor"] for c in e["conceptos"] if "Aportes" in c["concepto"])
                                          for e in liquidar(dos_ibc)["escenarios"]], [480000, 800000])
    igual("Moratoria: sin demanda aún y sin cumplirse 24 meses, sí corre",
          sancion_moratoria(3000000, date(2026, 6, 30), date(2026, 12, 31), SM, False).dias, 180)

    p = liquidar(plantilla())
    igual("Plantilla: doble método superado", p["auditoria"]["doble_metodo_superado"], True)
    igual("Plantilla: la diferencia total cuadra", p["delta_entre_escenarios"]["total"],
          p["escenarios"][1]["total"] - p["escenarios"][0]["total"])
    for nombre, accion in [("fecha final anterior a la inicial", lambda: dias_formula(date(2026, 5, 1), date(2026, 4, 1))),
                           ("período anterior al ingreso", lambda: liquidar(
                               dict(legal, periodos={"vacaciones_desde": "2020-01-01"}))),
                           ("base común de cesantías con dos escenarios", lambda: liquidar(
                               dict(plantilla(), periodos={"cesantias_desde": "2025-01-01",
                                                           "cesantias_base_por_anio": {"2025": 1}}))),
                           ("IBC común con dos escenarios", lambda: liquidar(dict(
                               dos_ibc, reintegro=dict(dos_ibc["reintegro"], ibc_mensual=3000000)))),
                           ("un campo mal escrito", lambda: liquidar(dict(
                               legal, escenarios=[{"etiqueta": "x", "base_mensual": 1, "integral": True}]))),
                           ("un «no» escrito entre comillas", lambda: liquidar(dict(
                               legal, sancion_moratoria={"hasta": "2026-12-31", "demanda_en_24_meses": "false"}))),
                           ("reintegro anterior al retiro", lambda: liquidar(dict(
                               largo, reintegro={"hasta": "2025-06-30"}))),
                           ("un año fuera del caso", lambda: liquidar(dict(
                               legal, periodos={"cesantias_desde": "2026-01-01",
                                                "cesantias_base_por_anio": {"2042": 1}}))),
                           ("vencimiento anterior a la terminación", lambda: indemnizacion_tiempo_restante(
                               3000000, date(2026, 6, 30), date(2025, 12, 31), False)),
                           ("año sin decreto", lambda: constantes_del_anio(2100))]:
        try:
            accion()
            igual(f"Rechaza {nombre}", False, True)
        except ValueError:
            igual(f"Rechaza {nombre}", True, True)

    print(f"\nAutotest: {corridas - len(fallas)} de {corridas} correctas."
          + ("" if not fallas else " FALLAS: " + " | ".join(fallas)))
    return 1 if fallas else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Liquidador laboral colombiano con doble método.")
    ap.add_argument("--entrada")
    ap.add_argument("--memoria", help="Ruta para escribir la memoria de cálculo en Markdown.")
    ap.add_argument("--json", help="Ruta para el resultado en JSON.")
    ap.add_argument("--excluir-dia-final", action="store_true",
                    help="Corre el escenario alterno sin contar el último día.")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--plantilla", action="store_true")
    ap.add_argument("--autotest", action="store_true")
    args = ap.parse_args()

    if args.autotest:
        return autotest()
    if args.plantilla:
        print(json.dumps(plantilla(), indent=2, ensure_ascii=False))
        return 0

    if args.demo:
        caso = plantilla()
    elif args.entrada:
        try:
            with open(args.entrada, "r", encoding="utf-8") as fh:
                caso = json.load(fh)
        except (OSError, ValueError) as e:
            print(f"No se pudo leer {args.entrada}: {e}", file=sys.stderr)
            return 2
    else:
        ap.error("Usa --entrada, --demo, --plantilla o --autotest.")
        return 2

    if args.excluir_dia_final:
        caso["excluir_dia_final"] = True

    try:
        r = liquidar(caso)
    except (ValueError, KeyError, TypeError, ArithmeticError) as e:
        falta = f"falta el campo {e}" if isinstance(e, KeyError) else str(e)
        print(f"No se pudo liquidar: {falta}", file=sys.stderr)
        return 2
    print(informe_consola(r))

    if args.memoria:
        with open(args.memoria, "w", encoding="utf-8") as fh:
            fh.write(memoria_markdown(r))
        print(f"\nMemoria de cálculo: {args.memoria}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(r, fh, indent=2, ensure_ascii=False)
        print(f"JSON: {args.json}")

    return 0 if r["auditoria"]["doble_metodo_superado"] else 1


if __name__ == "__main__":
    sys.exit(main())
