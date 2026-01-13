<<<<<<< HEAD
# import_data.py - PG8000 versiyonu
import json
import pg8000  # psycopg2 yerine pg8000!
from datetime import datetime
import os
import sys

def import_product_views():
    """product-views.json dosyasını PostgreSQL'e aktar"""
    
    print("=" * 60)
    print("PRODUCT-VIEWS.JSON -> POSTGRESQL IMPORT (pg8000 ile)")
    print("=" * 60)
    
    # JSON dosya yolu
    json_file = "data/product-views.json"
    
    if not os.path.exists(json_file):
        print(f"❌ HATA: {json_file} dosyası bulunamadı!")
        print("Lütfen product-views.json dosyasını 'data/' klasörüne kopyalayın.")
        return
    
    # 1. PostgreSQL bağlantısını kur
    print("🔌 PostgreSQL'e bağlanıyor (pg8000 ile)...")
    try:
        conn = pg8000.connect(
            host="localhost",
            port=5432,
            database="data-db",
            user="postgres",
            password="postgres"
        )
        cursor = conn.cursor()
        print("✅ PostgreSQL bağlantısı başarılı")
    except Exception as e:
        print(f"❌ HATA: PostgreSQL'e bağlanamadı: {e}")
        print("Lütfen pgAdmin'de 'data-db' veritabanının oluşturulduğundan emin olun.")
        return
    
    # 2. JSON dosyasını aç
    print(f"\n📂 {json_file} dosyası okunuyor...")
    
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        print(f"📊 Toplam {len(lines)} satır (event) bulundu")
    except Exception as e:
        print(f"❌ HATA: Dosya okunamadı: {e}")
        cursor.close()
        conn.close()
        return
    
    # 3. Satır satır işle ve veritabanına ekle
    print("\n⏳ Veritabanına ekleniyor...")
    added_count = 0
    error_count = 0
    
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line:  # Boş satır
            continue
        
        try:
            # JSON'u parse et
            data = json.loads(line)
            
            # Gerekli alanları al
            user_id = data.get('userid')
            product_id = data.get('properties', {}).get('productid')
            
            if user_id and product_id:
                # browsing_history tablosuna ekle
                cursor.execute("""
                    INSERT INTO browsing_history (user_id, product_id, viewed_at)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (user_id, product_id, viewed_at) DO NOTHING
                """, (user_id, product_id, datetime.now()))
                
                added_count += 1
                
                # Her 100 kayıtta bir ilerleme göster
                if added_count % 100 == 0:
                    print(f"  ✅ {added_count} kayıt eklendi...")
            else:
                error_count += 1
                
        except json.JSONDecodeError:
            error_count += 1
        except Exception as e:
            error_count += 1
    
    # 4. Değişiklikleri kaydet
    conn.commit()
    
    print("\n" + "=" * 60)
    print("🎉 İMPORT TAMAMLANDI!")
    print("=" * 60)
    print(f"📊 İstatistikler:")
    print(f"   Toplam satır: {len(lines)}")
    print(f"   Başarıyla eklendi: {added_count}")
    print(f"   Hatalı satır: {error_count}")
    
    if added_count > 0:
        print(f"\n✅ {added_count} kayıt browsing_history tablosuna eklendi!")
    else:
        print("\n⚠️ Hiç kayıt eklenmedi!")
        print("   Tabloyu kontrol edin: SELECT * FROM browsing_history LIMIT 5;")
    
    # 5. Temizlik
    cursor.close()
    conn.close()
    print("\n🔌 PostgreSQL bağlantısı kapatıldı")
    
    # 6. Kontrol için SQL önerisi
    print("\n" + "=" * 60)
    print("📋 KONTROL İÇİN PGADMIN'DE ŞU SQL'LERİ ÇALIŞTIRIN:")
    print("=" * 60)
    print("""
    -- 1. Toplam kayıt sayısı:
    SELECT COUNT(*) as total_views FROM browsing_history;
    
    -- 2. Son 10 kaydı gör:
    SELECT * FROM browsing_history 
    ORDER BY viewed_at DESC 
    LIMIT 10;
    
    -- 3. En çok gezen 5 kullanıcı:
    SELECT user_id, COUNT(*) as view_count 
    FROM browsing_history 
    GROUP BY user_id 
    ORDER BY view_count DESC 
    LIMIT 5;
    """)

if __name__ == "__main__":
=======
# import_data.py - PG8000 versiyonu
import json
import pg8000  # psycopg2 yerine pg8000!
from datetime import datetime
import os
import sys

def import_product_views():
    """product-views.json dosyasını PostgreSQL'e aktar"""
    
    print("=" * 60)
    print("PRODUCT-VIEWS.JSON -> POSTGRESQL IMPORT (pg8000 ile)")
    print("=" * 60)
    
    # JSON dosya yolu
    json_file = "data/product-views.json"
    
    if not os.path.exists(json_file):
        print(f"HATA: {json_file} dosyası bulunamadı!")
        print("Lütfen product-views.json dosyasını 'data/' klasörüne kopyalayın.")
        return
    
    # 1. PostgreSQL bağlantısını kur
    print("🔌 PostgreSQL'e bağlanıyor (pg8000 ile)...")
    try:
        conn = pg8000.connect(
            host="localhost",
            port=5432,
            database="data-db",
            user="postgres",
            password="postgres"
        )
        cursor = conn.cursor()
        print("PostgreSQL bağlantısı başarılı")
    except Exception as e:
        print(f"HATA: PostgreSQL'e bağlanamadı: {e}")
        print("Lütfen pgAdmin'de 'data-db' veritabanının oluşturulduğundan emin olun.")
        return
    
    # 2. JSON dosyasını aç
    print(f"\n📂 {json_file} dosyası okunuyor...")
    
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        print(f"📊 Toplam {len(lines)} satır (event) bulundu")
    except Exception as e:
        print(f"HATA: Dosya okunamadı: {e}")
        cursor.close()
        conn.close()
        return
    
    # 3. Satır satır işle ve veritabanına ekle
    print("\nVeritabanına ekleniyor...")
    added_count = 0
    error_count = 0
    
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line:  # Boş satır
            continue
        
        try:
            # JSON'u parse et
            data = json.loads(line)
            
            # Gerekli alanları al
            user_id = data.get('userid')
            product_id = data.get('properties', {}).get('productid')
            
            if user_id and product_id:
                # browsing_history tablosuna ekle
                cursor.execute("""
                    INSERT INTO browsing_history (user_id, product_id, viewed_at)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (user_id, product_id, viewed_at) DO NOTHING
                """, (user_id, product_id, datetime.now()))
                
                added_count += 1
                
                # Her 100 kayıtta bir ilerleme göster
                if added_count % 100 == 0:
                    print(f"  ✅ {added_count} kayıt eklendi...")
            else:
                error_count += 1
                
        except json.JSONDecodeError:
            error_count += 1
        except Exception as e:
            error_count += 1
    
    # 4. Değişiklikleri kaydet
    conn.commit()
    
    print("\n" + "=" * 60)
    print("🎉 İMPORT TAMAMLANDI!")
    print("=" * 60)
    print(f"📊 İstatistikler:")
    print(f"   Toplam satır: {len(lines)}")
    print(f"   Başarıyla eklendi: {added_count}")
    print(f"   Hatalı satır: {error_count}")
    
    if added_count > 0:
        print(f"\n✅ {added_count} kayıt browsing_history tablosuna eklendi!")
    else:
        print("\nHiç kayıt eklenmedi!")
        print("   Tabloyu kontrol edin: SELECT * FROM browsing_history LIMIT 5;")
    
    # 5. Temizlik
    cursor.close()
    conn.close()
    print("\n🔌 PostgreSQL bağlantısı kapatıldı")
    
    # 6. Kontrol için SQL önerisi
    print("\n" + "=" * 60)
    print("KONTROL İÇİN PGADMIN'DE ŞU SQL'LERİ ÇALIŞTIRIN:")
    print("=" * 60)
    print("""
    -- 1. Toplam kayıt sayısı:
    SELECT COUNT(*) as total_views FROM browsing_history;
    
    -- 2. Son 10 kaydı gör:
    SELECT * FROM browsing_history 
    ORDER BY viewed_at DESC 
    LIMIT 10;
    
    -- 3. En çok gezen 5 kullanıcı:
    SELECT user_id, COUNT(*) as view_count 
    FROM browsing_history 
    GROUP BY user_id 
    ORDER BY view_count DESC 
    LIMIT 5;
    """)

if __name__ == "__main__":
>>>>>>> feature-kafka
    import_product_views()