// src/components/dashboard/APITesterPanel.jsx
// Statik endpoint dokümantasyonu. Accordion ile detay gösterir.
// Herhangi bir API/store bağlantısı yok — tamamen UI bileşeni.

import React, { useState } from 'react';

const ENDPOINTS = [
  {
    id: 1, method: 'GET', color: 'bg-blue-600',
    path: '/api/recommendations/{user_id}',
    desc: 'Get Personalized Recommendations',
    strategy: 'Kullanıcı geçmişindeki son 3 kategoriyi analiz eder. Ürün sayısı < 5 ise boş döner.',
    inputs: 'user_id (String)',
    response: { user_id: 'user-123', type: 'personalized', recommendations: [{ product_id: 'PR-9942', personalized: true }] },
  },
  {
    id: 2, method: 'GET', color: 'bg-blue-600',
    path: '/api/history/{user_id}',
    desc: 'Retrieve User Browsing History',
    strategy: 'Son 20 ürünü "en son bakılan üstte" (DESC) olacak şekilde döndürür. limit/offset ile sayfalanır.',
    inputs: 'user_id (String), limit?, offset?',
    response: { user_id: 'user-123', total: 5, records: [{ id: 1, product_id: 'PR-8821', view_date: '2026-02-25T08:00:00' }] },
  },
  {
    id: 3, method: 'DELETE', color: 'bg-red-500',
    path: '/api/history/{user_id}',
    desc: 'Clear Entire History',
    strategy: 'Kullanıcının tüm geçmişini siler. Öneri motoru Strateji 2 (Genel) moduna döner.',
    inputs: 'user_id (String)',
    response: { user_id: 'user-123', deleted_count: 5, message: '5 kayıt silindi.' },
  },
  {
    id: 4, method: 'POST', color: 'bg-emerald-500',
    path: '/api/history',
    desc: 'Add Product View',
    strategy: 'Kullanıcının ürün tıklamasını kaydeder. Ürün bulunamazsa 404 döner.',
    inputs: 'user_id, product_id (body JSON)',
    response: { id: 42, user_id: 'user-123', product_id: 'PR-9942', view_date: '2026-04-27T10:00:00', category_id: 'electronics' },
  },
  {
    id: 5, method: 'DELETE', color: 'bg-red-500',
    path: '/api/history/{user_id}/{product_id}',
    desc: 'Delete Single View Record',
    strategy: 'Belirli bir ürünü kullanıcının geçmişinden siler. Kayıt yoksa 404 döner.',
    inputs: 'user_id, product_id (path)',
    response: { user_id: 'user-123', deleted_count: 1, message: '1 kayıt silindi.' },
  },
  {
    id: 6, method: 'GET', color: 'bg-blue-600',
    path: '/api/bestsellers',
    desc: 'Get Best Sellers',
    strategy: 'category_id verilirse o kategoriye özel; verilmezse genel liste. Redis Cache-Aside (TTL: 1h).',
    inputs: 'category_id? (query param)',
    response: { category_id: null, products: [{ product_id: 'product-170', distinct_users: 65 }] },
  },
  {
    id: 7, method: 'GET', color: 'bg-blue-600',
    path: '/api/users',
    desc: 'List Active Users',
    strategy: 'Kafka veya API üzerinden veritabanına ulaşmış kullanıcıları son aktiviteye göre listeler.',
    inputs: 'limit? (query param, max: 1000)',
    response: { total: 500, users: [{ user_id: 'user-9', view_count: 42, last_view_date: '2026-08-12T10:00:00' }] },
  },
  {
    id: 8, method: 'GET', color: 'bg-blue-600',
    path: '/',
    desc: 'Health Check',
    strategy: 'Root endpoint sistem sağlık durumunu raporlar.',
    inputs: 'None',
    response: { status: 'API is online', message: 'Recommendation Engine API is working.' },
  },
];

export default function APITesterPanel() {
  const [activeId, setActiveId] = useState(null);

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h3 className="text-xl font-black text-slate-900 flex items-center gap-2 italic">
            <span className="material-symbols-outlined text-[#7bb89f]">api</span>
            Endpoint Checker
          </h3>
          <p className="text-xs text-slate-500 mt-1 font-bold tracking-widest uppercase">
            API Endpoints Documentation
          </p>
        </div>
        <span className="text-[10px] bg-slate-100 px-3 py-1 rounded-lg font-black text-slate-400">
          V1.1.0-STABLE
        </span>
      </div>

      <div className="space-y-2">
        {ENDPOINTS.map((api) => (
          <div key={api.id} className="border border-slate-100 rounded-xl overflow-hidden shadow-sm">
            <button
              onClick={() => setActiveId(activeId === api.id ? null : api.id)}
              className={`w-full flex items-center gap-4 p-4 transition-colors text-left
                ${activeId === api.id ? 'bg-[#7bb89f]/5' : 'bg-white hover:bg-slate-50'}`}
            >
              <span className={`${api.color} text-white text-[10px] font-black px-3 py-1 rounded w-16 text-center flex-shrink-0`}>
                {api.method}
              </span>
              <span className="flex-1 font-mono text-xs text-slate-700 font-bold truncate">
                {api.path}
              </span>
              <span className="hidden md:block text-[10px] text-slate-400 font-black uppercase tracking-widest flex-shrink-0">
                {api.desc}
              </span>
              <span className={`material-symbols-outlined text-slate-400 transition-transform flex-shrink-0
                ${activeId === api.id ? 'rotate-180 text-[#7bb89f]' : ''}`}>
                expand_more
              </span>
            </button>

            {activeId === api.id && (
              <div className="p-6 bg-slate-50/50 border-t border-slate-100">
                <div className="grid md:grid-cols-2 gap-8">
                  <div className="space-y-4">
                    <div>
                      <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1.5 flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 bg-[#7bb89f] rounded-full"></span> Strategy
                      </p>
                      <p className="text-sm text-slate-700 font-medium leading-relaxed">{api.strategy}</p>
                    </div>
                    <div>
                      <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1.5 flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 bg-[#7bb89f] rounded-full"></span> Required Inputs
                      </p>
                      <code className="text-xs bg-[#7bb89f]/10 text-[#5a8a76] px-2 py-1 rounded font-bold border border-[#7bb89f]/20 inline-block italic">
                        {api.inputs}
                      </code>
                    </div>
                  </div>
                  <div>
                    <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1.5 flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 bg-[#7bb89f] rounded-full"></span> Sample Response
                    </p>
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
          <span className="flex items-center gap-1.5">
            <span className="w-2 h-2 bg-[#7bb89f] rounded-full animate-pulse"></span> System Online
          </span>
          <span>8 Endpoints</span>
        </div>
      </div>
    </div>
  );
}
