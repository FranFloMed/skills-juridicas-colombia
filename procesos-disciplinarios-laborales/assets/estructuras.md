# Estructura de cada entregable

## Contenido

- [1. Concepto de viabilidad (interno — no se notifica)](#1-concepto-de-viabilidad-interno--no-se-notifica)
- [2. Citación a descargos y formulación de cargos](#2-citación-a-descargos-y-formulación-de-cargos)
- [3. Acta de diligencia de descargos](#3-acta-de-diligencia-de-descargos)
- [4. Pronunciamiento definitivo (acto motivado)](#4-pronunciamiento-definitivo-acto-motivado)
- [5. Acta de compromiso (cierre sin sanción)](#5-acta-de-compromiso-cierre-sin-sanción)
- [6. Carta de llamado de atención simple (sin proceso)](#6-carta-de-llamado-de-atención-simple-sin-proceso)
- [7. Cuadro de control disciplinario](#7-cuadro-de-control-disciplinario)

Secciones y fórmulas sugeridas. Los números de artículo del RIT salen del mapa que llenaste en
`references/config-empleador.md`; aquí aparecen como `{{ }}`. Respeta el orden: la
secuencia es la que acredita el debido proceso, y un revisor externo la lee buscando exactamente
estos elementos.

Todos se generan con `scripts/generar_doc.js` (ver `assets/spec-ejemplo.json`).

---

## 1. Concepto de viabilidad (interno — no se notifica)

Es un documento **para la gerencia**, no para el trabajador. Nunca va al expediente que se
traslada. Estructura:

```
I.   Objeto de la consulta
II.  Hechos y cronología (con la fecha de conocimiento pleno identificada)
III. Análisis de viabilidad      → inmediatez · condonación/acto propio · non bis in idem
IV.  Imputabilidad individual     → cadena causal, eslabones, causa sistémica
V.   Calificación probable y techo sancionatorio realista
VI.  Riesgos procesales del caso concreto
VII. Recomendación: vía sancionatoria o vía correctiva, con su razón
```

Cierra siempre con una recomendación binaria y ejecutable, no con un "depende".

## 2. Citación a descargos y formulación de cargos

```
Encabezado institucional + título + subtítulo (art. 115 C.S.T. y RIT)
Tabla de datos: radicado · ciudad y fecha · trabajador · C.C. · cargo/área ·
                instancia que cita · fecha de los hechos · asunto (con calificación provisional)
Saludo
1. OBJETO DE LA COMUNICACIÓN     → apertura + cita a descargos + presunción de inocencia
2. HECHOS QUE SE INVESTIGAN      → 2.1, 2.2, 2.3 en lenguaje imputativo + nota de provisionalidad
3. CARGO FORMULADO Y NORMAS      → el cargo entre comillas angulares, tabla de normas, calificación
4. PRUEBAS Y DERECHO DE CONTRADICCIÓN → lista de pruebas + dónde consultarlas
5. FECHA, HORA Y LUGAR           → + término no inferior a 5 días hábiles + opción escrita
6. DERECHOS QUE LE ASISTEN       → ser oído, controvertir, aportar pruebas, asistencia sindical si aplica,
                                  ajustes razonables, medios tecnológicos
7. GARANTÍAS Y ADVERTENCIAS      → acto motivado, posible archivo, recurso de revisión, no es sanción
Firmas (empleador + gestión humana, si aplica)
Constancia de notificación / recibido (+ testigo si se niega a firmar)
```

**Fórmulas que funcionan:**

- Cargo: *«Presuntamente, el día [fecha] habría [conducta], apartándose de [procedimiento].»*
- Si la falta es de conducta y se discute el daño, agrega el párrafo **Naturaleza de la falta**:
  *"…se consuma con la sola inobservancia del procedimiento, con independencia de que el detrimento
  llegue o no a materializarse… la circunstancia de que [no hubo queja] **no sanea el procedimiento
  viciado ni exime de responsabilidad**; se valorará únicamente al graduar la sanción (dosimetría)."*
- Calificación: siempre **provisional**, y con la advertencia de que podrá ser mantenida, modificada
  o desestimada tras los descargos, invocando presunción de inocencia, in dubio pro disciplinado y
  proporcionalidad.

## 3. Acta de diligencia de descargos

```
Encabezado + ACTA DE DESCARGOS + radicado
Apertura: ciudad, fecha, hora, dirección; comparecientes con C.C. y calidad
          (trabajador · representante del empleador · testigo)
Constancia: citación previa (fecha), traslado de pruebas, y —si los hubo— descargos escritos
Asistencia: ¿está sindicalizado? [ SÍ / NO ]. Si lo está, puede asistirlo uno o dos representantes del
          sindicato (art. 115 par. 2). Si el RIT permite otro acompañante, se le informa
Cuestionario numerado (ver references/cuestionarios.md), con RTA por pregunta
Cierre de la diligencia: análisis posterior, decisión por escrito, hora de terminación
Firmas 2×2: empleador · trabajador · acompañante (si lo hubo) · testigo
```

**Cláusula de cierre que debe ir siempre:**
> *"La firma del trabajador acredita su participación en la diligencia y la fidelidad de lo
> consignado, y no implica aceptación de responsabilidad. En caso de negativa a firmar, se dejará
> constancia con la firma del testigo."*

Protege el acta por ambos lados: evita que la firma se lea como allanamiento y resuelve la negativa.

## 4. Pronunciamiento definitivo (acto motivado)

```
Encabezado + DECISIÓN DISCIPLINARIA — PRONUNCIAMIENTO DEFINITIVO + tabla de datos
1. OBJETO Y ACTUACIÓN SURTIDA    → cronología del trámite en viñetas (prueba el debido proceso)
2. HECHOS OBJETO DEL PROCESO
3. SÍNTESIS DE LOS DESCARGOS     → la versión del trabajador, con referencia a las preguntas
4. CONSIDERACIONES Y VALORACIÓN
   4.1 Conducta acreditada        → citando las respuestas concretas (preguntas N.º)
   4.2 Naturaleza de la conducta  → qué dice el RIT y por qué sería grave por defecto
   4.3 Circunstancias atenuantes  → antigüedad, antecedentes, causa compartida, ausencia de daño,
                                    reconocimiento del error
   4.4 Facultad de calificación   → artículo del RIT que permite bajar a leve, si existe
5. DECISIÓN → "RESUELVE:" con ordinales
Firmas + constancia de notificación
```

**Los ordinales que no pueden faltar:**
- **PRIMERO.** Calificar la conducta (con los literales exactos del RIT).
- **SEGUNDO.** Imponer la sanción, anclada en la norma del RIT que describe la conducta y dentro de los
  topes de los arts. 112 y 113 del CST.
- **TERCERO.** Dejar constancia del **compromiso de no repetición**.
- **CUARTO.** Si el RIT tiene un umbral de acumulación, advertirlo con sus **palabras exactas** (número,
  período y tipo de llamado) y dejar constancia de cuántos acumula. Si no lo tiene, este ordinal no va.
- **QUINTO.** Medidas de retroalimentación y prevención por gestión humana, **incluida la corrección de las
  causas sistémicas** detectadas.
- **SEXTO.** Recurso: ante quién y en qué plazo según el RIT; jurisdicción ordinaria, copia a hoja de vida y
  notificación personal.

La motivación debe apoyarse en **lo que el trabajador efectivamente respondió**, citando el número
de pregunta. Un pronunciamiento que no cita el acta parece escrito antes de la diligencia — y esa
es justamente la impugnación.

## 5. Acta de compromiso (cierre sin sanción)

Para cuando el proceso concluye sin reproche disciplinario, o como medida de gestión.

```
Encabezado + ACTA DE COMPROMISO + "Conclusión del proceso disciplinario sin sanción"
1. ANTECEDENTES                  → trámite surtido
2. CONSIDERACIONES Y CONCLUSIÓN  → por qué NO hay lugar a sanción + archivo del radicado
3. COMPROMISOS DEL COLABORADOR
4. COMPROMISOS DE LA EMPRESA     ← no omitir cuando la causa es estructural
Nota: no constituye sanción ni antecedente disciplinario
Firmas: empleador · colaborador · testigo
```

Cuando la causa es estructural, los **compromisos de la empresa** son lo que da legitimidad al
documento: sin ellos, el acta parece un reproche encubierto. Con ellos, es un acuerdo de mejora —
y obliga también a la empresa, lo cual conviene advertir a la gerencia.

## 6. Carta de llamado de atención simple (sin proceso)

Medida de gestión, si el RIT la permite o no la enumera entre las sanciones: recordatorio de funciones por escrito u observación. **No es
sanción disciplinaria**, por lo que no requiere descargos — y por eso mismo **no puede llamarse
"sanción" ni anunciar efectos sancionatorios**.

```
Encabezado + RECORDATORIO DE FUNCIONES / OBSERVACIÓN ESCRITA
Datos · Hechos · Procedimiento o función que se recuerda · Compromiso esperado
Nota: "La presente comunicación es una medida de gestión y retroalimentación{{, conforme al artículo __
del RIT}}; no constituye sanción disciplinaria."
Firma + constancia de recibido
```

> Cuidado: si el documento, aunque se titule "recordatorio", impone un efecto sancionatorio o se
> archiva como antecedente punitivo, un juez lo tratará como sanción impuesta sin debido proceso.
> O es medida de gestión de verdad, o se hace el proceso completo.

## 7. Cuadro de control disciplinario

Matriz de trazabilidad, una fila por actuación:

| Radicado | Colaborador | C.C. | Cargo | Fecha hechos | Citación | Diligencia | Decisión | Calificación | Sanción | ¿Cuenta para el umbral del RIT? | Vence ventana |
|---|---|---|---|---|---|---|---|---|---|---|---|

- La columna **"¿Cuenta para el umbral?"** distingue las actuaciones que el RIT suma de las que no.
- **"Vence ventana"** = fecha de la actuación más el período que fije el RIT. Permite ver de un vistazo quién está cerca
  del umbral y avisar a la gerencia **antes**, no después.
- Entregar como `.xlsx` (openpyxl) cuando se pida el cuadro, o como tabla en el chat si es consulta
  rápida.
