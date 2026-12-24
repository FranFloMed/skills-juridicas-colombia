# Configuración del empleador

La skill no trae datos de ninguna empresa. Antes de redactar, pide estos datos o déjalos como campo por
diligenciar (`{{ }}`). Un dato inventado en un acto sancionatorio es un argumento para la defensa.

## 1. Identidad para los documentos

Bloque `empleador` del spec JSON. Si falta, el script deja los campos en amarillo.

```json
{
  "empleador": {
    "razon_social": "{{RAZÓN SOCIAL}}",
    "nit": "{{NIT}}",
    "linea2": "{{sede o establecimiento, opcional}}",
    "linea3": "{{dependencia que adelanta el proceso, opcional}}",
    "pie": "{{razón social · ciudad}}",
    "encabezado": "CONFIDENCIAL — Documento de proceso disciplinario",
    "fuente": "Calibri",
    "colores": { "primario": "1F2A44", "acento": "8A8F98" },
    "nota_firma": "{{artículo del RIT sobre la firma de recibido, si existe}}"
  }
}
```

Además: dirección de las diligencias, quién representa al empleador, quién resuelve el recurso, testigo
habitual y forma de numerar los radicados. Confirma nombres, documentos y cargos contra el expediente.

## 2. Mapa del reglamento interno de trabajo (RIT)

Es lo único que no se puede improvisar. Abre el RIT vigente del empleador y llena esta tabla con el
número de artículo y el **texto literal**:

| Qué buscar | Artículo del RIT | Texto literal |
|---|---|---|
| Deberes y obligaciones del trabajador | {{ }} | {{ }} |
| Faltas leves y su menú de sanciones (primera y segunda vez) | {{ }} | {{ }} |
| Faltas graves y sus sanciones | {{ }} | {{ }} |
| Facultad de calificar como leve una falta grave, si existe | {{ }} | {{ }} |
| Acumulación de llamados de atención y ventana de tiempo, si existe | {{ }} | {{ }} |
| Medidas de gestión sin proceso (recordatorio, compromiso, observación) | {{ }} | {{ }} |
| Procedimiento, términos de defensa y quién decide | {{ }} | {{ }} |
| Recurso: quién lo resuelve y en qué plazo | {{ }} | {{ }} |
| Efecto de incumplir el trámite | {{ }} | {{ }} |

Tres cuidados:

- Si el RIT **no contempla** una figura, no la inventes ni la traigas de otro reglamento. El art. 114 del
  CST prohíbe sanciones no previstas en el reglamento, pacto, convención, fallo arbitral o contrato.
- Comprueba si el RIT se **actualizó** con el art. 115 del CST. El plazo de la Ley 2466 de 2025 era de doce
  meses desde su vigencia (hasta el 25 de junio de 2026). Un RIT sin actualizar no excusa aplicar la ley.
- Si el RIT da más garantías que la ley, prevalece lo más favorable al trabajador.

## 3. Tamaño del empleador

En una **micro o pequeña empresa** (Decreto 957 de 2019) que además tenga **menos de diez trabajadores** o en trabajo del hogar
no se exige el procedimiento completo. Se debe **escuchar previamente al trabajador** sobre los hechos y
respetar la defensa y el debido proceso (CST art. 115, par. 6).

## 4. Si no hay RIT

- El anclaje son el contrato y los arts. 58, 60 y 115 del CST.
- Solo caben las sanciones previstas en el contrato (art. 114). Si no hay ninguna, el menú es casi nulo y
  la vía realista es la **medida correctiva documentada**.
- Dilo antes de redactar: cambia la estrategia, y conviene recomendar adoptar un reglamento.
