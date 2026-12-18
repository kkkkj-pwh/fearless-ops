import React from 'react';
import { CheckCircle2, Info } from 'lucide-react';

export interface ToastItem {
  id: number;
  message: string;
  tone?: 'success' | 'info';
}

interface ToastContainerProps {
  toasts: ToastItem[];
}

export const ToastContainer: React.FC<ToastContainerProps> = ({ toasts }) => {
  if (toasts.length === 0) return null;

  return (
    <div
      aria-live="polite"
      className="fixed bottom-4 right-4 z-[60] flex flex-col gap-2 pointer-events-none"
    >
      {toasts.map((t) => (
        <div
          key={t.id}
          className="toast-enter pointer-events-auto flex items-center gap-2 px-3.5 py-2 rounded-lg bg-[#0F172A]/95 border border-[#334155] shadow-xl shadow-black/40 text-xs font-medium text-slate-100 backdrop-blur-md"
        >
          {t.tone === 'info' ? (
            <Info className="w-3.5 h-3.5 text-[#00AEEF] shrink-0" />
          ) : (
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
          )}
          <span>{t.message}</span>
        </div>
      ))}
    </div>
  );
};
