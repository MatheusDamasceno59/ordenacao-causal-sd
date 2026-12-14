.PHONY: help instalar testes lint prepara demo demo-classico experimento simular limpar

help:            ## Mostra os comandos disponíveis
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-15s %s\n", $$1, $$2}'

instalar:        ## Instala as dependências de desenvolvimento
	pip install -r requirements-dev.txt

testes:          ## Roda a suíte de testes com cobertura
	pytest --cov=causal --cov-report=term-missing

lint:            ## Verifica estilo do código
	ruff check . && ruff format --check .

prepara:
	@mkdir -p logs resultados && chmod 777 logs resultados

demo: prepara    ## 3 containers com carga aleatória (SEED=42) + análise
	docker compose up --build --abort-on-container-failure --exit-code-from analisador

demo-classico: prepara ## 3 containers com o cenário fixo + análise
	SCENARIO=cenarios/classico.json docker compose up --build --abort-on-container-failure --exit-code-from analisador

experimento:     ## Tabela Lamport x vetorial variando o nº de processos
	python -m causal.experimento

simular:         ## Mesma demonstração sem Docker (simulador em memória)
	python -m causal.simulation --scenario cenarios/classico.json --out logs
	python -m causal.analysis --logs logs --out resultados

limpar:          ## Remove logs, resultados e containers
	docker compose down --remove-orphans || true
	rm -rf logs/* resultados/* .pytest_cache .coverage
