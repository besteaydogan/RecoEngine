import React, { useState } from 'react';

const APITesterPanel = () => {
  // Hangi endpoint'in detayının açık olduğunu tutan state
  const [activeId, setActiveId] = useState(null);

  const endpoints = [
    {
      id: 1,
      method: 'GET',
      path: '/api/recommendations/{user_id}',
      desc: 'Get Personalized Recommendations',
      color: 'bg-blue-600',
      strategy: 'Kullanıcı geçmişindeki son 3 kategoriyi analiz eder. Ürün sayısı < 5 ise boş döner.',
      inputs: 'user_id (String)',
      response: { "user_id": "user-123", "type": "personalized", "products": ["PR-9942", "PR-1209"] }
    },
    {
      id: 2,
      method: 'GET',
      path: '/api/history/{user_id}',
      desc: 'Retrieve User Browsing History',
      color: 'bg-blue-600',
      strategy: 'Son 10 ürünü "en son bakılan üstte" (DESC) olacak şekilde tarih sırasına göre listeler.',
      inputs: 'user_id (String)',
      response: { "user_id": "user-123", "products": [{ "product_id": "PR-8821", "view_date": "2026-02-25" }] }
    },
    {
      id: 3,
      method: 'DELETE',
      path: '/api/history/{user_id}',
      desc: 'Clear Entire History',
      color: 'bg-red-500',
      strategy: 'Kullanıcının tüm geçmişini siler. Öneri motoru Strateji 2ye (Genel) döner.',
      inputs: 'user_id (String)',
      response: { "status": "success", "message": "History cleared" }
    },
    {
      id: 4,
      method: 'POST',
      path: '/api/history',
      desc: 'Add Product View',
      color: 'bg-emerald-500',
      strategy: 'Kullanıcının ürün tıklamasını kaydeder. Mevcutsa tarih güncellenir.',
      inputs: 'user_id, product_id',
      response: { "status": "created", "timestamp": "2026-02-25T08:50Z" }
    },
    {
      id: 5,
      method: 'DELETE',
      path: '/api/history/{user_id}/{product_id}',
      desc: 'Delete Single View Record',
      color: 'bg-red-500',
      strategy: 'Belirli bir ürünü kullanıcının geçmişinden siler. UI çöp kutusu butonuyla tetiklenir.',
      inputs: 'user_id, product_id',
      response: { "status": "success", "removed": "PR-2210" }
    },
    {
      id: 6,
      method: 'GET',
      path: '/api/bestsellers',
      desc: 'Get Global Best Sellers',
      color: 'bg-blue-600',
      strategy: 'Son 1 ayda tekil kullanıcı (distinct users) sayısı en yüksek olan ilk 10 ürünü getirir.',
      inputs: 'None',
      response: [{ "rank": 1, "product_id": "product-170", "distinct_users": 65 }]
    },
    {
      id: 7,
      method: 'GET',
      path: '/api/health',
      desc: 'Health Check',
      color: 'bg-blue-600',
      strategy: 'Servis ve veritabanı bağlantı durumunu, gecikme süresiyle birlikte raporlar.',
      inputs: 'None',
      response: { "status": "UP", "database": "connected", "latency": "24ms" }
    }
  ];

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h3 className="text-xl font-black text-slate-900 flex items-center gap-2 italic">
            <span className="material-symbols-outlined text-[#7bb89f]">api</span>
            Endpoint Checker
          </h3>
          <p className="text-xs text-slate-500 mt-1 font-bold">API ENDPOINTS DOCUMENTATION</p>
        </div>
        <span className="text-[10px] bg-slate-100 px-3 py-1 rounded-lg font-black text-slate-400">V1.0.4-STABLE</span>
      </div>

      <div className="space-y-3">
        {endpoints.map((api) => (
          <div key={api.id} className="border border-slate-100 rounded-xl overflow-hidden transition-all shadow-sm">
            {/* Tıklanabilir Alan */}
            <div 
              onClick={() => setActiveId(activeId === api.id ? null : api.id)}
              className={`flex items-center gap-4 p-4 cursor-pointer transition-colors ${activeId === api.id ? 'bg-[#7bb89f]/5' : 'bg-white hover:bg-slate-50'}`}
            >
              <div className={`${api.color} text-white text-[10px] font-black px-3 py-1 rounded w-16 text-center`}>
                {api.method}
              </div>
              <div className="flex-1 font-mono text-xs text-slate-700 font-bold truncate">
                {api.path}
              </div>
              <div className="hidden md:block text-[10px] text-slate-400 font-black uppercase tracking-widest">
                {api.desc}
              </div>
              <span className={`material-symbols-outlined text-slate-400 transition-transform ${activeId === api.id ? 'rotate-180 text-[#7bb89f]' : ''}`}>
                expand_more
              </span>
            </div>

            {/* Detay Paneli */}
            {activeId === api.id && (
              <div className="p-6 bg-slate-50/50 border-t border-slate-50 animate-in slide-in-from-top-2 duration-300">
                <div className="grid md:grid-cols-2 gap-8">
                  <div className="space-y-4">
                    <div>
                      <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-2 flex items-center gap-2">
                        <span className="w-1.5 h-1.5 bg-[#7bb89f] rounded-full"></span> Strategy
                      </h4>
                      <p className="text-sm text-slate-700 font-medium leading-relaxed">{api.strategy}</p>
                    </div>
                    <div>
                      <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-2 flex items-center gap-2">
                        <span className="w-1.5 h-1.5 bg-[#7bb89f] rounded-full"></span> Required Inputs
                      </h4>
                      <code className="text-xs bg-[#7bb89f]/10 text-[#5a8a76] px-2 py-1 rounded font-bold border border-[#7bb89f]/20 inline-block italic">
                        {api.inputs}
                      </code>
                    </div>
                  </div>
                  <div>
                    <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-2 flex items-center gap-2">
                      <span className="w-1.5 h-1.5 bg-[#7bb89f] rounded-full"></span> Sample Response
                    </h4>
                    <pre className="bg-slate-900 text-emerald-400 p-4 rounded-xl text-[11px] font-mono leading-relaxed overflow-x-auto shadow-inner">
                      {JSON.stringify(api.response, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
      
      <div className="mt-8 pt-6 border-t border-slate-50 flex items-center justify-between text-[10px] font-black text-slate-400 uppercase tracking-widest">
        <div className="flex gap-4">
          <span className="flex items-center gap-1.5"><span className="w-2 h-2 bg-[#7bb89f] rounded-full animate-pulse"></span> System Online</span>
          <span>Latency: 24ms</span>
        </div>
        <button className="text-[#7bb89f] hover:underline transition-all">Download Specs (JSON)</button>
      </div>
    </div>
  );
};

export default APITesterPanel;