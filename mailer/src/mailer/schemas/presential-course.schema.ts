import { z } from 'zod';

export const presentialCourseSchema = z.object({
  customerName: z.string().min(1),
  customerEmail: z.string().email(),
  courseBanner: z.string().min(1),
  courseName: z.string().min(1),
  courseDate: z.string().min(1),
  courseHour: z.string().min(1),
  locationLink: z.string().min(1),
  location: z.string().min(1),
  benefits: z.string().min(1),
});

export type PresentialCourseBody = z.infer<typeof presentialCourseSchema>;
