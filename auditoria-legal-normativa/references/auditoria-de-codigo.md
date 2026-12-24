# Auditoría del código que produjo las cifras

## Contenido

- [1. Dinero y precisión](#1-dinero-y-precisión)
- [2. Tiempo](#2-tiempo)
- [3. El "segundo método" tiene que ser realmente independiente](#3-el-segundo-método-tiene-que-ser-realmente-independiente)
- [4. Divisores, unidades y constantes](#4-divisores-unidades-y-constantes)
- [5. Lógica condicional](#5-lógica-condicional)
- [6. Salida y trazabilidad](#6-salida-y-trazabilidad)
- [7. Reproducibilidad](#7-reproducibilidad)
- [Cómo se reporta](#cómo-se-reporta)

Si los números de un escrito salieron de un script, **el script es parte del escrito**. Una
liquidación correcta en apariencia y equivocada en el código es indefendible en audiencia, porque
el error no se ve hasta que la contraparte lo encuentra.

Audita el código con la misma hipótesis que el documento: **hay un error, encuéntralo**.

---

## 1. Dinero y precisión

- [ ] ¿El dinero está en `float`? **Es un defecto que siempre se reporta**, y es 🟠 si cambia la cifra final. `0.1 + 0.2 != 0.3` en punto
      flotante; en liquidaciones largas el error se acumula. Debe usarse `Decimal` (o enteros en
      centavos) y la conversión debe hacerse desde cadena, no desde `float`:
      `Decimal("3000000")`, nunca `Decimal(3000000.0)`.
- [ ] ¿El redondeo está declarado y es consistente? ¿`ROUND_HALF_UP` (convención que se declara, no regla legal) o
      el redondeo bancario por defecto de Python, que no es el mismo?
- [ ] ¿Se redondea una sola vez al final, o en cada paso intermedio? Redondear en cada paso
      distorsiona el total; hacerlo solo al final es lo correcto, pero debe decirse.

## 2. Tiempo

- [ ] ¿Qué base de días usa: 30/360, 365, real/real? ¿Está declarada en la salida?
- [ ] ¿Incluye o excluye el día inicial y el día final? Pruébalo con un período de **un solo día**:
      debe dar 1, no 0 ni 2.
- [ ] ¿Cómo trata febrero y los meses de 31 días? Este es el punto donde más fallan las
      implementaciones: la convención laboral colombiana cuenta **30 días por mes**, de modo que
      trabajar febrero completo son 30 días, no 28.
- [ ] ¿Las fechas se parsean con formato explícito? Un `DD/MM` leído como `MM/DD` da errores que
      parecen plausibles y por eso no se detectan.
- [ ] Casos borde a correr siempre: período de un día; período que cruza año; período que empieza o
      termina el día 31; período que termina el último día de febrero; fecha final anterior a la
      inicial (debe fallar con un error claro, no devolver un negativo silencioso).

## 3. El "segundo método" tiene que ser realmente independiente

Este es el hallazgo más frecuente y el más engañoso. Un script que calcula
`base * dias / 360` y "verifica" con `base * dias / 360` escrito de otra forma **no verifica nada**:
reproduce el mismo error dos veces y devuelve "OK".

Un segundo método independiente cambia la **estructura** del cálculo, no la sintaxis:
- fórmula cerrada sobre el total **vs.** acumulación en bucle mes a mes;
- cálculo agregado **vs.** suma de tramos;
- aritmética directa **vs.** reconstrucción desde una tabla de devengos.

Prueba de fuego: **introduce a propósito un error** en uno de los dos métodos y comprueba que el
chequeo lo detecta. Si no lo detecta, el doble método es decorativo.

## 4. Divisores, unidades y constantes

- [ ] ¿Cada divisor es el correcto para su concepto? Un 360 donde iba 720 multiplica el resultado
      por dos y pasa desapercibido si nadie mira la magnitud.
- [ ] ¿Hay mezcla de bases mensuales y diarias sin convertir? (`salario/30` vs. `salario/360`).
- [ ] ¿Hay constantes legales **embebidas** en el código (SMLMV, UVT, IPC, tasas)? Es un defecto:
      caducan en silencio. Deben entrar como dato, o estar en un archivo aparte fechado por año, con su
      fuente registrada.
- [ ] ¿Cada constante usada aparece en la salida con su valor y su norma de origen?

## 5. Lógica condicional

- [ ] Los umbrales (`<` vs. `<=`): ¿qué pasa exactamente en el valor frontera? Un salario igual a
      10 SMLMV cae en una regla o en otra, y el código tiene que decidirlo explícitamente.
- [ ] Las ramas de la condición, ¿cubren todos los casos? ¿Hay un `else` que absorbe silenciosamente
      situaciones no previstas?
- [ ] ¿La función se aplica a supuestos para los que no fue escrita? (p. ej., una fórmula de
      indemnización de contrato indefinido aplicada a un contrato a término fijo). Debe advertirlo.

- [ ] **¿La regla coincide con el texto de la norma?** Abre el artículo y resuelve a mano un caso por cada
      rama, sobre todo los límites. Un doble método no detecta una regla mal entendida: los dos caminos
      repiten el mismo error y el resultado sale en verde. Ejemplo: reducir en proporción el primer año
      de la indemnización del art. 64 del CST, que la ley ordena pagar completo.

## 6. Salida y trazabilidad

- [ ] ¿La salida muestra **fórmula, datos de entrada y resultado**, o solo el resultado? Una cifra
      sin memoria de cálculo no es auditable por el juez ni por la contraparte.
- [ ] ¿Declara base de tiempo, tratamiento de extremos y redondeo?
- [ ] ¿Señala qué constantes NO fueron verificadas por el propio script?
- [ ] Si la verificación interna falla, ¿el script lo dice de forma visible y devuelve código de
      salida distinto de cero, o lo entierra en un `print` entre otros cien?

## 7. Reproducibilidad

- [ ] ¿Se puede volver a correr con los mismos insumos y obtener el mismo resultado?
- [ ] ¿Hay aleatoriedad sin semilla fija? (Relevante en simulaciones: sin semilla, el informe no es
      reproducible y la contraparte puede obtener otro número con el mismo método.)
- [ ] ¿Los insumos están guardados en un archivo, o se escribieron a mano en la consola y se
      perdieron?

---

## Cómo se reporta

Cada defecto de código va al informe con su severidad y, cuando cambia una cifra, con el
**impacto cuantificado**:

```
🔴 CRÍTICO — scripts/liquidacion.py, función vacaciones()
   Defecto: divisor 360 donde corresponde 720.
   Impacto: la compensación de vacaciones quedó al doble ($3.000.000 en vez de $1.500.000).
   Efecto en el escrito: la pretensión 4 y el total de la cuantía están mal.
   Corrección: cambiar el divisor y recalcular todos los totales dependientes.
```

Un hallazgo de código sin impacto cuantificado es una observación, no un hallazgo.
