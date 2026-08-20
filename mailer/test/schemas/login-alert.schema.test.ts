import { describe, expect, it } from 'vitest';
import { loginAlertSchema } from '../../src/mailer/schemas/login-alert.schema.js';

describe('loginAlertSchema', () => {
  const valid = {
    email: 'user@example.com',
    name: 'Test User',
    when: '2026-01-01 00:00:00 UTC',
    ip: '1.2.3.4',
    userAgent: 'vitest-agent',
  };

  it('acepta un payload completo', () => {
    expect(loginAlertSchema.safeParse(valid).success).toBe(true);
  });

  it.each(['email', 'name', 'when', 'ip', 'userAgent'])('rechaza cuando falta %s', (field) => {
    const { [field]: _omit, ...rest } = valid as Record<string, string>;
    expect(loginAlertSchema.safeParse(rest).success).toBe(false);
  });
});
