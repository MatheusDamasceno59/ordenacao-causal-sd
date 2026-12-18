.PHONY: help instalar testes lint prepara demo demo-classico experimento simular limpar relatorio painel painel-build

help:            ## Mostra os comandos disponíveis
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-15s %s\n", $$1, $$2}'

instalar:        ## Instala as dependências de desenvolvimento
	python -m pip install -r requirements-dev.txt

testes:          ## Roda a suíte de testes com cobertura
	python -m pytest --cov=causal --cov-report=term-missing

lint:            ## Verifica estilo do código
	ruff check . && ruff format --check .

export HOST_UID := $(shell id -u)
export HOST_GID := $(shell id -g)

prepara:         ## Prepara os diretórios de saída sob a identidade do usuário
	@mkdir -p logs resultados
	@test -w logs && test -w resultados || { echo "Sem permissão de escrita em logs ou resultados"; exit 1; }

demo: prepara    ## Três processos HTTP e análise estrita (semente padrão 42)
	@sh scripts/demo.sh

demo-classico: prepara ## Mesmo ambiente com o roteiro clássico
	@SCENARIO=cenarios/classico.json sh scripts/demo.sh

relatorio:       ## Regenera o PDF com Pandoc e WeasyPrint
	cd docs && pandoc --from=gfm --no-highlight --template=relatorio.html --standalone --metadata lang=pt-BR --metadata pagetitle="Ordenação causal de eventos" \
		--css=relatorio.css --pdf-engine=weasyprint relatorio.md -o relatorio.pdf

experimento:     ## Tabela Lamport x vetorial variando o nº de processos
	python -m causal.experimento

simular: prepara ## Mesma demonstração sem Docker (simulador em memória)
	python -m causal.simulation --scenario cenarios/classico.json --out logs
	python -m causal.analysis --logs logs --out resultados --strict

painel:          ## Painel web em modo de desenvolvimento (http://localhost:5173)
	cd frontend && npm ci && npm run dev

painel-build:    ## Lint e build de produção do painel web em frontend/dist
	cd frontend && npm ci && npm run lint && npm run build

limpar:          ## Remove logs, resultados e containers
	docker compose down --remove-orphans || true
	rm -rf logs/* resultados/* .pytest_cache .coverage
