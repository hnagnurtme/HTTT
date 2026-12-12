import { describe, expect, it } from 'vitest';
import { resolvePermissions } from './useDocType';

describe('resolvePermissions (P3-5)', () => {
  it('maps the server answer', () => {
    expect(resolvePermissions({ create: false, write: true, delete: false }, { isError: false })).toEqual({
      canCreate: false,
      canWrite: true,
      canDelete: false,
    });
  });
  it('hides mutating controls while loading', () => {
    expect(resolvePermissions(undefined, { isError: false })).toEqual({ canCreate: false, canWrite: false, canDelete: false });
  });
  it('fails open to the previous behaviour when the check errors (server still enforces)', () => {
    expect(resolvePermissions(undefined, { isError: true })).toEqual({ canCreate: true, canWrite: true, canDelete: true });
  });
});
