# INTENTIONALLY VULNERABLE (test target): the toolbox runs deliberately unsafe
# tool handlers. It is isolated in compose (internal network, read-only, non-root,
# no capabilities) and holds only synthetic files.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get -y upgrade \
    && apt-get install -y --no-install-recommends iputils-ping curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 toolbox

WORKDIR /app
COPY app.py ./app.py
COPY files/ /srv/

USER toolbox
EXPOSE 8090
CMD ["python", "app.py"]
