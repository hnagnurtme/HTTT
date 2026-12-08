import { useChartPalette } from './chart-palette';
import { EChartsBase } from './echarts-base';
import type { LineChartProps } from './line-chart';
import { buildLineOption, lineKeyboard, mainSeriesId } from './line-option';

/** ECharts drawing of `LineChart`; loaded on demand with the library. */
export default function LinePlot(props: LineChartProps) {
  const palette = useChartPalette();
  const option = buildLineOption(props, palette);
  return (
    <EChartsBase
      option={option} height={props.height ?? 180} keyboard={lineKeyboard(option, mainSeriesId(props.series))}
      inputKey={JSON.stringify([props.series, props.unit, props.reference, props.fromZero, props.bucket, props.isZoomable, props.window])}
    />
  );
}
