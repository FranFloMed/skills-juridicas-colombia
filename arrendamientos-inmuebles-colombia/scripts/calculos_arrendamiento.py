#!/usr/bin/env python3
"""Tope de reajuste de vivienda urbana y fechas límite de preaviso. No usa internet.

Reajuste (Ley 820 de 2003, arts. 18 y 20):
  python3 calculos_arrendamiento.py reajuste --canon 1000000 --fecha 2026-03-01 \
      --ultimo-reajuste 2025-03-01 [--ipc 5.10 --anio-ipc 2025 --fuente URL] \
      [--valor-comercial N --avaluo N]
  --ultimo-reajuste: fecha desde la que rige el canon actual; en el primer reajuste, la fecha
  de inicio del contrato.
Preaviso (vivienda: 3 meses, arts. 22 y 24; local: 6 meses, C. de Co. art. 520):
  python3 calculos_arrendamiento.py preaviso --vencimiento 2027-06-30 --tipo vivienda [--hoy AAAA-MM-DD]
  --vencimiento: ÚLTIMO DÍA del término o de la prórroga (no el aniversario del inicio).
"""
import argparse
import calendar
import sys
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_DOWN

# Solo valores leídos en fuente oficial (ver references/fuentes.md).
IPC_VERIFICADO = {
    2025: (Decimal("5.10"), "https://www.dane.gov.co/files/operaciones/IPC/dic2025/cp-IPC-dic2025.pdf"),
}
MESES_PREAVISO = {"vivienda": 3, "local": 6}
# Control de digitación (p. ej. 510 en vez de 5.10), no es una regla legal.
IPC_RAZONABLE = (Decimal(-5), Decimal(30))


def positivo(valor, nombre):
    valor = Decimal(valor)
    if not valor.is_finite() or valor <= 0:
        raise ValueError(f"{nombre}: debe ser un número mayor que cero.")
    return valor


def numero(texto):
    try:
        return Decimal(texto)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"no es un número (use punto decimal): {texto}")


def sumar_meses(f, n):
    total = f.year * 12 + f.month - 1 + n
    anio, mes = divmod(total, 12)
    return date(anio, mes + 1, min(f.day, calendar.monthrange(anio, mes + 1)[1]))


def reajuste(canon, fecha, ultimo, ipc=None, anio_ipc=None, fuente=None,
             valor_comercial=None, avaluo=None):
    canon = positivo(canon, "Canon")
    if valor_comercial is not None:
        valor_comercial = positivo(valor_comercial, "Valor comercial")
    if avaluo is not None:
        avaluo = positivo(avaluo, "Avalúo catastral")
    if fecha < sumar_meses(ultimo, 12):
        raise ValueError(f"No han pasado 12 meses: desde {sumar_meses(ultimo, 12)} (art. 20).")
    requerido = fecha.year - 1
    if ipc is None:
        if requerido not in IPC_VERIFICADO:
            raise ValueError(f"Falta el IPC de {requerido}: ábralo en el DANE y pase --ipc, --anio-ipc y --fuente.")
        ipc, fuente = IPC_VERIFICADO[requerido]
        anio_ipc = requerido
    elif anio_ipc != requerido or not fuente:
        raise ValueError(f"El IPC debe ser el de {requerido}, con --anio-ipc y --fuente (art. 20).")
    ipc = Decimal(str(ipc))
    if not ipc.is_finite() or not IPC_RAZONABLE[0] <= ipc <= IPC_RAZONABLE[1]:
        raise ValueError(f"IPC fuera de rango ({ipc}): escríbalo en porcentaje, p. ej. 5.10.")
    # IPC negativo: el art. 20 autoriza incrementar, no calcula rebajas.
    tope = (canon * (1 + max(ipc, Decimal(0)) / 100)).quantize(Decimal("1"), rounding=ROUND_DOWN)
    notas = [f"IPC {anio_ipc}: {ipc} % ({fuente})"]
    if anio_ipc in IPC_VERIFICADO and ipc != Decimal(str(IPC_VERIFICADO[anio_ipc][0])):
        notas.append(f"ALERTA: el IPC {anio_ipc} verificado es {IPC_VERIFICADO[anio_ipc][0]} %; "
                     "usaste otro valor.")
    bases = []
    if valor_comercial is not None:
        bases.append(valor_comercial)
    if avaluo is not None:
        bases.append(2 * avaluo)
    if bases:
        maximo = (min(bases) / 100).quantize(Decimal("1"), rounding=ROUND_DOWN)
        notas.append(f"Tope del art. 18: {maximo}")
        if tope > maximo:
            tope = maximo
            notas.append("El art. 18 limita el reajuste.")
        if canon > maximo:
            notas.append("ALERTA: el canon actual ya supera el tope del art. 18; no procede reajuste.")
        if valor_comercial is None:
            notas.append("Cota provisional: falta el valor comercial, que puede bajar el tope.")
        if avaluo is None:
            notas.append("Cota provisional: falta el avalúo catastral, que puede bajar el tope.")
    else:
        notas.append("Falta comprobar el tope del art. 18 (valor comercial y avalúo catastral).")
    return tope, notas


def preaviso(vencimiento, tipo, hoy):
    limite = sumar_meses(vencimiento, -MESES_PREAVISO[tipo])
    return limite, (limite - hoy).days


def autotest():
    d = date
    assert reajuste(1_000_000, d(2026, 3, 1), d(2025, 3, 1))[0] == 1_051_000
    # art. 18: base 90 millones (2 x 45) -> tope 900.000; no baja el canon vigente
    assert reajuste(880_000, d(2026, 3, 1), d(2025, 3, 1), valor_comercial=120_000_000,
                    avaluo=45_000_000)[0] == 900_000
    for malo in (lambda: reajuste(1_000_000, d(2026, 2, 28), d(2025, 3, 1)),
                 lambda: reajuste(1_000_000, d(2027, 3, 1), d(2026, 3, 1)),
                 lambda: reajuste(1_000_000, d(2027, 3, 1), d(2026, 3, 1), ipc=5.1, anio_ipc=2025, fuente="x")):
        try:
            malo()
        except ValueError:
            pass
        else:
            raise AssertionError("debió fallar")
    # art. 18: nunca se informa un canon máximo por encima del tope, aun con un solo dato
    f, u = d(2026, 3, 1), d(2025, 3, 1)
    for datos in ({"valor_comercial": 90_000_000, "avaluo": 80_000_000},
                  {"valor_comercial": 90_000_000}, {"avaluo": 45_000_000}):
        tope, notas = reajuste(1_000_000, f, u, **datos)
        assert tope == 900_000 and any("ya supera" in n for n in notas), datos
        assert any("provisional" in n for n in notas) == (len(datos) == 1), datos
    assert reajuste(1_000_000, f, u, valor_comercial=200_000_000)[0] == 1_051_000
    assert reajuste(1_000_000, f, u, ipc="-0.5", anio_ipc=2025, fuente="x")[0] == 1_000_000
    nan, inf = Decimal("NaN"), Decimal("Infinity")
    invalidos = [{"canon": nan}, {"canon": inf}, {"canon": 0}, {"valor_comercial": nan},
                 {"valor_comercial": inf}, {"avaluo": 0}, {"avaluo": -1}]
    invalidos += [{"ipc": x, "anio_ipc": 2025, "fuente": "x"} for x in (510, -50, nan, inf)]
    for cambio in invalidos:
        try:
            reajuste(**{"canon": 1_000_000, "fecha": f, "ultimo": u, **cambio})
        except ValueError:
            pass
        else:
            raise AssertionError(f"debió fallar: {cambio}")
    assert preaviso(d(2027, 6, 30), "vivienda", d(2026, 12, 24))[0] == d(2027, 3, 30)
    assert preaviso(d(2027, 5, 31), "vivienda", d(2026, 12, 24))[0] == d(2027, 2, 28)
    assert preaviso(d(2027, 6, 30), "local", d(2026, 12, 24)) == (d(2026, 12, 30), 6)
    print("autotest: correcto")


def main():
    if "--autotest" in sys.argv:
        return autotest()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="orden", required=True)
    r = s.add_parser("reajuste")
    r.add_argument("--canon", required=True, type=numero)
    r.add_argument("--fecha", required=True, type=date.fromisoformat)
    r.add_argument("--ultimo-reajuste", required=True, type=date.fromisoformat)
    r.add_argument("--ipc", type=numero)
    r.add_argument("--anio-ipc", type=int)
    r.add_argument("--fuente")
    r.add_argument("--valor-comercial", type=numero)
    r.add_argument("--avaluo", type=numero)
    v = s.add_parser("preaviso")
    v.add_argument("--vencimiento", required=True, type=date.fromisoformat)
    v.add_argument("--tipo", required=True, choices=MESES_PREAVISO)
    v.add_argument("--hoy", type=date.fromisoformat, default=date.today())
    a = p.parse_args()
    if a.orden == "reajuste":
        try:
            tope, notas = reajuste(a.canon, a.fecha, a.ultimo_reajuste, a.ipc, a.anio_ipc,
                                   a.fuente, a.valor_comercial, a.avaluo)
        except ValueError as e:
            sys.exit(str(e))
        print(f"Canon máximo: {tope}")
        print("\n".join(notas))
    else:
        limite, dias = preaviso(a.vencimiento, a.tipo, a.hoy)
        if dias < 0:
            print(f"ALERTA: la fecha límite ({limite}) ya pasó.")
        elif dias < 15:
            print(f"ALERTA: quedan {dias} días; límite {limite}.")
        else:
            print(f"Último día para que el aviso esté entregado: {limite} (quedan {dias} días).")
        if a.tipo == "local":
            print("Los 6 meses aplican al desahucio de los ordinales 2 y 3 del art. 518 (C. de Co. art. 520).")
            print("Envíe con margen y conserve prueba de la entrega; verifique festivos.")
        else:
            print("Envíe con margen por servicio postal autorizado y verifique festivos y entrega.")


if __name__ == "__main__":
    main()
