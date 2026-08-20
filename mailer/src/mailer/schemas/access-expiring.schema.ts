import { z } from 'zod';

export const accessExpiringSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1),
  courseName: z.string().min(1),
  expiresAt: z.string().min(1),
  daysLeft: z.number().int().positive(),
});

export type AccessExpiringBody = z.infer<typeof accessExpiringSchema>;
