import { describe, expect, it } from 'vitest';
import { looksLikeHtml, sanitizeRichText } from './rich-text';

describe('sanitizeRichText', () => {
  it('keeps digest formatting', () => {
    const html = '<p>Có <strong>13</strong> việc</p><ul><li><strong>RT-1</strong>: trễ hạn</li></ul>';
    expect(sanitizeRichText(html)).toBe(html);
  });

  it('drops scripts, handlers and unsafe links', () => {
    const out = sanitizeRichText(
      '<p onclick="x()">a<script>alert(1)</script><img src=x onerror="y()"><a href="javascript:z()">b</a></p>',
    );
    expect(out).toBe('<p>a<a>b</a></p>');
  });

  it('unwraps unknown tags but keeps text', () => {
    expect(sanitizeRichText('<font color="red">hi</font>')).toBe('hi');
  });

  it('detects html', () => {
    expect(looksLikeHtml('<p>x</p>')).toBe(true);
    expect(looksLikeHtml('a < b')).toBe(false);
  });
});
