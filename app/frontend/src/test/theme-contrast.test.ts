/// <reference types="node" />
import { readFileSync } from 'node:fs';
import { resolve as resolvePath } from 'node:path';
import { describe, expect, it } from 'vitest';

/*
 * WCAG contrast of the semantic text pairs in index.css, in both themes (RTS rule G1, ported in
 * plans/261126-1357-ui-system-refactor phase 1). Reads the stylesheet itself, so a token change that
 * breaks AA fails here before anyone sees it on a screen.
 */

// Read from disk: vitest returns CSS imports (even ?raw) empty, and it runs from app/.
const css = readFileSync(resolvePath(process.cwd(), 'src/index.css'), 'utf8');

function block(selector: string): string {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) throw new Error(`no ${selector} block`);
  return css.slice(start, css.indexOf('\n}', start));
}

function declarations(source: string): Record<string, string> {
  const out: Record<string, string> = {};
  for (const m of source.matchAll(/^\s*(--[\w-]+):\s*([^;]+);/gm)) out[m[1]] = m[2].trim();
  return out;
}

const light = declarations(block(':root'));
const dark = { ...light, ...declarations(block('.dark')) };

function resolve(vars: Record<string, string>, name: string, depth = 0): string {
  const value = vars[name];
  if (value === undefined) throw new Error(`${name} is not defined`);
  if (depth > 10) throw new Error(`${name} does not resolve`);
  const ref = /^var\((--[\w-]+)\)$/.exec(value);
  return ref ? resolve(vars, ref[1], depth + 1) : value;
}

function luminance(hex: string): number {
  const m = /^#([0-9a-f]{6})$/i.exec(hex);
  if (!m) throw new Error(`not a 6-digit hex colour: ${hex}`);
  const [r, g, b] = [0, 2, 4].map((i) => {
    const c = parseInt(m[1].slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function ratio(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const STATUSES = ['success', 'warning', 'danger', 'info', 'neutral', 'maint'] as const;

/** [text, background]: every pair must reach 4.5:1. */
const TEXT_PAIRS: [string, string][] = [
  ['--foreground', '--background'],
  ['--foreground', '--card'],
  ['--foreground', '--muted'],
  ['--foreground-secondary', '--card'],
  ['--muted-foreground', '--background'],
  ['--muted-foreground', '--card'],
  ['--muted-foreground', '--muted'],
  ['--popover-foreground', '--popover'],
  ['--primary-foreground', '--primary'],
  ['--primary-ink', '--card'],
  ['--primary-ink', '--background'],
  ['--primary-ink', '--primary-light'],
  ['--brand-foreground', '--brand-deep'],
  ['--toast-foreground', '--toast'],
  ['--danger-foreground', '--danger-solid-hover'],
  ['--brand-foreground', '--brand'],
  ['--brand-ink', '--card'],
  ['--brand-ink', '--background'],
  ['--brand-light-foreground', '--brand-light'],
  // Chip filter: the chosen chip (background text on a foreground fill) carries its count in that same colour.
  ['--background', '--foreground'],
  ['--highlight-foreground', '--highlight'],
  ['--brand-secondary-foreground', '--brand-secondary'],
  ...STATUSES.flatMap((s): [string, string][] => [
    [`--${s}`, '--card'],
    [`--${s}`, '--background'],
    [`--${s}`, `--${s}-light`],
    [`--${s}-foreground`, `--${s}-solid`],
  ]),
];

describe.each([
  ['light', light],
  ['dark', dark],
])('%s theme contrast', (_theme, vars) => {
  it.each(TEXT_PAIRS)('%s on %s reaches 4.5:1', (text, background) => {
    expect(ratio(resolve(vars, text), resolve(vars, background))).toBeGreaterThanOrEqual(4.5);
  });

  it.each(['--brand-gradient', '--brand-gradient-hover'])('white text on every stop of %s reaches 4.5:1', (name) => {
    const stops = [...resolve(vars, name).matchAll(/(#[0-9a-f]{6}|var\((--[\w-]+)\))/gi)].map((m) => (m[2] ? resolve(vars, m[2]) : m[1]));
    expect(stops.length).toBeGreaterThan(1);
    for (const stop of stops) expect(ratio('#ffffff', stop), stop).toBeGreaterThanOrEqual(4.5);
  });

  it('focus ring reaches 3:1 against the card', () => {
    expect(ratio(resolve(vars, '--ring'), resolve(vars, '--card'))).toBeGreaterThanOrEqual(3);
  });
});

describe('theme layers', () => {
  it('dark overrides the semantic layer only, never a scale step', () => {
    const scale = /^--(slate|night|blue|magenta|green|amber|red|violet|gray|coal|orange|sun)-/;
    expect(Object.keys(declarations(block('.dark'))).filter((name) => scale.test(name))).toEqual([]);
  });
});
