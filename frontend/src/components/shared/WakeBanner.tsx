import { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { subscribeServerWaking } from '@/services/apiClient';

/**
 * Displays a non-blocking banner whenever an API request stays pending for >3.5s
 * (for example, while a free-tier Render instance wakes from sleep).
 */
export function WakeBanner() {
  const [isWaking, setIsWaking] = useState(false);

  useEffect(() => subscribeServerWaking(setIsWaking), []);

  if (!isWaking) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-4 right-4 z-50 flex items-center gap-2.5 rounded-full border border-violet-500/30 bg-surface/95 px-4 py-2 text-xs font-medium text-foreground shadow-soft backdrop-blur-md"
    >
      <Loader2 className="h-3.5 w-3.5 animate-spin text-violet-600 dark:text-violet-300" />
      <span>Waking the server… this can take up to a minute on free hosting.</span>
    </div>
  );
}
