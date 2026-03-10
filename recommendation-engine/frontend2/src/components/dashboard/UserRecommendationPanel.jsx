import React, { useState } from 'react';
import ProductCard from '../shared/ProductCard';
// Mock dataları tamamen sildik!

const UserRecommendationPanel = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [userId, setUserId] = useState('user-123');
  
  // İki ayrı state tutuyoruz: Biri geçmiş, biri tavsiyeler için (Başlangıçta boşlar)
  const [history, setHistory] = useState([]); 
  const [recommendations, setRecommendations] = useState([]);

  const handleShow = async () => {
    if (!userId.trim()) return; // ID boşsa istek atma
    
    setIsLoading(true);
    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';

    try {
      // PROMISE.ALL: İki isteği aynı anda atıp bekliyoruz
      const [historyRes, recoRes] = await Promise.all([
        fetch(`${baseUrl}/api/history/${userId}`),
        fetch(`${baseUrl}/api/recommendations/${userId}`)
      ]);

      // GEÇMİŞ VERİSİ
      if (historyRes.ok) {
        const historyData = await historyRes.json();
        console.log("Geçmiş:", historyData); // F12'den yapıyı inceleyebilirsin
        
        setHistory(historyData.records || []); 
      } else {
        setHistory([]);
      }

      // TAVSİYE VERİSİ
      if (recoRes.ok) {
        const recoData = await recoRes.json();
        console.log("Tavsiyeler:", recoData);
        // Backend'in dönüş yapısına göre .recommendations veya direkt kendisini al
        setRecommendations(recoData.recommendations || recoData || []);
      } else {
        setRecommendations([]);
      }

    } catch (error) {
      console.error("Kullanıcı verileri çekilirken hata:", error);
      setHistory([]);
      setRecommendations([]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDelete = (id) => {
    // product_id veya id'ye göre silme işlemi
    setHistory(prev => prev.filter(item => (item.product_id || item.id) !== id));
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-100 p-8">
      
      {/* Arama ve ID Girişi */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 mb-10">
        <div>
          <h3 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <span className="material-symbols-outlined text-[#7bb89f]">person</span> 
            Kullanıcı Analiz Paneli
          </h3>
          <p className="text-xs text-slate-500 mt-1">Gezinti geçmişi ve tavsiyeler.</p>
        </div>

        <div className="flex items-center gap-2 bg-slate-50 p-1.5 rounded-xl border border-slate-200 min-w-[320px]">
          <input 
            type="text" 
            placeholder="User ID (Örn: user-1)" 
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            // Enter tuşuyla da aramayı tetikleyelim
            onKeyDown={(e) => e.key === 'Enter' && handleShow()}
            className="flex-1 bg-transparent border-none focus:ring-0 text-slate-900 font-bold px-3 outline-none"
          />
          <button 
            onClick={handleShow}
            disabled={isLoading}
            className="bg-[#7bb89f] px-6 py-2 rounded-lg font-bold text-white hover:bg-[#68a089] transition-all active:scale-95 disabled:opacity-50"
          >
            {isLoading ? 'Yükleniyor...' : 'Göster'}
          </button>
        </div>
      </div>

      <div className="space-y-12">
        {/* Gezinti Geçmişi */}
        <section>
          <h4 className="font-bold text-slate-800 uppercase tracking-widest text-[10px] mb-6 border-b pb-2 flex justify-between">
            Gezinti Geçmişi 
            <span className="text-slate-400">ID: {userId}</span>
          </h4>
          
          {history.length > 0 ? (
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
              {history.map((item, index) => (
                <ProductCard 
                  key={`history-${item.product_id}-${index}`}
                  product={item} 
                  isHistory={true} 
                  onDelete={() => handleDelete(item.product_id || item.id)} 
                />
              ))}
            </div>
          ) : (
            <div className="text-center py-12 bg-slate-50 rounded-xl border border-dashed border-slate-200 text-slate-400 text-sm">
              Bu kullanıcıya ait geçmiş verisi bulunamadı.
            </div>
          )}
        </section>

        {/* Tavsiyeler */}
        <section>
          <h4 className="font-bold text-slate-800 uppercase tracking-widest text-[10px] mb-6 border-b pb-2">Size Özel Tavsiyeler</h4>
          {recommendations.length > 0 ? (
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
              {recommendations.map((item, index) => (
                <ProductCard 
                  key={`reco-${item.product_id}-${index}`}
                  product={item} 
                  isHistory={false} 
                />
              ))}
            </div>
          ) : (
            <div className="text-center py-12 bg-slate-50 rounded-xl border border-dashed border-slate-200 text-slate-400 text-sm">
              Tavsiye edilecek ürün bulunamadı.
            </div>
          )}
        </section>
      </div>
    </div>
  );
};

export default UserRecommendationPanel;