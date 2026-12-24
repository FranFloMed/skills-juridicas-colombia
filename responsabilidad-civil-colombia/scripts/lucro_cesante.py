#!/usr/bin/env python3
"""Lucro cesante consolidado y futuro. Sin conexión a internet.

Fórmulas (leídas en Consejo de Estado, Sección Tercera, exp. 31170 y 19146;
ver references/fuentes.md):
  actualización  Ra = R * índice_final / índice_inicial
  consolidado    S  = Ra * ((1+i)^n - 1) / i
  futuro         S  = Ra * ((1+i)^n - 1) / (i * (1+i)^n)
  i = 0.004867 mensual (6 % anual).

Rechaza valores no finitos, más de 1200 meses, meses y fechas a la vez, y
pérdida de capacidad (lesiones) junto con gastos propios (muerte).

El script no presume nada: porcentajes, índices, meses y vida probable los
entrega quien lo usa, con su prueba. No hace acrecimiento ni reparto.

Ejemplo:
  python3 lucro_cesante.py --renta 2000000 --ipc-inicial 100 --ipc-final 120 \
      --gastos-propios 25 --fecha-hecho 2024-03-10 --fecha-corte 2026-12-24 \
      --meses-futuros 240
"""
import argparse
import calendar
import contextlib
import io
import math
import sys
from datetime import date

I = 0.004867
MAX_MESES = 1200  # 100 años


def meses_entre(a, b):
    """Meses completos entre dos fechas más los días sobrantes / 30."""
    if b < a:
        raise ValueError("la fecha de corte es anterior al hecho")

    def sumar(f, m):
        anio, mes = divmod(f.year * 12 + f.month - 1 + m, 12)
        dia = min(f.day, calendar.monthrange(anio, mes + 1)[1])
        return date(anio, mes + 1, dia)

    m = (b.year - a.year) * 12 + b.month - a.month
    if sumar(a, m) > b:
        m -= 1
    return m + min((b - sumar(a, m)).days, 29) / 30


def renta_actualizada(renta, ipc_ini, ipc_fin, prestaciones=0.0,
                      perdida=100.0, gastos=0.0):
    valores = (renta, ipc_ini, ipc_fin, prestaciones, perdida, gastos)
    if not all(math.isfinite(v) for v in valores):
        raise ValueError("todos los valores deben ser números finitos")
    if renta <= 0 or ipc_ini <= 0 or ipc_fin <= 0:
        raise ValueError("renta e índices deben ser positivos")
    for p in (prestaciones, perdida, gastos):
        if not 0 <= p <= 100:
            raise ValueError("los porcentajes van de 0 a 100")
    if perdida < 100 and gastos > 0:
        raise ValueError("lesiones (--perdida) y muerte (--gastos-propios) "
                         "no se combinan")
    return (renta * ipc_fin / ipc_ini * (1 + prestaciones / 100)
            * (perdida / 100) * (1 - gastos / 100))


def validar_meses(n):
    if not math.isfinite(n):
        raise ValueError("los meses deben ser un número finito")
    if n < 0:
        raise ValueError("meses negativos")
    if n > MAX_MESES:
        raise ValueError(f"más de {MAX_MESES} meses: revisa la cifra")


def consolidado(ra, n):
    validar_meses(n)
    return ra * ((1 + I) ** n - 1) / I


def futuro(ra, n):
    validar_meses(n)
    return ra * ((1 + I) ** n - 1) / (I * (1 + I) ** n)


def autotest():
    fallos = []

    def igual(nombre, a, b, tol):
        if abs(a - b) > tol:
            fallos.append(f"{nombre}: {a} != {b}")

    # Método independiente: sumar mes por mes (sin la fórmula cerrada).
    for ra in (1_000_000.0, 232_309.0, 3_456_789.0):
        for n in (1, 12, 120, 396):
            acumulado, saldo = 0.0, 0.0
            for _ in range(n):  # cada cuota vencida gana interés
                saldo = saldo * (1 + I) + ra
            factor = 1.0
            for _ in range(n):  # cada cuota futura se descuenta
                factor /= 1 + I
                acumulado += ra * factor
            igual(f"consolidado {ra} {n}", consolidado(ra, n), saldo, 0.01)
            igual(f"futuro {ra} {n}", futuro(ra, n), acumulado, 0.01)
    # Cifra publicada en la sentencia 31170 del Consejo de Estado.
    igual("caso 31170", consolidado(232_309, 210.36), 84_814_490, 1)
    # Valores a mano.
    igual("un mes consolidado", consolidado(1000, 1), 1000, 1e-6)
    igual("un mes futuro", futuro(1000, 1), 1000 / 1.004867, 1e-6)
    igual("renta", renta_actualizada(1_000_000, 100, 150, 25, 50, 0),
          937_500, 1e-6)
    igual("gastos", renta_actualizada(2_000_000, 100, 100, gastos=25),
          1_500_000, 1e-6)
    igual("meses exactos",
          meses_entre(date(2024, 1, 15), date(2026, 1, 15)), 24, 1e-9)
    igual("meses con días",
          meses_entre(date(2026, 1, 1), date(2026, 3, 16)), 2.5, 1e-9)
    igual("fin de mes",
          meses_entre(date(2026, 1, 31), date(2026, 2, 28)), 1, 1e-9)
    # Entradas que deben rechazarse (código 2) y una válida (código 0).
    base = ["--renta", "1000", "--ipc-inicial", "100", "--ipc-final", "100"]
    meses = ["--meses-consolidado", "12"]
    hecho = ["--fecha-hecho", "2025-01-01"]
    corte = ["--fecha-corte", "2026-01-01"]

    def codigo(args):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida), \
                contextlib.redirect_stderr(salida):
            try:
                return ejecutar(args)
            except SystemExit as e:
                return e.code

    igual("válida", codigo(base + hecho + corte), 0, 0)
    for nombre, args in (
        ("renta nan", ["--renta", "nan"] + base[2:] + meses),
        ("renta inf", ["--renta", "inf"] + base[2:] + meses),
        ("desborde", ["--renta", "1e308", "--ipc-inicial", "1",
                      "--ipc-final", "1e10"] + meses),
        ("meses enormes", base + ["--meses-consolidado", "1e7"]),
        ("meses nan", base + meses + ["--meses-futuros", "nan"]),
        ("meses y fechas", base + meses + hecho + corte),
        ("meses y una fecha", base + meses + hecho),
        ("fechas invertidas", base + ["--fecha-hecho", "2026-01-01",
                                      "--fecha-corte", "2025-01-01"]),
        ("pérdida y gastos", base + meses + ["--perdida", "50",
                                             "--gastos-propios", "25"]),
    ):
        igual(nombre, codigo(args), 2, 0)
    if fallos:
        print("\n".join(fallos))
        return 1
    print("autotest: todo correcto")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--autotest", action="store_true")
    p.add_argument("--renta", type=float, help="ingreso mensual histórico")
    p.add_argument("--ipc-inicial", type=float, help="IPC del mes del ingreso")
    p.add_argument("--ipc-final", type=float, help="IPC más reciente")
    p.add_argument("--prestaciones", type=float, default=0,
                   help="%% que se suma por prestaciones (solo si procede)")
    p.add_argument("--perdida", type=float, default=100,
                   help="%% de pérdida de capacidad (lesiones)")
    p.add_argument("--gastos-propios", type=float, default=0,
                   help="%% que se resta por gastos de la víctima (muerte)")
    p.add_argument("--fecha-hecho", type=date.fromisoformat)
    p.add_argument("--fecha-corte", type=date.fromisoformat)
    p.add_argument("--meses-consolidado", type=float)
    p.add_argument("--meses-futuros", type=float, default=0)
    a = p.parse_args(argv)
    if a.autotest:
        return autotest()
    if None in (a.renta, a.ipc_inicial, a.ipc_final):
        p.error("faltan --renta, --ipc-inicial e --ipc-final")
    n_c = a.meses_consolidado
    if n_c is not None and (a.fecha_hecho or a.fecha_corte):
        p.error("da --meses-consolidado o las fechas, no ambos")
    if n_c is None:
        if not (a.fecha_hecho and a.fecha_corte):
            p.error("da --meses-consolidado o --fecha-hecho y --fecha-corte")
        n_c = meses_entre(a.fecha_hecho, a.fecha_corte)
    ra = renta_actualizada(a.renta, a.ipc_inicial, a.ipc_final,
                           a.prestaciones, a.perdida, a.gastos_propios)
    c, f = consolidado(ra, n_c), futuro(ra, a.meses_futuros)
    if not math.isfinite(c + f):
        raise ValueError("el resultado no es finito: revisa las cifras")
    print(f"Renta base actualizada (Ra): {ra:,.2f}")
    print(f"  = {a.renta:,.2f} x {a.ipc_final}/{a.ipc_inicial}"
          f" x (1+{a.prestaciones}%) x {a.perdida}% x (1-{a.gastos_propios}%)")
    print(f"Consolidado  n={n_c:.2f} meses: {c:,.0f}")
    print(f"Futuro       n={a.meses_futuros:.2f} meses: {f:,.0f}")
    print(f"Total: {c + f:,.0f}")
    print("Borrador: comprobar índices, porcentajes, meses y criterio de la sala.")
    return 0


def ejecutar(argv=None):
    try:
        return main(argv)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(ejecutar())
