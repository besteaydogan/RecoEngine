// src/components/shared/ProductCard.jsx
// Saf (dumb) bileşen — sadece prop alır, state tutmaz.
// İki mod: history (silme butonu) | öneri (Özel Seçim badge).

import React from 'react';

export default function ProductCard({ product, isHistory, onDelete }) {
  const displayId = product.product_id || product.id || 'ID_YOK';
  const displayName = product.name || `Ürün: ${displayId}`;
  const displayCategory = product.category || product.category_id || 'Kategori Yok';
  const isPersonalized = !isHistory && product.personalized !== false;

  return (
    <div
      className={`
        group relative bg-white border p-5 rounded-2xl transition-all duration-300 cursor-pointer
        hover:-translate-y-2 hover:shadow-xl hover:shadow-[#7bb89f]/20
        ${isHistory
          ? 'border-slate-200 hover:border-[#7bb89f]'
          : 'border-[#7bb89f]/40 bg-gradient-to-b from-white to-[#7bb89f]/5'}
      `}
    >
      {/* Silme Butonu */}
      {isHistory && onDelete && (
        <button
          onClick={(e) => { e.stopPropagation(); onDelete(displayId); }}
          className="absolute top-3 right-3 p-1.5 bg-slate-50 rounded-full text-slate-400
            hover:bg-red-500 hover:text-white shadow-sm
            opacity-0 group-hover:opacity-100 transition-all duration-200 z-10"
          title="Sil"
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24"
            fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/>
            <path d="M10 11v6"/><path d="M14 11v6"/>
            <path d="M9 6V4h6v2"/>
          </svg>
        </button>
      )}

      {/* Kişiselleştirilmiş Badge */}
      {isPersonalized && (
        <div className="absolute -top-px -right-px bg-[#7bb89f] text-white text-[9px] font-black
          px-2.5 py-1 rounded-bl-xl rounded-tr-2xl uppercase tracking-widest shadow-sm">
          Özel
        </div>
      )}

      <div className="flex flex-col h-full space-y-3">
        <div className="flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 bg-slate-200 rounded-full"></span>
          <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider truncate">
            {displayId}
          </p>
        </div>

        <h3 className="text-sm font-bold text-slate-800 leading-tight group-hover:text-[#7bb89f] transition-colors line-clamp-2">
          {displayName}
        </h3>

        <div className="pt-1">
          <span className="inline-block bg-slate-100 group-hover:bg-[#7bb89f]/10 text-slate-500
            group-hover:text-[#7bb89f] text-[10px] font-bold px-2 py-0.5 rounded-lg
            transition-colors uppercase tracking-tight">
            {displayCategory}
          </span>
        </div>
      </div>
    </div>
  );
}