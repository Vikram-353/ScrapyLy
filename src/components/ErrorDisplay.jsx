import { AlertCircle, X } from 'lucide-react';
import { useState } from 'react';

export function ErrorDisplay({ error, onDismiss }) {
  const [isVisible, setIsVisible] = useState(true);

  const handleDismiss = () => {
    setIsVisible(false);
    if (onDismiss) {
      onDismiss();
    }
  };

  if (!isVisible) return null;

  return (
    <div className="mt-6 w-full max-w-3xl bg-gradient-to-r from-red-50 to-pink-50 dark:from-red-900/20 dark:to-pink-900/20 border-2 border-red-200 dark:border-red-800 rounded-xl p-5 flex items-start gap-4 shadow-lg dark:shadow-gray-900/50 animate-slideDown">
      <AlertCircle className="w-6 h-6 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
      <div className="flex-1">
        <div className="flex items-start justify-between">
          <div>
            <p className="font-semibold text-red-900 dark:text-red-300 mb-1">Error</p>
            <p className="text-sm text-red-700 dark:text-red-400">{error}</p>
          </div>
          <button
            onClick={handleDismiss}
            className="ml-4 text-red-400 dark:text-red-500 hover:text-red-600 dark:hover:text-red-400 transition-colors"
            aria-label="Dismiss error"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
}

