import { describe, expect, it } from 'vitest';
import { courseUpdatedSchema } from '../../src/mailer/schemas/course-updated.schema.js';

describe('courseUpdatedSchema', () => {
  const valid = {
    email: 'user@example.com',
    name: 'Test User',
    courseName: 'Facebook Ads',
    changeSummary: 'Se actualizó el video de la lección "Intro".',
  };

  it('acepta un payload completo', () => {
    expect(courseUpdatedSchema.safeParse(valid).success).toBe(true);
  });

  it.each(['email', 'name', 'courseName', 'changeSummary'])('rechaza cuando falta %s', (field) => {
    const { [field]: _omit, ...rest } = valid as Record<string, string>;
    expect(courseUpdatedSchema.safeParse(rest).success).toBe(false);
  });
});
