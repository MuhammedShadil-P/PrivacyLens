import { useQuery } from '@tanstack/react-query';
import {
  fetchAnalyses,
  fetchAnalysisDetail,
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

export function useApps(params?: { q?: string; category?: string }) {
  return useQuery({
    queryKey: ['apps', params?.q ?? '', params?.category ?? 'All'],
    queryFn: () =>
      fetchApps({
        q: params?.q || undefined,
        category: params?.category && params.category !== 'All' ? params.category : undefined,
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
  });
}

export function useUploads() {
  return useQuery({
    queryKey: ['uploads'],
    queryFn: fetchUploads,
  });
}

export function usePlatformSettings() {
  return useQuery({
    queryKey: ['settings'],
    queryFn: fetchSettings,
  });
}
