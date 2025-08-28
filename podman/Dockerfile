FROM python:3.11-slim AS builder

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_DEFAULT_TIMEOUT=120
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV POETRY_HTTP_TIMEOUT=300

# Instala dependências de build
RUN apt-get update \
	&& apt-get install -y --no-install-recommends \
	   build-essential \
	   ffmpeg \
	   libsndfile1 \
	&& rm -rf /var/lib/apt/lists/*

# Atualiza pip e copia metadados para aproveitar cache
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# Copia metadados para aproveitar cache
COPY pyproject.toml poetry.lock* /app/

# Instala o Poetry e dependências
RUN pip install --no-cache-dir poetry \
	&& poetry config virtualenvs.create false \
	&& poetry install --no-root --no-interaction --no-ansi --without dev

# Copia o código fonte
COPY src/ /app/src/

FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Instala bibliotecas de runtime necessárias
RUN apt-get update \
	&& apt-get install -y --no-install-recommends \
	   ffmpeg \
	   libsndfile1 \
	&& rm -rf /var/lib/apt/lists/*

# Copia pacotes Python instalados no stage builder
COPY --from=builder /usr/local /usr/local

# Copia o código fonte
COPY src/ /app/src/

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]