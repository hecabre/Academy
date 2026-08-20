import { z } from 'zod';

export const loginAlertSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1),
  when: z.string().min(1),
  ip: z.string().min(1),
  userAgent: z.string().min(1),
});

export type LoginAlertBody = z.infer<typeof loginAlertSchema>;
