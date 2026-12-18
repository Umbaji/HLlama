FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt

COPY . .

# Not root (pentest H-04). uid 10001 is the one the Helm chart already runs
# the pod as. The code stays owned by root and read-only to the process. Two
# folders are written at runtime and belong to it: static/ (the ingestion
# report the deployment reads back) and content/knowledge/ (the corpus an
# admin applies from the dashboard).
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app \
 && chown -R app:app /app/static /app/content/knowledge
USER 10001:10001

EXPOSE 8000

# The documentary base is ingested by the application itself when it starts,
# in the background: the passages of the documents live in the database, and
# nothing else puts them there. A failure of the ingestion does not stop the
# app - an outage is worse than an empty base - but it is reported, and the
# deployment fails on it.
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000 --no-server-header"]
