/** Toast state, kept outside React so `notify` works from mutation hooks; `<Toaster>` renders it. */
export type ToastTone = 'success' | 'error' | 'info' | 'warning';
export interface ToastMessage { id: string; tone: ToastTone; message: string; title?: string }

const DURATION_MS = 5000;

let toasts: ToastMessage[] = [];
const listeners = new Set<() => void>();
// Monotonic ids: two toasts raised in the same tick cannot collide.
let sequence = 0;

const emit = (next: ToastMessage[]) => { toasts = next; listeners.forEach((l) => l()); };
export const subscribe = (listener: () => void) => { listeners.add(listener); return () => { listeners.delete(listener); }; };
export const snapshot = () => toasts;

export function dismissToast(id: string) {
  emit(toasts.filter((t) => t.id !== id));
}

export function showToast(toast: Omit<ToastMessage, 'id'>) {
  sequence += 1;
  const id = `toast-${sequence}`;
  emit([...toasts, { ...toast, id }]);
  // An error stays until closed: the reader may need longer than 5 s to read or copy it.
  if (toast.tone !== 'error') setTimeout(() => dismissToast(id), DURATION_MS);
  return id;
}
