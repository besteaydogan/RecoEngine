// src/components/dashboard/UserRecommendationPanel.jsx
// Smart component: TanStack Query hook'larından veri çeker.
// State yönetimi (loading, error) hook'lara devredilmiştir.

import React, { useState } from 'react';
import ProductCard from '../shared/ProductCard';
import { SkeletonGrid } from '../shared/SkeletonCard';
import {
  useActiveUsers,
  useUserHistory,
  useRecommendations,
  useDeleteSingleView,
} from '../../hooks/useRecoQueries';
import useAppStore from '../../store/useAppStore';

function EmptyState({ message }) {
  return (
    <div className="text-center py-12 bg-slate-50 rounded-xl border border-dashed border-slate-200 text-slate-400 text-sm">
      {message}
    </div>
  );
}

function ErrorState({ message }) {
  return (
    <div className="text-center py-8 bg-red-50 rounded-xl border border-dashed border-red-200 text-red-500 text-sm font-medium">
      ⚠ {message}
    </div>
  );
}

export default function UserRecommendationPanel() {
  const [inputValue, setInputValue] = useState('user-123');
  const { searchedUserId, setSearchedUserId, addToast } = useAppStore();
  const activeUsersQuery = useActiveUsers();

  // TanStack Query hook'ları — sadece searchedUserId doluysa çalışır
  const historyQuery = useUserHistory(searchedUserId);
  const recoQuery = useRecommendations(searchedUserId);
  const deleteMutation = useDeleteSingleView(searchedUserId);

  const handleSearch = () => {
    const trimmed = inputValue.trim();
    if (!trimmed) return;
    setSearchedUserId(trimmed);
  };

  const handleUserSelection = (userId) => {
    setInputValue(userId);
    setSearchedUserId(userId);
  };

  const handleDelete = async (productId) => {
    try {
      await deleteMutation.mutateAsync(productId);
      addToast({ type: 'success', message: 'Ürün geçmişten silindi.' });
    } catch {
      addToast({ type: 'error', message: 'Silme işlemi başarısız.' });
    }
  };

  const isLoading = historyQuery.isFetching || recoQuery.isFetching;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-100 p-8">
      {/* Başlık ve Arama */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 mb-10">
        <div>
          <h3 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <span className="material-symbols-outlined text-[#7bb89f]">person</span>
            Kullanıcı Analiz Paneli
          </h3>
          <p className="text-xs text-slate-500 mt-1">Gezinti geçmişi ve kişisel tavsiyeler.</p>
        </div>

        <div className="flex flex-col gap-2 min-w-[320px]">
          <div className="flex items-center gap-2 bg-slate-50 p-1.5 rounded-xl border border-slate-200">
            <input
              type="text"
              placeholder="User ID (Örn: user-9)"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              className="flex-1 bg-transparent border-none focus:ring-0 text-slate-900 font-bold px-3 outline-none text-sm"
            />
            <button
              onClick={handleSearch}
              disabled={isLoading}
              className="bg-[#7bb89f] px-6 py-2 rounded-lg font-bold text-white text-sm
                hover:bg-[#68a089] transition-all active:scale-95 disabled:opacity-50"
            >
              {isLoading ? 'Yükleniyor...' : 'Göster'}
            </button>
          </div>
          <select
            aria-label="Akıştaki kullanıcılar"
            value=""
            onChange={(event) => handleUserSelection(event.target.value)}
            disabled={activeUsersQuery.isLoading || !activeUsersQuery.data?.users?.length}
            className="w-full bg-white border border-slate-200 rounded-lg px-3 py-2 text-xs text-slate-600 outline-none"
          >
            <option value="">
              {activeUsersQuery.isLoading
                ? 'Kullanıcılar yükleniyor...'
                : `Akıştaki kullanıcılar (${activeUsersQuery.data?.total ?? 0})`}
            </option>
            {activeUsersQuery.data?.users?.map((user) => (
              <option key={user.user_id} value={user.user_id}>
                {user.user_id} · {user.view_count} görüntüleme
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="space-y-12">
        {/* Gezinti Geçmişi */}
        <section>
          <h4 className="font-bold text-slate-800 uppercase tracking-widest text-[10px] mb-6 border-b pb-2 flex justify-between">
            Gezinti Geçmişi
            {searchedUserId && <span className="text-slate-400 normal-case font-normal">ID: {searchedUserId}</span>}
          </h4>

          {!searchedUserId ? (
            <EmptyState message="Kullanıcı ID girin ve 'Göster' butonuna tıklayın." />
          ) : historyQuery.isLoading ? (
            <SkeletonGrid count={5} />
          ) : historyQuery.isError ? (
            <ErrorState message={historyQuery.error?.message || 'Geçmiş yüklenemedi.'} />
          ) : historyQuery.data?.records?.length > 0 ? (
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
              {historyQuery.data.records.map((item, idx) => (
                <ProductCard
                  key={`history-${item.product_id}-${idx}`}
                  product={item}
                  isHistory
                  onDelete={handleDelete}
                />
              ))}
            </div>
          ) : (
            <EmptyState message="Bu kullanıcıya ait geçmiş bulunamadı." />
          )}
        </section>

        {/* Kişisel Tavsiyeler */}
        <section>
          <h4 className="font-bold text-slate-800 uppercase tracking-widest text-[10px] mb-6 border-b pb-2">
            Size Özel Tavsiyeler
          </h4>

          {!searchedUserId ? (
            <EmptyState message="Kullanıcı ID girin ve 'Göster' butonuna tıklayın." />
          ) : recoQuery.isLoading ? (
            <SkeletonGrid count={5} />
          ) : recoQuery.isError ? (
            <ErrorState message={recoQuery.error?.message || 'Tavsiyeler yüklenemedi.'} />
          ) : recoQuery.data?.length > 0 ? (
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
              {recoQuery.data.map((item, idx) => (
                <ProductCard
                  key={`reco-${item.product_id}-${idx}`}
                  product={item}
                  isHistory={false}
                />
              ))}
            </div>
          ) : (
            <EmptyState message="Tavsiye edilecek ürün bulunamadı." />
          )}
        </section>
      </div>
    </div>
  );
}
