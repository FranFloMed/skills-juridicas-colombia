"""
Utilidades de cálculo para conceptos jurídicos colombianos.

FILOSOFÍA DE ESTE MÓDULO
------------------------
1. NO trae constantes precargadas (SMLMV, UVT, IPC, tasas). Cambian cada año y hardcodearlas
   induce errores silenciosos. Se inyectan como argumentos, y su fuente debe quedar citada en la
   memoria de cálculo del concepto.
2. Toda cifra que vaya al concepto se calcula dos veces. `verificar_doble_metodo` compara los dos
   resultados; el segundo cálculo lo escribe quien usa el módulo, por un camino distinto.
3. Las bases de días (360 vs 365) se declaran explícitamente, nunca se asumen.

USO TÍPICO
----------
    from calculos import Constantes, verificar_doble_metodo
    c = Constantes(anio=2026, smlmv=..., auxilio_transporte=..., fuente="Decreto ... de 2025")
    ...
    verificar_doble_metodo(valor_a, valor_b, "cesantías")

Comprobación: python3 calculos.py --autotest. Sin dependencias ni conexión a internet.

ADVERTENCIA: este módulo hace ARITMÉTICA, no derecho. Decidir qué se liquida, desde cuándo y si
está prescrito es una decisión jurídica que se toma antes de tocar el teclado.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional


# ---------------------------------------------------------------------------
# Constantes del caso (inyectadas y con fuente)
# ---------------------------------------------------------------------------

@dataclass
class Constantes:
    """Constantes económicas del año aplicable. TODAS deben venir de fuente oficial verificada."""
    anio: int
    smlmv: Optional[Decimal] = None                 # Decreto anual del Gobierno
    auxilio_transporte: Optional[Decimal] = None    # Decreto anual del Gobierno
    uvt: Optional[Decimal] = None                   # Resolución DIAN
    ipc_anual: Optional[Decimal] = None             # DANE (en fracción: 0.0512 = 5.12%)
    interes_bancario_corriente: Optional[Decimal] = None  # Resolución Superfinanciera (fracción E.A.)
    fuente: str = ""                                # Norma/resolución + enlace

    def exigir(self, *campos: str) -> None:
        """Falla ruidosamente si falta una constante necesaria. Mejor un error que un número inventado."""
        faltantes = [c for c in campos if getattr(self, c) is None]
        if faltantes:
            raise ValueError(
                f"Constantes faltantes para {self.anio}: {faltantes}. "
                "Búsquelas en fuente oficial antes de calcular. NO las estime."
            )
        if not self.fuente:
            raise ValueError("Debe registrar la fuente oficial de las constantes (norma + enlace).")


# ---------------------------------------------------------------------------
# Utilidades base
# ---------------------------------------------------------------------------

def pesos(x) -> Decimal:
    """Redondeo al peso colombiano (half-up)."""
    return Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def dias_360(d1: date, d2: date, incluir_final: bool = True) -> int:
    """
    Días bajo mes comercial de 30 días (base 360), habitual en liquidaciones laborales.
    `incluir_final` debe decidirse jurídicamente y declararse en la memoria de cálculo.
    """
    if d2 < d1:
        raise ValueError(f"Fechas invertidas: {d2} es anterior a {d1}.")
    y1, m1, dd1 = d1.year, d1.month, min(d1.day, 30)
    # Llegar al último día de un mes es llegar al día 30, también en febrero: el mes completo vale 30.
    fin_de_mes = (d2 + timedelta(days=1)).month != d2.month
    y2, m2, dd2 = d2.year, d2.month, 30 if fin_de_mes else d2.day
    dias = (y2 - y1) * 360 + (m2 - m1) * 30 + (dd2 - dd1)
    return dias + 1 if incluir_final else dias


def dias_calendario(d1: date, d2: date, incluir_final: bool = True) -> int:
    """Días calendario reales (base 365). Método independiente para verificación cruzada."""
    dias = (d2 - d1).days
    return dias + 1 if incluir_final else dias


def verificar_doble_metodo(valor_a, valor_b, etiqueta: str, tolerancia=Decimal("1")) -> Decimal:
    """
    Compara el resultado de dos métodos de cálculo independientes.
    Si difieren más de la tolerancia (por defecto $1 de redondeo), NO se entrega: hay un error.
    """
    a, b = Decimal(str(valor_a)), Decimal(str(valor_b))
    dif = abs(a - b)
    if dif > tolerancia:
        raise AssertionError(
            f"[AUDITORÍA ARITMÉTICA] '{etiqueta}': los dos métodos NO coinciden.\n"
            f"  Método 1: {a}\n  Método 2: {b}\n  Diferencia: {dif}\n"
            f"Corrija el error antes de incorporar la cifra al concepto."
        )
    print(f"[OK] {etiqueta}: doble método coincide ({a}, dif={dif}).")
    return pesos(a)


def prueba_razonabilidad(valor, minimo, maximo, etiqueta: str) -> None:
    """Sanity check de magnitud. Un resultado fuera de rango es un error, no un hallazgo."""
    v = Decimal(str(valor))
    if not (Decimal(str(minimo)) <= v <= Decimal(str(maximo))):
        raise AssertionError(
            f"[RAZONABILIDAD] '{etiqueta}' = {v} está fuera del rango plausible "
            f"[{minimo}, {maximo}]. Revise entradas, unidades y fórmula."
        )
    print(f"[OK] {etiqueta}: magnitud plausible ({v}).")


# ---------------------------------------------------------------------------
# Bloques de cálculo frecuentes
# ---------------------------------------------------------------------------

def base_liquidacion(salario_basico, promedio_variable=0, auxilio_transporte=0,
                     incluye_auxilio: bool = True) -> Decimal:
    """
    Base de liquidación prestacional.
    OJO JURÍDICO: el auxilio de transporte se incluye para cesantías y prima, pero NO para
    vacaciones. Esa decisión se toma antes, y aquí solo se refleja con `incluye_auxilio`.
    """
    base = Decimal(str(salario_basico)) + Decimal(str(promedio_variable))
    if incluye_auxilio:
        base += Decimal(str(auxilio_transporte))
    return base


def proporcional(base, dias: int, divisor: int = 360) -> Decimal:
    """Regla de tres estándar de liquidaciones: base * dias / divisor."""
    return Decimal(str(base)) * Decimal(dias) / Decimal(divisor)


def indexar_ipc(valor, ipc_final, ipc_inicial) -> Decimal:
    """
    Indexación / corrección monetaria: VP = valor * (IPC_final / IPC_inicial).
    Usar los ÍNDICES del DANE (no las variaciones porcentuales). Citar la fuente y el mes exacto.
    """
    return Decimal(str(valor)) * (Decimal(str(ipc_final)) / Decimal(str(ipc_inicial)))


def _validar_tasa_y_dias(tasa, dias) -> None:
    """La tasa va en fracción (0.12 = 12 %). Un 12 escrito como 12 multiplicaría el resultado por cien."""
    if not 0 <= Decimal(str(tasa)) <= 1:
        raise ValueError(f"Tasa {tasa}: escríbela en fracción, por ejemplo 0.12 para 12 %.")
    if dias < 0:
        raise ValueError(f"Días negativos: {dias}.")


def interes_simple(capital, tasa_anual, dias: int, base: int = 365) -> Decimal:
    """
    Interés simple. `tasa_anual` es una tasa NOMINAL anual en fracción (0.12 = 12 % anual).
    Una tasa efectiva anual (E.A.), como la que certifica la Superfinanciera, no se aplica aquí
    tal cual: se usa `interes_compuesto` o se convierte antes a la periodicidad del cobro.
    """
    _validar_tasa_y_dias(tasa_anual, dias)
    return Decimal(str(capital)) * Decimal(str(tasa_anual)) * Decimal(dias) / Decimal(base)


def interes_compuesto(capital, tasa_ea, dias: int, base: int = 365) -> Decimal:
    """Interés compuesto: C * ((1+i)^(d/base) - 1), con `tasa_ea` efectiva anual en fracción."""
    _validar_tasa_y_dias(tasa_ea, dias)
    c = Decimal(str(capital))
    i = Decimal(str(tasa_ea))
    exp = Decimal(dias) / Decimal(base)
    return c * ((Decimal(1) + i) ** exp - Decimal(1))


# ---------------------------------------------------------------------------
# Autotest del módulo
# ---------------------------------------------------------------------------

def autotest() -> int:
    """Casos resueltos a mano. Las cifras son inventadas."""
    fallas = []

    def igual(nombre, obtenido, esperado):
        bien = obtenido == esperado
        print(f"[{'OK' if bien else 'FALLA'}] {nombre}: {obtenido}")
        if not bien:
            fallas.append(nombre)

    igual("año completo, base 360", dias_360(date(2025, 1, 1), date(2025, 12, 31)), 360)
    igual("año completo, calendario", dias_calendario(date(2025, 1, 1), date(2025, 12, 31)), 365)
    igual("febrero completo, base 360", dias_360(date(2025, 2, 1), date(2025, 2, 28)), 30)
    igual("enero y febrero, base 360", dias_360(date(2025, 1, 1), date(2025, 2, 28)), 60)
    igual("febrero bisiesto completo, base 360", dias_360(date(2024, 2, 1), date(2024, 2, 29)), 30)
    igual("mes de 31 días, base 360", dias_360(date(2025, 1, 1), date(2025, 1, 31)), 30)
    igual("un solo día, base 360", dias_360(date(2025, 3, 10), date(2025, 3, 10)), 1)
    igual("medio año, base 360", dias_360(date(2025, 1, 1), date(2025, 6, 30)), 180)
    igual("proporcional: 2.000.000 x 180 / 360", pesos(proporcional(2_000_000, 180)), Decimal(1_000_000))
    igual("base sin auxilio", base_liquidacion(1_000_000, 0, 200_000, incluye_auxilio=False), Decimal(1_000_000))
    igual("base con auxilio", base_liquidacion(1_000_000, 0, 200_000), Decimal(1_200_000))
    igual("indexación: índice de 100 a 110", pesos(indexar_ipc(1_000_000, 110, 100)), Decimal(1_100_000))
    igual("interés simple 12 % por un año", pesos(interes_simple(1_000_000, "0.12", 365)), Decimal(120_000))
    igual("interés compuesto 21 % por dos años", pesos(interes_compuesto(1_000_000, "0.21", 730)), Decimal(464_100))
    igual("redondeo al peso", pesos("10.5"), Decimal(11))

    def debe_fallar(nombre, funcion, error):
        try:
            funcion()
        except error:
            print(f"[OK] {nombre}: avisa el error")
        else:
            print(f"[FALLA] {nombre}: no avisó")
            fallas.append(nombre)

    debe_fallar("constante sin dato", lambda: Constantes(anio=2026).exigir("smlmv"), ValueError)
    debe_fallar("constante sin fuente", lambda: Constantes(anio=2026, smlmv=Decimal(1)).exigir("smlmv"), ValueError)
    debe_fallar("fechas invertidas", lambda: dias_360(date(2025, 2, 1), date(2025, 1, 1)), ValueError)
    debe_fallar("tasa escrita como 12", lambda: interes_simple(100, 12, 30), ValueError)
    debe_fallar("días negativos", lambda: interes_simple(100, "0.12", -5), ValueError)
    debe_fallar("dos métodos que no coinciden", lambda: verificar_doble_metodo(100, 105, "x"), AssertionError)
    debe_fallar("valor fuera de rango", lambda: prueba_razonabilidad(10, 20, 30, "x"), AssertionError)

    print("Autotest:", "OK" if not fallas else "FALLAS: " + " | ".join(fallas))
    return 1 if fallas else 0


if __name__ == "__main__":
    raise SystemExit(autotest())
