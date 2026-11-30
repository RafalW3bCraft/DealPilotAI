FROM python:3.13.5-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHON_DOTENV_DISABLED=1
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
COPY scripts/project_requirements.py ./scripts/project_requirements.py
ARG INSTALL_QDAY_VERIFIER=false
RUN if [ "$INSTALL_QDAY_VERIFIER" = "true" ]; then \
         python scripts/project_requirements.py --profile runtime --profile qday > /tmp/runtime-requirements.txt; \
       elif [ "$INSTALL_QDAY_VERIFIER" = "false" ]; then \
         python scripts/project_requirements.py --profile runtime > /tmp/runtime-requirements.txt; \
       else exit 1; fi \
    && pip install --only-binary=:all: --no-cache-dir -r /tmp/runtime-requirements.txt -c requirements.txt \
    && pip check \
    && rm /tmp/runtime-requirements.txt
COPY . .
RUN useradd --uid 10001 --create-home app && mkdir -p /app/data && chown app:app /app/data
USER app
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "45", "deployment.staging_wsgi:app"]
