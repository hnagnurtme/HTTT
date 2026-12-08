import { describe, expect, it } from 'vitest';
import { summarizeBars, summarizeDonut, summarizeLine } from './chart-summary';
import { timeTickFormat } from './chart-format';

describe('chart summaries', () => {
  it('names the range and the latest value of each line', () => {
    const text = summarizeLine('Nhiệt độ 24 giờ', [
      { id: 'v', label: 'Hôm nay', points: [{ t: '2026-11-26T01:00:00', v: 21.5 }, { t: '2026-11-26T02:00:00', v: null }, { t: '2026-11-26T03:00:00', v: 24 }] },
    ], '°C');
    expect(text).toBe('Nhiệt độ 24 giờ. Hôm nay: thấp nhất 21,5 °C, cao nhất 24 °C, gần nhất 24 °C lúc 03:00 26/11, 2 giá trị');
  });

  it('uses the Vietnamese calendar day and the band extrema for a daily bucket', () => {
    const series = [{ id: 'v', label: 'Điện áp', points: [{ t: '2026-11-23T17:00:00Z', v: 3, min: 2, max: 5 }] }];
    expect(summarizeLine('Điện áp', series, 'V', '1d')).toContain('thấp nhất 2 V, cao nhất 5 V, gần nhất 3 V lúc 24/11, 1 giá trị');
  });

  it('says a series without readings has no data', () => {
    expect(summarizeLine('RSSI', [{ id: 'v', label: 'RSSI', points: [{ t: '2026-11-26T01:00:00', v: null }] }])).toBe('RSSI. RSSI: chưa có dữ liệu');
  });

  it('gives the total, the highest bar and, when stacked, each series total', () => {
    const bars = [
      { key: 'a', label: '24/11', values: { c: 1, w: 2 } },
      { key: 'b', label: '25/11', title: 'Thứ ba 25/11', values: { c: 4, w: 0 } },
    ];
    expect(summarizeBars('Cảnh báo 7 ngày', bars, [{ id: 'c', label: 'Nghiêm trọng' }, { id: 'w', label: 'Cảnh báo' }]))
      .toBe('Cảnh báo 7 ngày: tổng 7; cao nhất Thứ ba 25/11 với 4; Nghiêm trọng 5, Cảnh báo 2');
  });

  it('lists every donut segment with its count', () => {
    expect(summarizeDonut('Thiết bị theo trạng thái', [{ label: 'Trực tuyến', value: 7 }, { label: 'Mất kết nối', value: 2 }]))
      .toBe('Thiết bị theo trạng thái: Trực tuyến 7, Mất kết nối 2; tổng 9');
  });

  it('ticks in hours within two days and in dates beyond', () => {
    expect(timeTickFormat(['2026-11-25T00:00:00Z', '2026-11-26T00:00:00Z'])).toBe('HH:mm');
    expect(timeTickFormat(['2026-11-20T00:00:00Z', '2026-11-26T00:00:00Z'])).toBe('DD/MM');
  });
});
