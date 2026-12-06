# Semantron Site: the parish website, built from the Publisher's public output (decision 0045).
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/work/app SITE_WORK=/work
RUN apt-get update && apt-get install -y --no-install-recommends rsync openssh-client ca-certificates tini \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY app/ /work/app/
RUN mkdir -p /work/data /work/out /work/content /work/secrets && useradd -r -u 1000 -d /work site \
    && chown -R site /work/data /work/out
USER site
WORKDIR /work
ENTRYPOINT ["/usr/bin/tini", "--", "python", "-m", "sitebuild"]
CMD ["loop", "5"]
