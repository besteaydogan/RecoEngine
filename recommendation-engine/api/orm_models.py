# orm_models.py
# Veritabanı tablolarını Python sınıfları olarak temsil eder.
# Pydantic ile ilgisi yok — sadece SQLAlchemy ORM tanımları.

import uuid
# SQLAlchemy 2.0 ile gelen native Uuid tipi ve ForeignKey eklendi
from sqlalchemy import Column, String, Numeric, Text, Integer, DateTime, BigInteger, func, ForeignKey, Uuid
from sqlalchemy.orm import DeclarativeBase, relationship

# tüm ORM modelleri bu Base sınıfından türetilir, böylece SQLAlchemy'nin tablo tanımlama mekanizması çalışır
class Base(DeclarativeBase):
    pass

# tablo: products
class Product(Base):
    __tablename__ = "products"

    # sütun tanımlamaları - primary_key=True → bu sütun birincil anahtar olarak tanımlanır(benzersiz kimlik), autoincrement=True → integer id'ler otomatik artar
    product_id  = Column(String, primary_key=True)  # UUID kullanarak benzersiz ürün kimliği oluşturur, default olarak uuid.uuid4 fonksiyonunu kullanır
    category_id = Column(String, nullable=True)  # ürünler kategorilere ayrılabilir, bu sütun opsiyonel ve indekslidir (kategoriye göre sorgular hızlı olur)

    def __repr__(self):
        # bu nesne print ile ekrana basıldığında veya hata mesajlarında göründüğünde okunabilir bir formatta gösterilmesini sağlar
        return f"<Product id={self.product_id} category_id={self.category_id}>"


# tablo: user_views 
# Kafka consumer'ın doldurduğu tablo; kullanıcı-ürün görüntüleme geçmişi
class UserView(Base):
    __tablename__ = "user_views"

    # autoincrement=True: veritabanı her yeni kayıtta bu ID'yi otomatik 1 artırır
    id         = Column(Integer, primary_key=True, autoincrement=True)
    # index=True: bu sütun üzerinde indeks oluşturur, böylece bu sütuna göre yapılan sorgular daha hızlı olur (örneğin, belirli bir user_id'nin tüm görüntüleme geçmişini çekmek gibi)
    # veritabanında bir indeks oluşturur, böylece bu sütuna göre yapılan sorgular daha hızlı olur (örneğin, belirli bir user_id'nin tüm görüntüleme geçmişini çekmek gibi)
    user_id    = Column(String(100), nullable=False, index=True)
    product_id = Column(String, ForeignKey("products.product_id"), nullable=False)
    
    # server_default=func.now() → bu sütun için varsayılan değeri veritabanı tarafında "şu anki zaman" olarak ayarlar, böylece Kafka consumer bu alanı boş bıraktığında veritabanı otomatik olarak doldurur
    # kaydın eklendiği anki sunucu zamanını otomatik olarak atar, böylece Kafka consumer bu alanı boş bıraktığında veritabanı otomatik olarak doldurur
    view_date  = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # SQLAlchemy'ye bu sütunun products tablosundaki product_id ile ilişkili olduğunu söyler, böylece ORM sorgularında bu ilişkiyi kullanabiliriz (örneğin, bir UserView kaydından ilişkili Product bilgilerine kolayca erişebiliriz)
    product = relationship("Product")  

    def __repr__(self):
        return f"<UserView user={self.user_id} product={self.product_id}>"


# tablo: best_sellers_by_category 
# ETL pipeline'ın periyodik olarak güncellediği materyalize tablo
class BestSellerByCategory(Base):
    __tablename__ = "best_sellers_by_category"

    # composite primary key: category_id + product_id — böylece her kategori için bir ürün birincil anahtar olarak tanımlanır, aynı ürün farklı kategorilerde olabilir
    # bir ürün bir kategoride sadece 1 kez yer alabilir. İki sütun birleşip tekillik sağlar.    
    category_id    = Column(String(100), primary_key=True)
    product_id     = Column(String, primary_key=True)

    distinct_users = Column(BigInteger, nullable=False, default=0)

    def __repr__(self):
        return f"<BestSellerByCategory cat={self.category_id} product={self.product_id}>"


# tablo: best_sellers_general 
# Kategori bağımsız en çok satanlar — fallback önerileri için kullanılır
class BestSellerGeneral(Base):
    __tablename__ = "best_sellers_general"

    product_id     = Column(Uuid, primary_key=True)
    distinct_users = Column(BigInteger, nullable=False, default=0)

    def __repr__(self):
        return f"<BestSellerGeneral product={self.product_id}>"