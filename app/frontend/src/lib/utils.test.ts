import { describe, expect, it } from 'vitest';
import { cn } from './utils';

describe('cn with the role scales', () => {
  it('keeps a type role next to a text colour', () => {
    expect(cn('text-label text-muted-foreground')).toBe('text-label text-muted-foreground');
    expect(cn('text-caption text-danger')).toBe('text-caption text-danger');
  });

  it('lets a later type role win over an earlier one', () => {
    expect(cn('text-body', 'text-caption')).toBe('text-caption');
  });

  it('resolves conflicts inside the radius and elevation roles', () => {
    expect(cn('rounded-control', 'rounded-surface')).toBe('rounded-surface');
    expect(cn('shadow-raised', 'shadow-overlay')).toBe('shadow-overlay');
  });

  it('still resolves colour conflicts between semantic tokens', () => {
    expect(cn('text-danger', 'text-success')).toBe('text-success');
    expect(cn('bg-card', 'bg-muted')).toBe('bg-muted');
  });

  it('lets a later height token win over an earlier one', () => {
    expect(cn('h-field px-3', 'h-control')).toBe('px-3 h-control');
    expect(cn('size-control', 'size-control-sm')).toBe('size-control-sm');
  });
});
