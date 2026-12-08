import { buildBarOption } from './bar-option';
import type { BarChartProps } from './bar-chart';
import { useChartPalette } from './chart-palette';
import { EChartsBase } from './echarts-base';

/** ECharts drawing of `BarChart`; loaded on demand with the library. */
export default function BarPlot(props: BarChartProps) {
  const palette = useChartPalette();
  return (
    <EChartsBase option={buildBarOption(props, palette)} height={props.height ?? 180} keyboard={{ seriesIndex: 0, dataIndices: props.bars.map((_, index) => index) }}
      inputKey={JSON.stringify([props.bars, props.series, props.unit, props.reference, props.highlightIndex])}
    />
  );
}
