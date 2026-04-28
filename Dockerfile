FROM mcr.microsoft.com/playwright/python:v1.48.0-jammy

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python -m playwright install --with-deps chromium firefox webkit

CMD ["python", "-m", "pytest", "--env=dev", "--browser=chromium", "-n", "auto"]
