# Auditoría final: bibliográfica, aritmética y de coherencia

Se ejecuta **siempre** antes de entregar. No es un trámite: es lo que separa un concepto firmable de
un texto bonito. Si un ítem falla, se corrige o se declara — nunca se maquilla.

---

## A. Auditoría bibliográfica

Recorrer el documento y construir la tabla de fuentes. **Toda** norma, sentencia, concepto o doctrina
mencionada en el cuerpo debe aparecer aquí.

| # | Fuente (identificación completa) | Tipo | Lo que se le atribuye | ¿Está en la *ratio*? | Vigencia | Semáforo | Enlace |
|---|---|---|---|---|---|---|---|

Checklist:

- [ ] Cada sentencia fue **abierta y leída** en fuente oficial o espejo normativo confiable en esta sesión.
- [ ] Número, fecha, corporación/sala y magistrado ponente **coinciden con el texto**, no con el recuerdo.
- [ ] La tesis atribuida **está en la *ratio decidendi***, no en un *obiter* ni en un salvamento.
- [ ] La nomenclatura corresponde a la corporación y al año (C-/SU-/T-, SL/SC/SP-AAAA, radicado CE).
- [ ] Ninguna sentencia aparece con dos años o dos ponentes distintos dentro del mismo documento.
- [ ] Cada norma tiene **vigencia verificada**: modificaciones, derogatorias, control de constitucionalidad.
- [ ] Los conceptos de entidades administrativas están marcados como **criterio auxiliar**, no como fuente vinculante.
- [ ] **Cero ⚠️ sustentando un argumento.** Lo no verificado salió del razonamiento y quedó declarado
      en "Vacíos de verificación".
- [ ] Las citas textuales son breves, entrecomilladas y con enlace; el resto está parafraseado.
- [ ] La jurisprudencia **adversa** identificada está incluida y respondida, no omitida.

**Prueba de fuego**: si un colega abre cualquier enlace de la tabla, ¿encuentra exactamente lo que el
concepto dice que encontrará? Si hay una sola en la que la respuesta sea "no estoy seguro", esa se
vuelve a verificar.

---

## B. Auditoría aritmética

Aplica a toda cifra: liquidaciones, indemnizaciones, intereses, indexación, sanciones, cuotas,
perjuicios, participaciones, impuestos.

### B.1 Constantes
- [ ] Cada constante (SMLMV, auxilio de transporte, UVT, IPC, interés bancario corriente) corresponde
      **al año aplicable** al caso, no al año en curso por defecto.
- [ ] Cada constante tiene **fuente citada** (decreto, resolución DIAN, boletín DANE, resolución
      Superfinanciera) verificada en esta sesión.

### B.2 Cálculo
- [ ] Todo se calculó **en Python**, no mentalmente.
- [ ] Se recalculó por un **método independiente** (día a día vs. fórmula agregada; o descomposición
      por periodos vs. cálculo único). Diferencia máxima tolerada: **$1** por redondeo.
- [ ] **Base de días** declarada y consistente (360 vs. 365; mes comercial de 30 días).
- [ ] Manejo explícito del **día inicial y final** (¿se cuenta el primero? ¿el último?).
- [ ] **Prescripción / caducidad** aplicada a los periodos que corresponda (no liquidar lo prescrito
      sin advertirlo).
- [ ] Redondeos al peso, y declarados.
- [ ] **Prueba de razonabilidad**: ¿la magnitud tiene sentido? (Una cesantía que da más que el salario
      anual es un error, no un hallazgo.)

### B.3 Auditoría del propio código
- [ ] Unidades coherentes (pesos vs. miles; días vs. meses).
- [ ] Sin errores de orden de operaciones ni de precedencia.
- [ ] Sin variables sobrescritas silenciosamente.
- [ ] Los datos de entrada del script son **exactamente** los hechos del caso (releerlos, no confiar).
- [ ] El resultado impreso es el que se transcribe al documento (copiar, no retipear de memoria).

### B.4 Trazabilidad
- [ ] En el Anexo B queda la **memoria de cálculo**: fórmula, datos de entrada, constantes con fuente,
      resultado, y método de verificación cruzada.

---

## C. Auditoría de coherencia

- [ ] La conclusión **se sigue** de las premisas expuestas (no hay salto lógico).
- [ ] No hay **tesis sin sustento** (afirmaciones jurídicas sin norma ni jurisprudencia que las respalde).
- [ ] No hay **sustento sin uso** (fuentes citadas que no sirven a ningún argumento: se eliminan).
- [ ] Las cifras del cuerpo, de las conclusiones y del anexo **coinciden entre sí**.
- [ ] El contraargumento de la contraparte está construido en su versión **más fuerte**, y respondido.
- [ ] Los términos (prescripción, caducidad, ejecutoria) están advertidos **al inicio** si están corriendo.
- [ ] Los supuestos asumidos por falta de información están **visibles**, no enterrados.
- [ ] Las recomendaciones son **accionables**: qué, quién, cuándo, con qué documento.

---

## D. Declaración de cierre (va en el documento)

Al final del concepto, incluir literalmente el resultado de esta auditoría, por ejemplo:

> **Nota de auditoría.** Se verificaron N normas y M providencias en fuentes oficiales
> (relatorías de las altas cortes y sistemas normativos oficiales). Se descartaron K fuentes por
> [inexistencia / impertinencia / falta de vigencia]. Las cifras fueron calculadas y verificadas por
> doble método, con constantes tomadas de [fuentes]. Quedan los siguientes vacíos de verificación:
> [lista o "ninguno"]. Este concepto es un insumo técnico de apoyo y no sustituye la decisión del
> abogado responsable ni constituye garantía de resultado judicial.

Si no se puede firmar esa nota con honestidad, el concepto no está listo para entregarse.
