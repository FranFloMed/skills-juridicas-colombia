# Bases de cálculo y constantes: dónde se pierden las liquidaciones

## Contenido

- [1. Las constantes se buscan, nunca se recuerdan](#1-las-constantes-se-buscan-nunca-se-recuerdan)
- [2. Cada concepto tiene su base. Decláralas antes de calcular](#2-cada-concepto-tiene-su-base-decláralas-antes-de-calcular)
- [3. Salario, ingreso total e IBC: tres cosas distintas](#3-salario-ingreso-total-e-ibc-tres-cosas-distintas)
- [4. Escenarios: por qué casi nunca hay un solo número](#4-escenarios-por-qué-casi-nunca-hay-un-solo-número)
- [5. Compensación e imputación](#5-compensación-e-imputación)
- [6. Errores que la auditoría encuentra una y otra vez](#6-errores-que-la-auditoría-encuentra-una-y-otra-vez)

Dos cosas hunden una liquidación: usar una sola base para todo, y recordar una constante en lugar
de buscarla. Este archivo ataca las dos.

---

## 1. Las constantes se buscan, nunca se recuerdan

| Constante | Quién la fija | Dónde verificarla |
|---|---|---|
| SMLMV y auxilio de transporte | Decretos anuales del Gobierno | `assets/constantes-anuales.json` trae 2019 a 2027. Para otro año, el decreto en el normograma de la Cancillería, SUIN-Juriscol o el Diario Oficial |
| UVT | Resolución anual de la DIAN | Portal DIAN |
| IPC (indexación) | DANE | Serie oficial del DANE: anota base, mes inicial y mes final |
| Interés bancario corriente y de usura | Resolución de la Superintendencia Financiera | Resolución del período |
| Tarifas de aportes (pensión, salud, riesgos) | Ley 100/93 y normas reglamentarias | Verificar vigencia; cambian |

Para cada una, registra en la memoria: **valor, año o mes, norma que la fija, enlace y fecha de
consulta**. Una constante sin esos cinco datos es un hallazgo de auditoría, no un dato.

Si el decreto aplicable tiene una demanda de nulidad en curso, **dilo**: cambia el escenario de
riesgo y el cliente debe saberlo.

---

## 2. Cada concepto tiene su base. Decláralas antes de calcular

| Concepto | Base | Advertencia frecuente |
|---|---|---|
| **Cesantías** | Último salario mensual; promedio del último año si fue variable o cambió en los últimos meses. | Incluye auxilio de transporte cuando corresponde. Elegir mal la base entre "último" y "promedio" es el error más común en salarios variables. |
| **Intereses a las cesantías** | Cesantías causadas × 12 % anual, proporcional al tiempo. | Se calculan sobre las cesantías **del período**, no sobre el acumulado histórico. |
| **Prima de servicios** | Salario del semestre; promedio si varió. | Incluye el auxilio de transporte de quien tiene derecho a él (Ley 1 de 1963 art. 7). |
| **Vacaciones** | Último salario; promedio del año si es variable. | Sin auxilio de transporte, horas extras ni descanso obligatorio (CST arts. 189 y 192). Se compensan en proporción aunque no se complete el año (Ley 995 de 2005 art. 1). |
| **Indemnización art. 64 CST** | Salario, con fórmula según tipo de contrato y rango salarial. | La fórmula 30+20 / 20+15 es solo para indefinido, y el primer año se paga **completo** aunque se haya trabajado menos. Fijo: tiempo que faltaba. Obra: lo mismo, mínimo 15 días. |
| **Indemnizaciones tarifadas en días** | El salario que la norma indique. | Define si incluye los pagos cuya naturaleza se discute y corre **los dos escenarios**. |
| **Sanción moratoria** | Un día de salario por día de mora. | Base 30/360 desde el día siguiente a la terminación. Sin tope si gana hasta 1 SMLMV; si gana más, tope de 24 meses y luego intereses. Sin demanda en ese plazo, solo intereses. |
| **Salarios dejados de percibir** | Salario a la terminación. | Declara si aplicas incrementos legales, convencionales o por IPC. |
| **Salario integral** | No se liquidan cesantías, intereses ni prima; sí vacaciones. | Comprueba el pacto escrito y el mínimo (CST art. 132). Aportes sobre el 70 % (Ley 797 de 2003 art. 5). |
| **Indexación** | Mes a mes, con el IPC de cuando cada suma se hizo exigible. | Aplicar un solo índice a todo el período infla o reduce el resultado. No se acumula con la moratoria. |
| **Aportes** | **IBC**, no el salario sin más, hasta 25 SMLMV. | Verifica el límite de pagos no salariales excluibles de la base. |

---

## 3. Salario, ingreso total e IBC: tres cosas distintas

Confundirlos produce liquidaciones que parecen correctas y no lo son.

- **Salario**: lo que retribuye el servicio. Es la base de prestaciones e indemnizaciones.
- **Ingreso total**: todo lo que el trabajador recibe, salarial o no. Sirve para medir la realidad
  económica y para calcular equivalencias (por ejemplo, si una suma pagada coincide con una
  indemnización tarifada), pero **no** es automáticamente la base de nada.
- **IBC**: la base sobre la que se cotiza, con reglas propias de inclusión y exclusión.

Cuando el caso discute si un pago es salarial, escribe los tres números por separado y di cuál usas
para cada concepto. Esa claridad, sola, previene la mitad de las objeciones de la contraparte.

---

## 4. Escenarios: por qué casi nunca hay un solo número

Si la naturaleza de un pago está en disputa, hay al menos dos liquidaciones correctas: la que
resulta si el juez acoge tu tesis y la que resulta si no. Preséntalas en paralelo.

El **delta** entre ambas es información estratégica de primer orden:
- es lo que realmente se juega en el pleito, y la respuesta a "¿cuánto vale el caso?";
- determina si la pretensión vale el esfuerzo probatorio que exige.

Nombra cada escenario por su **supuesto**, no por su resultado: "con el pago reconocido como
salarial" dice algo; "escenario optimista" no dice nada y suena a presentación comercial.

---

## 5. Compensación e imputación

Dos reglas prácticas:

1. **Ofrece la compensación tú.** Pedir el reintegro y callar lo recibido entrega un argumento
   gratis a la contraparte y erosiona la buena fe procesal ante el juez.
2. **La imputación la propone quien primero la razona.** Si el acuerdo descompone la suma por
   concepto, úsala y cita la cláusula. Si la suma es global, propón una imputación con criterio
   explícito y explica por qué. El silencio no es neutral: lo llena la contraparte.

Deja constancia de si la compensación se aplica **antes o después** de la indexación: cambia el
resultado y es una objeción clásica.

---

## 6. Errores que la auditoría encuentra una y otra vez

- Base de tiempo no declarada, o distinta entre conceptos sin explicarlo.
- Cifra del cuerpo del escrito distinta de la de la tabla o de la de las pretensiones.
- Auxilio de transporte incluido donde no va, o excluido donde sí.
- Divisor equivocado (360 donde iba 720): duplica el resultado y pasa inadvertido si nadie mira la
  magnitud.
- Indexación sumada a la moratoria sobre las mismas prestaciones: la Corte las considera incompatibles
  (CSJ SL17025-2016). El script las separa.
- Primer año del art. 64 reducido en proporción al tiempo servido.
- Compensación aplicada dos veces, o no aplicada.
- Sanción moratoria pedida como si fuera automática.
- Prescripción no descontada: se reclaman períodos ya prescritos y se debilita todo el conjunto.

Antes de entregar, pide una revisión independiente (la skill `auditoria-legal-normativa`, si está
instalada, u otra persona). Es mejor que el error lo encuentre tu auditor y no el juez.
