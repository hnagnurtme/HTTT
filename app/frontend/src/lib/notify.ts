import { showToast } from '@/shared/ui/toast-store';

/**
 * App-wide toasts. Mutation hooks call this instead of a UI component, so they stay free of UI code.
 * The `<Toaster>` lives in main.tsx.
 */
export const notify = {
  success: (text: string) => showToast({ tone: 'success', message: text }),
  /** `description` sits under `text` (e.g. a fixed title over the server's message). */
  error: (text: string, description?: string) =>
    showToast(description ? { tone: 'error', title: text, message: description } : { tone: 'error', message: text }),
  info: (text: string) => showToast({ tone: 'info', message: text }),
  warning: (text: string) => showToast({ tone: 'warning', message: text }),
};
