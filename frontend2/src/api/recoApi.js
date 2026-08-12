// src/api/recoApi.js
// Tüm backend API çağrıları burada merkezi olarak yönetilir.
// Backend URL değişirse sadece bu dosyayı güncellemeniz yeterli.

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// ── Yardımcı: yanıt kontrolü ──────────────────────────────────────────────────
async function handleResponse(res) {
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

// ── Recommendations ───────────────────────────────────────────────────────────
export const fetchRecommendations = (userId) =>
  fetch(`${API_BASE_URL}/api/recommendations/${userId}`).then(handleResponse);

// ── Browsing History ──────────────────────────────────────────────────────────
export const fetchActiveUsers = () =>
  fetch(`${API_BASE_URL}/api/users?limit=1000`).then(handleResponse);

export const fetchHistory = (userId, limit = 20, offset = 0) =>
  fetch(`${API_BASE_URL}/api/history/${userId}?limit=${limit}&offset=${offset}`).then(handleResponse);

export const addViewEvent = (userId, productId) =>
  fetch(`${API_BASE_URL}/api/history`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, product_id: productId }),
  }).then(handleResponse);

export const deleteHistory = (userId) =>
  fetch(`${API_BASE_URL}/api/history/${userId}`, { method: 'DELETE' }).then(handleResponse);

export const deleteSingleView = (userId, productId) =>
  fetch(`${API_BASE_URL}/api/history/${userId}/${productId}`, { method: 'DELETE' }).then(handleResponse);

// ── Best Sellers ──────────────────────────────────────────────────────────────
export const fetchBestSellers = (categoryId = null) => {
  const url = categoryId
    ? `${API_BASE_URL}/api/bestsellers?category_id=${categoryId}`
    : `${API_BASE_URL}/api/bestsellers`;
  return fetch(url).then(handleResponse);
};
