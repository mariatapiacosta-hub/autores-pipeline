# Base de datos de autores — Prueba Técnica Senior Data Engineer

## Objetivo

Construir una base de datos enriquecida de autores de libros a partir de un fichero semilla,
usando información pública disponible en internet.

El foco de la prueba está en el proceso: cómo se acota un problema abierto, qué decisiones se toman para obtener, normalizar y almacenar la información, y cómo se defiende la calidad del resultado.

## Punto de partida

- Fichero de entrada: `data/authors_seed.csv`.
- Contiene una única columna, `author_name`, con 500 nombres de autores.
- No se proporciona ninguna otra información de partida: ni fuentes de datos, ni esquema de destino, ni herramientas obligatorias. Todo eso forma parte de las decisiones a tomar.

## Restricciones

- Tiempo de dedicación orientativo: 2-3 horas.
- No incluir claves, tokens ni información sensible en el repositorio.
- Se valora más una solución acotada, trazable y defendible que una solución grande y difícil de verificar.

## Entregable

El repositorio incluye:

- Código necesario para generar la base de datos: [`notebooks/`](notebooks/), [`src/`](src/), [`sql/`](sql/).
- Base de datos o export resultante: [`data/enriched_authors.db`](data/enriched_authors.db) (SQLite) y su export plano [`data/authors_enriched_export.csv`](data/authors_enriched_export.csv).
- Instrucciones para ejecutar el proyecto: ver [Cómo ejecutar el proyecto](#cómo-ejecutar-el-proyecto).
- Breve explicación de las decisiones técnicas tomadas: ver [Decisiones técnicas](#decisiones-técnicas).
- Breve informe de calidad, limitaciones y casos dudosos: [`INFORME_CALIDAD.md`](INFORME_CALIDAD.md).
- Registro del uso de IA (carpeta [`ai-usage/`](ai-usage/)): metodología del uso de la IA.

## Ambigüedades del objetivo / la prueba

El enunciado deja abiertas varias decisiones. A continuación, se listan aquellas identificadas para decidir posteriormente:

1. **Qué cuenta como "autor de libros"**: el .csv puede incluir nombres que también aparezcan en otros ámbitos como el cine, música, política, o nombres en varios idiomas/alfabetos.
2. **Qué fuentes de "información pública" usar**: no se especifica ninguna API o plataforma concreta. Hay que elegir y justificar.
3. **Qué es "información adicional"**: no se define el tipo de información que se require. Puede ser datos personales, obras, premiso, etc.
4. **Qué motor de base de datos usar**: no se especifica ninguna tecnología concreta. 
5. **Qué significa "normalizar"**: no se especifica pero se contempla que aplique a: fichero semilla, información recogida de internet y a BD final.


> Estas ambigüedades se resolvieron mediante decisiones de diseño documentadas, no supuestos implícitos. La justificación de cada decisión se recoge en [Decisiones técnicas](#decisiones-técnicas) y en [`INFORME_CALIDAD.md`](INFORME_CALIDAD.md).

## Decisiones técnicas

El proceso se dividió en pasos numerados ([`notebooks/01`](notebooks/01_explore_seed_data.ipynb) a
[`04`](notebooks/04_run_pipeline_at_scale.ipynb)), cada uno ejecutado y verificado de verdad antes de
construir el siguiente encima.

Para evitar duplicar (y con ello desincronizar) la justificación, **la explicación completa de cada
decisión vive en un único sitio canónico** — la celda markdown del notebook donde se tomó, o el informe
de calidad. Lo de abajo es un índice de una línea con el puntero a ese sitio, no una segunda copia del
razonamiento.

- **Perfilado antes de limpiar** — se explora el seed antes de escribir lógica de limpieza. Detalle:
  [notebook 01](notebooks/01_explore_seed_data.ipynb) §1.10.
- **Normalización ligera y sin listas hardcodeadas** — solo transformaciones genéricas y seguras; ninguna
  lista de nombres o placeholders específica de este CSV. Detalle:
  [notebook 02](notebooks/02_normalize_seed.ipynb) §2.2–§2.3.
- **Wikidata como única fuente** — API pública sin clave, con los claims (`P31`, `P106`) necesarios para
  desambiguar. Detalle: [notebook 03](notebooks/03_resolve_authors_wikidata.ipynb) §3.1.
- **Desambiguación por persona + ocupación literaria** (no "primer resultado") — exige `P31=Q5` y una
  ocupación `P106` del conjunto literario, **externalizado en**
  [`config/literary_occupations.json`](config/literary_occupations.json) para adaptarlo a otro seed sin
  tocar código. Derivación empírica: [notebook 03](notebooks/03_resolve_authors_wikidata.ipynb) §3.3–§3.4.
- **Cuatro estados de resolución** (`RESOLVED`, `UNRESOLVED`, `AMBIGUOUS`, `ERROR`) más `DUPLICATE` —
  evita forzar una respuesta sin evidencia. Definición: [`sql/schema.sql`](sql/schema.sql); reparto real:
  [`INFORME_CALIDAD.md`](INFORME_CALIDAD.md) §1.
- **SQLite con auditoría del 100% de las filas** (`resolution_audit`), no solo las resueltas. Esquema:
  [`sql/schema.sql`](sql/schema.sql).
- **Pipeline reanudable e idempotente** — cada fila se persiste en el momento; una ejecución interrumpida
  se retoma sin repetir llamadas. Detalle: [notebook 04](notebooks/04_run_pipeline_at_scale.ipynb)
  §4.2–§4.3 y [`src/db.py`](src/db.py).
- **Los ambiguos no se auto-resuelven** — se dejan con toda la evidencia para revisión manual. Razonamiento:
  [`INFORME_CALIDAD.md`](INFORME_CALIDAD.md) §4.3.

## Cómo ejecutar el proyecto

Requisitos: Python 3.9+ (probado con 3.9.6, ver [`.python-version`](.python-version)).

**Atajo (recomendado):** hay un [`Makefile`](Makefile) que automatiza exactamente los mismos pasos
de abajo:

```bash
make setup     # crea .venv e instala requirements.txt
make run       # ejecuta los 4 notebooks en orden y resume el resultado
make verify    # imprime el reparto de estados desde la BD resultante
```

`make run-fresh` regenera desde cero (borra la BD y vuelve a consultar Wikidata en vivo); ten en
cuenta que Wikidata es una fuente viva, así que las cifras pueden variar ligeramente respecto a la BD
entregada, que es el artefacto congelado de referencia.

**Equivalente manual**, paso a paso:

```bash
python3 -m venv .venv
source .venv/bin/activate       # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Ejecutar los notebooks en orden desde la raíz del repositorio (cada uno valida sus propios resultados
antes de continuar; el paso 4 tarda varios minutos porque hace ~500-3000 llamadas reales a la API de
Wikidata con límite de frecuencia):

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/01_explore_seed_data.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_normalize_seed.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_resolve_authors_wikidata.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/04_run_pipeline_at_scale.ipynb
```

También se pueden abrir con `jupyter lab` / `jupyter notebook` y ejecutar celda a celda.

El paso 4 es reanudable: si se interrumpe o falla a mitad (p. ej. por un límite de la API), volver a
ejecutarlo retoma donde se quedó sin repetir llamadas ya resueltas.

Resultado: [`data/enriched_authors.db`](data/enriched_authors.db) (tablas `authors` y
`resolution_audit`) y su export plano [`data/authors_enriched_export.csv`](data/authors_enriched_export.csv).

## Estructura del repositorio

```
data/                   Datos de entrada, intermedios y resultado final
notebooks/              Un notebook por paso del pipeline, ejecutado con outputs reales (no en blanco)
src/                    Lógica reutilizable: cliente de Wikidata y persistencia en SQLite
sql/                    Esquema de la base de datos
config/                 Configuración de dominio externalizada (conjunto de ocupaciones literarias)
ai-usage/               Registro del uso de IA, un fichero por paso del pipeline
INFORME_CALIDAD.md      Informe de calidad, limitaciones y casos dudosos
requirements.txt        Dependencias con versión fijada
```

