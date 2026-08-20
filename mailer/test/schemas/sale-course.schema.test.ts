import { describe, expect, it } from 'vitest';
import { saleCourseSchema } from '../../src/mailer/schemas/sale-course.schema.js';

describe('saleCourseSchema', () => {
  it('acepta un payload de venta válido', () => {
    const result = saleCourseSchema.safeParse({
      customerName: 'Jane Doe',
      customerEmail: 'jane@example.com',
      courses: [{ name: 'Curso 1', image: 'http://x/1.png', price: '100' }],
      total: '100',
      paymentMethod: 'card',
    });
    expect(result.success).toBe(true);
  });

  it('rechaza un arreglo de cursos vacío', () => {
    const result = saleCourseSchema.safeParse({
      customerName: 'Jane Doe',
      customerEmail: 'jane@example.com',
      courses: [],
      total: '100',
      paymentMethod: 'card',
    });
    expect(result.success).toBe(false);
  });

  it('rechaza un curso al que le faltan campos obligatorios', () => {
    const result = saleCourseSchema.safeParse({
      customerName: 'Jane Doe',
      customerEmail: 'jane@example.com',
      courses: [{ name: 'Curso 1' }],
      total: '100',
      paymentMethod: 'card',
    });
    expect(result.success).toBe(false);
  });
});
