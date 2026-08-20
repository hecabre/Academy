import { z } from 'zod';

export const liveSessionReminderSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1),
  courseName: z.string().min(1),
  localDate: z.string().min(1),
  localTime: z.string().min(1),
  timezoneLabel: z.string().min(1),
});

export type LiveSessionReminderBody = z.infer<typeof liveSessionReminderSchema>;
