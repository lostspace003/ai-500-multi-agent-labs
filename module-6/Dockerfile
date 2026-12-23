FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common common
COPY data data
COPY section-1 section-1
COPY section-2 section-2
EXPOSE 8080
CMD ["python", "section-1/server.py"]
