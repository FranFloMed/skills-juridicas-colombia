# Desde cuándo corre

| Forma | Cuándo se entiende hecha | Norma | `--notificacion` |
|---|---|---|---|
| Personal en el despacho | El día del acta | CGP art. 291 num. 5 | `personal` |
| Aviso (civil) | Al finalizar el día siguiente al de la entrega en el destino | CGP art. 292 | `aviso` |
| Aviso (actuación administrativa) | Al finalizar el día siguiente al de la entrega; publicado, al finalizar el siguiente al retiro | CPACA art. 69 | `aviso` |
| Estado | Con la anotación en el estado (se inserta al día siguiente de la providencia): usa la fecha del estado, no la del auto | CGP art. 295; Ley 2213 art. 9 | `estado` |
| Estrados | Inmediatamente, aunque la parte no asista | CGP art. 294; Ley 2452 art. 208; Ley 906 art. 169 | `estrados` |
| Conducta concluyente | El día del escrito o la manifestación; con apoderado nuevo, el día en que se notifica el auto que le reconoce personería | CGP art. 301 | `conducta` |
| Mensaje de datos (personal) | Pasados dos días hábiles desde el envío; el término cuenta con acuse o acceso comprobado | Ley 2213 art. 8; Ley 2452 art. 209 | `mensaje-datos` |
| Electrónica contenciosa | Pasados dos días hábiles desde el envío; el término corre desde el siguiente | CPACA arts. 199 y 205 (mod. Ley 2080 de 2021 arts. 48 y 52) | `mensaje-datos` |
| Electrónica administrativa | Desde la fecha y hora en que el administrado accede, certificada | CPACA art. 56 (mod. Ley 2080 art. 10) | `personal`, con la fecha del acceso |
| Tutela | «Por el medio que el juez considere más expedito y eficaz»; el fallo, a más tardar al día siguiente de proferido | Decreto 2591 arts. 16 y 30 | según el medio |

## Mensaje de datos: cómo cuenta el programa

Envío día 0; transcurren dos días hábiles (1 y 2); el término empieza el hábil 3. Hay quien lee que
la notificación ocurre el día 3 y el término empieza el 4: el programa muestra esa fecha como «otra
lectura» y usa la primera, que vence antes.

- **Sin acuse ni constancia de acceso a tiempo** (Ley 2213 art. 8; Ley 2452 art. 209; CPACA art.
  199 presume la recepción con acuse o constancia), no uses `mensaje-datos`: pregunta cuándo se
  constató la recepción. Si fue **después** de los dos días, cuenta desde el día siguiente a esa fecha
  con `--notificacion personal --fecha <fecha del acuse o acceso>` (solo en despachos; en sede
  administrativa rige CPACA art. 56). Es la fecha temprana: no sumes otros dos días desde el acuse.
  Si no consta ninguna fecha, no des un vencimiento.
- Quien alegue que no se enteró debe decirlo bajo juramento al pedir la nulidad (Ley 2213 art. 8).
- Los dos días se cuentan con el calendario del sitio donde corre el término: en Semana Santa o
  vacancia no avanzan ante un juzgado con vacaciones colectivas.

## Aviso: el «día siguiente»

Si se entrega un viernes, el programa toma como principal que queda surtido el sábado (término desde
el lunes) y muestra la lectura de «día siguiente hábil» (surtido el lunes, término desde el martes).

## Tutela

- Impugnación: tres días siguientes a la notificación (Decreto 2591 art. 31). Se cuentan hábiles por
  la regla general del art. 62 de la Ley 4 de 1913; el art. 1 solo dice que todos los días y horas
  son hábiles **para interponer** la tutela.
- Si la notificación fue por mensaje de datos: según la
  [SU-387 de 2022](https://www.corteconstitucional.gov.co/relatoria/2022/SU387-22.htm) (M.P. Paola
  Andrea Meneses Mosquera, 3 nov 2022, §§ 78 y 79), se entiende hecha pasados dos días hábiles desde el
  envío y el término corre desde el día siguiente, también para impugnar el fallo de primera instancia
  (aplicó el art. 8 del Decreto 806 de 2020, antecedente de la Ley 2213). En el programa:
  `--notificacion mensaje-datos`. **Recomendación prudente:** si puedes, impugna dentro de los tres días
  siguientes al recibo (`--notificacion personal`) y deja los dos días como margen. Informa ambas
  fechas, con la temprana como «actúe a más tardar».
- Fallo: diez días desde la solicitud (art. 29); segunda instancia, veinte desde que se recibe el
  expediente (art. 32).

## Penal (Ley 906)

Regla general: en estrados. La ausencia injustificada a la audiencia citada no impide la
notificación (art. 169).
