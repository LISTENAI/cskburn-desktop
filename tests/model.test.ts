import { describe, expect, it } from 'vitest';
import { MODELS, normalizeModelName, resolveFlashOffset } from '../src/utils/model';

describe('VenusA 芯片选择与 LPK 芯片标签', () => {
  it.each(['venusa', 'VenusA', 'VENUSA', 'csk7', 'CSK7', 'CSK7011'])('%s 识别为 venusa', (tag) => {
    expect(normalizeModelName(tag)).toBe('venusa');
  });

  it('向芯片选择器提供 CSK7 及独立的 Flash 映射', () => {
    expect(MODELS.find(model => model.name === 'venusa')).toMatchObject({
      brandName: 'CSK7',
      flashRegions: [{ base: 0x30000000, size: 128 * 1024 * 1024 }],
    });
  });

  it.each([['venus', 'venus'], ['CSK6011', 'venus'], ['6', 'venus'], ['LS2601', 'arcs'], ['arcs', 'arcs'], ['unknown', null]])('保留 %s 的识别结果', (tag, expected) => {
    expect(normalizeModelName(tag!)).toBe(expected);
  });
});

describe('VenusA Flash 地址转换', () => {
  it.each([[0, 4096, 0], [0x30000000, 4096, 0], [0x30010000, 4096, 0x10000], [0x37fff000, 4096, 0x7fff000]])('转换地址 %i', (addr, size, expected) => {
    expect(resolveFlashOffset(addr, size)).toBe(expected);
  });

  it.each([[0x37fff000, 4097], [0x38000000, 4096]])('拒绝跨界地址或 PSRAM %i', (addr, size) => {
    expect(resolveFlashOffset(addr, size)).toBeNull();
  });
});
