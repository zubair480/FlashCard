FROM runpod/base:1.0.7-cuda1281-ubuntu2204
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "-u", "flash_handler.py"]
