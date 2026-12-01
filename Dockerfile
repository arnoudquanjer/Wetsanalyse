FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 WETSANALYSE_ROOT=/data
COPY scripts/ /app/scripts/
COPY contracts/ /app/contracts/
USER 65534:65534
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health').read()"
CMD ["python", "-B", "scripts/serve_data.py"]
