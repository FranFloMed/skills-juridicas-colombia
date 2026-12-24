# Calendario

## Festivos

Ley 51 de 1983 (art. 1):

- **No se trasladan:** 1 de enero, 1 de mayo, 20 de julio, 7 de agosto, 8 y 25 de diciembre, Jueves
  y Viernes Santo.
- **Pasan al lunes siguiente si no caen en lunes** (también si caen domingo): 6 de enero, 19 de
  marzo, 29 de junio, 15 de agosto, 12 de octubre, 1 y 11 de noviembre, Ascensión, Corpus Christi y
  Sagrado Corazón.
- **Desde 2026:** 9 de julio, Virgen de Chiquinquirá, festivo nacional que se disfruta según la Ley
  51 (Ley 2578 de 2026 art. 6, D.O. 53.510 del 2 de junio de 2026). Ejemplos: 13/07/2026 y
  12/07/2027. Fue demandada ante la Corte Constitucional y no se comprobó ningún fallo a 24 de
  diciembre de 2026: revisa su vigencia.

La Ley 51 nombra las fiestas móviles pero no su fecha. El programa usa el calendario religioso:
Pascua gregoriana; Ascensión, Corpus y Sagrado Corazón en los lunes 43, 64 y 71 días después.
Contrástalo con un calendario oficial del año.

## Vacancia judicial

- Domingos, festivos, Semana Santa y del **20 de diciembre al 10 de enero, inclusive** (Ley 31 de
  1971 art. 1; Decreto 546 de 1971 art. 2), leídas a través de la sentencia C-300 de 2026
  (conjuez ponente Luis Hernando Parra Nieto, 14 sep 2026), que declaró exequible de forma
  condicionada la vacancia «comprendida entre el 20 de diciembre de cada año y el 10 de enero
  siguiente»: no suspende el control automático de los decretos legislativos de estados de excepción.
- Las vacaciones de la Rama son colectivas, salvo, entre otros, Consejos Superior y seccionales,
  Dirección Ejecutiva, **juzgados penales municipales** y **de ejecución de penas y medidas de
  seguridad**, Fiscalía y Medicina Legal (Ley 270 art. 146, mod. Ley 2430 de 2024 art. 74).
- El programa excluye toda la Semana Santa (lunes a domingo de Pascua). En sede administrativa solo
  son festivos el jueves y el viernes.

## Sábados

La Ley 51 no los declara festivos. El programa los excluye porque normalmente el despacho no abre, y
los días cerrados no cuentan (CGP art. 118). Si la entidad o el despacho atiende sábados, usa
`--sabado-habil`. `{{ acuerdo de horario del Consejo Superior aplicable }}`

## Cierres y acuerdos

- Cualquier cierre del juzgado detiene los términos de días (CGP art. 118).
- El Consejo Superior de la Judicatura reglamenta los trámites judiciales y administrativos en lo no
  previsto por el legislador (Ley 270 art. 85 num. 1 lit. a, mod. Ley 2430 art. 35). Busca acuerdos y
  circulares del Consejo Superior y del seccional en ramajudicial.gov.co, y la constancia del
  secretario.
- 17 de diciembre: el programa **no** lo excluye; avisa. `{{ confirmar si el despacho cierra ese día
  y con qué norma }}`
- Cada cierre confirmado se indica con `--cierre`.

## Suspensión por el terremoto del 10 de agosto de 2026

El PCSJA26-12564 suspendió desde el **10 de agosto de 2026** los términos judiciales y administrativos
de la Rama en Caldas, Cauca, Chocó, Quindío, Risaralda, Tolima, Valle del Cauca, Puerto Boyacá y Puerto
Salgar (según lo cita el PCSJA26-12567, leído en la fuente oficial). «Oficial» abajo significa lectura
automática resumida del acuerdo el 24-dic-2026, no transcripción literal.

| Territorio (`--terremoto`) | Suspendido hasta | Corren desde | Acto | ¿Confirmado en fuente oficial? |
|---|---|---|---|---|
| `caldas` | 11 sep | 14 sep | PCSJA26-12567; no prorrogado por el 12589 | Sí el fin; la reincorporación por despacho (CSJCAA26-124 y 130): confirmar en el despacho |
| `quindio` | 11 sep | 14 sep | igual | Sí el fin; CSJQUA26-34: confirmar en el despacho |
| `valle` | 11 sep | 14 sep | igual | Sí el fin; CSJVAA26-76, 77, 79 y 80: confirmar en el despacho |
| `risaralda-penal-laboral-administrativo` | 20 sep | 21 sep | CSJRIA26-0082 y 0083 | **No**: confirmar en el despacho |
| `risaralda-civil-familia` (y demás) | 27 sep | 28 sep | CSJRIA26-0082 y 0083 | **No**: confirmar en el despacho |
| `choco` (Distrito de Quibdó y administrativo del Chocó) | 11 oct | 13 oct (el 12 fue festivo) | PCSJA26-12589 | Sí |
| `tolima-cauca` (Ibagué, Popayán y administrativos) | 13 ago | 14 ago | PCSJA26-12568 | El levantamiento sí (lo cita el 12589); la fecha **no**: confirmar en el despacho |

- **Caldas, Quindío, Valle y Chocó: las fechas de la tabla son las más tardías posibles.** Los consejos
  seccionales podían reincorporar despachos antes (PCSJA26-12589, art. 1, parágrafo segundo). Si el
  despacho volvió antes, el término vence antes: confirma la fecha y, si es anterior, calcula sin
  `--terremoto` y con `--cierre 2026-08-10:DÍA-ANTERIOR-A-LA-VUELTA`. Mientras no conste, dilo y aconseja
  actuar sin agotar el plazo.
- **Risaralda:** el PCSJA26-12589 prorrogó hasta el 11 de octubre y dejó al seccional la reincorporación
  gradual. Que la seccional levantó la suspensión por etapas consta en su página; las fechas del 21 y 28
  de septiembre no se confirmaron. Son las que vencen antes: úsalas mientras no conste otra cosa.
- Puerto Boyacá y Puerto Salgar no tienen opción propia: confirma a qué distrito pertenece el despacho y
  hasta cuándo estuvo suspendido; indica los días con `--cierre`.
- **Nunca se suspendieron:** tutelas, hábeas corpus, control de garantías, audiencias con personas privadas
  de la libertad y actos urgentes de investigación con control de legalidad.
- **Términos de días:** no corren los días suspendidos (CGP art. 118). **Meses y años** (caducidad,
  prescripción): no restes días por tu cuenta; verifica el efecto en el acuerdo y con el despacho.
- **Sede administrativa** (no la cubre la tabla): el Decreto Legislativo 1384 de 2026, art. 2, permite a
  las entidades con capacidad afectada suspender términos hasta el 31 de diciembre de 2026, y suspender
  o ampliar los de particulares afectados; no se puede rechazar algo solo por extemporáneo si se acredita
  sumariamente que el incumplimiento se debió directamente a la calamidad. Revisa el acto de la entidad.
- **Concursos de mérito:** aplazados hasta el 31 de diciembre de 2026 (mismo decreto, art. 7).

## Por jurisdicción

- **Civil, familia, comercial, agrario:** CGP arts. 106, 109, 117 a 120.
- **Contencioso administrativo:** lo no regulado en el CPACA remite al código de procedimiento civil
  (art. 306), hoy entendido como el CGP.
- **Laboral:** Ley 2452 de 2025, vigente un año después de su publicación (2 de abril de 2025), es
  decir desde abril de 2026; los procesos iniciados antes siguen con las normas anteriores
  (art. 330). Cómputo: art. 324. Audiencias en horas hábiles: art. 125.
- **Penal:** indagación e investigación y control de garantías: todos los días y horas son hábiles.
  Ante el juez de conocimiento: días y horas hábiles según el horario judicial, que el juez puede
  habilitar (Ley 906 art. 157). Identifica ante qué juez corre antes de contar.
- **Tutela:** perentorios e improrrogables (Decreto 2591 art. 15). Ver `notificaciones.md`.
- **Sede administrativa:** no hay vacancia judicial. Diciembre y enero corren, salvo sábados,
  domingos, festivos y los días en que la entidad no atienda (Ley 4 de 1913 art. 62; indícalos con
  `--cierre`). Ejemplo: un derecho de petición se resuelve en quince días salvo norma especial (CPACA
  art. 14, sustituido por la Ley 1755 de 2015: confirma el texto vigente antes de citarlo).
