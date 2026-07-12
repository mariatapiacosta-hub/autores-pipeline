# Informe de calidad, limitaciones y casos dudosos

Todas las cifras de este informe se obtuvieron consultando `data/enriched_authors.db` tras la ejecución
completa del paso 4 ([`notebooks/04_run_pipeline_at_scale.ipynb`](notebooks/04_run_pipeline_at_scale.ipynb)),
no estimadas. Las consultas SQL usadas se incluyen junto a cada cifra para que se puedan reproducir.

## 1. Cobertura

```sql
SELECT status, COUNT(*) FROM resolution_audit GROUP BY status;
```

| Estado | Filas | % sobre 500 |
|---|---|---|
| `RESOLVED` | 471 | 94.2% |
| `AMBIGUOUS` | 25 | 5.0% |
| `UNRESOLVED` | 4 | 0.8% |
| `DUPLICATE` | 0 | 0.0% |
| `ERROR` | 0 | 0.0% |

Las 471 filas `RESOLVED` colapsan en **464 autores distintos** en la tabla `authors` (`SELECT COUNT(*)
FROM authors`) — 7 filas del seed resolvieron al mismo `wikidata_id` que otra fila (ver §3).

## 2. Completitud de campos (sobre los 464 autores)

```sql
SELECT COUNT(*) FROM authors WHERE isni IS NOT NULL;         -- 464 (100.0%)
SELECT COUNT(*) FROM authors WHERE birth_date IS NOT NULL;   -- 437 (94.2%) -- precisión de día
SELECT COUNT(*) FROM authors WHERE birth_year IS NOT NULL;   -- 464 (100.0%)
```

El 100% de ISNI no es un error: el filtro de resolución (paso 3) ya exige ocupación literaria + persona
verificada en Wikidata, lo que en la práctica selecciona autores con suficiente presencia bibliográfica
como para tener identificador de control de autoridades. No es una propiedad garantizada del pipeline en
general, solo la consecuencia observada de aplicarlo a este seed.

`birth_year` es siempre extraíble cuando Wikidata tiene *alguna* fecha, aunque sea de baja precisión;
`birth_date` (ISO `YYYY-MM-DD`) solo se rellena cuando la precisión de Wikidata es de día exacto — ver
[`src/wikidata_client.py`](src/wikidata_client.py), `extract_identifiers`.

## 3. Señal de duplicado más fuerte que la del paso 2: convergencia de resolución

El paso 2 deduplicaba por texto (acento/mayúsculas/espacio) y no encontró ningún duplicado en este seed.
La resolución contra Wikidata, en cambio, sí detectó 7 pares de filas que son **la misma persona real**
bajo un seudónimo y su nombre real — algo que ninguna comparación de texto podía capturar:

| Fila A | Fila B | `wikidata_id` |
|---|---|---|
| George Eliot | Mary Ann Evans | Q131333 |
| Romain Gary | Émile Ajar | Q157322 |
| Karen Blixen | Isak Dinesen | Q182804 |
| Dr. Seuss | Theodor Seuss Geisel | Q298685 |
| J. K. Rowling | Robert Galbraith | Q34660 |
| Lewis Carroll | Charles Lutwidge Dodgson | Q38082 |
| Mark Twain | Samuel Clemens | Q7245 |

```sql
SELECT wikidata_id, COUNT(*), GROUP_CONCAT(raw_name, ' | ')
FROM resolution_audit WHERE status = 'RESOLVED'
GROUP BY wikidata_id HAVING COUNT(*) > 1;
```

Se dejan ambas filas del seed en `resolution_audit` (trazabilidad completa), pero comparten un único
registro en `authors` — no hay ningún autor duplicado en la base final.

## 4. Casos dudosos

### 4.1 Placeholders correctamente descartados

`Anonymous` y `Various Authors` quedan `UNRESOLVED` con motivo `no_literary_human_candidate` — no por
ninguna lista de exclusión (se retiró deliberadamente en el paso 2 por romper la reproducibilidad con
otro CSV), sino porque no resuelven a ninguna persona real con ocupación literaria en Wikidata. Es el
resultado correcto llegando por el mecanismo correcto.

### 4.2 No resueltos que sí eran autores reales — tres causas distintas

De los 4 `UNRESOLVED` finales, 2 son autores reales que el pipeline no consiguió resolver, cada uno por
un motivo diferente (investigado contra la API en vivo, no asumido):

- **`Atul Gawande`**: sus ocupaciones reales en Wikidata (`medical author`, `researcher`, `surgeon`,
  `professor`, `journalist`) no incluyen ninguna del conjunto literario definido en el paso 3.
  **Limitación de alcance, no corregida a propósito**: el filtro basado en ocupación no captura autores
  cuya profesión principal declarada en Wikidata es otra (medicina, ciencia, política) aunque hayan
  publicado libros reales. Ampliar el conjunto de ocupaciones para cubrir este caso arriesga incluir a
  cualquier académico que publique, diluyendo el alcance "autor de libros" del README.
- **`Adonis`** (seudónimo del poeta sirio Ali Ahmad Said Esber): sí existe en Wikidata (`Q380787`), pero
  bajo la transliteración `Adunis`; buscando el nombre exacto del seed (`Adonis`) solo aparecen la
  deidad griega y un género de planta homónimos. **Limitación de transliteración de búsqueda, no
  corregida a propósito** — resolverla en general requeriría probar transliteraciones alternativas por
  autor, fuera del alcance de esta prueba.

(Un tercer caso, `Anne Frank`, apareció inicialmente en este grupo por la misma causa de ocupación —
`diarist` no estaba en el conjunto original — y sí se corrigió, al ser una adición inequívoca y de
riesgo mínimo. Ver [`ai-usage/paso-4-ejecucion-a-escala.md`](ai-usage/paso-4-ejecucion-a-escala.md).)

### 4.3 Ambiguos (25 filas) — no autorresueltos a propósito

Los 25 casos `AMBIGUOUS` se revisaron en su totalidad (no una muestra) en el notebook 04. Siguen tres
patrones distintos:

1. **Autor conocido + pariente también etiquetado "writer"** (7 casos) — p. ej. `Alexandre Dumas` /
   `Alexandre Dumas fils` (su hijo, también escritor real y notable), `Charles Dickens` /
   `Charles Dickens, Jr.`, `John Steinbeck` / `John Steinbeck IV`.
2. **Autor conocido + homónimo real no emparentado** (14 casos, el grupo mayoritario) — p. ej.
   `Stephen King` / `Stephen King-Hall`, `William Shakespeare` / `William G. Shakespeare`, `Herodotus` /
   otro Herodoto histórico distinto, o entradas de Wikidata de baja calidad con el mismo nombre exacto y
   sin descripción (`Domingo Faustino Sarmiento`, `Karel Čapek`).
3. **Dos autores reales y distintos, ambos genuinamente notables** (4 casos, los más difíciles) — p. ej.
   `José Martí` resuelve también a `José Martínez Ruiz`, que es el nombre real de **Azorín** (otro autor
   del propio seed); `Mario Benedetti` coincide con un poeta italiano homónimo distinto; `Mary
   Wollstonecraft` coincide con su propia hija, **Mary Shelley** (ambas autoras reales y notables);
   `Nguyễn Du` coincide con `Nguyễn Dữ` (otro escritor vietnamita real) y, más sorprendentemente, con
   `Ho Chi Minh` (que también tiene `writer` entre sus ocupaciones registradas en Wikidata).

**Decisión deliberada: no se auto-resuelve ninguno.** Una heurística simple ("toma el primer candidato")
acertaría en los dos primeros patrones pero fallaría en silencio exactamente en el patrón 3 — donde el
coste de un error es mayor, porque el resultado *parece* correcto (es un autor real) mientras atribuye
datos al autor equivocado. Los 25 casos quedan en `resolution_audit` con todos los candidatos y sus
descripciones en `candidates_json`, listos para revisión manual con la evidencia ya reunida — coherente
con el criterio del enunciado de preferir una solución acotada y trazable sobre una más "completa" pero
difícil de verificar.

```sql
SELECT raw_name, candidates_json FROM resolution_audit WHERE status = 'AMBIGUOUS';
```

### 4.4 Fechas de nacimiento de baja precisión

6 de los 464 autores tienen fecha de nacimiento con precisión de década o peor (Wikidata no conoce el
año exacto):

| Autor | Valor crudo de Wikidata | Precisión |
|---|---|---|
| Homer | `-0900-00-00` | 7 (siglo) |
| Sappho | `-0650-00-00` | 7 (siglo) |
| Euripides | `-0480-00-00` | 8 (década) |
| Thucydides | `-0460-00-00` | 8 (década) |
| Seneca | `-0004-00-00` | 8 (década) |
| Plutarch | `+0040-00-00` | 8 (década) |

Para estos 6, `birth_date` queda `NULL` a propósito (no es una fecha ISO válida) y solo `birth_year` está
poblado, junto con `birth_date_precision` para que quien consuma los datos sepa cuánto confiar en el
valor — decisión tomada en el paso 4 tras encontrar el caso `Homer` durante la validación del paso 3.

### 4.5 Decisiones de "no limpiar" que resultaron acertadas

Tres nombres del seed habrían sido corrompidos por una limpieza de texto genérica (stripping de
honoríficos, forzado de mayúsculas) que se decidió explícitamente no implementar en el paso 2:

- `Dr. Seuss` — "Dr." es parte del seudónimo, no un título; resuelve correctamente y además converge con
  `Theodor Seuss Geisel` (§3).
- `Sor Juana Inés de la Cruz` — "Sor" es parte del nombre histórico, no un honorífico a eliminar.
- `bell hooks` — minúscula intencionada; resuelve correctamente sin forzar capitalización.

Los tres se resolvieron sin intervención especial, validando la decisión tomada en el paso 2.

## 5. Limitaciones conocidas del pipeline (más allá de este seed concreto)

- **Una sola fuente (Wikidata).** No hay verificación cruzada con una segunda fuente independiente; si
  Wikidata tiene un dato erróneo, el pipeline lo hereda sin detectarlo.
- **Filtro basado en ocupación declarada, no en existencia de obra publicada.** Un autor con libros
  reales pero sin la ocupación "correcta" en Wikidata (§4.2, `Atul Gawande`) puede no resolver. Una
  alternativa más robusta pero más costosa sería verificar `P800` (obra notable) en vez de, o además de,
  `P106` (ocupación) — no implementada por alcance de tiempo.
- **Búsqueda solo en inglés (`language=en`).** Puede introducir sesgo hacia transliteraciones/grafías
  anglosajonas (§4.2, `Adonis`/`Adunis`) y penalizar autores mejor documentados en otros idiomas.
- **`literary scholar` (Q17167049) excluido del conjunto de ocupaciones literarias por defecto**
  (decisión del paso 3): un crítico o académico literario que también haya publicado libros propios
  quedaría fuera. No se ha observado ningún caso así en este seed, pero no está descartado.
- **Los `AMBIGUOUS` requieren revisión manual** — es una decisión deliberada (§4.3), no una limitación
  técnica no resuelta, pero implica que el 5% de la base de datos no tiene un autor asignado sin que
  alguien revise `candidates_json` fila a fila.
- **Sin normalización de nombre de pila/apellidos** (decisión del paso 2): la tabla `authors` almacena
  `preferred_label` tal como lo devuelve Wikidata, no un nombre estructurado en componentes.
