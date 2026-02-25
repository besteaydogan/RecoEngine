import React, { useState } from 'react';
import ProductCard from '../shared/ProductCard';
import { mockHistory, mockRecommendations } from '../../data/mockData';

const UserRecommendationPanel = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [userId, setUserId] = useState('user-123'); // Inputtaki metin
  const [history, setHistory] = useState(mockHistory); // Ekranda görünen liste

  const handleShow = () => {
    setIsLoading(true);
    // Gerçekçi bir gecikme ekleyelim
    setTimeout(() => {
      // Eğer user-123 yazılıysa listeyi göster, değilse boş göster (Simülasyon)
      if (userId === 'user-123') {
        setHistory(mockHistory);
      } else {
        setHistory([]);
      }
      setIsLoading(false);
    }, 600);
  };

  const handleDelete = (id) => {
    // Ekranda görünen listeden siler
    setHistory(prev => prev.filter(item => item.id !== id));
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
            placeholder="User ID (Örn: user-123)" 
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            className="flex-1 bg-transparent border-none focus:ring-0 text-slate-900 font-bold px-3 outline-none"
          />
          <button 
            onClick={handleShow}
            disabled={isLoading}
            className="bg-[#7bb89f] px-6 py-2 rounded-lg font-bold text-white hover:bg-[#68a089] transition-all active:scale-95"
          >
            {isLoading ? '...' : 'Göster'}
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
              {history.map((item) => (
                <ProductCard 
                  key={item.id} 
                  product={item} 
                  isHistory={true} 
                  onDelete={() => handleDelete(item.id)} 
                />
              ))}
            </div>
          ) : (
            <div className="text-center py-12 bg-slate-50 rounded-xl border border-dashed border-slate-200 text-slate-400 text-sm">
              Bu kullanıcıya ait veri bulunamadı. (İpucu: user-123 yazın)
            </div>
          )}
        </section>

        {/* Tavsiyeler */}
        <section>
          <h4 className="font-bold text-slate-800 uppercase tracking-widest text-[10px] mb-6 border-b pb-2">Size Özel Tavsiyeler</h4>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
            {mockRecommendations.map((item) => (
              <ProductCard 
                key={item.id} 
                product={item} 
                isHistory={false} 
              />
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};

export default UserRecommendationPanel;