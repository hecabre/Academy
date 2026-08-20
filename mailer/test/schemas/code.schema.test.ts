import { describe, expect, it } from 'vitest';
import { codeSchema } from '../../src/mailer/schemas/code.schema.js';

describe('codeSchema', () => {
  it('acepta un email válido y un código entero', () => {
    const result = codeSchema.safeParse({ email: 'user@example.com', code: 482913 });
    expect(result.success).toBe(true);
  });

  it('rechaza un email inválido', () => {
    const result = codeSchema.safeParse({ email: 'not-an-email', code: 482913 });
    expect(result.success).toBe(false);
  });

  it('rechaza un código que no es entero', () => {
    const result = codeSchema.safeParse({ email: 'user@example.com', code: 4.5 });
    expect(result.success).toBe(false);
  });

  it('rechaza cuando falta el código', () => {
    const result = codeSchema.safeParse({ email: 'user@example.com' });
    expect(result.success).toBe(false);
  });
});
