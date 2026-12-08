import { describe, expect, it } from 'vitest';
import { skeletonKindOf } from './page-skeleton-kind';

describe('skeletonKindOf', () => {
  it.each([
    ['/home', 'dashboard'],
    ['/devices', 'list'],
    ['/devices/abc', 'detail'],
    ['/twins/42', 'detail'],
    ['/ingestion/monitor', 'list'],
    ['/api-docs/tag/devices', 'list'],
  ])('%s -> %s', (path, kind) => {
    expect(skeletonKindOf(path)).toBe(kind);
  });
});
