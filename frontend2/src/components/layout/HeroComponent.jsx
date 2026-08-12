import React from "react";
import MenuComponent from "./MenuComponent";
import shopGeneral from '../../assets/shopGeneral.png';

const HeroComponent = ({ onNavigate, onAboutClick }) => {
  // Logoya tıklayınca sayfayı en üstte yeniler
  const handleLogoClick = () => {
    window.location.reload();
  };

  return (
    <div className="custom-gradient pb-12">
      <header className="max-w-7xl mx-auto px-6 py-6 flex items-center justify-between">
        <div className="flex items-center gap-3 cursor-pointer group" onClick={handleLogoClick}>
          <div className="bg-white p-2 rounded-lg text-primary shadow-sm group-hover:rotate-12 transition-transform">
            <span className="material-symbols-outlined block text-2xl">shopping_bag</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 tracking-tight">RecoPlorer</h1>
        </div>
        
        <MenuComponent onNavigate={onNavigate} onAboutClick={onAboutClick} />
      </header>

      <div className="max-w-7xl mx-auto px-6 mt-12 grid md:grid-cols-2 gap-12 items-center">
        <div className="space-y-6">
          <h2 className="text-5xl font-black text-slate-900 leading-tight">
            <br/>RecoPlorer<br/>Kişisel Tavsiye Motoru
          </h2>
          <p className="text-lg text-slate-700 max-w-md">
            RecoPlorer, kullanıcıların kişiselleştirilmiş alışveriş deneyimini tavsiye motoruyla görselleştirmemizi sağlamaktadır. Kullanıcı davranışlarını analiz ederek, her bir kullanıcıya özel ürün önerileri sunar.
          </p>
          <button 
            onClick={onAboutClick} // Yeni sayfa açar
            className="bg-slate-900 hover:bg-slate-800 text-white font-bold px-8 py-4 rounded-xl shadow-lg shadow-slate-900/10 transition-all flex items-center gap-2 group"
          >
            Detaylar... <span className="material-symbols-outlined group-hover:translate-x-1 transition-transform">arrow_forward</span>
          </button>
        </div>
        <div className="hidden md:block">
          <div className="relative w-full aspect-square bg-white/30 backdrop-blur-sm rounded-full flex items-center justify-center p-8 border border-white/40">
            <img 
              className="w-full h-full object-contain drop-shadow-2xl animate-float" 
              src={shopGeneral} 
              alt="RecoPlorer Illustration" 
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default HeroComponent;