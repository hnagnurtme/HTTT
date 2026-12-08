import { isAxiosError } from 'axios';
import { frappeClient } from './frappe-client';
import type { FrappeDocRecord, FrappeDocTypeMeta, FrappeLinkOption } from '@/types/frappe.types';

export type FrappeFilter = [string, string, string | number | boolean | string[]];

export interface ListDocsParams {
  fields: string[];
  filters?: FrappeFilter[];
  orFilters?: FrappeFilter[];
  limitStart?: number;
  pageLength?: number;
  orderBy?: string;
}

export function extractFrappeError(error: unknown, fallback = 'Thao tác thất bại. Vui lòng thử lại.'): string {
  if (!isAxiosError(error)) {
    return error instanceof Error ? error.message : fallback;
  }
  const data = error.response?.data as
    | { _server_messages?: string; exception?: string; message?: string }
    | undefined;
  if (data?._server_messages) {
    try {
      const list = JSON.parse(data._server_messages) as string[];
      const parsed = list.map((raw) => {
        try {
          const item = JSON.parse(raw) as { message?: string };
          return (item.message ?? raw).replace(/<[^>]+>/g, '');
        } catch {
          return raw;
        }
      });
      if (parsed.length > 0) return parsed.join(' ');
    } catch {
      /* ignore parse failure */
    }
  }
  if (data?.message && typeof data.message === 'string') return data.message;
  if (data?.exception && typeof data.exception === 'string') {
    const parts = data.exception.split(':');
    return parts.slice(1).join(':').trim() || data.exception;
  }
  return fallback;
}

export const doctypeApi = {
  async getMeta(doctype: string): Promise<FrappeDocTypeMeta> {
    const res = await frappeClient.get<{ docs: FrappeDocTypeMeta[] }>('/api/method/frappe.desk.form.load.getdoctype', {
      params: { doctype },
    });
    const doc = res.data?.docs?.find((d) => d.name === doctype) ?? res.data?.docs?.[0];
    if (!doc) {
      throw new Error(`DocType ${doctype} not found`);
    }
    return doc;
  },

  async list(doctype: string, params: ListDocsParams): Promise<FrappeDocRecord[]> {
    const res = await frappeClient.get<{ data: FrappeDocRecord[] }>(`/api/resource/${encodeURIComponent(doctype)}`, {
      params: {
        fields: JSON.stringify(params.fields),
        filters: params.filters && params.filters.length > 0 ? JSON.stringify(params.filters) : undefined,
        or_filters: params.orFilters && params.orFilters.length > 0 ? JSON.stringify(params.orFilters) : undefined,
        limit_start: params.limitStart ?? 0,
        limit_page_length: params.pageLength ?? 25,
        order_by: params.orderBy ?? 'modified desc',
      },
    });
    return res.data?.data ?? [];
  },

  async count(doctype: string, filters?: FrappeFilter[], orFilters?: FrappeFilter[]): Promise<number> {
    if (orFilters && orFilters.length > 0) {
      // frappe.client.get_count does not accept or_filters consistently; fallback to counting fetched names up to 500
      const rows = await this.list(doctype, {
        fields: ['name'],
        filters,
        orFilters,
        limitStart: 0,
        pageLength: 500,
      });
      return rows.length;
    }
    const res = await frappeClient.get<{ message: number }>('/api/method/frappe.client.get_count', {
      params: {
        doctype,
        filters: filters && filters.length > 0 ? JSON.stringify(filters) : undefined,
      },
    });
    return Number(res.data?.message ?? 0);
  },

  async get(doctype: string, name: string): Promise<FrappeDocRecord> {
    const res = await frappeClient.get<{ data: FrappeDocRecord }>(
      `/api/resource/${encodeURIComponent(doctype)}/${encodeURIComponent(name)}`,
    );
    return res.data.data;
  },

  async create(doctype: string, payload: Record<string, unknown>): Promise<FrappeDocRecord> {
    const res = await frappeClient.post<{ data: FrappeDocRecord }>(`/api/resource/${encodeURIComponent(doctype)}`, payload);
    return res.data.data;
  },

  async update(doctype: string, name: string, payload: Record<string, unknown>): Promise<FrappeDocRecord> {
    const res = await frappeClient.put<{ data: FrappeDocRecord }>(
      `/api/resource/${encodeURIComponent(doctype)}/${encodeURIComponent(name)}`,
      payload,
    );
    return res.data.data;
  },

  async remove(doctype: string, name: string): Promise<void> {
    await frappeClient.delete(`/api/resource/${encodeURIComponent(doctype)}/${encodeURIComponent(name)}`);
  },

  async submit(doc: FrappeDocRecord & { doctype: string }): Promise<FrappeDocRecord> {
    const res = await frappeClient.post<{ message: FrappeDocRecord }>('/api/method/frappe.client.submit', { doc });
    return res.data.message;
  },

  async uploadFile(
    file: File,
    options?: { isPrivate?: boolean; doctype?: string; docname?: string; fieldname?: string },
  ): Promise<{ file_url: string; file_name: string; is_private: number }> {
    const formData = new FormData();
    formData.append('file', file, file.name);
    formData.append('is_private', options?.isPrivate === false ? '0' : '1');
    if (options?.doctype) formData.append('doctype', options.doctype);
    if (options?.docname) formData.append('docname', options.docname);
    if (options?.fieldname) formData.append('fieldname', options.fieldname);

    const res = await frappeClient.post<{
      message: { file_url: string; file_name: string; is_private: number };
    }>('/api/method/upload_file', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data.message;
  },

  async cancel(doctype: string, name: string): Promise<FrappeDocRecord> {
    const res = await frappeClient.post<{ message: FrappeDocRecord }>('/api/method/frappe.client.cancel', {
      doctype,
      name,
    });
    return res.data.message;
  },

  async searchLink(doctype: string, txt = ''): Promise<FrappeLinkOption[]> {
    try {
      const res = await frappeClient.get<{ message?: FrappeLinkOption[]; results?: FrappeLinkOption[] }>(
        '/api/method/frappe.desk.search.search_link',
        {
          params: {
            doctype,
            txt,
            page_length: 25,
          },
        },
      );
      const list = res.data?.message ?? res.data?.results ?? [];
      if (Array.isArray(list) && list.length > 0) {
        return list;
      }
    } catch {
      // Fallback to /api/resource list below
    }

    try {
      const filters: FrappeFilter[] = txt.trim() ? [['name', 'like', `%${txt.trim()}%`]] : [];
      const rows = await this.list(doctype, {
        fields: ['name'],
        filters,
        limitStart: 0,
        pageLength: 25,
      });
      return rows.map((r) => ({ value: r.name, description: '' }));
    } catch {
      return [];
    }
  },
};
