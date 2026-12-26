import { createContext, useContext, useState, type ReactNode } from 'react';
import type { ExperienceMode } from '@/types/api';
import { updateSettings } from '@/services/privacylensApi';

const STORAGE_KEY = 'privacylens-experience-mode';

interface ExperienceModeContextValue {
  mode: ExperienceMode;
  isSimple: boolean;
  isAdvanced: boolean;
  setMode: (next: ExperienceMode, syncBackend?: boolean) => void;
}

const ExperienceModeContext = createContext<ExperienceModeContextValue | null>(null);

function readStoredMode(): ExperienceMode {
  if (typeof window === 'undefined') return 'simple';
  try {
    const stored = window.localStorage?.getItem(STORAGE_KEY);
    return stored === 'advanced' ? 'advanced' : 'simple';
  } catch {
    return 'simple';
  }
}

export function ExperienceModeProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<ExperienceMode>(readStoredMode);

  const setMode = (next: ExperienceMode, syncBackend = true) => {
    setModeState(next);
    try {
      window.localStorage?.setItem(STORAGE_KEY, next);
    } catch {
      // Storage unavailable (private browsing / restricted environment)
    }
    if (syncBackend) {
      updateSettings({ experience_mode: next }).catch(() => {
        // Non-blocking sync; local experience mode still updates immediately
      });
    }
  };

  return (
    <ExperienceModeContext.Provider
      value={{
        mode,
        isSimple: mode === 'simple',
        isAdvanced: mode === 'advanced',
        setMode,
      }}
    >
      {children}
    </ExperienceModeContext.Provider>
  );
}

export function useExperienceMode(): ExperienceModeContextValue {
  const ctx = useContext(ExperienceModeContext);
  if (!ctx) throw new Error('useExperienceMode must be used inside ExperienceModeProvider');
  return ctx;
}
