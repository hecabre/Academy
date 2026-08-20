import { describe, expect, it } from 'vitest';
import { liveSessionReminderSchema } from '../../src/mailer/schemas/live-session-reminder.schema.js';

describe('liveSessionReminderSchema', () => {
  const valid = {
    email: 'user@example.com',
    name: 'Test User',
    courseName: 'Facebook Ads',
    localDate: '05/03/2026',
    localTime: '13:00',
    timezoneLabel: 'America/Bogota',
  };

  it('acepta un payload completo', () => {
    expect(liveSessionReminderSchema.safeParse(valid).success).toBe(true);
  });

  it.each(['email', 'name', 'courseName', 'localDate', 'localTime', 'timezoneLabel'])(
    'rechaza cuando falta %s',
    (field) => {
      const { [field]: _omit, ...rest } = valid as Record<string, string>;
      expect(liveSessionReminderSchema.safeParse(rest).success).toBe(false);
    },
  );
});
