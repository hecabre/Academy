import type { Request, Response } from 'express';
import { z } from 'zod';
import { describe, expect, it, vi } from 'vitest';
import { validateBody } from '../../src/middlewares/validate.middleware.js';

const schema = z.object({ name: z.string().min(1) });

function mockRes() {
  const res: Partial<Response> = {};
  res.status = vi.fn().mockReturnValue(res);
  res.json = vi.fn().mockReturnValue(res);
  return res as Response;
}

describe('validateBody', () => {
  it('llama a next() y normaliza req.body cuando el input es válido', () => {
    const req = { body: { name: 'ok' } } as Request;
    const res = mockRes();
    const next = vi.fn();

    validateBody(schema)(req, res, next);

    expect(next).toHaveBeenCalledTimes(1);
    expect(req.body).toEqual({ name: 'ok' });
  });

  it('responde 400 con el detalle cuando el input es inválido', () => {
    const req = { body: {} } as Request;
    const res = mockRes();
    const next = vi.fn();

    validateBody(schema)(req, res, next);

    expect(next).not.toHaveBeenCalled();
    expect(res.status).toHaveBeenCalledWith(400);
    expect(res.json).toHaveBeenCalledWith(
      expect.objectContaining({ error: 'validation_error' }),
    );
  });
});
