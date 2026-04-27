// src/components/dashboard/BestSellerTable.jsx
// Smart component: useBestSellers hook'u ile veriyi çeker.
// Prop drilling yok — doğrudan hook kullanır.

import React from 'react';
import { useBestSellers } from '../../hooks/useRecoQueries';

function TableSkeleton() {
  return (
    <tbody className="bg-white divide-y divide-slate-200">
      {Array.from({ length: 5 }).map((_, i) => (
        <tr key={i} className="animate-pulse">
          <td className="px-3 py-2 border-r border-slate-200 bg-[#f8f9fa]">
            <div className="h-3 bg-slate-200 rounded w-4 mx-auto"></div>
          </td>
          <td className="px-3 py-2 border-r border-slate-200">
            <div className="h-3 bg-slate-200 rounded w-32"></div>
          </td>
          <td className="px-3 py-2 border-r border-slate-200">
            <div className="h-3 bg-slate-200 rounded w-12"></div>
          </td>
          <td className="px-3 py-2">
            <div className="h-3 bg-slate-200 rounded w-24"></div>
          </td>
        </tr>
      ))}
    </tbody>
  );
}

export default function BestSellerTable() {
  const { data: bestSellers = [], isLoading, isError, error } = useBestSellers();

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-8 relative min-h-[400px]">
      {/* Loading göstergesi */}
      {isLoading && (
        <div className="absolute top-4 right-8 z-50">
          <div className="flex items-center gap-2 bg-white/90 backdrop-blur-sm border border-slate-200 px-3 py-1.5 rounded-xl shadow-lg">
            <div className="w-3.5 h-3.5 border-2 border-[#7bb89f] border-t-transparent rounded-full animate-spin"></div>
            <span className="text-xs font-medium text-slate-600">Güncelleniyor...</span>
          </div>
        </div>
      )}

      <div className="mb-8">
        <h3 className="text-xl font-black text-slate-900 flex items-center gap-2">
          <span className="material-symbols-outlined text-orange-500">database</span>
          Genel En Çok Satanlar
        </h3>
        <p className="text-xs text-slate-400 mt-1 font-medium">Son 1 aya ait sipariş verisi · distinct_users bazında sıralı</p>
      </div>

      {isError ? (
        <div className="flex items-center justify-center h-48 text-red-400 text-sm font-medium gap-2">
          <span>⚠</span>
          <span>{error?.message || 'Veri yüklenemedi. Backend bağlantısını kontrol edin.'}</span>
        </div>
      ) : (
        <>
          <div className="overflow-hidden border border-slate-200 rounded-lg shadow-inner bg-[#f8f9fa]">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse font-mono text-[13px]">
                <thead>
                  <tr className="bg-[#e9ecef] border-b border-slate-300">
                    <th className="px-3 py-2 text-slate-500 border-r border-slate-300 w-10 text-center italic font-normal">#</th>
                    <th className="px-3 py-2 text-slate-700 border-r border-slate-300 font-semibold">product_id</th>
                    <th className="px-3 py-2 text-slate-700 border-r border-slate-300 font-semibold">distinct_users</th>
                    <th className="px-3 py-2 text-slate-700 font-semibold">calculated_at</th>
                  </tr>
                </thead>

                {isLoading ? (
                  <TableSkeleton />
                ) : (
                  <tbody className="bg-white divide-y divide-slate-200">
                    {bestSellers.length > 0 ? (
                      bestSellers.map((item, idx) => (
                        <tr key={idx} className="hover:bg-blue-50/50 transition-colors">
                          <td className="px-3 py-1.5 text-slate-400 border-r border-slate-200 text-center bg-[#f8f9fa]">
                            {idx + 1}
                          </td>
                          <td className="px-3 py-1.5 text-slate-900 border-r border-slate-200">
                            {item.product_id}
                          </td>
                          <td className="px-3 py-1.5 text-slate-900 border-r border-slate-200">
                            {item.distinct_users}
                          </td>
                          <td className="px-3 py-1.5 text-slate-600">
                            {item.calculated_at ?? '—'}
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan="4" className="px-3 py-6 text-center text-slate-400 text-sm">
                          Henüz veri yok. ETL işlemini çalıştırın.
                        </td>
                      </tr>
                    )}
                  </tbody>
                )}
              </table>
            </div>
          </div>

          <div className="mt-2 text-[11px] text-slate-500 font-sans flex justify-between px-1">
            <span>Showing rows 1 – {bestSellers.length}</span>
            <span className={`font-bold ${isError ? 'text-red-400' : 'text-[#7bb89f]'}`}>
              {isError ? '● Query failed' : '● Query returned successfully'}
            </span>
          </div>
        </>
      )}
    </div>
  );
}