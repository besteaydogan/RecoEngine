import json
import time
from datetime import datetime
from kafka import KafkaProducer

# producer-kafka göndericisini hazırla
producer = KafkaProducer(
    bootstrap_servers = ['localhost:9092'], # docker'daki Kafka portu
    # gönderilecek veri json formatına ve bayt dizisine çevirilir
    # json.dumps(v) dict'i json metnine (string) çevirir
    # encode, json metnini Kafka'nın anlayabileceği bayt formatına çevirir(json->bayt)
    # bu kodun yazılma amacı, Kafka'ya mesajı her gönderdiğimizde dönüşümün manuel olmasını engellemek
    value_serializer = lambda v: json.dumps(v).encode('utf-8')
)

topic_name = 'product-views' # veriler rastgele bir yere atılmaz, her veri türü için bir topic belirlenir

# json dosyasını satır satır oku ve veri gönder
try:
    # dosyayı 'r' yani read modunda açıyoruz
    with open('product-views.json', 'r') as file:
        for line in file:
            # json verisini python dict'ine çeviriyoruz
            event_data = json.loads(line)

            # güncel timestamp eklenir
            # isoformat -> 2026-01-12T12:00:00 gibi standart bir format
            event_data['timestamp'] = datetime.now().isoformat()

            # kafka'ya gönder
            producer.send(topic_name, value = event_data)

            # BURAYI EKLEDİK
            #print(f"DEBUG: Mesaj Kafka'ya gönderildi: {event_data['userid']}", flush = True)

            # ne gönderdiğimizi terminalde görelim
            user = event_data.get('userid')
            product = event_data.get('properties', {}).get('productid')
            print(f"Gönderildi -> Kullanıcı: {user}, Ürün: {product}")

            # saniyede 1 event
            # bu satır olmazsa kod tüm dosyayı milisaniyeler icçinde bitirir
            # döküman özellikle saniyede bir akış istediği için bu çok kritiktir
            time.sleep(1)

# producer.py ve json dosyası aynı klasörde değilse error
except FileNotFoundError:
    print("Hata: product-views.json dosyası bulunamadı.")
except Exception as e:
    print(f"Bir hata oluştu: {e}")
finally:
    # kalan mesajların gönderildiğinden emin olur
    # program hata alsa da almasa da en son mutlaka buraso çalışı
    # kafka'ya 'elimdeki bütün işleri bitir ve bağlntıyı güveli kapat' demiş oluyoruz
    producer.flush()
    producer.close()
