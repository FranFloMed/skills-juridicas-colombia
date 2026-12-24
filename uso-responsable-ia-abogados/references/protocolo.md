# Protocolo práctico

## 1. Qué se puede delegar

Criterio propio de esta skill, apoyado en el control humano (AC739-2026) y, para la Rama, en el Acuerdo
PCSJA24-12243.

| Se puede, con revisión | Solo como borrador o contraste | No se delega |
|---|---|---|
| Ordenar notas, corregir estilo, resumir un texto que se entrega, cronologías, listas de chequeo | Primer borrador, líneas de argumento, preguntas de interrogatorio, contraargumentos, búsqueda de pistas de jurisprudencia | Decidir la vía y la estrategia; afirmar que una norma o sentencia existe; calcular un término sin recalcularlo; valorar pruebas; en la Rama Judicial, además, decidir; juramentos y afirmaciones de hecho; firmar; pronosticar resultado al cliente; enviar o radicar solo |

## 2. Cuatro filtros por cada cita

| Filtro | Pregunta | Cómo se responde | Si falla |
|---|---|---|---|
| 1. Existe | ¿Está en el repositorio oficial con ese número, año, corporación y radicado? | Relatoría o diario oficial, abierto por ti; nunca otra IA ni un blog | Se elimina |
| 2. Dice eso | ¿El pasaje o artículo dice lo que se le atribuye? | Leerlo completo; cotejar comillas palabra por palabra | Se corrige o elimina |
| 3. Aplica | ¿Está vigente, rige en la fecha del caso, es ratio y no un salvamento o el argumento de una parte, hechos comparables? | Notas de vigencia, decisiones posteriores, resolutiva | Se cambia o se explica la diferencia |
| 4. Prueba | ¿Sostiene la conclusión del escrito, y cada hecho tiene soporte en el expediente? | Relacionar tesis, cita y prueba | Se reescribe el argumento |

Registra enlace, fecha y qué parte leíste. Lo que no pase los cuatro queda `{{ }}` o sale del escrito.

Señales de alarma: cita textual perfecta para tu tesis, radicado que no aparece, ponente que no coincide,
artículo con numerales que no tiene, sentencia sobre otro tema.

Tabla: `cita | existe | dice eso | aplica | prueba | enlace | fecha | quién verificó`.

## 3. Registro de uso

Una fila por uso, guardada en el expediente interno. Para servidores judiciales usa los campos del art. 10
del Acuerdo.

```
Fecha | Asunto (código interno) | Persona | Herramienta, modelo y proveedor | Tarea
Datos entregados (¿seudonimizados?) | Instrucción dada | Qué se usó y dónde quedó | Verificó | Fecha
```

## 4. Antes de usar una herramienta

- [ ] Sé si retiene, comparte o usa lo que le doy para entrenar, y lo dejé configurado.
- [ ] Sé dónde se procesa y bajo qué contrato (Ley 1581, art. 26).
- [ ] El cliente autorizó lo que la autorización deba cubrir.
- [ ] El despacho la permite.

## 5. Lista de control antes de radicar

- [ ] Cada norma, sentencia y cita textual pasó los cuatro filtros.
- [ ] Hechos, nombres, fechas, cifras y anexos cotejados con el expediente.
- [ ] Términos calculados aparte, con su norma.
- [ ] Sin etiquetas de anonimización, `{{ }}` ni respuestas de la herramienta dentro del texto.
- [ ] Pretensiones coherentes con la vía; juramentos ciertos.
- [ ] Sin promesas ni afirmaciones que no pueda probar.
- [ ] Datos personales solo los necesarios para el proceso.
- [ ] Uso registrado; aviso al despacho si corresponde.
- [ ] El abogado que firma lo leyó completo.
