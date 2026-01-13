import psycopg2
from psycopg2 import extras

# veritabanı yapılandırması
# docker üzerinde çalışan postgresql (data-db) bağlantı bilgileri
DB_CONFIG = {
    "host": "localhost",
    "database": "data-db",
    "user": "postgres",
    "password": "postgres",
    "port": "5432"
}

# bu fonksiyon batch processing(toplu işleme) görevini yürütür
# sipariş verilerini analiz eder ve API'nin hızlı çalışması için table kısmına yazar
def run_etl():
    conn = None
    try:
        # bağlantı aşaması
        print("Bağlantı kuruluyor: PostgreSQL...")
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        print("Bağlantı başarılı. ETL işlemleri başlıyor...\n")

        # genel en çok satanlar - non-personalized
        # son 1 ayda en çok farklı kullanıcı(distinct users) tarafından satın alınan ilk 10 ürün
        print("[İşlem 1/2] genel en çok satanlar hesaplanıyor...")

        # yeni/tanınmayan/geçmişi olmayan kullancılar için
        general_query = """
        INSERT INTO best_sellers_general (product_id, distinct_users)
        SELECT 
            oi.product_id, 
            COUNT(DISTINCT o.user_id) as buyer_count
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.order_id
        GROUP BY oi.product_id
        ORDER BY buyer_count DESC 
        LIMIT 10 
        ON CONFLICT (product_id) DO UPDATE 
        SET distinct_users = EXCLUDED.distinct_users, 
            calculated_at = CURRENT_TIMESTAMP; -- Tablondaki calculated_at kolonunu günceller
        """
        cur.execute(general_query) # cursor -> sql sorgusunu veritabanına gönderir
        print("-> 'best_sellers_general' tablosu güncellendi.")

        # kategori bazlı en çok satanlar - personalized
        # her kategori için kendi içinde en çok satan ilk 10 ürün
        # bu veri, API tarafında kullanıcının baktığı kategorilerle eşleştirilecek
        print("[İşlem 2/2] Kategori bazlı en çok satanlar hesaplanıyor...")

        # bilinen/gezinen/kişiselleştirilmiş öneriler için
        category_query = """
        INSERT INTO best_sellers_by_category (category_id, product_id, distinct_users)
        SELECT category_id, product_id, buyer_count
        FROM (
            SELECT 
                p.category_id, 
                p.product_id, 
                COUNT(DISTINCT o.user_id) as buyer_count,
                ROW_NUMBER() OVER (PARTITION BY p.category_id ORDER BY COUNT(DISTINCT o.user_id) DESC) as rank
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            JOIN products p ON oi.product_id = p.product_id
            GROUP BY p.category_id, p.product_id
        ) ranked_products
        WHERE rank <= 10
        ON CONFLICT (category_id, product_id) DO UPDATE 
        SET distinct_users = EXCLUDED.distinct_users, 
            calculated_at = CURRENT_TIMESTAMP; -- Tablondaki calculated_at kolonunu günceller
        """
        cur.execute(category_query)
        print("-> 'best_sellers_by_category' tablosu güncellendi.")

        # kaydetme ve kapatma
        conn.commit() # tüm işlemleri veritabanına işle
        print("\n" + "="*50)
        print("ETL SÜRECİ BAŞARIYLA TAMAMLANDI")
        print("="*50)

    except psycopg2.Error as e:
        print(f"\n[Beklenmedik hata]: {e}")
    finally:
        # Kaynakları serbest bırak
        if conn:
            cur.close()
            conn.close()
            print("Veritabanı bağlantısı güvenli bir şekilde kapatıldı")
if __name__ == "__main__":
    run_etl()
