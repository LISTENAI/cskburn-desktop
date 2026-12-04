import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const targets = [
  'aarch64-apple-darwin', 'x86_64-apple-darwin',
  'aarch64-unknown-linux-gnu', 'x86_64-unknown-linux-gnu',
  'x86_64-pc-windows-msvc.exe',
];

describe('随应用发布的 cskburn', () => {
  it.each(targets)('%s 包含 VenusA 支持', (target) => {
    const binary = readFileSync(`src-tauri/cskburn-cli/cskburn-${target}`);
    expect(binary.includes(Buffer.from('venusa'))).toBe(true);
    expect(binary.includes(Buffer.from('VenusA (CSK7)'))).toBe(true);
  });

  const target = `${process.arch === 'arm64' ? 'aarch64' : 'x86_64'}-${process.platform === 'darwin' ? 'apple-darwin' : process.platform === 'win32' ? 'pc-windows-msvc.exe' : 'unknown-linux-gnu'}`;
  it('本机 sidecar 的帮助包含 Venusa，版本与升级目标一致', () => {
    const executable = `src-tauri/cskburn-cli/cskburn-${target}`;
    expect(execFileSync(executable, ['--help'], { encoding: 'utf8' })).toContain('venusa: VenusA (CSK7)');
    expect(execFileSync(executable, ['--version'], { encoding: 'utf8' })).toContain('1.32.0-alpha.5');
  });
});
