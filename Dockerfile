ARG PYTHON_IMAGE=python:3.10-slim
FROM ${PYTHON_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app \
    PORT=5000

WORKDIR /app

RUN useradd -m -u 1000 remi && chown -R remi:remi /app
USER remi

COPY --chown=remi:remi requirements.txt .
RUN pip install --user -r requirements.txt

COPY --chown=remi:remi . .

ENV PATH="/home/remi/.local/bin:$PATH"
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/')" || exit 1

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "5000"]
