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
