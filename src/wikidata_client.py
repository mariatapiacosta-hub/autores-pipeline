"""Búsqueda y resolución de autores contra Wikidata.

Lógica diseñada y validada en notebooks/03_resolve_authors_wikidata.ipynb (8 filas reales del
seed, incluyendo un caso de desambiguación real y dos placeholders no-autor). Se extrae aquí,
sin cambios de comportamiento, porque el paso 4 la reutiliza a escala (~500 filas) y duplicarla
en otro notebook habría significado mantener dos copias de la misma lógica de resolución.
"""

import json
import pathlib
import time

import requests

WIKIDATA_SEARCH_URL = "https://www.wikidata.org/w/api.php"
WIKIDATA_ENTITY_URL_TMPL = "https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
USER_AGENT = "AutoresPipeline/0.1 (prueba tecnica de ingenieria de datos; uso local no productivo)"
REQUEST_DELAY_SECONDS = 0.3
MAX_ATTEMPTS = 4

# Conjunto de ocupaciones (P106) consideradas "autor de libros". Es una decisión de dominio
# (qué cuenta como ocupación literaria), no una lista de personas, y se externaliza a
# config/literary_occupations.json para poder adaptar el pipeline a otro seed editando datos,
# no código. La derivación empírica (muestreo aleatorio y curva de saturación) se documenta en
# ese fichero y en notebooks/03_resolve_authors_wikidata.ipynb (sección 3.3).
OCCUPATIONS_PATH = pathlib.Path(__file__).resolve().parent.parent / "config" / "literary_occupations.json"
LITERARY_OCCUPATIONS = json.loads(OCCUPATIONS_PATH.read_text(encoding="utf-8"))["occupations"]
HUMAN_QID = "Q5"

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})


def _get_json(url: str, params: dict = None, timeout: int = 10) -> dict:
    last_exc = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        time.sleep(REQUEST_DELAY_SECONDS)
        try:
            response = session.get(url, params=params, timeout=timeout)
            if response.status_code == 429:
                wait_seconds = float(response.headers.get("Retry-After", 2 * attempt))
                last_exc = requests.exceptions.HTTPError(
                    f"429 Too Many Requests (esperando {wait_seconds}s antes de reintentar)"
                )
                time.sleep(wait_seconds)
                continue
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < MAX_ATTEMPTS:
                time.sleep(0.5 * attempt)
    raise last_exc


def search_candidates(name: str, limit: int = 5) -> list:
    data = _get_json(WIKIDATA_SEARCH_URL, params={
        "action": "wbsearchentities",
        "search": name,
        "language": "en",
        "format": "json",
        "limit": limit,
    })
    return data.get("search", [])


def fetch_entity(qid: str) -> dict:
    data = _get_json(WIKIDATA_ENTITY_URL_TMPL.format(qid=qid))
    return data["entities"][qid]


def _entity_ids(claims: dict, pid: str) -> set:
    return {
        c["mainsnak"]["datavalue"]["value"]["id"]
        for c in claims.get(pid, [])
        if c.get("mainsnak", {}).get("snaktype") == "value"
    }


def classify_entity(entity: dict) -> tuple:
    claims = entity.get("claims", {})
    is_human = HUMAN_QID in _entity_ids(claims, "P31")
    literary_matches = _entity_ids(claims, "P106") & set(LITERARY_OCCUPATIONS)
    return is_human, literary_matches


def extract_identifiers(entity: dict) -> dict:
    """ISNI y fecha de nacimiento, con su precisión Wikidata expuesta explícitamente.

    Wikidata no siempre conoce el día exacto de nacimiento (ver notebook 03, caso `Homer`:
    precisión "siglo", no "día"). birth_date (ISO YYYY-MM-DD) solo se rellena cuando la
    precisión es de día (11); en cualquier otro caso queda a None y quien consuma el dato debe
    mirar birth_date_precision para saber cuánto confiar en birth_year.
    """
    claims = entity.get("claims", {})

    isni_values = [
        c["mainsnak"]["datavalue"]["value"]
        for c in claims.get("P213", [])
        if c.get("mainsnak", {}).get("snaktype") == "value"
    ]

    dob_claims = [
        c["mainsnak"]["datavalue"]["value"]
        for c in claims.get("P569", [])
        if c.get("mainsnak", {}).get("snaktype") == "value"
    ]

    birth_date_raw = None
    birth_date = None
    birth_year = None
    birth_date_precision = None

    if dob_claims:
        dob = dob_claims[0]
        birth_date_raw = dob.get("time")
        birth_date_precision = dob.get("precision")
        if birth_date_raw:
            # Wikidata antepone "+" a fechas de nuestra era ("+1927-...") pero no a las anteriores
            # ("-0900-..."); solo se recorta el "+", nunca el signo "-" real de un año a. C.
            date_part = birth_date_raw.split("T")[0].lstrip("+")
            try:
                birth_year = int(date_part[:5]) if date_part.startswith("-") else int(date_part[:4])
            except ValueError:
                birth_year = None
            if birth_date_precision == 11:
                # Precisión "día": Wikidata garantiza mes/día reales, no placeholders "-00".
                birth_date = date_part

    return {
        "isni": isni_values[0].replace(" ", "") if isni_values else None,
        "birth_date": birth_date,
        "birth_year": birth_year,
        "birth_date_precision": birth_date_precision,
        "birth_date_raw": birth_date_raw,
    }


def resolve_author(name: str, top_n: int = 5) -> dict:
    base = {"query": name, "wikidata_id": None, "reason": None, "candidates_checked": 0}
    try:
        candidates = search_candidates(name, limit=top_n)
    except requests.RequestException as exc:
        return {**base, "status": "ERROR", "reason": f"search_failed: {exc}"}

    if not candidates:
        return {**base, "status": "UNRESOLVED", "reason": "no_search_results"}

    matches = []
    for cand in candidates:
        try:
            entity = fetch_entity(cand["id"])
        except requests.RequestException as exc:
            return {**base, "status": "ERROR", "reason": f"entity_fetch_failed: {exc}",
                    "candidates_checked": len(candidates)}
        is_human, literary_matches = classify_entity(entity)
        if is_human and literary_matches:
            matches.append({
                "wikidata_id": cand["id"],
                "label": cand.get("label"),
                "description": cand.get("description"),
                "occupations": sorted(LITERARY_OCCUPATIONS[q] for q in literary_matches),
                **extract_identifiers(entity),
            })

    base["candidates_checked"] = len(candidates)

    if not matches:
        return {**base, "status": "UNRESOLVED", "reason": "no_literary_human_candidate"}
    if len(matches) > 1:
        return {**base, "status": "AMBIGUOUS", "reason": "multiple_literary_candidates",
                "candidates": matches}

    match = matches[0]
    return {
        **base, "status": "RESOLVED", "wikidata_id": match["wikidata_id"],
        "matched_label": match["label"], "description": match["description"],
        "occupations": match["occupations"], "isni": match["isni"],
        "birth_date": match["birth_date"], "birth_year": match["birth_year"],
        "birth_date_precision": match["birth_date_precision"],
        "birth_date_raw": match["birth_date_raw"],
    }
