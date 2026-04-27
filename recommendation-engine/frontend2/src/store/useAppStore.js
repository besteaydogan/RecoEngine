// src/store/useAppStore.js
// Global UI state: aktif sayfa ve bildirim (toast) kuyruğu.
// Sunucu verisi (recommendations, history) TanStack Query'de yönetiliyor;
// bu store'da sadece UI durumu tutulur.

import { create } from 'zustand';

const useAppStore = create((set) => ({
  // ── Sayfa navigasyonu ──────────────────────────────────────────────────────
  currentPage: 'home', // 'home' | 'about'
  setCurrentPage: (page) => set({ currentPage: page }),

  // ── Kullanıcı analiz paneli: aranan user_id ───────────────────────────────
  searchedUserId: '',
  setSearchedUserId: (id) => set({ searchedUserId: id }),

  // ── Toast bildirimleri ────────────────────────────────────────────────────
  // { id, type: 'success'|'error'|'loading', message }
  toasts: [],
  addToast: (toast) =>
    set((state) => ({
      toasts: [...state.toasts, { id: Date.now(), ...toast }],
    })),
  removeToast: (id) =>
    set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
}));

export default useAppStore;