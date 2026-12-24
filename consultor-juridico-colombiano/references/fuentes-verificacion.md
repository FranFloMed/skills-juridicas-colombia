# Fuentes oficiales y protocolo de verificación

Regla base del skill: **lo que no se verifica, no se cita.** Este archivo dice dónde y cómo verificar.

## Contenido
1. Jurisprudencia — dónde buscar por corporación
2. Normas — dónde verificar vigencia
3. Protocolo de verificación paso a paso
4. Nomenclatura de providencias (para no inventar formatos)
5. Constantes económicas oficiales
6. Señales de alucinación (autodiagnóstico)

---

## 1. Jurisprudencia — dónde buscar por corporación

### Corte Constitucional
- Buscador de relatoría: `https://www.corteconstitucional.gov.co/relatoria/buscador_new/`
  (providencias desde 1992).
- **Texto completo**: `https://www.corteconstitucional.gov.co/relatoria/{AÑO}/{tipo}-{numero}-{aa}.htm`
  para C y T (ejemplo: `/relatoria/2001/c-836-01.htm`). **Las SU van sin guion después de SU**
  (`/relatoria/2017/su049-17.htm`). Si la dirección está mal, el sitio muestra la portada, no un error.
- Espejos útiles cuando el sitio no responde (sirven para confirmar existencia y contenido):
  - Gestor Normativo de Función Pública: `https://www.funcionpublica.gov.co/eva/gestornormativo/`
  - SUIN-Juriscol (Minjusticia): `https://suin-juriscol.gov.co/`
  - Secretaría del Senado: `http://www.secretariasenado.gov.co/senado/basedoc/`

### Corte Suprema de Justicia (Casación Civil, Laboral, Penal)
- Consulta de jurisprudencia (Rama Judicial), con búsqueda por uno o varios campos combinados:
  `https://consultajurisprudencial.ramajudicial.gov.co/WebRelatoria/csj/index.xhtml`
- Consulta por texto completo: `https://consultaprovidencias.cortesuprema.gov.co/`
- Portal: `https://cortesuprema.gov.co/` (boletines y extractos jurisprudenciales por sala).

### Consejo de Estado
- Buscador: `https://www.consejodeestado.gov.co/buscador-de-jurisprudencia2/index.htm`
- Ojo con el corte temporal: "Mi Relatoría" (integrado a SAMAI) contiene las decisiones **tituladas
  a partir del 1° de diciembre de 2021**; para providencias anteriores hay que usar el sistema
  tradicional enlazado allí mismo. Si una búsqueda no arroja resultados, puede ser por el corte,
  no porque la providencia no exista: probar en el otro sistema antes de descartar.

### Rama Judicial (general)
- `https://jurisprudencia.ramajudicial.gov.co/WebRelatoria/consulta/index.xhtml`

### Advertencia técnica
Varios de estos buscadores son páginas interactivas y la lectura automática no siempre los abre.
Ábrelos en Chrome y lee en pantalla. Si no tienes navegador:
1. Buscar en la web el número exacto + corporación + tema (ej.: `"SL1234-2020" Corte Suprema sala laboral`).
2. Abrir el resultado que apunte a un dominio oficial o a un espejo normativo confiable.
3. Confirmar en el texto: número, fecha, magistrado ponente, tema y **la tesis exacta** que se le atribuye.

**Nunca** dar por verificada una sentencia porque aparezca citada en un blog, en un resumen o en un
PDF de tercero sin poder llegar al texto. Un tercero puede estar repitiendo la misma alucinación.

---

## 2. Normas — dónde verificar vigencia

| Fuente | Uso |
|---|---|
| `https://www.funcionpublica.gov.co/eva/gestornormativo/` | El mejor para **vigencia**: muestra derogatorias, modificaciones y sentencias de control artículo por artículo. |
| `https://suin-juriscol.gov.co/` | Sistema Único de Información Normativa (Minjusticia). |
| `http://www.secretariasenado.gov.co/senado/basedoc/` | Códigos y leyes con notas de vigencia. |
| Diario Oficial / Imprenta Nacional | Publicación y entrada en vigor. |
| DIAN, Supersociedades, Superfinanciera, MinTrabajo | Conceptos y circulares del regulador (criterio auxiliar, **no** norma). |

Para cada norma citada, registrar:
`Norma | Artículo | ¿Vigente? | ¿Modificado por? | ¿Derogado por? | Control de constitucionalidad | Enlace`

**Trampa clásica**: el art. 4º de la Ley 169 de 1896 (doctrina probable) — pilar de la C-836/01 —
fue derogado por el art. 92 de la Ley 2430 de 2024, que lo menciona de forma expresa. Verificar **siempre**, incluso lo que "todo
abogado sabe".

---

## 3. Protocolo de verificación paso a paso

Para **cada** providencia que se pretenda usar:

1. **Buscar** por número + corporación + tema.
2. **Abrir el texto** en fuente oficial o espejo normativo confiable.
3. **Confirmar los cinco datos**: (i) número/radicado, (ii) fecha, (iii) magistrado ponente,
   (iv) corporación y sala, (v) decisión.
4. **Confirmar la tesis**: localizar en el texto el pasaje que sostiene lo que se le va a atribuir,
   y verificar que está en la *ratio decidendi*, no en un *obiter* ni en un salvamento de voto.
5. **Confirmar vigencia** de la regla: ¿fue superada por una posterior? ¿La norma interpretada sigue viva?
6. **Registrar** en la tabla de fuentes con enlace y semáforo.

Si en el paso 2, 3 o 4 falla algo → **❌ DESCARTADA**. Si no se logra acceso al texto, ni siquiera en Chrome → **⚠️ NO
VERIFICADA** y no puede sustentar nada; se declara en "Vacíos de verificación".

---

## 4. Nomenclatura de providencias

Usar el formato correcto evita inventar identificadores imposibles.

**Corte Constitucional**
- `C-XXX/AA` — control de constitucionalidad (efectos erga omnes, cosa juzgada constitucional).
- `SU-XXX/AA` — sentencia de unificación de tutela (unifica la jurisprudencia de la Corte).
- `T-XXX/AA` — revisión de tutela (la *ratio* constituye precedente).
- `A-XXX/AA` — autos.

**Corte Suprema de Justicia** (sistema vigente de numeración por sala + año):
- Sala Laboral: `SL####-AAAA`
- Sala Civil: `SC####-AAAA` · Tutela civil: `STC####-AAAA`
- Sala Penal: `SP####-AAAA` · Tutela penal: `STP####-AAAA`
- Sentencias antiguas y providencias en general: **radicado + fecha + M.P.**

**Consejo de Estado**: `Sección/Subsección + radicado (interno y de expediente) + fecha + C.P.`
Las de unificación se identifican además como **sentencia de unificación jurisprudencial**.

Si no se está seguro del formato, **buscar antes de escribir**. Un número mal formado es la huella
digital de una cita inventada.

---

## 5. Constantes económicas oficiales

Cambian cada año. **Se buscan siempre, jamás se recuerdan.**

| Constante | Fuente oficial |
|---|---|
| SMLMV y auxilio de transporte | Decreto anual del Gobierno (MinTrabajo) |
| UVT | Resolución anual de la DIAN |
| IPC (para indexación) | DANE |
| Interés bancario corriente y de usura | Resolución de la Superintendencia Financiera |
| Moratoria laboral | Art. 65 CST, modificado por la Ley 789 de 2002 art. 29. No es solo un interés: la regla está debajo |

**Moratoria del art. 65 CST.** Un día de salario por cada día de retardo. Para quien gana más de un salario
mínimo, los días de salario llegan hasta 24 meses y desde el mes 25 corren intereses a la tasa máxima de
créditos de libre asignación que certifica la Superfinanciera; si no demandó dentro de los 24 meses, solo hay
intereses, desde la terminación (CSJ SL2338-2023). Para quien gana hasta un salario mínimo, el día de salario
corre hasta el pago, sin ese tope. No es automática: se discute la justificación del empleador.

Registrar en la memoria de cálculo: valor, año, norma o resolución que lo fija, y enlace.

---

## 6. Señales de alucinación (autodiagnóstico antes de entregar)

Revisar el borrador y sospechar si:

- Hay una sentencia "perfecta", que dice exactamente lo que el caso necesita, con un número redondo.
- Se cita un M.P. sin haber leído el encabezado del fallo.
- Se atribuye a una C-XXX una regla de tutela, o a una T-XXX un efecto erga omnes.
- El número no encaja con la nomenclatura de esa corporación en ese año.
- La cita proviene de "recuerdo" y no de un enlace abierto en esta sesión.
- La misma sentencia aparece citada con dos años distintos en el propio documento.

Cualquiera de estas señales obliga a volver a verificar o a eliminar la cita.
