# Reglas de cómputo

Índice: 1. Días · 2. Meses y años · 3. Ejecutoria y traslados · 4. Interrupción y suspensión del
proceso · 5. Caducidad y prescripción · 6. Conciliación · 7. Radicación electrónica y horario

## 1. Términos de días

- En leyes y actos oficiales, los plazos de días se entienden sin feriados ni vacaciones, salvo que
  se diga otra cosa; si el último día es feriado o de vacancia, se extiende al primer hábil
  (Ley 4 de 1913 art. 62).
- **Términos en horas:** el programa **no** los calcula y no se convierten en días. «Dentro de tantas
  horas» llega hasta el último minuto de la última hora; «después de tantas horas» empieza en el
  primer minuto de la hora siguiente (Ley 4 de 1913 art. 60). Confirma en la norma especial desde qué
  momento corren y si son horas hábiles: `{{ norma especial del término en horas }}`. Entrega día y
  hora límite; si no consta la hora de partida, pregúntala y entretanto actúa de inmediato.
- Los plazos de día, mes o año terminan a la medianoche del último día (Ley 4 de 1913 art. 59). En
  un proceso manda además el cierre del despacho para presentar escritos (punto 7).
- Lo que debe observarse «desde» un día empieza pasada la medianoche anterior; «hasta» un día,
  incluye ese día (Ley 4 de 1913 art. 61).
- En el proceso: el término dado en audiencia a quien estaba obligado a ir corre desde que se
  otorga; en los demás casos, desde el día siguiente a la notificación; si es común, desde el día
  siguiente a la última notificación (CGP art. 118; Ley 2452 art. 324).
- No se cuentan los días de vacancia judicial ni aquellos en que el juzgado esté cerrado por
  cualquier causa (CGP art. 118, inciso final; Ley 2452 art. 324).
- Los términos legales son perentorios e improrrogables salvo disposición en contrario (CGP art.
  117). Se pueden renunciar por quien se beneficia (art. 119).
- **Días calendario:** solo si la norma lo dice. Si el último es inhábil, el programa no lo corre:
  muestra el día prorrogado como posible y aconseja actuar el hábil anterior, porque la segunda
  regla del art. 62 se lee aquí sobre plazos de meses, años y días hábiles. Corren desde el día
  siguiente a surtida la notificación, sea hábil o no. {{ confirmar la norma especial del término }}

## 2. Términos de meses y años

- Se cuentan según el calendario; si el último día es feriado o de vacancia, se extiende al primer
  hábil (Ley 4 de 1913 arts. 59 y 62).
- Vencen el mismo día en que empezaron a correr del mes o año correspondiente; si ese mes no tiene
  ese día, el último del mes; si es inhábil, el primer hábil siguiente (CGP art. 118; Ley 2452
  art. 324).
- La vacancia y los cierres intermedios **no** se descuentan: el descuento del art. 118 es para
  términos de días.
- Corren desde el día siguiente a la notificación, **sea hábil o no**: no se espera al primer día
  hábil.
- **Dos lecturas del día de partida.** Por el tenor del art. 118, «el día que empezó a correr» es el
  siguiente al hecho o notificación: notificado el 10 de febrero de 2026, cuatro meses vencen el 11
  de junio. Otra lectura toma el número del día del hecho (10 de junio). El programa pone como
  principal jurídica la del texto del art. 118, pero imprime primero «actúe a más tardar» con la temprana.
  Aquí no hay jurisprudencia verificada que resuelva la duda: si puedes, no esperes al último día.

## 3. Ejecutoria y traslados

- Providencias dictadas en audiencia: ejecutoriadas al notificarse, si no se impugnan o no admiten
  recursos; si se pide aclaración o complementación, al resolverse (CGP art. 302; Ley 2452 art.
  214, que añade adición y corrección).
- Fuera de audiencia: tres días después de notificadas, cuando no tienen recursos o vencieron sin
  usarlos, o cuando quede ejecutoriada la que los resuelva (CGP art. 302; Ley 2452 art. 214).
- Actos administrativos: firmeza según CPACA art. 87 (por ejemplo, desde el día siguiente al
  vencimiento del término para recurrir sin que se haya recurrido).
- Traslado fuera de audiencia: en secretaría por tres días, salvo norma en contrario (CGP art. 110).
- Si la parte envió el escrito por canal digital, se prescinde del traslado secretarial: se entiende
  hecho a los dos días hábiles siguientes al envío (Ley 2213 art. 9, parágrafo; CPACA art. 201A;
  Ley 2452 art. 208, parágrafo). En la Ley 2213 y en la laboral el término además se cuenta desde el
  acuse o la constancia de entrega o acceso.
- Retiro de copias de la demanda: notificado por conducta concluyente, aviso o comisionado, hay tres
  días para pedirlas, vencidos los cuales empiezan ejecutoria y traslado (CGP art. 91).

## 4. Interrupción y suspensión del proceso

- **Recursos.** Si se recurre la providencia que concede el término, o el auto del que depende, el
  término se interrumpe y vuelve a correr desde el día siguiente a la notificación de lo resuelto
  (CGP art. 118; Ley 2452 art. 324).
- **Expediente al despacho.** No corren los términos; se reanudan el día siguiente a la notificación
  de la providencia, o desde el tercer día siguiente a su fecha si es de «cúmplase» (mismos arts.).
- **Interrupción** (CGP art. 159; Ley 2452 art. 117): muerte, enfermedad grave o privación de la
  libertad de la parte sin apoderado, del apoderado (o su inhabilidad, exclusión o suspensión), o
  del representante o curador sin apoderado. Produce efectos desde el hecho, o desde la providencia
  siguiente si ocurre al despacho. Durante ella no corren términos, salvo medidas urgentes y de
  aseguramiento. Citados: cinco días para comparecer (CGP art. 160; Ley 2452 art. 118).
- **Suspensión** (CGP art. 161): prejudicialidad o común acuerdo por tiempo determinado, pedida
  antes de la sentencia; la de común acuerdo suspende desde que se presenta, salvo pacto distinto.
  Produce los efectos de la interrupción desde la ejecutoria del auto que la decreta (art. 162).
  Reanudación: art. 163. En lo laboral, Ley 2452 art. 119.
- El programa no calcula sola la reanudación: indica los días detenidos con `--cierre`, y ante la
  duda de si el término se reinicia o continúa, lee el auto y el artículo aplicable.

## 5. Caducidad y prescripción

- Si el término es de meses o años y vence en día inhábil o de vacancia, pasa al primer hábil
  (Ley 4 de 1913 art. 62; CGP art. 118). Para presentar una demanda, el calendario es el judicial.
- CGP art. 94: la demanda interrumpe la prescripción e impide la caducidad si el auto admisorio o
  mandamiento se notifica al demandado dentro del año siguiente a la notificación al demandante; el
  requerimiento escrito al deudor interrumpe la prescripción una sola vez. Casos de ineficacia:
  art. 95.
- Laboral: regla general de tres años desde que la obligación es exigible, salvo especiales (CST
  art. 488, mod. Ley 2466 de 2025 art. 62; Ley 2452 art. 317). La demanda (art. 318) y el reclamo
  escrito del trabajador recibido por el empleador, este «por un lapso igual» (art. 319), la
  interrumpen. También la reclamación previa ante la entidad pública (Ley 2452 arts. 11 y 319
  lit. b).
- Contencioso: cada medio de control tiene su término en CPACA art. 164; léelo con sus reformas.
- Tutela: no tiene caducidad, pero hay juicio de inmediatez; eso no se cuenta aquí.

## 6. Conciliación extrajudicial (Ley 2220 de 2022)

- **Regla general (art. 56):** la solicitud suspende prescripción o caducidad hasta el acta, las
  constancias de ley o tres meses (o la prórroga del art. 60), lo que ocurra primero. «Esta
  suspensión operará por una sola vez y será improrrogable».
- **Contencioso (art. 96):** hasta la ejecutoria de la providencia que impruebe el acuerdo, las
  constancias o tres meses, lo primero. La prórroga pactada de los tres meses no suspende.
- El art. 60 permite prorrogar hasta por tres meses más de mutuo acuerdo. Como el art. 56 la
  menciona y a la vez llama improrrogable a la suspensión, hay dos lecturas: el programa cuenta tres
  meses y, con `--prorroga`, muestra además la fecha con la prórroga.
- La ley no dice cómo contar el remanente. El programa cuenta días calendario y, entre incluir o no
  el día de la solicitud, toma como principal la más temprana. En meses y años la principal sigue el
  CGP art. 118 (punto 2) y avisa si la otra lectura vence antes. Si en la lectura estricta el término
  ya había vencido al pedir la conciliación, la primera línea lo alerta. Radica cuanto antes después de la constancia.
- La conciliación no suspende términos ya vencidos.
- En asuntos laborales no es requisito de procedibilidad (art. 67, parágrafo 1).

## 7. Radicación electrónica y horario

- Los memoriales, incluidos los mensajes de datos, son oportunos si se **reciben antes del cierre
  del despacho** del día en que vence el término (CGP art. 109). En lo laboral, si se reciben dentro
  del horario de servicios fijado por la autoridad (Ley 2452 art. 81).
- Cuenta la recepción, no el envío. Guarda el acuse.
- El horario lo fijan actos de la autoridad judicial, que esta skill no transcribe:
  `{{ horario del despacho }}`.
- En sede administrativa, pregunta a la entidad su horario y días de atención. La autoridad debe
  registrar fecha y hora de los mensajes y acusar recibo (CPACA art. 61).
