FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
# The cache keeps finished downloads, so a retry on a slow connection is quick.
RUN --mount=type=cache,target=/root/.cache/pip \
  pip install --timeout 120 --retries 10 -r requirements.txt
COPY app ./app
USER nobody
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --retries=6 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
