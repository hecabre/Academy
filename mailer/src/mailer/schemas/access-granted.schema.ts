import { z } from 'zod';

export const accessGrantedSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1),
  courseName: z.string().min(1),
  modality: z.string().min(1),
});

export type AccessGrantedBody = z.infer<typeof accessGrantedSchema>;
