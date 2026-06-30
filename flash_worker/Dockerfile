FROM runpod/base:0.7.0-cuda12.4.1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "-u", "flash_handler.py"]
