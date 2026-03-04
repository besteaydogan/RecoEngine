import React from 'react';

const AboutPage = ({ onBack }) => (
  <div className="min-h-screen p-10 md:p-20 bg-background-light text-slate-800">
    <button onClick={onBack} className="flex items-center gap-2 text-primary font-bold mb-8 hover:opacity-80 transition-opacity">
      <span className="material-symbols-outlined">arrow_back</span> Geri Dön
    </button>
    
    <header className="mb-12">
      <h1 className="text-4xl font-black mb-4">Gerçek Zamanlı Öneri Motoru Projesi</h1>
      <p className="text-lg text-slate-600">
        Bu proje, e-ticaret platformundaki kullanıcılar için batch ve gerçek zamanlı (real-time) veri ardışık düzenleri (data pipelines) ve yüksek performanslı REST API'ler kullanılarak geliştirilmiş bir öneri motorudur.
      </p>
    </header>

    <div className="space-y-12">
      {/* 1. Mimari Bileşenler */}
      <section>
        <h2 className="text-2xl font-bold border-b-2 border-slate-200 pb-2 mb-6">Mimari Bileşenler ve Veri Akışı</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-100">
            <h3 className="font-bold text-lg text-primary mb-2">1. View Producer App</h3>
            <p className="text-sm">
              Sağlanan <code>product-views.json</code> dosyasını okuyarak Kafka'ya saniyede bir event (olay) gönderen uygulamadır. Gönderilen her ürün görüntüleme event'ine güncel zaman damgası (timestamp) eklenmektedir.
            </p>
          </div>
          <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-100">
            <h3 className="font-bold text-lg text-primary mb-2">2. Stream Reader App</h3>
            <p className="text-sm">
              Kafka'ya akan gerçek zamanlı ürün görüntüleme verilerini (stream) okuyan ve API / Veritabanı sistemleri ile entegrasyonu sağlayan uygulamadır.
            </p>
          </div>
          <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-100">
            <h3 className="font-bold text-lg text-primary mb-2">3. ETL Process (Batch)</h3>
            <p className="text-sm">
              Veritabanındaki sipariş (order) verilerini işleyerek kategori bazlı ve genel "En Çok Satanlar" listelerini periyodik olarak hazırlayan süreçtir. Bu süreç son 1 aya ait sipariş verilerini baz alır.
            </p>
          </div>
          <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-100">
            <h3 className="font-bold text-lg text-primary mb-2">4. Recommendation REST API</h3>
            <p className="text-sm">
              Öneri algoritmalarının sonuçlarını dışarıya sunan, birim testleri (unit testing) yazılmış yüksek performanslı uç noktaları barındıran servistir.
            </p>
          </div>
        </div>
      </section>

      {/* 2. API Uç Noktaları ve Stratejiler */}
      <section>
        <h2 className="text-2xl font-bold border-b-2 border-slate-200 pb-2 mb-6">API Servisleri ve Öneri Stratejileri</h2>
        
        <div className="space-y-6">
          {/* Browsing History */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-100">
            <h3 className="font-bold text-xl mb-3">Gözatma Geçmişi (Browsing History)</h3>
            <ul className="list-disc pl-5 space-y-2 text-sm">
              <li><strong>GET Endpoint:</strong> Belirli bir kullanıcı ID'si (user-id) alır. Kullanıcının görüntülediği son 10 ürünü görüntüleme tarihine göre sıralı olarak döndürür.</li>
              <li><strong>DELETE Endpoint:</strong> Kullanıcıların geçmişlerinden istedikleri belirli bir ürünü (product-id) silmelerine olanak tanır.</li>
            </ul>
          </div>

          {/* Best Sellers */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-100">
            <h3 className="font-bold text-xl mb-3">En Çok Satanlar (Best Seller Products)</h3>
            <p className="text-sm mb-4">
              Herhangi bir öneri listesinin dönebilmesi için listede minimum 5 ürün bulunması şarttır; aksi halde API boş bir liste döndürür. İki farklı strateji uygulanır:
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-slate-50 p-4 rounded border border-slate-200">
                <h4 className="font-bold text-primary mb-2">Strateji 1: Kişiselleştirilmiş</h4>
                <p className="text-sm">
                  Kullanıcının gözatma geçmişinden en fazla 3 kategori çıkarılır. Son 1 ayda en çok sayıda farklı kullanıcı tarafından satın alınan bu kategorilerdeki en iyi 10 ürün önerilir.
                </p>
              </div>
              <div className="bg-slate-50 p-4 rounded border border-slate-200">
                <h4 className="font-bold text-primary mb-2">Strateji 2: Genel (Kişiselleştirilmemiş)</h4>
                <p className="text-sm">
                  Kullanıcının henüz bir gözatma geçmişi yoksa, herhangi bir kategori filtresi olmaksızın platform genelinde son 1 ayda en çok farklı kullanıcı tarafından satın alınan ilk 10 ürün listelenir. 
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Veritabanı ve Altyapı */}
      <section>
        <h2 className="text-2xl font-bold border-b-2 border-slate-200 pb-2 mb-6">Veri Kaynakları ve Altyapı</h2>
        <p className="text-sm mb-4">
          Proje ortamı, sağlanan <code>docker-compose.yml</code> dosyası aracılığıyla yönetilmekte olup Kafka, Zookeeper ve PostgreSQL konteynerlerini içerir[cite: 40, 42].
        </p>
        <ul className="list-disc pl-5 space-y-2 text-sm bg-white p-6 rounded-lg shadow-sm border border-slate-100">
          <li><strong>PostgreSQL (data-db):</strong> Sistemdeki ilişkisel verileri tutar. Temel tablolar şunlardır:
            <ul className="list-circle pl-5 mt-2 space-y-1">
              <li><code>products</code> (product_id, category_id)</li>
              <li><code>orders</code> (order_id, user_id)</li>
              <li><code>order_items</code> (id, order_id, product_id, quantity)</li>
            </ul>
          </li>
          <li><strong>Apache Kafka:</strong> 9092 portunda çalışır. Uygulamalar arası asenkron iletişimi ve gerçek zamanlı ürün görüntüleme akışını (clickstream) sağlar.</li>
        </ul>
      </section>
    </div>
  </div>
);


export default AboutPage;