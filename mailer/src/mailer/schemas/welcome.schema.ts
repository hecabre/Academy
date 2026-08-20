import { z } from 'zod';

export const welcomeSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1),
});

export type WelcomeBody = z.infer<typeof welcomeSchema>;
