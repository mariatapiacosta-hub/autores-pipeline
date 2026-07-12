# Registro de uso de IA — Metodología general

**Herramienta:** Claude Code.

Este documento explica **cómo** se ha usado la IA en el proyecto y, sobre todo, **dónde está la
frontera** entre lo que aportó el humano y lo que aportó la IA. 

## Principio rector: la IA como ejecutor, no como razonador

La decisión de fondo, tomada al empezar y por escasez de tiempo, fue **delegar en la IA el trabajo de
implementación para reducir el fallo humano de tecleo y acelerar el desarrollo, reservando para mí el
razonamiento**. La IA actuó como un ejecutor rápido y competente; el criterio —qué construir, con qué
fuentes, bajo qué reglas y si el resultado era aceptable— fue siempre humano. En ningún momento se dio
por buena una primera idea o conclusión de la IA: cada detalle se verificó, se contrastó y, cuando hizo
falta, se contradijo.

Esta separación es deliberada porque la IA, incluso con un *guideline* claro y explícito, **se
descarrila con frecuencia**: rellena huecos con suposiciones plausibles, "recuerda" datos que no ha
verificado y tiende a cerrar en falso los casos difíciles. Mantenerla en el rol de ejecutor —y no de
decisor— es lo que ha permitido aprovechar su velocidad sin heredar sus errores.

## Lo que aporté yo: el conocimiento de dominio y el marco de trabajo

Mi trabajo principal fue el conocimiento del dominio y la dirección del proyecto. En concreto:

- **Comprender la complejidad del dominio de nombres de autores**: homónimos, seudónimos frente a
  nombres reales, honoríficos que forman parte del nombre, transliteraciones, minúsculas intencionadas
  y placeholders que no identifican a nadie. Esa comprensión es la que definió qué casos eran "difíciles" y merecían tratamiento especial.
- **Comprender las distintas tipologías de libros y de autoría**, para poder decidir qué cuenta —y qué no— como "autor de libros" a efectos de esta base.
- **Investigar las fuentes de datos públicas** sobre las que (a) concretar qué nombres son realmente
  autores de libros y (b) obtener la información adicional, y seleccionar Wikidata con criterio, no por
  defecto.
- **Conocer en profundidad cómo funciona la API de Wikidata**: qué endpoints usar, y el tipo y la
  estructura de lo que devuelve (`claims`, propiedades `P31`/`P106`/`P213`/`P569`, precisión de fechas), para poder juzgar si el código de la IA la estaba usando correctamente.
- **Definir las reglas de verificación** de la información: qué condiciones debe cumplir una coincidencia para aceptarse, cuándo declarar ambigüedad y cuándo dejar algo sin resolver.
- **Definir el roadmap del proyecto**: análisis y limpieza del *seed*, decisiones de enriquecimiento,
  elección de tecnologías, exigencia de trazabilidad y acotación de la complejidad del desarrollo al
  tiempo disponible.
- **Contrastar y contradecir los resultados** aportados por la IA, en vez de aceptarlos.
- **Redactar las conclusiones** a partir de la evidencia validada.

Además, fui yo quien aportó la documentación y las fuentes de información base, decidió los pasos a
implementar y las tecnologías a utilizar, y marcó **las acciones admitidas y prohibidas**.

## Guardarraíles explícitos impuestos a la IA

El marco de trabajo se dio como reglas explícitas y no negociables, que la IA tenía que respetar en cada
paso:

- **Nunca asumir ni inventar.** Ante un hueco de información, verificar contra la fuente real, no
  rellenar de memoria.
- **Siempre justificar.** Cada implementación o sugerencia debía venir acompañada de su porqué.
- **Aportar evidencia por cada acción**: el enlace directo a la fuente, la respuesta real de la API o la ejecución que respalda la afirmación. Sin evidencia, la propuesta no se aceptaba.

Estas reglas no son decorativas: fueron la herramienta concreta con la que se detectaron y corrigieron
errores reales durante la construcción (por ejemplo, una etiqueta de ocupación "recordada" que al
consultarla en vivo resultó ser otra, o un `429` de Wikidata provocado por el propio volumen de
peticiones).

## Cómo se trabajó la implementación

El desarrollo fue un ciclo estrecho de *humano en el bucle*, no una generación en bloque:

1. La IA generaba el código de un paso (un notebook).
2. Yo lo **ejecutaba** y comprobaba el resultado real, no el resultado descrito.
3. Verificaba el **razonamiento** detrás de cada decisión, exigiendo evidencia.
4. **Mejoraba** el paso aportando mi visión y mi conocimiento consolidado del dominio antes de dar por
   cerrada la iteración y pasar al siguiente notebook.

Cada paso del pipeline quedó así revisado y endurecido por mí; la contribución de la IA fue la primera
versión ejecutable, no la versión final. En más de una ocasión contradije abiertamente a la IA a pesar
de haberle dado un *guideline* claro, precisamente porque tendía a descarrilar.

## Resumen

Dada la escasez de tiempo, preferí delegar en la IA la **implementación** para reducir el fallo humano,
manteniéndola en el papel de **ejecutor y no de razonador**. El conocimiento de dominio, las decisiones
de arquitectura, las reglas de verificación y el criterio de calidad fueron míos. No di por buena
ninguna primera idea ni conclusión de la IA: todo se verificó, se contrastó y, cuando fue necesario, se
contradijo. El resultado es un proyecto en el que la IA aceleró la ejecución sin decidir por mí, y en el que cada afirmación es trazable hasta su evidencia.
