import React, { useState } from 'react';

export const ConfirmActionButton: React.FC<{
  label: string;
  confirmLabel?: string;
  onConfirm: () => void;
}> = ({ label, confirmLabel = 'Confirm?', onConfirm }) => {
  const [armed, setArmed] = useState(false);
  return (
    <button
      type="button"
      onClick={() => {
        if (armed) {
          setArmed(false);
          onConfirm();
        } else {
          setArmed(true);
        }
      }}
      onBlur={() => setArmed(false)}
      className={`text-xs px-2.5 py-1 rounded border font-medium ${
        armed ? 'bg-red-600 text-white border-red-600' : 'bg-white text-red-700 border-red-200'
      }`}
    >
      {armed ? confirmLabel : label}
    </button>
  );
};
