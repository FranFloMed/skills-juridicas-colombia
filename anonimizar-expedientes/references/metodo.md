# Método, comprobación y límites

## Índice
1. Qué identifica directamente
2. Qué identifica indirectamente
3. Tabla de equivalencias
4. Comprobación
5. Reversión
6. Escaneos, imágenes y audio
7. Metadatos de Word y PDF
8. Límites del programa

## 1. Identificadores directos

| Dato | El programa |
|---|---|
| Nombres, apellidos, apodos | Solo los que se le indiquen (con variantes: mayúsculas, sin tilde, parciales, orden inverso). Los parecidos (errata, diminutivo, partidos o pegados) e iniciales solo se avisan |
| Cédula, tarjeta de identidad, cédula de extranjería, pasaporte, NUIP | Formatos corrientes precedidos de palabra clave; suelto, con 7 o más dígitos, solo se avisa |
| NIT | Con la palabra NIT o con formato 000.000.000-0; otros solo se avisan |
| Tarjeta profesional | Con «T.P.» o «tarjeta profesional» |
| Correo | Formato normal; con espacios o disfrazado solo se avisa |
| Teléfono | Formatos corrientes de celular y fijo, o precedido de «tel», «celular»; otros solo se avisan |
| Dirección | Formatos corrientes calle/carrera # 00-00; otros, veredas, fincas y conjuntos solo se avisan |
| Radicado de 23 dígitos | 23 dígitos seguidos o con guiones, puntos o espacios, o tras «radicado»/«rad.»; otros solo se avisan |
| Matrícula inmobiliaria, placa, cuenta, historia clínica | Con su palabra clave; en una lista puede reemplazar solo el primero |
| Firmas, huellas, rostros, fotos, códigos QR, voz | No: revisión a ojo |
| Usuarios de redes, direcciones web, IP, números de contrato, póliza, expediente administrativo, factura, chasis, motor | No los reemplaza (avisa algunos): agrégalos como término `~` |

## 2. Identificadores indirectos

Uno solo puede no identificar; varios juntos sí.

- Cargo único («la personera del municipio», «el único cirujano del hospital»).
- Lugar pequeño, empresa, colegio, sindicato.
- Fechas exactas de nacimiento, accidente, parto, despido.
- Cifras muy particulares (salario, predio, indemnización).
- Parentescos, profesión rara, rasgos físicos, enfermedad poco común.
- Hechos que salieron en prensa.
- Radicados de otros procesos, número de sentencia de instancia, número de resolución o escritura.

Tratamiento: generalizar («municipio del sur del país», «directivo de la entidad», «en 2024»), suprimir
si no afecta el análisis o dividir la consulta. Si lo que identifica es justo lo que decide el caso, no hay
anonimización posible: trabaja en abstracto o sin herramienta externa.

## 3. Tabla de equivalencias

- Una etiqueta por persona o dato y la misma en todo el texto y en todos los documentos del caso. Para
  varios documentos, únelos en uno antes de correr el programa: cada corrida numera desde 1. No uses
  `--sobrescribir` sobre la tabla de otro documento: sin ella ese texto no se puede revertir.
- Etiquetas por rol ([DEMANDANTE], [EMPLEADOR]), no iniciales ni nombres parecidos.
- Si dos personas comparten apellido, el apellido suelto queda como [NOMBRE_COMPARTIDO_n]: decide cuál es.
- La tabla la conserva el abogado. No se envía, no se pega en la IA ni va en la misma carpeta que se
  comparte. Bórrala cuando ya no se necesite, según las reglas de conservación del despacho.
- En Windows los permisos restringidos del archivo no aplican igual: usa una carpeta protegida.

## 4. Comprobación

- [ ] Leí el texto completo, de principio a fin.
- [ ] Busqué cada apellido, apodo, diminutivo, inicial y errata probable.
- [ ] Busqué «@», «C.C», «Nit», «calle», «carrera», y secuencias de 6 o más dígitos.
- [ ] Revisé encabezados, pies, notas, comentarios, tablas, anexos y nombre del archivo.
- [ ] Revisé la lista «revisar» de la tabla.
- [ ] Prueba del conocido: alguien cercano al caso no sabría de quién se habla.
- [ ] Números de ley, artículos, sentencias y cifras relevantes siguen intactos.
- [ ] Con menores, víctimas o salud: segunda lectura por otra persona.

## 5. Reversión

El programa restituye un solo valor por etiqueta: donde había solo el apellido pondrá el nombre completo y
donde había mayúsculas pondrá la forma que escribiste. [NOMBRE_COMPARTIDO_n] vuelve en minúsculas y sin
tildes: corrígelo. Si la IA alteró o inventó una etiqueta, el programa la informa. Nunca radiques un texto
revertido sin cotejarlo con el original.

## 6. Escaneos, imágenes y audio

- Un escaneo es una imagen: el programa no lo lee. Un reconocimiento de texto (OCR) puede leer mal nombres
  y números y entonces no se reemplazan. Hazlo sin conexión o no subas el escaneo.
- Cuidado: subir el escaneo a un servicio en línea para reconocer texto ya es compartir los datos.
- Firmas, sellos, huellas, fotos, membretes y códigos de barras o QR: recortar o tapar en la imagen y
  volver a exportar como imagen plana.
- Audio y video: la voz y el rostro identifican (los biométricos son sensibles, Ley 1581, art. 5). Usa una
  transcripción seudonimizada.

## 7. Metadatos de Word y PDF

- Word: propiedades (autor, empresa, título), comentarios, control de cambios, texto oculto, versiones,
  nombre de plantilla. En Word: Archivo > Información > Inspeccionar documento, sobre una **copia**. El
  programa entrega texto plano, sin metadatos; incluye texto oculto y comentarios (seudonimizados) y no
  incluye texto eliminado.
- PDF: propiedades, capas, anotaciones, adjuntos y texto bajo recuadros negros. Usa la función de
  censura de un editor de PDF (no un dibujo), sanea el documento y comprueba copiando todo el texto y
  buscando los nombres.
- El nombre del archivo y de la carpeta también identifican.

## 8. Límites del programa

- Seudonimiza; no garantiza nada. No detecta nombres no indicados ni datos indirectos.
- Un nombre que también es palabra común (Rosa, Cruz, Franco) puede reemplazarse de más al inicio de una
  frase; en minúscula se marca como dudoso y no se toca.
- Las palabras de un nombre de una sola letra (iniciales) no se reemplazan solas.
- Ningún patrón es completo. Trata como no revisado todo número, correo, dirección o nombre que veas en la
  salida, aunque no esté en la lista «revisar».
- Las cédulas o cuentas de menos de 7 dígitos escritas sin su palabra clave no se reemplazan ni se avisan;
  tampoco el segundo número corto de una lista.
- Apodos, diminutivos y usuarios de redes que no se parezcan al nombre solo se reemplazan si los escribes
  en la lista. Los que se parecen se avisan, no se reemplazan.
- Un nombre no indicado escrito sin tratamiento («señora», «don», «testigo»…) no se avisa. Tampoco los
  municipios ni los departamentos.
- La lista «revisar» incluye avisos sobre valores en pesos sin «$», normas seguidas y otros números que no
  identifican: decide uno por uno.
- Un número de 10 dígitos que empiece por 3 puede etiquetarse como teléfono sin serlo.
- Solo texto plano (.txt, .md o sin extensión) y .docx. No lee .eml, .html, .pptx, PDF, .doc, .odt, hojas de cálculo ni imágenes. No lee gráficos,
  diagramas ni objetos incrustados de un .docx.
