import { describe, expect, it } from 'vitest';
import { accessGrantedSchema } from '../../src/mailer/schemas/access-granted.schema.js';

describe('accessGrantedSchema', () => {
  const valid = {
    email: 'user@example.com',
    name: 'Test User',
    courseName: 'Facebook Ads',
    modality: 'standard',
  };

  it('acepta un payload completo', () => {
    expect(accessGrantedSchema.safeParse(valid).success).toBe(true);
  });

  it.each(['email', 'name', 'courseName', 'modality'])('rechaza cuando falta %s', (field) => {
    const { [field]: _omit, ...rest } = valid as Record<string, string>;
    expect(accessGrantedSchema.safeParse(rest).success).toBe(false);
  });
});
