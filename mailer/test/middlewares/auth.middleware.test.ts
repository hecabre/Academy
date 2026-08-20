import type { Request, Response } from 'express';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../../src/config/env.js', () => ({
  env: { apiKey: 'secret-key' },
}));

const { requireApiKey } = await import('../../src/middlewares/auth.middleware.js');

function mockRes() {
  const res: Partial<Response> = {};
  res.status = vi.fn().mockReturnValue(res);
  res.json = vi.fn().mockReturnValue(res);
  return res as Response;
}

describe('requireApiKey', () => {
  let next: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    next = vi.fn();
  });

  it('rechaza peticiones sin el header', () => {
    const req = { get: () => undefined } as unknown as Request;
    const res = mockRes();

    requireApiKey(req, res, next);

    expect(res.status).toHaveBeenCalledWith(401);
    expect(next).not.toHaveBeenCalled();
  });

  it('rechaza peticiones con la clave incorrecta', () => {
    const req = { get: () => 'wrong-key' } as unknown as Request;
    const res = mockRes();

    requireApiKey(req, res, next);

    expect(res.status).toHaveBeenCalledWith(401);
    expect(next).not.toHaveBeenCalled();
  });

  it('llama a next() cuando la clave coincide', () => {
    const req = { get: () => 'secret-key' } as unknown as Request;
    const res = mockRes();

    requireApiKey(req, res, next);

    expect(next).toHaveBeenCalledTimes(1);
    expect(res.status).not.toHaveBeenCalled();
  });
});
