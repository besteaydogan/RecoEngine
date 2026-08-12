// src/hooks/useRecoQueries.js
// TanStack Query ile tüm sunucu veri hook'ları tek dosyada toplanır.
// Smart component'ler bu hook'ları kullanır; API katmanına doğrudan erişmez.

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  fetchRecommendations,
  fetchActiveUsers,
  fetchHistory,
  deleteSingleView,
  deleteHistory,
  fetchBestSellers,
} from '../api/recoApi';

export function useActiveUsers() {
  return useQuery({
    queryKey: ['active-users'],
    queryFn: fetchActiveUsers,
    refetchInterval: 2000,
    select: (data) => ({
      total: data?.total ?? 0,
      users: data?.users ?? [],
    }),
  });
}

// ── Best Sellers ──────────────────────────────────────────────────────────────
export function useBestSellers(categoryId = null) {
  return useQuery({
    queryKey: ['bestsellers', categoryId],
    queryFn: () => fetchBestSellers(categoryId),
    staleTime: 1000 * 60 * 10, // 10 dakika önbellekte taze say
    select: (data) => data?.products ?? [],
  });
}

// ── User History ──────────────────────────────────────────────────────────────
export function useUserHistory(userId) {
  return useQuery({
    queryKey: ['history', userId],
    queryFn: () => fetchHistory(userId),
    enabled: !!userId, // userId boşsa istek atma
    select: (data) => ({
      total: data?.total ?? 0,
      records: data?.records ?? [],
    }),
  });
}

// ── Recommendations ───────────────────────────────────────────────────────────
export function useRecommendations(userId) {
  return useQuery({
    queryKey: ['recommendations', userId],
    queryFn: () => fetchRecommendations(userId),
    enabled: !!userId,
    select: (data) => data?.recommendations ?? [],
  });
}

// ── Delete Single View (Mutation) ─────────────────────────────────────────────
export function useDeleteSingleView(userId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (productId) => deleteSingleView(userId, productId),
    // Optimistic update: UI'da anında sil, sonra sunucu ile senkronize et
    onMutate: async (productId) => {
      await queryClient.cancelQueries({ queryKey: ['history', userId] });
      const previous = queryClient.getQueryData(['history', userId]);
      queryClient.setQueryData(['history', userId], (old) => {
        if (!old) return old;
        return {
          ...old,
          records: old.records.filter((r) => r.product_id !== productId),
          total: old.total - 1,
        };
      });
      return { previous };
    },
    onError: (_err, _productId, context) => {
      queryClient.setQueryData(['history', userId], context.previous);
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['history', userId] });
    },
  });
}

// ── Delete All History (Mutation) ─────────────────────────────────────────────
export function useDeleteHistory(userId) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => deleteHistory(userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['history', userId] });
      queryClient.invalidateQueries({ queryKey: ['recommendations', userId] });
    },
  });
}
