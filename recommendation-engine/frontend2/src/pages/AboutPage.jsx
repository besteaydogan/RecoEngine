const AboutPage = ({ onBack }) => (
  <div className="min-h-screen p-20 bg-background-light">
    <button onClick={onBack} className="flex items-center gap-2 text-primary font-bold mb-8">
      <span className="material-symbols-outlined">arrow_back</span> Geri Dön
    </button>
    <h1 className="text-4xl font-black">Proje Hakkında</h1>
    <p className="mt-4 text-slate-600">Buraya detaylı dökümantasyon gelecek.</p>
  </div>
);
export default AboutPage;