import { useEffect, useState, type CSSProperties, type RefObject } from 'react';

/** Below this the workspace would be too cramped to work in; the page scrolls as usual instead. */
const MIN_HEIGHT = 420;
const DESKTOP = '(min-width: 768px)';

/**
 * Size that makes an element end at the bottom edge of the scrolling `main`, so the page itself stops
 * scrolling: what sits above it (page header, tabs) stays in view and the element scrolls its own
 * parts. Measured from the element's place in `main`, not the viewport, so a scrolled page gives the
 * same answer. Undefined on phones and while measuring, which leaves the normal page flow.
 */
export function useFillMain(ref: RefObject<HTMLElement | null>): CSSProperties | undefined {
  const [style, setStyle] = useState<CSSProperties>();
  useEffect(() => {
    const el = ref.current;
    const main = el?.closest('main');
    if (!el || !main) return;
    const desktop = window.matchMedia(DESKTOP);
    const measure = () => {
      if (!desktop.matches) return setStyle(undefined);
      const top = el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop;
      const padBottom = parseFloat(getComputedStyle(main).paddingBottom) || 0;
      // It runs down over the page's bottom padding, which a negative margin takes back, so its
      // footer sits on the bottom edge of the screen.
      setStyle({ height: Math.max(MIN_HEIGHT, Math.floor(main.clientHeight - top)), marginBottom: -padBottom });
    };
    measure();
    // The header above can wrap or load later; the window can resize.
    const observer = new ResizeObserver(measure);
    observer.observe(main);
    if (main.firstElementChild) observer.observe(main.firstElementChild);
    desktop.addEventListener('change', measure);
    return () => { observer.disconnect(); desktop.removeEventListener('change', measure); };
  }, [ref]);
  return style;
}
