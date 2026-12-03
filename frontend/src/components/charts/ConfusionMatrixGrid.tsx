import React from 'react';

export const ConfusionMatrixGrid: React.FC<{ matrix: number[][] }> = ({ matrix }) => (
  <div className="grid grid-cols-2 gap-2 max-w-xs text-center text-xs">
    <div className="p-3 rounded bg-emerald-50 border border-emerald-200">
      <p className="text-gray-500">TN (Low→Low)</p>
      <p className="text-lg font-bold text-emerald-800">{matrix[0]?.[0] ?? 0}</p>
    </div>
    <div className="p-3 rounded bg-amber-50 border border-amber-200">
      <p className="text-gray-500">FP (Low→High)</p>
      <p className="text-lg font-bold text-amber-800">{matrix[0]?.[1] ?? 0}</p>
    </div>
    <div className="p-3 rounded bg-orange-50 border border-orange-200">
      <p className="text-gray-500">FN (High→Low)</p>
      <p className="text-lg font-bold text-orange-800">{matrix[1]?.[0] ?? 0}</p>
    </div>
    <div className="p-3 rounded bg-teal-50 border border-teal-200">
      <p className="text-gray-500">TP (High→High)</p>
      <p className="text-lg font-bold text-teal-800">{matrix[1]?.[1] ?? 0}</p>
    </div>
  </div>
);
