# Skills jurídicas para Colombia

Diez skills gratuitas de derecho colombiano para trabajar con Claude, hechas para abogados: buscar jurisprudencia, elegir la acción, redactar una demanda laboral, liquidar un contrato o revisar un escrito antes de radicarlo.

Una *skill* es una carpeta con instrucciones que Claude lee cuando la tarea lo pide. No necesitas saber programar.

> **Antes de usarlas.** Son una ayuda de trabajo para abogados. No son asesoría legal, no reemplazan el criterio profesional y no prometen resultados. Una IA se puede equivocar: abre cada sentencia y cada norma en su enlace oficial antes de citarla, y rehaz las cuentas importantes. Responde por el escrito quien lo firma.

## Las skills

| Skill | Para qué sirve | Ten en cuenta |
|---|---|---|
| [`auditoria-legal-normativa`](auditoria-legal-normativa/) | Revisa un escrito antes de que salga: citas, vigencia, cifras y coherencia. | Trae un programa que hace el inventario de citas. |
| [`consultor-juridico-colombiano`](consultor-juridico-colombiano/) | Conceptos jurídicos y líneas jurisprudenciales con fuentes verificadas. | Trae un programa de cálculos. |
| [`demanda-laboral-ley-2452`](demanda-laboral-ley-2452/) | Reclamación, poder, demanda, contestación y recursos con el nuevo Código Procesal del Trabajo. |  |
| [`estabilidad-reforzada-transacciones`](estabilidad-reforzada-transacciones/) | Teoría del caso cuando un «mutuo acuerdo» pudo encubrir un despido con fuero. | Dos teorías: la de la Corte Constitucional y la de la Corte Suprema. |
| [`jurisprudencia-corte-constitucional`](jurisprudencia-corte-constitucional/) | Buscar, leer y citar sentencias de la Corte Constitucional. | Trae un programa que comprueba citas textuales. |
| [`jurisprudencia-corte-suprema`](jurisprudencia-corte-suprema/) | Buscar, leer y citar sentencias de la Corte Suprema. | Trae un programa que comprueba citas textuales. |
| [`laboral-seguridad-social-colombia`](laboral-seguridad-social-colombia/) | Consultas de derecho laboral y de la seguridad social. |  |
| [`liquidador-laboral-colombia`](liquidador-laboral-colombia/) | Liquidaciones, indemnizaciones, moratoria y reintegro con memoria de cálculo. | Trae el programa de cálculo. Valores de 2019 a 2027. |
| [`procesalista-colombiano`](procesalista-colombiano/) | Elegir la acción, sus requisitos y sus términos. | Varias materias. |
| [`procesos-disciplinarios-laborales`](procesos-disciplinarios-laborales/) | Citación a descargos, acta y decisión, con análisis previo de viabilidad. | Genera el documento en Word. |

Algunas mencionan otras skills que no están en este repositorio (`matriz-hechos-pruebas`, `interrogatorios-audiencia-laboral` y `prediccion-exito-litigio`). Las de aquí funcionan sin ellas.

## Cómo instalarlas en Claude

Estos pasos se comprobaron en el [centro de ayuda de Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) el 24 de diciembre de 2026. Los nombres de los menús pueden cambiar.

1. Entra a la carpeta [**descargas**](descargas/), abre el ZIP de la skill que quieras y pulsa el botón de descarga (**Download raw file**). Hay uno por skill. No lo descomprimas.
2. En Claude, abre **Ajustes > Capacidades** y activa la creación de archivos y ejecución de código. Las skills la necesitan.
3. Abre **Plugins** en la barra lateral, pulsa **Add** y luego **Upload plugin**, y elige el archivo. Si en tu barra lateral dice **Customize**, entra a **Customize > Skills**, pulsa **+**, luego **Create skill**, y elige **Upload a skill**.
4. Abre una conversación nueva y pide lo que necesitas con tus palabras. Por ejemplo: «Liquida un contrato indefinido del 1 de marzo de 2024 al 30 de septiembre de 2026, con salario de 2.400.000 y despido sin justa causa».

En un plan de equipo o empresa, quien administra la cuenta debe permitir que se suban skills.

**En Claude Code:** copia la carpeta de la skill dentro de `~/.claude/skills/`.

**Recomendado:** conecta [Claude en Chrome](https://claude.com/chrome). Muchos sitios oficiales bloquean la lectura automática. Con Chrome, las skills intentan abrir la norma o la sentencia en pantalla para comprobarla. Pide un plan pago de Claude. Sin Chrome también funcionan, pero te dirán qué debes buscar tú.

## Cuida el secreto profesional

- No pegues nombres, cédulas, datos de salud ni documentos de tus clientes si no tienes autorización para hacerlo. Trabaja con iniciales o con roles («la trabajadora», «la empresa»).
- Los programas de cálculo y revisión que traen las skills no se conectan a internet.
- Los ejemplos y casos de prueba de este repositorio son inventados.

## Cómo se revisaron

Cada skill pasó por auditorías independientes hechas con IA, en sesiones separadas de la que la escribió. Se publica solo si la última auditoría no encontró errores críticos ni mayores. Cada carpeta trae `references/fuentes.md`, con el enlace, la fecha de consulta y la marca de cada fuente, y `evals/`, con sus casos de prueba.

Marcas: **[V]** leído en fuente oficial; **[V] parcial** leído solo en la parte que se indica; `{{ }}` dato pendiente que debes confirmar.

Las normas y la jurisprudencia cambian. La fecha de consulta te dice hasta cuándo llega la revisión.

## Reportar un error

Abre un *issue* con la skill, el texto que está mal y el enlace a la fuente oficial que lo demuestra. **No incluyas datos de casos reales.** Para un problema de seguridad o de datos personales, sigue [SECURITY.md](SECURITY.md).

## Autor

Francisco Florez Medina. Contacto: contacto@milegalia.app

## Licencia

[Apache 2.0](LICENSE). Puedes usarlas, modificarlas y compartirlas, también en tu despacho, si conservas la licencia y los avisos.
