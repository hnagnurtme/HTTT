import { frappeClient } from './frappe-client';

export interface StructuredCardItem {
  label: string;
  value: string;
}

export interface StructuredCard {
  evidence_id: string;
  title: string;
  doctype: string;
  name: string;
  route: string;
  items: StructuredCardItem[];
}

export interface ChatCitation {
  id: string;
  label: string;
  doctype: string;
  name: string;
  route: string;
  page?: number | null;
  excerpt?: string;
}

export interface ChatAskResponse {
  session_id: string | null;
  status: 'Success' | 'Refused' | 'Access_Denied' | 'Out_Of_Scope' | 'Fallback' | 'Error';
  source: 'AI_Hybrid' | 'AI_Local' | 'Deterministic_Fallback' | 'Guardrail';
  answer_markdown: string;
  structured_cards: StructuredCard[];
  citations: ChatCitation[];
  tools_called: string[];
  served_by_model: string;
  failover_trace: string[];
  deployment_mode: 'cloud_hybrid' | 'on_premise';
  pii_masked_count: number;
  latency_ms: number;
  footprint_id?: string | null;
}

export interface ChatSessionSummary {
  name: string;
  title: string;
  started_at: string;
  last_message_at: string;
}

export interface ChatSessionMessage {
  role: 'User' | 'Assistant';
  status: ChatAskResponse['status'];
  source: ChatAskResponse['source'];
  served_by_model?: string;
  tools_called?: string[];
  citations?: ChatCitation[];
  structured_cards?: StructuredCard[];
  footprint_id?: string | null;
  latency_ms?: number;
  content: string;
  created_at?: string | null;
}

export interface GatewayTierStatus {
  tier: number;
  provider: string;
  model: string;
  status: 'ACTIVE' | 'STANDBY' | 'COOLDOWN' | 'OFFLINE' | 'UNCONFIGURED';
  cooldown_remaining_s: number;
}

export interface GatewayStatusResponse {
  deployment_mode: 'cloud_hybrid' | 'on_premise';
  lock_on_premise: boolean;
  embedding_provider: string;
  gateway_reachable: boolean;
  ai_chat_enabled: boolean;
  ai_runtime_mode: 'cloud_hybrid' | 'on_premise';
  ai_local_model: string;
  tiers: GatewayTierStatus[];
  user_scope: {
    user: string;
    primary_role: string;
    primary_role_label: string;
    allowed_locations: string[] | null;
    has_land_access: boolean;
    has_asset_access: boolean;
    can_read_maintenance: boolean;
    can_read_lessee_pii: boolean;
  };
}

export const aiChatApi = {
  async ask(params: {
    message: string;
    session_id?: string | null;
    context_doctype?: string | null;
    context_name?: string | null;
  }): Promise<ChatAskResponse> {
    const res = await frappeClient.post<{ message: ChatAskResponse }>('/api/method/paams.ai.chat.ask', params);
    return res.data.message;
  },

  async listSessions(limit = 30): Promise<ChatSessionSummary[]> {
    const res = await frappeClient.get<{ message: ChatSessionSummary[] }>('/api/method/paams.ai.chat.list_sessions', {
      params: { limit },
    });
    return res.data.message ?? [];
  },

  async getSessionMessages(sessionId: string): Promise<{
    session_id: string;
    title: string;
    user: string;
    messages: ChatSessionMessage[];
  }> {
    const res = await frappeClient.get<{
      message: { session_id: string; title: string; user: string; messages: ChatSessionMessage[] };
    }>('/api/method/paams.ai.chat.get_session_messages', {
      params: { session_id: sessionId },
    });
    return res.data.message;
  },

  async deleteSession(sessionId: string): Promise<{ deleted: boolean }> {
    const res = await frappeClient.post<{ message: { deleted: boolean } }>('/api/method/paams.ai.chat.delete_session', {
      session_id: sessionId,
    });
    return res.data.message;
  },

  async getGatewayStatus(): Promise<GatewayStatusResponse> {
    const res = await frappeClient.get<{ message: GatewayStatusResponse }>('/api/method/paams.ai.chat.get_gateway_status');
    return res.data.message;
  },
};
