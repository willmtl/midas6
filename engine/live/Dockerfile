FROM python:3.13-slim
WORKDIR /data
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY wheel_live.py overlays_live.py rsi2_live.py /app/
ENTRYPOINT ["python", "/app/wheel_live.py"]
