# 1. Taban olarak hafif bir Python sürümü seçiyoruz
FROM python:3.11-slim

# 2. Konteyner içinde çalışma klasörümüzü belirliyoruz
WORKDIR /app

# 3. Önce gereksinimleri kopyalayıp kuruyoruz (Önbelleği verimli kullanmak için)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Tüm proje dosyalarımızı (API, kafka_stream, etl vb.) içeri kopyalıyoruz
COPY . .

# 5. Modüllerin birbirini bulabilmesi için Python yolunu ana dizin yapıyoruz
ENV PYTHONPATH=/app