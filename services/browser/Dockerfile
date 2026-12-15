# The Playwright image already ships Chromium and every system library it needs.
FROM mcr.microsoft.com/playwright/python:v1.66.0-noble

WORKDIR /service

COPY requirements.txt .
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt

COPY app ./app

USER pwuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
