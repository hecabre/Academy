import { z } from 'zod';

export const courseSchema = z.object({
  name: z.string().min(1),
  image: z.string().min(1),
  price: z.string().min(1),
});

export const saleCourseSchema = z.object({
  customerName: z.string().min(1),
  customerEmail: z.string().email(),
  courses: z.array(courseSchema).min(1),
  total: z.string().min(1),
  paymentMethod: z.string().min(1),
});

export type SaleCourseBody = z.infer<typeof saleCourseSchema>;
