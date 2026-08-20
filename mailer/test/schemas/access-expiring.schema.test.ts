import { describe, expect, it } from 'vitest';
import { accessExpiringSchema } from '../../src/mailer/schemas/access-expiring.schema.js';

describe('accessExpiringSchema', () => {
  const valid = {
    email: 'user@example.com',
    name: 'Test User',
    courseName: 'Facebook Ads',
    expiresAt: '12/03/2026',
    daysLeft: 7,
  };

  it('acepta un payload completo', () => {
    expect(accessExpiringSchema.safeParse(valid).success).toBe(true);
  });

  it.each(['email', 'name', 'courseName', 'expiresAt'])('rechaza cuando falta %s', (field) => {
    const { [field]: _omit, ...rest } = valid as Record<string, unknown>;
    expect(accessExpiringSchema.safeParse(rest).success).toBe(false);
  });

  it('rechaza daysLeft no positivo', () => {
    expect(accessExpiringSchema.safeParse({ ...valid, daysLeft: 0 }).success).toBe(false);
  });

  it('rechaza daysLeft faltante', () => {
    const { daysLeft: _omit, ...rest } = valid;
    expect(accessExpiringSchema.safeParse(rest).success).toBe(false);
  });
});
