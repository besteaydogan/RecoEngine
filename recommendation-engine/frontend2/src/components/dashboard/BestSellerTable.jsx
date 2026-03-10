import React from 'react';

const BestSellerTable = ({ isLoading, bestSellers }) => {
  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-8 relative min-h-[400px]">
      
      {/* LOADING BARI */}
      {isLoading && (
        <div className="absolute top-4 right-8 z-50 animate-fade-in">
          <div className="flex items-center gap-3 bg-white/90 backdrop-blur-sm border border-slate-200 px-4 py-2 rounded-xl shadow-lg">
            <div className="w-4 h-4 border-2 border-[#7bb89f] border-t-transparent rounded-full animate-spin"></div>
            <span className="text-sm font-medium text-slate-600">Veriler güncelleniyor...</span>
          </div>
        </div>
      )}

      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <h3 className="text-xl font-black text-slate-900 flex items-center gap-2">
            <span className="material-symbols-outlined text-orange-500">database</span>
            Genel En Çok Satanlar Tablosu 
          </h3>
        </div>
      </div>
      
      {/* pgAdmin Veri Çıktısı Tasarımı */}
      <div className="overflow-hidden border border-slate-200 rounded-lg shadow-inner bg-[#f8f9fa]">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse font-mono text-[13px]">
            <thead>
              <tr className="bg-[#e9ecef] border-b border-slate-300">
                <th className="px-3 py-2 text-slate-500 border-r border-slate-300 w-10 text-center italic font-normal">#</th>
                <th className="px-3 py-2 text-slate-700 border-r border-slate-300">product_id</th>
                <th className="px-3 py-2 text-slate-700 border-r border-slate-300">distinct_users</th>
                <th className="px-3 py-2 text-slate-700">calculated_at</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-200">
              {bestSellers && bestSellers.length > 0 ? (
                bestSellers.map((item, index) => (
                  <tr key={index} className="hover:bg-blue-50/50 transition-colors">
                    <td className="px-3 py-1.5 text-slate-400 border-r border-slate-200 text-center bg-[#f8f9fa]">
                      {index + 1}
                    </td>
                    <td className="px-3 py-1.5 text-slate-900 border-r border-slate-200">
                      {item.product_id}
                    </td>
                    <td className="px-3 py-1.5 text-slate-900 border-r border-slate-200">
                      {item.distinct_users}
                    </td>
                    <td className="px-3 py-1.5 text-slate-600">
                      {item.calculated_at}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="4" className="px-3 py-4 text-center text-slate-500">
                    {!isLoading && "Veri bulunamadı veya backend'e bağlanılamadı."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* pgAdmin Status Bar */}
      <div className="mt-2 text-[11px] text-slate-500 font-sans flex justify-between px-1">
        <span>Showing rows 1 - {bestSellers?.length || 0}</span>
        <span className="font-bold text-[#7bb89f]">● Query returned successfully</span>
      </div>
    </div>
  );
};

export default BestSellerTable;