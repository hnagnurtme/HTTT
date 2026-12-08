import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { BarChart, ChartCard, DonutChart, LineChart } from '.';
import type { LineSeries } from '.';

// The ECharts plots need a canvas jsdom does not have; what they draw is tested through the
// option builders (chart-option.test.ts). Here the plot is a marker.
vi.mock('./line-plot', () => ({ default: () => <div data-testid="line-plot" /> }));
vi.mock('./bar-plot', () => ({ default: () => <div data-testid="bar-plot" /> }));

const fanState: LineSeries[] = [{
  id: 'v', label: 'fan_state',
  points: [{ t: '2026-11-24T08:00:00Z', v: 1, note: 'từ lệnh' }, { t: '2026-11-24T10:00:00Z', v: 0 }],
}];

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('chart states', () => {
  it('shows a chart-shaped skeleton while loading', () => {
    render(<LineChart label="x" series={fanState} isLoading />);
    expect(screen.getByRole('status', { name: 'Đang tải biểu đồ' })).toBeTruthy();
  });

  it('says there is no data instead of drawing a blank plot', () => {
    render(<LineChart label="x" series={[{ id: 'v', label: 'x', points: [{ t: '2026-11-24T08:00:00Z', v: null }] }]} />);
    expect(screen.getByText('Chưa có dữ liệu trong khoảng này')).toBeTruthy();
    expect(screen.queryByRole('img')).toBeNull();
  });

  it('draws a known zero as a reading, not as missing data', async () => {
    render(<BarChart label="x" bars={[{ key: 'a', label: 'a', values: { v: 0 } }]} series={[{ id: 'v', label: 'x' }]} />);
    expect(screen.queryByText('Chưa có dữ liệu trong khoảng này')).toBeNull();
    expect(await screen.findByTestId('bar-plot')).toBeTruthy();
  });

  it('takes its own empty line', () => {
    render(<BarChart label="x" bars={[{ key: 'a', label: 'a', values: { v: null } }]} series={[{ id: 'v', label: 'x' }]} emptyText="Không có cảnh báo nào trong 7 ngày qua" />);
    expect(screen.getByText('Không có cảnh báo nào trong 7 ngày qua')).toBeTruthy();
  });

  it('shows an error with a retry', () => {
    const onRetry = vi.fn();
    render(<BarChart label="x" bars={[]} series={[{ id: 'v', label: 'x' }]} error={new Error('boom')} onRetry={onRetry} />);
    expect(screen.getByText('Không tải được biểu đồ')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Thử lại' }));
    expect(onRetry).toHaveBeenCalledOnce();
  });
});

describe('LineChart', () => {
  it('is an image named by its summary, and loads its plot', async () => {
    render(<LineChart label="fan_state 24 giờ" series={fanState} unit="%" />);
    expect(screen.getByRole('img').getAttribute('aria-label')).toMatch(/^fan_state 24 giờ\. fan_state: thấp nhất 0 %, cao nhất 1 %, gần nhất 0 %/);
    expect(await screen.findByTestId('line-plot')).toBeTruthy();
  });
});

describe('BarChart', () => {
  it('is an image named by its total and highest bar, and loads its plot', async () => {
    const bars = ['20/11', '21/11', '22/11'].map((label, n) => ({ key: label, label, values: { v: n + 1 } }));
    render(<BarChart label="Cảnh báo" bars={bars} series={[{ id: 'v', label: 'Cảnh báo' }]} highlightIndex={2} />);
    expect(screen.getByRole('img', { name: 'Cảnh báo: tổng 6; cao nhất 22/11 với 3' })).toBeTruthy();
    expect(await screen.findByTestId('bar-plot')).toBeTruthy();
  });
});

describe('DonutChart', () => {
  it('lists every segment with its count and names the whole', () => {
    render(
      <DonutChart
        label="Thiết bị theo trạng thái" centre="70%" caption="trực tuyến"
        segments={[{ label: 'Trực tuyến', value: 7, tone: 'ok' }, { label: 'Mất kết nối', value: 2, tone: 'crit' }, { label: 'Chưa có gói tin', value: 1, tone: 'off' }]}
      />,
    );
    expect(screen.getByRole('img', { name: 'Thiết bị theo trạng thái: Trực tuyến 7, Mất kết nối 2, Chưa có gói tin 1; tổng 10' })).toBeTruthy();
    const items = screen.getAllByRole('listitem').map((li) => li.textContent);
    expect(items).toEqual(['Trực tuyến7', 'Mất kết nối2', 'Chưa có gói tin1']);
    expect(screen.getByText('70%')).toBeTruthy();
  });

  it('shows the empty line when every count is zero', () => {
    render(<DonutChart label="x" centre="-" caption="x" segments={[{ label: 'a', value: 0, tone: 'ok' }]} />);
    expect(screen.getByText('Chưa có dữ liệu trong khoảng này')).toBeTruthy();
  });
});

describe('ChartCard', () => {
  it('frames a chart with its title, figures, actions and legend', () => {
    render(
      <ChartCard title="Dữ liệu" actions={<button type="button">24 giờ</button>} figures={[{ label: 'Hiện tại', value: '846 kW' }]} legend={<span>Hôm nay</span>}>
        <div>plot</div>
      </ChartCard>,
    );
    expect(screen.getByRole('heading', { name: 'Dữ liệu' })).toBeTruthy();
    expect(screen.getByText('Hiện tại').nextSibling?.textContent).toBe('846 kW');
    expect(screen.getByRole('button', { name: '24 giờ' })).toBeTruthy();
    expect(screen.getByText('Hôm nay')).toBeTruthy();
  });
});
