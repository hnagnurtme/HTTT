import { render, type RenderOptions } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactElement, ReactNode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { TooltipProvider } from '@/components/ui/tooltip';

/** Router + react-query + Radix TooltipProvider, which most components now expect. */
export function Providers({ children, initialEntries }: { children: ReactNode; initialEntries?: string[] }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return (
    <QueryClientProvider client={client}>
      <TooltipProvider delayDuration={0}>
        <MemoryRouter initialEntries={initialEntries}>{children}</MemoryRouter>
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export const renderWithProviders = (ui: ReactElement, options?: RenderOptions & { initialEntries?: string[] }) =>
  render(ui, { wrapper: ({ children }) => <Providers initialEntries={options?.initialEntries}>{children}</Providers>, ...options });

/** Make `useMediaQuery` answer `matches` for every query (desktop vs phone layouts). */
export const mockViewport = (matches: boolean) => {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: (query: string) => ({
      matches, media: query, onchange: null,
      addListener: () => undefined, removeListener: () => undefined,
      addEventListener: () => undefined, removeEventListener: () => undefined, dispatchEvent: () => false,
    }),
  });
};
