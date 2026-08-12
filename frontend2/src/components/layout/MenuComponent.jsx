import React, { useState } from 'react';

const MenuComponent = ({ onNavigate, onAboutClick }) => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div 
      className="relative"
      onMouseEnter={() => setIsOpen(true)}
      onMouseLeave={() => setIsOpen(false)}
    >
      <button 
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 bg-white/80 backdrop-blur-md px-4 py-2 rounded-xl border border-white/50 shadow-sm hover:shadow-md transition-all active:scale-95"
      >
        <span className="material-symbols-outlined text-slate-700">menu</span>
        <span className="font-bold text-slate-700">Menu</span>
      </button>

      <div className={`
        absolute right-0 w-56 bg-white rounded-xl shadow-xl border border-slate-100 z-50 overflow-hidden
        transition-all duration-200 origin-top-right
        ${isOpen ? 'opacity-100 scale-100 visible' : 'opacity-0 scale-95 invisible'}
      `}
      style={{ marginTop: '8px' }}
      >
        <div className="absolute -top-2 left-0 w-full h-2 bg-transparent" />

        <div className="p-2 space-y-1">
          {/* Yeni sayfa açar */}
          <button 
            onClick={() => { onAboutClick(); setIsOpen(false); }}
            className="w-full flex items-center gap-3 px-3 py-2 hover:bg-[#7bb89f]/10 rounded-lg text-slate-700 font-medium transition-colors text-left"
          >
            <span className="material-symbols-outlined text-lg">info</span> Proje Hakkında
          </button>

          {/* Kullanıcı Analiz Paneline kaydırır */}
          <button 
            onClick={() => { onNavigate('liste'); setIsOpen(false); }}
            className="w-full flex items-center gap-3 px-3 py-2 hover:bg-[#7bb89f]/10 rounded-lg text-slate-700 font-medium transition-colors text-left"
          >
            <span className="material-symbols-outlined text-lg">analytics</span> Liste
          </button>
          
          {/* Best Sellers kısmına kaydırır */}
          <button 
            onClick={() => { onNavigate('tavsiye'); setIsOpen(false); }}
            className="w-full flex items-center gap-3 px-3 py-2 hover:bg-[#7bb89f]/10 rounded-lg text-slate-700 font-medium transition-colors text-left"
          >
            <span className="material-symbols-outlined text-lg">trending_up</span> Kullanıcı Tavsiye
          </button>
          
          {/* En alttaki Checker'a kaydırır */}
          <button 
            onClick={() => { onNavigate('api'); setIsOpen(false); }}
            className="w-full flex items-center gap-3 px-3 py-2 hover:bg-[#7bb89f]/10 rounded-lg text-slate-700 font-medium border-t border-slate-50 pt-3 mt-1 transition-colors text-left"
          >
            <span className="material-symbols-outlined text-lg">api</span> Endpoint Checker
          </button>
        </div>
      </div>
    </div>
  );
};

export default MenuComponent;