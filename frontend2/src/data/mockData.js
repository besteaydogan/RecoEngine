export const mockHistory = [
  { id: 'h1', name: 'Kablosuz Kulaklık', category: 'Elektronik', productId: 'PR-8821', viewedAt: new Date('2026-02-20T10:00:00Z') },
  { id: 'h2', name: 'Kol Saati', category: 'Aksesuar', productId: 'PR-2210', viewedAt: new Date('2026-02-19T15:30:00Z') },
  { id: 'h3', name: 'Sırt Çantası', category: 'Giyim', productId: 'PR-4509', viewedAt: new Date('2026-02-18T12:45:00Z') },
  { id: 'h4', name: 'Masa Lambası', category: 'Ev & Yaşam', productId: 'PR-7732', viewedAt: new Date('2026-02-17T09:20:00Z') },
];

export const mockRecommendations = [
  { id: 'r1', name: 'Mekanik Klavye', category: 'Elektronik', personalized: true, productId: 'PR-9942' },
  { id: 'r2', name: 'Kahve Makinesi', category: 'Mutfak', personalized: true, productId: 'PR-1209' },
  { id: 'r3', name: 'Cam Matara', category: 'Spor', personalized: true, productId: 'PR-4432' },
  { id: 'r4', name: 'Gaming Mouse', category: 'Elektronik', personalized: true, productId: 'PR-7721' },
];

export const mockBestSellers = [
  { rank: 1, product_id: 'PR-001', distinct_users: 12450, calculated_at: new Date('2026-02-24T08:00:00Z') },
  { rank: 2, product_id: 'PR-002', distinct_users: 9820, calculated_at: new Date('2026-02-24T08:00:00Z') },
  { rank: 3, product_id: 'PR-003', distinct_users: 7140, calculated_at: new Date('2026-02-24T08:00:00Z') },
];

export const mockApiEndpoints = [
  {
    method: 'GET',
    path: '/api/users/{userId}/recommendations',
    description: 'Kullanıcıya özel öneriler getir',
    params: { userId: 'string (UUID)' },
    response: { products: [{ id: 'string', name: 'string', category: 'string' }] }
  },
  {
    method: 'POST',
    path: '/api/users/{userId}/history',
    description: 'Kullanıcı geçmişini güncelle',
    params: { userId: 'string (UUID)', productId: 'string' },
    response: { success: true }
  },
  {
    method: 'DELETE',
    path: '/api/users/{userId}/history/{productId}',
    description: 'Geçmişten ürün sil',
    params: { userId: 'string (UUID)', productId: 'string' },
    response: { success: true }
  },
];

export const allProducts = [
    { id: 'p1', name: 'Bluetooth Hoparlör', category: 'Elektronik', productId: 'PR-8821' },
    { id: 'p2', name: 'Spor Ayakkabı', category: 'Giyim', productId: 'PR-4509' },
    { id: 'p3', name: 'Dijital Saat', category: 'Aksesuar', productId: 'PR-2210' },
    { id: 'p4', name: 'Kitap Okuma Lambası', category: 'Ev & Yaşam', productId: 'PR-7732' },
    { id: 'p5', name: 'Kablosuz Şarj Cihazı', category: 'Elektronik', productId: 'PR-9942' },
    { id: 'p6', name: 'French Press Kahve Makinesi', category: 'Mutfak', productId: 'PR-1209' },
    { id: 'p7', name: 'Sporcu Matara', category: 'Spor', productId: 'PR-4432' },
    { id: 'p8', name: 'Oyun Mouse\'u', category: 'Elektronik', productId: 'PR-7721' },
];