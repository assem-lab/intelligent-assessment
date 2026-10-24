
FROM python:3.13-slim

WORKDIR /app

RUN useradd --create-home --uid 10001 student

USER student

CMD ["python", "--version"]
