import React from 'react';

export const PaginationBar: React.FC<{
  page: number;
  hasNext: boolean;
  hasPrev: boolean;
  onPageChange: (nextPage: number) => void;
}> = ({ page, hasNext, hasPrev, onPageChange }) => (
  <div className="flex items-center justify-between pt-3 border-t border-gray-200 text-xs">
    <span className="text-gray-500">Page {page}</span>
    <div className="flex gap-2">
      <button disabled={!hasPrev} onClick={() => onPageChange(page - 1)} className="btn-secondary text-xs py-1">
        Previous
      </button>
      <button disabled={!hasNext} onClick={() => onPageChange(page + 1)} className="btn-secondary text-xs py-1">
        Next
      </button>
    </div>
  </div>
);
