// src/components/shared/ToastNotifications.jsx
// Ekranın sağ alt köşesinde görünen bildirimler.
// useAppStore üzerinden yönetilir; otomatik kaybolur.

import React, { useEffect } from 'react';
import useAppStore from '../../store/useAppStore';

const icons = {
  success: '✓',
  error: '✕',
  loading: null,
};

const colors = {
  success: 'bg-[#7bb89f] text-white',
  error: 'bg-red-500 text-white',
  loading: 'bg-white border border-slate-200 text-slate-700',
};

function Toast({ toast }) {
  const removeToast = useAppStore((s) => s.removeToast);

  useEffect(() => {
    if (toast.type === 'loading') return;
    const t = setTimeout(() => removeToast(toast.id), 3000);
    return () => clearTimeout(t);
  }, [toast.id, toast.type, removeToast]);

  return (
    <div
      className={`flex items-center gap-3 px-4 py-3 rounded-xl shadow-lg text-sm font-medium
        transition-all duration-300 animate-slide-up ${colors[toast.type]}`}
    >
      {toast.type === 'loading' ? (
        <div className="w-4 h-4 border-2 border-[#7bb89f] border-t-transparent rounded-full animate-spin" />
      ) : (
        <span className="font-black">{icons[toast.type]}</span>
      )}
      <span>{toast.message}</span>
    </div>
  );
}

export default function ToastNotifications() {
  const toasts = useAppStore((s) => s.toasts);
  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-6 right-6 flex flex-col gap-2 z-[100] pointer-events-none">
      {toasts.map((t) => (
        <Toast key={t.id} toast={t} />
      ))}
    </div>
  );
}