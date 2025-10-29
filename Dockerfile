# Usar uma imagem base oficial do Python
FROM python:3.11-slim

# Definir o diretório de trabalho
WORKDIR /app

# Permitir escolher qual arquivo de dependências usar
ARG REQUIREMENTS_FILE=requirements.txt
ENV REQUIREMENTS_FILE=${REQUIREMENTS_FILE}

# Copiar ambos os arquivos de dependências
COPY requirements.txt requirements.txt
COPY requirements-vectorizer.txt requirements-vectorizer.txt

# Instalar as dependências
RUN pip install --no-cache-dir -r ${REQUIREMENTS_FILE}

# Copiar todo o código da aplicação (que estará na subpasta 'app')
COPY ./app /app/app

# (O 'command' será fornecido pelo docker-compose)