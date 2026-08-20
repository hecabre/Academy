import { z } from 'zod';

export const courseUpdatedSchema = z.object({
  email: z.string().email(),
  name: z.string().min(1),
  courseName: z.string().min(1),
  changeSummary: z.string().min(1),
});

export type CourseUpdatedBody = z.infer<typeof courseUpdatedSchema>;
