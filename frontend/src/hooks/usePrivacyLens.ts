import { useQuery } from '@tanstack/react-query';
import {
  fetchAnalyses,
  fetchAnalysisDetail,
  fetchAnalysisStatus,
  fetchApps,
  fetchHealth,
  fetchSettings,
  fetchUploads,
} from '@/services/privacylensApi';

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30000,
    retry: 1,
  });
}

export function useApps(params?: { q?: string; category?: string; source?: string; include_demo?: boolean }) {
  return useQuery({
    queryKey: [
      'apps',
      params?.q ?? '',
      params?.category ?? 'All',
      params?.source ?? 'all',
      Boolean(params?.include_demo),
    ],
    queryFn: () =>
      fetchApps({
        q: params?.q || undefined,
        category: params?.category && params.category !== 'All' ? params.category : undefined,
        source: params?.source && params.source !== 'all' ? params.source : undefined,
        include_demo: Boolean(params?.include_demo),
      }),
  });
}

export function useAnalyses() {
  return useQuery({
    queryKey: ['analyses'],
    queryFn: () => fetchAnalyses(),
  });
}

export function useAnalysisDetail(analysisId?: string) {
  return useQuery({
    queryKey: ['analysis', analysisId],
    queryFn: () => fetchAnalysisDetail(analysisId!),
    enabled: Boolean(analysisId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === 'queued' || status === 'processing' ? 2000 : false;
    },
  });
}

export function useAnalysisStatus(analysisId?: string | null) {
  return useQuery({
    queryKey: ['analysis-status', analysisId],
    queryFn: () => fetchAnalysisStatus(analysisId!),
    enabled: Boolean(analysisId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (!status) return 1500;
      return status === 'queued' || status === 'processing' ? 1500 : false;
    },
  });
}

export function useUploads() {
  return useQuery({
    queryKey: ['uploads'],
    queryFn: fetchUploads,
    refetchInterval: (query) => {
      const hasActive = query.state.data?.items.some(
        (item) => item.analysis_status === 'queued' || item.analysis_status === 'processing'
      );
      return hasActive ? 2500 : false;
    },
  });
}

export function usePlatformSettings() {
  return useQuery({
    queryKey: ['settings'],
    queryFn: fetchSettings,
  });
}
