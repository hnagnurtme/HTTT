import { isAxiosError } from 'axios';
import { frappeClient } from './frappe-client';
import { getDisplayDoctypeLabel } from '@/features/doctype/lib/labels-vi';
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

export interface WorkflowActionsInfo {
  has_workflow: boolean;
  workflow?: string;
  state: string | null;
  actions: { action: string; next_state: string }[];
}

export interface WorkflowApplyResult {
  name: string;
  state: string | null;
  docstatus: number;
}

/** Tên trường (Postgres/Frappe) -> nhãn tiếng Việt cho thông báo trùng; giá trị cụ thể KHÔNG bao giờ được đưa vào thông báo. */
const UNIQUE_FIELD_LABEL_VI: Record<string, string> = {
  cccd: 'Số CCCD',
  cccd_ben_thue: 'Số CCCD',
  spouse_cccd: 'Số CCCD của vợ/chồng',
  email: 'Email',
  username: 'Tên tài khoản',
  policy_code: 'Mã chính sách',
  reference_name: 'Mã tham chiếu',
};

const DOCTYPE_PERM_RE = /does not have doctype access|PermissionError|Not permitted|No permission for|không có quyền/i;
const UNIQUE_RE = /UniqueViolation|UniqueValidationError|duplicate key value|Duplicate entry|DuplicateEntryError/i;

function stripHtml(text: string): string {
  return text.replace(/<[^>]+>/g, '');
}

/** Lấy tên trường vi phạm unique từ thông điệp Postgres/MariaDB nếu có (không lấy giá trị). */
function uniqueFieldLabel(raw: string): string {
  const pg = /Key \(([a-zA-Z0-9_]+)\)=/.exec(raw) ?? /unique constraint "[^"]*?_([a-zA-Z0-9_]+?)_key"/.exec(raw);
  const mysql = /for key '(?:[^'.]*\.)?([a-zA-Z0-9_]+)'/.exec(raw);
  const field = (pg ?? mysql)?.[1];
  return (field && UNIQUE_FIELD_LABEL_VI[field]) || 'Giá trị này';
}

/** Dịch lỗi quyền tiếng Anh của Frappe sang tiếng Việt, giữ tên loại hồ sơ nếu nhận ra được. */
function permissionMessage(raw: string): string {
  const m = /(?:for document|doctype|No permission for)\s+(?:<[^>]+>)?([A-Z][A-Za-z0-9 ]+?)(?:<|\s*$|[,.:])/.exec(raw);
  const doctype = m?.[1]?.trim();
  const label = doctype ? getDisplayDoctypeLabel(doctype) : '';
  return label && label !== doctype
    ? `Bạn không có quyền thực hiện thao tác này trên "${label}".`
    : 'Bạn không có quyền thực hiện thao tác này.';
}

/** Chuyển lỗi gốc (thường tiếng Anh/kỹ thuật) sang thông báo tiếng Việt an toàn; trả null nếu không nhận ra. */
export function translateKnownError(raw: string): string | null {
  if (UNIQUE_RE.test(raw)) return `${uniqueFieldLabel(raw)} đã tồn tại trong hệ thống. Vui lòng kiểm tra lại, không tạo trùng.`;
  if (DOCTYPE_PERM_RE.test(raw)) return permissionMessage(raw);
  return null;
}

export interface DocTypePermissions {
  create: boolean;
  write: boolean;
  delete: boolean;
}

export interface CreatedViolation {
  name: string;
}

export function extractFrappeError(error: unknown, fallback = 'Thao tác thất bại. Vui lòng thử lại.'): string {
  if (!isAxiosError(error)) {
    return error instanceof Error ? error.message : fallback;
  }
  const data = error.response?.data as
    | { _server_messages?: string; exception?: string; exc_type?: string; message?: string }
    | undefined;
  const status = error.response?.status;

  // 1) Lỗi đã biết (trùng khóa, thiếu quyền): xét trên toàn bộ thông điệp thô, không in giá trị nhạy cảm.
  const rawParts = [data?._server_messages, data?.exc_type, data?.exception, typeof data?.message === 'string' ? data.message : '']
    .filter((x): x is string => typeof x === 'string' && x.length > 0)
    .join(' ');
  const known = rawParts ? translateKnownError(stripHtml(rawParts)) : null;
  if (known) return known;
  if (status === 403 && !data?._server_messages) return 'Bạn không có quyền thực hiện thao tác này.';

  if (data?._server_messages) {
    try {
      const list = JSON.parse(data._server_messages) as string[];
      const parsed = list.map((raw) => {
        try {
          const item = JSON.parse(raw) as { message?: string };
          return stripHtml(item.message ?? raw);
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

  async getWorkflowActions(doctype: string, name: string): Promise<WorkflowActionsInfo> {
    const res = await frappeClient.get<{ message: WorkflowActionsInfo }>(
      '/api/method/paams.paams_core.api.get_workflow_actions',
      { params: { doctype, name } },
    );
    return res.data.message;
  },

  async applyWorkflowAction(doctype: string, name: string, action: string): Promise<WorkflowApplyResult> {
    const res = await frappeClient.post<{ message: WorkflowApplyResult }>(
      '/api/method/paams.paams_core.api.apply_workflow_action',
      { doctype, name, action },
    );
    return res.data.message;
  },

  /**
   * Quyền thật của người dùng hiện tại ở mức DocType (frappe.client.has_permission, docname rỗng = mức DocType).
   * Chỉ để ẩn nút trên giao diện; máy chủ vẫn kiểm quyền ở mọi thao tác ghi.
   */
  async getPermissions(doctype: string): Promise<DocTypePermissions> {
    const check = async (permType: 'create' | 'write' | 'delete'): Promise<boolean> => {
      const res = await frappeClient.get<{ message?: { has_permission?: boolean } }>(
        '/api/method/frappe.client.has_permission',
        { params: { doctype, docname: '', perm_type: permType } },
      );
      return res.data?.message?.has_permission === true;
    };
    const [create, write, del] = await Promise.all([check('create'), check('write'), check('delete')]);
    return { create, write, delete: del };
  },

  /** P2-3: tạo hồ sơ xử phạt nháp từ phiếu kiểm tra có phát hiện vi phạm (method whitelist ở backend). */
  async createViolationFromInspection(inspectionName: string): Promise<CreatedViolation> {
    const res = await frappeClient.post<{ message: CreatedViolation }>(
      '/api/method/paams.dat_cong_ich.doctype.paams_land_inspection.paams_land_inspection.create_violation_from_inspection',
      { inspection: inspectionName },
    );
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
