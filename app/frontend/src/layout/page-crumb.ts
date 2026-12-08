import { createContext, useContext, useEffect } from 'react';
import { useLocation } from 'react-router-dom';

export interface PageCrumb { path: string; label: string }

/** Lets a detail page put its own name (a twin, a device) into the document title and the topbar. */
export const PageCrumbContext = createContext<(crumb: PageCrumb | null) => void>(() => undefined);

/**
 * Shows `label` in the title while the calling page is mounted. The crumb carries its page's path:
 * while the next route's chunk loads, React hides the old page without running its cleanup, so the
 * shell shows a crumb only on the path that set it.
 */
export function usePageCrumb(label: string | null | undefined) {
  const setCrumb = useContext(PageCrumbContext);
  const { pathname } = useLocation();
  useEffect(() => {
    setCrumb(label ? { path: pathname, label } : null);
    return () => setCrumb(null);
  }, [label, pathname, setCrumb]);
}
