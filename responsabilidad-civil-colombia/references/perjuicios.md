# Perjuicios y prueba

## Índice
1. Patrimoniales  2. Extrapatrimoniales  3. Prueba  4. Lucro cesante  5. Juramento estimatorio

## 1. Patrimoniales
- La indemnización comprende daño emergente y lucro cesante, salvo que la ley la limite (C.C. art.
  1613). Daño emergente: la pérdida; lucro cesante: la ganancia que deja de percibirse (art. 1614).
- Valoración con reparación integral, equidad y criterios técnicos actuariales (Ley 446 de 1998,
  art. 16; CGP art. 283).

## 2. Extrapatrimoniales en la Sala de Casación Civil
SC10297-2014, M.P. Ariel Salazar Ramírez, 5 de agosto de 2014, rad. 11001-31-03-003-2003-00660-01
(parte considerativa; se leyó con herramienta que no cubrió el final del fallo):
- **Daño moral:** lesión de la esfera sentimental y afectiva. La presunción simple es el medio más
  idóneo, no el único.
- **Daño a la vida de relación:** privación objetiva de realizar actividades cotidianas.
- **Bienes personalísimos de especial protección constitucional** (por ejemplo buen nombre o propia
  imagen): el daño se configura al demostrar su violación culposa.
- Comprueba la jurisprudencia posterior de la Sala antes de pedir categorías o montos.
- **Montos:** esta skill no fija topes civiles porque no los leyó: `{{ sentencia reciente de la Sala
  Civil }}`. Los topes del Consejo de Estado son de otra jurisdicción.
- Para fijar la cuantía procesal, los extrapatrimoniales se miran con los parámetros
  jurisprudenciales máximos vigentes al demandar (CGP art. 25).

## 3. Prueba del daño
- Cierto, personal y antijurídico son los rasgos que suelen exigirse; `{{ sentencia }}` si vas a
  afirmarlo como regla.
- Daño emergente: facturas, comprobantes, cotizaciones, dictamen de reparación.
- Lucro cesante: contratos, nómina, declaraciones de renta, contabilidad; incapacidad y pérdida de
  capacidad laboral; registro civil y dependencia económica en muerte.
- Extrapatrimoniales: parentesco, testimonios, historia clínica, dictámenes.
- La condena se hace en concreto (CGP art. 283).

## 4. Lucro cesante
Fórmulas leídas en el Consejo de Estado, Sección Tercera: sentencia de 28 de agosto de 2014, exp.
31170, C.P. Enrique Gil Botero, y de unificación de 22 de abril de 2015, exp. 19146, C.P. Stella
Conto Díaz del Castillo. Son de responsabilidad del Estado. ⚠️ Antes de usarlas en un proceso civil,
confirma en una sentencia sustitutiva de la Sala Civil el método y los parámetros.

- Actualización: Ra = R × índice final / índice inicial (índice de precios al consumidor).
- Consolidado (del hecho a la liquidación): S = Ra × ((1+i)^n − 1) / i
- Futuro (de la liquidación en adelante): S = Ra × ((1+i)^n − 1) / (i × (1+i)^n)
- i = 0,004867 mensual (6 % anual).

El texto digital de la 19146 trae la fórmula del consolidado con un error de transcripción; usa la de
arriba, que reproduce la cifra consolidada publicada en la 31170.

Parámetros que esas sentencias usaron y que **no son automáticos**:
| Parámetro | En las sentencias leídas | Qué hacer |
|---|---|---|
| Prestaciones sociales | +25 % a salarios no integrales | Probar la relación laboral; el Consejo de Estado revisó después estos criterios: `{{ }}` |
| Gastos propios (muerte) | −25 % | Justificar |
| Lesiones | se aplica el % de pérdida de capacidad | Dictamen |
| Hijos | hasta los 25 años; acrecimiento (19146) | El script no reparte ni acrece |
| Vida probable | la 31170 usó la Res. 0497 de 1997; la 19146 no aplicó la 1555 de 2010 porque se basa en experiencia de 2005-2008 | `{{ tabla vigente para la fecha del hecho }}` |
| Sin prueba de ingreso | salario mínimo, por equidad; la 31170 tomó el vigente al fallar porque superaba el histórico actualizado | Decir que es presunción |

**Meses en caso de muerte** (método de la 19146): halla el tiempo máximo de ayuda como el menor
entre (a) el periodo del beneficiario que la habría recibido por más tiempo (hijos no discapacitados,
hasta los 25 años; los demás, su vida probable) y (b) la vida probable del fallecido. El consolidado
no puede pasar de ese máximo. `--meses-futuros` = tiempo máximo − meses consolidados (si da
negativo, 0; en ese caso liquida el consolidado con `--meses-consolidado` igual al máximo). En
lesiones: vida probable de la víctima en meses − meses consolidados. Muestra los meses y la tabla
usada.

Muestra siempre la memoria: Ra, n, fórmula y resultado. Meses = meses completos más días/30
(convención del script; declárala). La renta, el hecho y la fecha de corte deben ser coherentes.

## 5. Juramento estimatorio (CGP art. 206, con la Ley 1743 de 2014, art. 13)
- Obligatorio al pretender indemnización, compensación, frutos o mejoras: estimación razonada y
  discriminada por concepto, bajo juramento. Hace prueba del monto mientras no se objete.
- La objeción debe especificar razonadamente la inexactitud; hay cinco días para que quien estimó
  aporte o pida pruebas. El juez puede decretar pruebas de oficio si la ve injusta, ilegal o
  fraudulenta.
- El juez no reconoce más de lo estimado, salvo perjuicios posteriores a la demanda o que la
  contraparte lo objete.
- No aplica a daños extrapatrimoniales ni cuando reclama un incapaz.
- Sanción 1: si lo estimado excede en 50 % lo probado, 10 % de la diferencia, a favor del Consejo
  Superior de la Judicatura.
- Sanción 2: si se niegan las pretensiones por falta de demostración de los perjuicios, 5 % del
  valor pretendido; solo cuando esa falta sea imputable a actuar negligente o temerario.
- Control de constitucionalidad: C-157/13 condicionó el parágrafo (no hay sanción si la falta de
  demostración obedece a hechos ajenos a la voluntad de la parte pese a obrar con diligencia);
  C-279/13 declaró exequibles los incisos 1 a 6 por los cargos analizados; C-332/13 ordenó estarse a
  lo resuelto; C-067/16 declaró exequible «la diferencia entre la cantidad estimada y la cantidad
  probada».
