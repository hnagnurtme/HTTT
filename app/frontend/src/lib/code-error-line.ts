/**
 * The line a sandbox error names. QuickJS stacks end in `<file>:<line>:<col>` (`at encodeDownlink
 * (script.js:12:5)`); the first such pair wins. Undefined when the message carries none.
 */
export function errorLineOf(messages: (string | undefined | null)[]): number | undefined {
  for (const m of messages) {
    const hit = m ? /:(\d+):(\d+)/.exec(m) : null;
    if (hit) return Number(hit[1]);
  }
  return undefined;
}
