#!/usr/bin/env node
/**
 * Enforces the mechanical parts of the UI design-system rules (docs/frontend-ui.md; ported from RTS
 * scripts/check-ui-conventions.mjs in plans/261126-1357-ui-system-refactor phase 2).
 *
 * A styling rule that only a reviewer enforces drifts, so each check here reports file:line and the
 * rule it guards. The app is migrated screen by screen, so the check runs against a baseline:
 *
 *   node scripts/check-ui-conventions.mjs                    fail on any violation the baseline does not hold
 *   node scripts/check-ui-conventions.mjs --write-baseline   record today's violations (after fixing some)
 *
 * The baseline counts violations per file and per check. A file may only go down: a new violation
 * fails, and so does a file that now has fewer than recorded, until the baseline is rewritten, so
 * the recorded debt can only shrink. Phase 8 deletes the baseline and every violation fails.
 *
 * A line can opt out with `ui-conventions-allow: <reason>`; the reason is required.
 */
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const APP = join(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = join(APP, 'src');
const BASELINE = join(APP, 'scripts/ui-conventions-baseline.json');

/** Vendor-shaped shadcn/Radix code is exempt; app primitives are not. */
const EXEMPT = [/^src\/components\/ui\//, /^src\/shared\/ui\/_radix\//];

function filesUnder(directory, extensions) {
  const found = [];
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) found.push(...filesUnder(path, extensions));
    else if (extensions.some((extension) => entry.name.endsWith(extension))) found.push(path);
  }
  return found;
}

/** Tailwind's default palette families: index.css removes them, so a use would not even render. */
const PALETTE_FAMILIES =
  'slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose';

export const CHECKS = [
  {
    id: 'A4 hard-coded colour',
    pattern: /\[#[0-9a-fA-F]{3,8}\]|['"]#[0-9a-fA-F]{6}['"]/g,
    hint: 'use a semantic colour token (bg-card, text-muted-foreground, text-danger, ...)',
  },
  {
    id: 'A4 default Tailwind palette',
    pattern: new RegExp(
      String.raw`\b(?:bg|text|border|ring|fill|stroke|from|via|to|divide|outline|shadow|accent|caret|decoration|placeholder)-(?:${PALETTE_FAMILIES})-\d{2,3}\b`,
      'g',
    ),
    hint: 'the default palette does not exist here; use a semantic token',
  },
  {
    id: 'A5 arbitrary length',
    pattern: /-\[-?\d*\.?\d+(?:px|rem|em)\]/g,
    hint: 'use the spacing or type scale, or declare a token in index.css',
  },
  {
    id: 'A5 arbitrary tracking',
    pattern: /\btracking-\[[^\]]+\]/g,
    hint: 'type roles carry their own letter-spacing; use tracking-wide for uppercase labels',
  },
  {
    id: 'A2 radius outside the role scale',
    pattern: /\brounded(?:-[trbl]{1,2})?-(?:sm|md|lg|xl|2xl|3xl|full|\[[^\]]+\])(?![\w-])/g,
    hint: 'use rounded-inner | rounded-control | rounded-well | rounded-surface | rounded-overlay | rounded-pill',
  },
  {
    id: 'B2 type step outside the role scale',
    pattern: /\btext-(?:2xs|xs|sm|base|lg|xl|2xl|3xl|4xl|5xl)(?![\w-])/g,
    hint: 'use text-display | text-title | text-heading | text-body | text-label | text-caption',
  },
  {
    id: 'A2 shadow outside the elevation scale',
    pattern: /\bshadow-(?:sm|md|lg|xl|2xl|\[[^\]]+\])(?![\w-])/g,
    hint: 'use shadow-raised | shadow-floating | shadow-overlay',
  },
  {
    id: 'B4 square icon written as a height/width pair',
    pattern: /\bh-(\d+(?:\.\d+)?) w-\1\b/g,
    hint: 'use size-N',
  },
  {
    id: 'F1 text on a pale tint',
    pattern: /\bbg-(?:success|warning|danger|info|neutral|maint|primary|brand|lime|warn|destructive)-(?:light|soft)\b/g,
    hint: 'no pale-tint boxes or pills (plans/261126-1706-ui-cloudflare-style): Badge status/solid/label, Alert, bg-selected for a highlighted row',
  },
  {
    id: 'F2 gradient outside the login',
    pattern: /\bbg-(?:brand|primary)-gradient\b|\bbg-gradient-to-[trbl]{1,2}\b|\bbg-linear-/g,
    hint: 'buttons and surfaces are flat; the sun gradient is for the login page only (allow it there with a reason)',
  },
  {
    // The shadcn Button stays only as the behaviour layer under components/ui (exempt above).
    id: 'F3 legacy button import',
    pattern: /from ['"]@\/components\/ui\/button['"]/g,
    hint: 'import Button / IconButton from @/shared/ui; outline is the default variant, ghost stays ghost, a filled action is variant="primary"',
  },
  {
    id: 'F4 raw feature button',
    pattern: /<button(?=[\s/>])/g,
    appliesTo: /^src\/features\//,
    hint: 'use Button or IconButton from @/shared/ui',
  },
  {
    id: 'C4 emoji in the interface',
    pattern: /[\u{1F300}-\u{1FAFF}\u{1F000}-\u{1F0FF}\u{2600}-\u{27BF}]|\u{FE0F}/gu,
    hint: 'use a lucide icon plus a colour token; emoji do not follow the theme',
  },
];

/** violations[file][checkId] = [{ line, matches }] */
export function scan(files) {
  const violations = {};
  for (const file of files) {
    const rel = relative(APP, file);
    if (EXEMPT.some((re) => re.test(rel))) continue;
    if (/\.test\.tsx?$/.test(rel)) continue;
    readFileSync(file, 'utf8')
      .split('\n')
      .forEach((text, index) => {
        if (/ui-conventions-allow:\s*\S/.test(text)) return;
        for (const check of CHECKS) {
          if (check.appliesTo && !check.appliesTo.test(rel)) continue;
          const matches = text.match(check.pattern);
          if (!matches) continue;
          ((violations[rel] ??= {})[check.id] ??= []).push({ line: index + 1, matches });
        }
      });
  }
  return violations;
}

function counts(violations) {
  const out = {};
  for (const [file, byCheck] of Object.entries(violations).sort(([a], [b]) => a.localeCompare(b))) {
    out[file] = {};
    for (const [id, hits] of Object.entries(byCheck)) out[file][id] = hits.reduce((n, h) => n + h.matches.length, 0);
  }
  return out;
}

function main() {
  const violations = scan(filesUnder(SRC, ['.ts', '.tsx']));
  const current = counts(violations);
  const total = (c) => Object.values(c).flatMap(Object.values).reduce((a, b) => a + b, 0);

  if (process.argv.includes('--write-baseline')) {
    writeFileSync(BASELINE, `${JSON.stringify(current, null, 2)}\n`);
    console.log(`UI conventions: baseline written, ${total(current)} violation(s) in ${Object.keys(current).length} file(s).`);
    return;
  }

  const baseline = existsSync(BASELINE) ? JSON.parse(readFileSync(BASELINE, 'utf8')) : {};
  const failures = [];
  const shrunk = [];
  const checkIds = new Set([...CHECKS.map((c) => c.id)]);

  for (const file of new Set([...Object.keys(current), ...Object.keys(baseline)])) {
    for (const id of checkIds) {
      const now = current[file]?.[id] ?? 0;
      const allowed = baseline[file]?.[id] ?? 0;
      if (now > allowed) {
        const hint = CHECKS.find((c) => c.id === id).hint;
        const hits = violations[file][id].map((h) => `${file}:${h.line}  ${h.matches.join(', ')}`);
        failures.push(`${id}: ${now} in ${file}, baseline allows ${allowed}\n    ${hint}\n    ${hits.join('\n    ')}`);
      } else if (now < allowed) {
        shrunk.push(`${file}: ${id} ${allowed} -> ${now}`);
      }
    }
  }

  if (failures.length > 0) {
    console.error('UI convention violations (docs/frontend-ui.md):\n');
    console.error(failures.join('\n\n'));
  }
  if (shrunk.length > 0) {
    console.error(`\nFixed since the baseline was written (good), record it with \`pnpm lint:ui --write-baseline\`:\n  ${shrunk.join('\n  ')}`);
  }
  if (failures.length > 0 || shrunk.length > 0) process.exit(1);

  console.log(`UI conventions: no new violations (${total(current)} left in the baseline).`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main();
