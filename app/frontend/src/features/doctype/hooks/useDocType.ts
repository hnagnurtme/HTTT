import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { doctypeApi, type FrappeFilter } from '@/api/doctype.api';
import type { FrappeDocRecord } from '@/types/frappe.types';

export function useDocTypeMeta(doctype: string) {
  return useQuery({
    queryKey: ['doctype-meta', doctype],
    queryFn: () => doctypeApi.getMeta(doctype),
    staleTime: 60_000,
  });
}

export function useDocList(
  doctype: string,
  params: {
    fields: string[];
    filters?: FrappeFilter[];
    orFilters?: FrappeFilter[];
    page: number;
    pageSize: number;
    enabled?: boolean;
  },
) {
  const limitStart = Math.max(0, (params.page - 1) * params.pageSize);
  return useQuery({
    queryKey: ['doctype-list', doctype, params.fields, params.filters, params.orFilters, limitStart, params.pageSize],
    queryFn: async () => {
      const [rows, total] = await Promise.all([
        doctypeApi.list(doctype, {
          fields: params.fields,
          filters: params.filters,
          orFilters: params.orFilters,
          limitStart,
          pageLength: params.pageSize,
        }),
        doctypeApi.count(doctype, params.filters, params.orFilters),
      ]);
      return { rows, total };
    },
    enabled: params.enabled ?? true,
    placeholderData: keepPreviousData,
  });
}

export function useDocDetail(doctype: string, name: string | null) {
  return useQuery({
    queryKey: ['doctype-detail', doctype, name],
    queryFn: () => doctypeApi.get(doctype, name!),
    enabled: Boolean(name),
  });
}

export function useLinkSearch(linkDoctype: string | undefined, txt: string, enabled: boolean) {
  return useQuery({
    queryKey: ['doctype-link-search', linkDoctype, txt],
    queryFn: () => doctypeApi.searchLink(linkDoctype!, txt),
    enabled: Boolean(linkDoctype) && enabled,
    staleTime: 30_000,
  });
}

export function useDocMutations(doctype: string) {
  const qc = useQueryClient();
  const invalidate = () => {
    void qc.invalidateQueries({ queryKey: ['doctype-list', doctype] });
    void qc.invalidateQueries({ queryKey: ['doctype-detail', doctype] });
  };

  const createMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) => doctypeApi.create(doctype, payload),
    onSuccess: invalidate,
  });

  const updateMutation = useMutation({
    mutationFn: ({ name, payload }: { name: string; payload: Record<string, unknown> }) => doctypeApi.update(doctype, name, payload),
    onSuccess: invalidate,
  });

  const deleteMutation = useMutation({
    mutationFn: (name: string) => doctypeApi.remove(doctype, name),
    onSuccess: invalidate,
  });

  const submitMutation = useMutation({
    mutationFn: (doc: FrappeDocRecord) => doctypeApi.submit({ ...doc, doctype }),
    onSuccess: invalidate,
  });

  return { createMutation, updateMutation, deleteMutation, submitMutation };
}
