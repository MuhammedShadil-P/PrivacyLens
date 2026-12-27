import axios from 'axios';

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

// Track slow requests (e.g. Render free-tier cold starts) so the UI can show "Waking the server…"
type WakingListener = (isWaking: boolean) => void;
const wakingListeners = new Set<WakingListener>();
let inFlightCount = 0;
let wakingTimer: ReturnType<typeof setTimeout> | null = null;
let isServerWaking = false;

function emitWaking(next: boolean) {
  if (isServerWaking === next) return;
  isServerWaking = next;
  wakingListeners.forEach((listener) => listener(next));
}

function markRequestStart() {
  inFlightCount += 1;
  if (inFlightCount === 1 && wakingTimer === null) {
    wakingTimer = setTimeout(() => {
      if (inFlightCount > 0) {
        emitWaking(true);
      }
    }, 3500);
  }
}

function markRequestEnd() {
  inFlightCount = Math.max(0, inFlightCount - 1);
  if (inFlightCount === 0) {
    if (wakingTimer !== null) {
      clearTimeout(wakingTimer);
      wakingTimer = null;
    }
    emitWaking(false);
  }
}

export function subscribeServerWaking(listener: WakingListener): () => void {
  wakingListeners.add(listener);
  listener(isServerWaking);
  return () => {
    wakingListeners.delete(listener);
  };
}

export const apiClient = axios.create({
  baseURL,
  timeout: 65000,
  withCredentials: true,
  headers: {
    Accept: 'application/json',
  },
});

apiClient.interceptors.request.use(
  (config) => {
    markRequestStart();
    return config;
  },
  (error) => {
    markRequestEnd();
    return Promise.reject(error);
  }
);

apiClient.interceptors.response.use(
  (response) => {
    markRequestEnd();
    return response;
  },
  (error) => {
    markRequestEnd();
    return Promise.reject(error);
  }
);

export function extractApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { detail?: string; error?: string } | undefined;
    if (typeof data?.detail === 'string' && data.detail.trim()) {
      return data.detail;
    }
    if (error.code === 'ECONNABORTED') {
      return 'The request timed out while waiting for the server. Free-tier hosts can take up to a minute to wake up — please retry.';
    }
    if (!error.response) {
      return 'Cannot reach the PrivacyLens backend API. Please wait a moment and retry.';
    }
    return `Request failed with status ${error.response.status}.`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return 'An unexpected error occurred.';
}
