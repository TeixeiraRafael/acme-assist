FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --create-home --uid 10001 stubs
WORKDIR /app
COPY server.py ./server.py
COPY sites/ /sites/
USER stubs
EXPOSE 80
CMD ["python", "server.py"]
