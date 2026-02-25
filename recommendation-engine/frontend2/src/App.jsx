import React, { useState, useRef } from 'react'; // useState ve useRef buraya eklendi
import HeroComponent from './components/layout/HeroComponent';
import UserRecommendationPanel from './components/dashboard/UserRecommendationPanel';
import BestSellerTable from './components/dashboard/BestSellerTable';
import APITesterPanel from './components/dashboard/APITesterPanel';
import AboutPage from './pages/AboutPage'; // Bu dosyayı oluşturduğundan emin ol

function App() {
  const [currentPage, setCurrentPage] = useState('home'); // 'home' veya 'about'
  const [status, setStatus] = useState('idle');

  // Kaydırma (Scroll) için Referanslar
  const analysisRef = useRef(null);
  const bestSellerRef = useRef(null);
  const apiTesterRef = useRef(null);

  // Merkezi Kaydırma Fonksiyonu
  const scrollToSection = (section) => {
    // Eğer Proje Hakkında sayfasındaysak önce Home'a dön
    if (currentPage !== 'home') {
      setCurrentPage('home');
      // Sayfa render olduktan hemen sonra kaydır
      setTimeout(() => executeScroll(section), 100);
    } else {
      executeScroll(section);
    }
  };

  const executeScroll = (section) => {
    const refs = {
      liste: analysisRef,    // Kullanıcı Analiz Paneli
      tavsiye: bestSellerRef, // Best Sellers Data Output
      api: apiTesterRef      // Endpoint Checker
    };
    
    refs[section]?.current?.scrollIntoView({ 
      behavior: 'smooth', 
      block: 'start' 
    });
  };

  // Veri yükleme simülasyonu
  const handleAction = () => {
    setStatus('loading');
    setTimeout(() => {
      setStatus('success');
      setTimeout(() => setStatus('idle'), 3000);
    }, 800);
  };

  // Sayfa içeriğini seçen ana yapı
  if (currentPage === 'about') {
    return <AboutPage onBack={() => setCurrentPage('home')} />;
  }

  return (
    <div className="bg-background-light min-h-screen font-display">
      {/* HeroComponent'e yeni navigasyon fonksiyonlarını geçiyoruz */}
      <HeroComponent 
        onNavigate={scrollToSection} 
        onAboutClick={() => setCurrentPage('about')}
        onAction={handleAction}
      />
      
      <main className="max-w-7xl mx-auto px-6 -mt-10 space-y-12 pb-20">
        {/* Her bölüme bir ref atadık */}
        <div ref={analysisRef}>
          <UserRecommendationPanel />
        </div>
        
        <div ref={bestSellerRef}>
          <BestSellerTable />
        </div>
        
        <div ref={apiTesterRef}>
          <APITesterPanel />
        </div>
      </main>
      
      {/* Bildirimler */}
      <div className="fixed bottom-6 right-6 flex flex-col gap-3 z-[100] pointer-events-none">
        {status === 'loading' && (
          <div className="bg-white/90 backdrop-blur border border-slate-200 p-4 rounded-xl shadow-lg flex items-center gap-3">
            <div className="size-5 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
            <p className="text-sm font-medium text-slate-700">Veriler yükleniyor...</p>
          </div>
        )}
        {status === 'success' && (
          <div className="bg-primary p-4 rounded-xl shadow-lg flex items-center gap-3 text-white">
            <span className="material-symbols-outlined">check_circle</span>
            <p className="text-sm font-bold">Veriler başarıyla yüklendi!</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;