FROM python:3.10-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 5000
ENV BINANCE_MODE=testnet
CMD ["python", "app.py"]
