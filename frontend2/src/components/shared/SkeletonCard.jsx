// src/components/shared/SkeletonCard.jsx
// ProductCard yüklenirken gösterilecek placeholder.

import React from 'react';

export function SkeletonCard() {
  return (
    <div className="bg-white border border-slate-100 p-5 rounded-2xl animate-pulse">
      <div className="flex items-center gap-1.5 mb-3">
        <div className="w-1.5 h-1.5 bg-slate-200 rounded-full"></div>
        <div className="h-2.5 bg-slate-200 rounded w-16"></div>
      </div>
      <div className="h-4 bg-slate-200 rounded w-full mb-2"></div>
      <div className="h-4 bg-slate-200 rounded w-3/4 mb-4"></div>
      <div className="h-5 bg-slate-100 rounded w-20"></div>
    </div>
  );
}

export function SkeletonGrid({ count = 5 }) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-4">
      {Array.from({ length: count }).map((_, i) => (
        <SkeletonCard key={i} />
      ))}
    </div>
  );
}