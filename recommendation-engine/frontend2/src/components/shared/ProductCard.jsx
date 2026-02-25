import React from 'react';

const ProductCard = ({ product, isHistory, onDelete }) => {
  return (
    <div className={`
      group relative bg-white border p-5 rounded-2xl transition-all duration-300 cursor-pointer
      hover:-translate-y-2 hover:shadow-xl hover:shadow-[#7bb89f]/20
      ${!isHistory 
        ? 'border-[#7bb89f]/40 bg-gradient-to-b from-white to-[#7bb89f]/5' 
        : 'border-slate-200 hover:border-[#7bb89f]'
      }
    `}>
      
      {/* Silme Butonu (Gezinti Geçmişi Modu) */}
      {isHistory && (
        <button 
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
          className="absolute top-3 right-3 p-2 bg-slate-50 rounded-full text-slate-400 
                     hover:bg-red-500 hover:text-white shadow-sm 
                     opacity-0 group-hover:opacity-100 transition-all duration-200 z-10"
          title="Sil"
        >
          <span className="material-symbols-outlined text-base">delete</span>
        </button>
      )}
      
      {/* Personalized Badge (Tavsiye Modu) */}
      {!isHistory && product.personalized && (
        <div className="absolute -top-px -right-px bg-[#7bb89f] text-white text-[10px] font-black 
                        px-3 py-1 rounded-bl-xl rounded-tr-2xl uppercase tracking-widest shadow-sm">
          Özel Seçim
        </div>
      )}

      {/* İçerik Düzeni */}
      <div className="flex flex-col h-full space-y-3">
        {/* Product ID - Üstte küçük vurgu */}
        <div className="flex items-center gap-1.5">
          <span className="material-symbols-outlined text-[14px] text-slate-300 font-light">fingerprint</span>
          <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            {product.productId}
          </p>
        </div>

        {/* Ürün İsmi */}
        <h3 className="text-base font-bold text-slate-800 leading-tight group-hover:text-[#7bb89f] transition-colors line-clamp-2">
          {product.name}
        </h3>
        
        {/* Kategori - Altta Badge şeklinde */}
        <div className="pt-2">
          <span className="inline-block bg-slate-100 group-hover:bg-[#7bb89f]/10 text-slate-500 
                         group-hover:text-[#7bb89f] text-[11px] font-bold px-2.5 py-1 rounded-lg 
                         transition-colors uppercase tracking-tight">
            {product.category}
          </span>
        </div>
      </div>
    </div>
  );
};

export default ProductCard;