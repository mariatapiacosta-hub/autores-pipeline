-- Un autor real y verificado por fila distinta de wikidata_id. Si dos filas del seed resuelven
-- al mismo wikidata_id (p. ej. un apodo y el nombre completo), colapsan en una sola fila aquí
-- -- señal de duplicado más fiable que el folding de texto del paso 2, porque viene de una
-- identidad externa verificada, no de una comparación de cadenas.
CREATE TABLE IF NOT EXISTS authors (
    wikidata_id           TEXT PRIMARY KEY,
    preferred_label       TEXT NOT NULL,
    description           TEXT,
    occupations           TEXT,     -- ocupaciones literarias coincidentes, unidas por coma
    isni                  TEXT,
    birth_date            TEXT,     -- ISO YYYY-MM-DD, solo cuando Wikidata tiene precisión de día
    birth_year            INTEGER,  -- año astronómico con signo (negativo = a. C.)
    birth_date_precision  INTEGER,  -- código de precisión de Wikidata (11=día, 9=año, 7=siglo...)
    birth_date_raw        TEXT      -- valor tal cual devuelto por Wikidata, para trazabilidad
);

-- Una fila por cada fila del seed normalizado (paso 2), sea cual sea su resultado. Es el
-- registro de trazabilidad completo: por qué cada autor de entrada terminó donde terminó.
CREATE TABLE IF NOT EXISTS resolution_audit (
    seed_row_id         INTEGER PRIMARY KEY,
    raw_name            TEXT NOT NULL,
    normalized_name     TEXT NOT NULL,
    status              TEXT NOT NULL CHECK (status IN
                             ('RESOLVED', 'UNRESOLVED', 'AMBIGUOUS', 'ERROR', 'DUPLICATE')),
    reason              TEXT,
    wikidata_id         TEXT REFERENCES authors(wikidata_id),
    candidates_checked  INTEGER,
    candidates_json     TEXT      -- lista completa de candidatos para AMBIGUOUS (revisión manual)
);
