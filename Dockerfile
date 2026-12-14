# Imagem única usada pelos processos P1..Pn e pelo analisador.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY causal/ causal/
COPY cenarios/ cenarios/

# Executa sem privilégios de root.
RUN useradd --create-home --uid 1000 app && mkdir -p /logs /resultados && chown app /logs /resultados
USER app

EXPOSE 8000
HEALTHCHECK --interval=2s --timeout=2s --retries=15 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/saude')" || exit 1

CMD ["python", "-m", "causal.server"]
