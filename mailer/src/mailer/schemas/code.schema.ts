import { z } from 'zod';

export const codeSchema = z.object({
  email: z.string().email(),
  code: z.number().int(),
});

export type CodeBody = z.infer<typeof codeSchema>;
