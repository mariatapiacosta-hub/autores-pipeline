# Makefile de reproducibilidad — orquesta el pipeline SIN cambiar su lógica.
#
# Uso típico:
#   make setup     # crea .venv e instala requirements.txt (una sola vez)
#   make run       # ejecuta los 4 notebooks en orden, in-place
#   make verify    # comprueba que la BD resultante existe y resume su estado
#   make export    # (informativo) recuerda dónde queda el export plano
#   make clean     # borra artefactos regenerables (NO borra la BD ni el seed)

PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin
NBCONVERT := $(BIN)/jupyter nbconvert --to notebook --execute --inplace

NOTEBOOKS := \
	notebooks/01_explore_seed_data.ipynb \
	notebooks/02_normalize_seed.ipynb \
	notebooks/03_resolve_authors_wikidata.ipynb \
	notebooks/04_run_pipeline_at_scale.ipynb

DB := data/enriched_authors.db
EXPORT := data/authors_enriched_export.csv

.DEFAULT_GOAL := help

.PHONY: help
help: ## Muestra esta ayuda
	@echo "Targets disponibles:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

.PHONY: setup
setup: ## Crea el entorno virtual e instala dependencias fijadas
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install --upgrade pip
	$(BIN)/pip install -r requirements.txt
	@echo "Entorno listo. Ahora: make run"

.PHONY: run
run: ## Ejecuta los 4 notebooks en orden (in-place). El paso 4 hace llamadas reales a Wikidata.
	@for nb in $(NOTEBOOKS); do \
		echo ">>> Ejecutando $$nb"; \
		$(NBCONVERT) $$nb || exit 1; \
	done
	@$(MAKE) --no-print-directory verify

.PHONY: run-fresh
run-fresh: ## Regenera desde cero (borra la BD antes de ejecutar). Asume posible deriva de Wikidata.
	@echo "Aviso: se va a borrar $(DB) y regenerar desde la API en vivo."
	rm -f $(DB) $(EXPORT)
	@$(MAKE) --no-print-directory run

.PHONY: verify
verify: ## Comprueba que la BD existe y resume el reparto de estados de resolución
	@test -f $(DB) || { echo "No existe $(DB). Ejecuta 'make run' primero."; exit 1; }
	@echo "Base de datos: $(DB)"
	@$(PYTHON) -c "import sqlite3; c=sqlite3.connect('$(DB)'); \
rows=c.execute('SELECT status, COUNT(*) FROM resolution_audit GROUP BY status ORDER BY 2 DESC').fetchall(); \
a=c.execute('SELECT COUNT(*) FROM authors').fetchone()[0]; \
print('resolution_audit:'); [print('  %-11s %d' % (s,n)) for s,n in rows]; \
print('autores distintos en authors:', a)"

.PHONY: export
export: ## Recuerda dónde queda el export plano (lo genera el propio paso 4)
	@test -f $(EXPORT) && echo "Export disponible: $(EXPORT)" || \
		echo "Aún no hay export. Ejecuta 'make run'."

.PHONY: clean
clean: ## Borra artefactos regenerables (checkpoints, cachés). NO borra BD, seed ni export.
	rm -rf .ipynb_checkpoints notebooks/.ipynb_checkpoints
	find . -type d -name __pycache__ -not -path './.venv/*' -exec rm -rf {} + 2>/dev/null || true
	@echo "Limpieza de artefactos regenerables completada."
