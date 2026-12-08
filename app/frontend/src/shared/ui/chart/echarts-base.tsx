import { BarChart, LineChart } from 'echarts/charts';
import { AxisPointerComponent, DataZoomComponent, GridComponent, MarkAreaComponent, MarkLineComponent, MarkPointComponent, TooltipComponent } from 'echarts/components';
import * as echarts from 'echarts/core';
import { CanvasRenderer } from 'echarts/renderers';
import { useEffect, useRef, type KeyboardEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/utils';

/*
 * The one place that talks to ECharts (ported from RTS `shared/ui/chart/echarts-base.tsx`). Only
 * the pieces the app draws are registered, once, at module load: lines (with the band and the
 * marks hung off them) and bars. Nothing outside shared/ui/chart imports echarts, and this module is
 * reached only through the lazy plots, so the library never lands in the entry chunk.
 */
echarts.use([
  LineChart,
  BarChart,
  GridComponent,
  TooltipComponent,
  AxisPointerComponent,
  // Reference lines, gap shading and the latest-point marker.
  MarkLineComponent,
  MarkAreaComponent,
  MarkPointComponent,
  // The zoom strip under a long history.
  DataZoomComponent,
  CanvasRenderer,
]);

export type EChartsOption = echarts.EChartsCoreOption;

export interface EChartsBaseProps {
  option: EChartsOption;
  height: number;
  /** Arrow keys walk this series' points and show the tooltip: the plot is reachable without a mouse. */
  keyboard?: { seriesIndex: number; dataIndices: number[] };
  /**
   * Serialised inputs the option was built from. Formatters are closures that JSON drops, so a
   * change of unit, label or note would otherwise look like no change at all.
   */
  inputKey?: string;
  className?: string;
}

export function EChartsBase({ option, height, keyboard, inputKey = '', className }: EChartsBaseProps) {
  const { t } = useTranslation();
  const host = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  const applied = useRef('');
  const focused = useRef(-1);

  useEffect(() => {
    const element = host.current;
    if (!element) return;
    const instance = echarts.init(element, undefined, { renderer: 'canvas' });
    chart.current = instance;
    // The host is a grid/flex child whose width is known only after layout.
    const observer = new ResizeObserver(() => instance.resize());
    observer.observe(element);
    return () => {
      observer.disconnect();
      instance.dispose();
      chart.current = null;
      applied.current = '';
    };
  }, []);

  useEffect(() => {
    const instance = chart.current;
    if (!instance) return;
    // A parent re-render (a poll, a sibling's state) builds an equal option; setting it again
    // would reset the zoom the reader chose. The option plus the inputs behind its formatters is
    // the identity: JSON alone cannot see a closure change.
    const key = `${JSON.stringify(option)}|${inputKey}`;
    if (key === applied.current) return;
    applied.current = key;
    focused.current = -1;
    // notMerge: the option is always built whole, so nothing from the last one may linger.
    instance.setOption(option, { notMerge: true });
  }, [option, inputKey]);

  const onKeyDown = (event: KeyboardEvent) => {
    const instance = chart.current;
    if (!instance || !keyboard || keyboard.dataIndices.length === 0) return;
    const step = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : event.key === 'End' ? Infinity : event.key === 'Home' ? -Infinity : 0;
    if (!step) return;
    event.preventDefault();
    const count = keyboard.dataIndices.length;
    const start = focused.current < 0 && step < 0 ? count : focused.current;
    const next = Math.min(count - 1, Math.max(0, start + step));
    focused.current = next;
    instance.dispatchAction({ type: 'showTip', seriesIndex: keyboard.seriesIndex, dataIndex: keyboard.dataIndices[next] });
  };

  return (
    <div
      ref={host}
      tabIndex={keyboard ? 0 : undefined}
      aria-label={keyboard ? t('Dùng phím mũi tên để xem từng giá trị') : undefined}
      onKeyDown={onKeyDown}
      onBlur={() => { focused.current = -1; chart.current?.dispatchAction({ type: 'hideTip' }); }}
      style={{ height }}
      className={cn('w-full rounded-inner outline-none focus-visible:ring-3 focus-visible:ring-ring', className)}
    />
  );
}
