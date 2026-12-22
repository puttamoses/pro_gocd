FROM python:3.12-slim
WORKDIR /app
COPY app.py index.html ./
USER nobody
EXPOSE 8000
CMD ["python3", "app.py"]
