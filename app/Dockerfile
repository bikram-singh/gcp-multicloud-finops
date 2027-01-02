FROM python:3.15-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv
COPY api/requirements.txt api/requirements.txt
RUN pip install -r api/requirements.txt
COPY api api
COPY web web
RUN useradd -r -u 10001 app && chown -R app /srv
USER app
CMD exec gunicorn --bind :$PORT --workers 1 --threads 4 --timeout 60 api.main:app
