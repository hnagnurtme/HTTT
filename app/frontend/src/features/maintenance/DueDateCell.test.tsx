import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { DueDateCell } from './DueDateCell';
import { prioritizeColumn } from './prioritize-column';

afterEach(cleanup);

const today = new Date(2026, 11, 13);

describe('DueDateCell', () => {
  it('hiện ngày và chip Trễ hạn', () => {
    render(<DueDateCell value="2026-12-01" today={today} />);
    expect(screen.getByText('01/12/2026')).toBeTruthy();
    expect(screen.getByText('Trễ hạn')).toBeTruthy();
  });
  it('hiện chip ≤ 15 ngày', () => {
    render(<DueDateCell value="2026-12-20" today={today} />);
    expect(screen.getByText('≤ 15 ngày')).toBeTruthy();
  });
  it('không chip khi đã xong', () => {
    render(<DueDateCell value="2026-12-01" isDone today={today} />);
    expect(screen.queryByText('Trễ hạn')).toBeNull();
  });
});

describe('prioritizeColumn', () => {
  it('đưa cột lên ngay sau cột đầu', () => {
    const cols = [{ id: 'identity' }, { id: 'a' }, { id: 'due' }, { id: 'b' }];
    expect(prioritizeColumn(cols, 'due').map((c) => c.id)).toEqual(['identity', 'due', 'a', 'b']);
    expect(prioritizeColumn(cols, 'missing')).toBe(cols);
  });
});
