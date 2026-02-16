
import json # kafka'dan gelen stringleri python sözlüğüne çevirmek için
import psycopg2 # python ile postgresql arasında köprü kurmak için
from kafka import KafkaConsumer # kafka'daki mesajları okuyabilmek için

# veritabanı bağlantısı yapılır
try:
    conn = psycopg2.connect (
        host = "localhost", # veritabanı lokalde-docker içinde çalışıyor
        database = "data-db", # veritabanı ismi
        user = "postgres",
        password = "postgres",
        port = "5432" 
    )
    # cursor, veritabanı içinde komutları yürütecek olan "elimizdir"
    cursor = conn.cursor()
    print("PostgreSQL bağlantısı başarılı.")
except Exception as e:
    # eğer şifre yanlış veya docker kapalıysa burası çalışır
    print(f"Veritabanı bağlantı hatası:  {e}")
    exit()

# kafka'ya abone olma
# 'product-views' isimli posta kutusu dinlenmeye başlanır
consumer = KafkaConsumer(
    'product-views', # dinlenecek channel'ın topic adı
    bootstrap_servers = ['localhost:9092'], # kafka'nın bulunduğu adres
    auto_offset_reset = 'earliest', # ben yokken gönderilen eski mesajları da baştan oku
    # kafka'dan gelen karmaşık baytları okunabilir py sözlüğüne çevirir
    value_deserializer = lambda m: json.loads(m.decode('utf-8'))
)

# ana döngü-veriyi yakalama ve yazma
try:
    # kafka'ya her yeni mesaj düştüğünde bu döngü bir kez döner
    for message in consumer:
        #print(f"DEBUG: Kafka'dan mesaj yakalandı!", flush = True) #BURASI EKLENDİ!!!
        event = message.value # gelen mesajın içeriğini (userid, prodcutid vb.) alıyoruz

        # veri ayıklama
        user_id = event.get('userid')
        # properties içindeki productid'yi al, yoksa boş bırak:
        product_id = event.get('properties', {}).get('productid')
        # producer'ın o an eklediği zaman bilgisini al:
        view_date = event.get('timestamp')

        # sql sorgusu hazırlama:
        # %s işaretleri güvenlik içindir (sql injection saldırılarını önler)
        insert_query = """
            INSERT INTO user_views(user_id, product_id, view_date)
            VALUES(%s, %s, %s)
            """
        
        # komutu çalıştırma:
        # verileri sırasıyla %s yerlerine koyup veritabanına gönderir
        cursor.execute(insert_query, (user_id, product_id, view_date))

        # onaylama
        # bu satır önemli!!!! yaptığım işi kalıcı olarak kaydet komutudur
        conn.commit()

        print(f"Kaydedildi: Kullanıcı {user_id} -> Ürün {product_id}")

except Exception as e:
    print(f"KRİTİK HATA: {e}") # Hatayı ekrana zorla yazdır
    import traceback
    traceback.print_exc() # Hatanın tam yerini göster

finally:
    # açık kalan kapıları kapatırız(?)
    cursor.close()
    conn.close()