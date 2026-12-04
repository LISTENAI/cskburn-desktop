import { beforeEach, expect, it, vi } from 'vitest';

const mock = vi.hoisted(() => ({
  sidecar: vi.fn(),
  stdout: undefined as undefined | ((data: Uint8Array) => void),
  close: undefined as undefined | ((result: { code: number; signal: null }) => Promise<void>),
}));
vi.mock('@tauri-apps/plugin-shell', () => ({ Command: { sidecar: mock.sidecar } }));
import { cskburn, CSKBurnUnnormalExitError } from '../src/utils/cskburn';

beforeEach(() => {
  mock.sidecar.mockReset();
  mock.sidecar.mockReturnValue({
    stdout: { on: (_event: string, callback: typeof mock.stdout) => { mock.stdout = callback; } },
    stderr: { on: vi.fn() },
    once: (event: string, callback: typeof mock.close) => { if (event === 'close') mock.close = callback; },
    spawn: vi.fn().mockResolvedValue({ kill: vi.fn() }),
  });
});

it('Venusa 烧录参数及 v1.32 日志驱动完整进度、校验与结束回调', async () => {
  const handlers = {
    onChipId: vi.fn(), onFlashId: vi.fn(), onPartition: vi.fn(), onProgress: vi.fn(),
    onWrote: vi.fn(), onVerified: vi.fn(), onResetting: vi.fn(), onFinished: vi.fn(),
    onWaitingForDevice: vi.fn(), onEnteringUpdateMode: vi.fn(),
  };
  const result = cskburn('/dev/test', 1500000, 'venusa', ['--verify-all', '0x0', '/tmp/app.bin'], handlers);
  expect(mock.sidecar).toHaveBeenCalledWith('cskburn-cli/cskburn', [
    '-s', '/dev/test', '-b', '1500000', '--chip', 'venusa', '--verbose', '--chip-id',
    '--probe-timeout', '1000', '--reset-attempts', '2', '--reset-delay', '100',
    '--verify-all', '0x0', '/tmp/app.bin',
  ], { encoding: 'raw' });
  for (const line of [
    'Waiting for device...', 'Entering update mode...',
    'chip-id: 01A02B81320D0B38', 'flash-id: 852018', 'Detected flash size: 16 MB',
    'Burning partition 1/1... (0x00000000, 4.00 KB)', '4.00 KB / 4.00 KB',
    'Writing took 0.10s', 'md5 (0x00000000-0x00001000): ddd496a3d932f39fe91b9e01c989af8e',
    'Resetting...', 'Finished',
  ]) mock.stdout!(new TextEncoder().encode(line));
  await mock.close!({ code: 0, signal: null });
  await expect(result).resolves.toMatchObject({ code: 0 });
  expect(handlers.onChipId).toHaveBeenCalledWith('01A02B81320D0B38');
  expect(handlers.onFlashId).toHaveBeenCalledWith('852018', 16 * 1024 * 1024);
  expect(handlers.onPartition).toHaveBeenCalledWith(0, 1, 0);
  expect(handlers.onProgress).toHaveBeenCalledWith(0, 1);
  expect(handlers.onWrote).toHaveBeenCalledWith(0);
  expect(handlers.onVerified).toHaveBeenCalledWith(0, 'ddd496a3d932f39fe91b9e01c989af8e');
  for (const event of ['onWaitingForDevice', 'onEnteringUpdateMode', 'onResetting', 'onFinished'] as const) {
    expect(handlers[event]).toHaveBeenCalledOnce();
  }
});

it('保留新版本结构化错误码且不报告成功', async () => {
  const onFinished = vi.fn();
  const result = cskburn('/dev/test', 1500000, 'venusa', [], { onFinished });
  const rejected = expect(result).rejects.toMatchObject({
    name: CSKBurnUnnormalExitError.name, code: 1, errorCode: 'E_TIMEOUT', message: 'Device timed out',
  });
  mock.stdout!(new TextEncoder().encode('ERROR [E_TIMEOUT]: Device timed out'));
  await mock.close!({ code: 1, signal: null });
  await rejected;
  expect(onFinished).not.toHaveBeenCalled();
});
