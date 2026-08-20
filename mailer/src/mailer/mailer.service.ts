import { env } from '../config/env.js';
import { renderTemplate } from '../lib/templates.js';
import { transporter } from '../lib/transporter.js';
import type { AccessExpiringBody } from './schemas/access-expiring.schema.js';
import type { AccessGrantedBody } from './schemas/access-granted.schema.js';
import type { CourseUpdatedBody } from './schemas/course-updated.schema.js';
import type { LiveSessionReminderBody } from './schemas/live-session-reminder.schema.js';
import type { LoginAlertBody } from './schemas/login-alert.schema.js';
import type { PresentialCourseBody } from './schemas/presential-course.schema.js';
import type { SaleCourseBody } from './schemas/sale-course.schema.js';

const ACADEMY_FROM = `"Academy by dentarios" <academy@dentarios.com.mx>`
const WELCOME_FROM = `"Academy" <hola@dentarios.com.mx>`

export async function sendWelcomeEmail(email: string, name: string): Promise<void> {
  await transporter.sendMail({
    from: WELCOME_FROM,
    to: email,
    subject: 'Welcome to Our Service',
    html: renderTemplate('welcome', { name }),
  });
}

export async function sendVerificationCode(email: string, code: number): Promise<void> {
  await transporter.sendMail({
    from: ACADEMY_FROM,
    to: email,
    subject: `Código de verificación Academy by dentarios ${code}`,
    html: renderTemplate('verification-code', { code }),
  });
}

export async function sendSaleMail(saleData: SaleCourseBody): Promise<void> {
  const year = new Date().getFullYear();

  await transporter.sendMail({
    from: ACADEMY_FROM,
    to: saleData.customerEmail,
    subject: 'Confirmación de compra - Academy by Dentarios',
    html: renderTemplate('sale', {
      customerName: saleData.customerName,
      courses: saleData.courses,
      total: saleData.total,
      paymentMethod: saleData.paymentMethod,
      year,
    }),
  });
}

export async function sendPresentialCourseMail(data: PresentialCourseBody): Promise<void> {
  await transporter.sendMail({
    from: ACADEMY_FROM,
    to: data.customerEmail,
    subject: '🎉 ¡Entrada confirmada! - Academy by dentarios',
    html: renderTemplate('presential-course', {
      customerName: data.customerName,
      courseName: data.courseName,
      courseDate: data.courseDate,
      courseHour: data.courseHour,
      locationLink: data.locationLink,
      location: data.location,
      benefits: data.benefits,
      courseBanner: data.courseBanner,
    }),
  });
}

export async function sendLiveSessionReminderEmail(data: LiveSessionReminderBody): Promise<void> {
  await transporter.sendMail({
    from: ACADEMY_FROM,
    to: data.email,
    subject: `Tu sesión en vivo "${data.courseName}" empieza en 1 hora`,
    html: renderTemplate('live-session-reminder', {
      name: data.name,
      courseName: data.courseName,
      localDate: data.localDate,
      localTime: data.localTime,
      timezoneLabel: data.timezoneLabel,
    }),
  });
}

export async function sendAccessGrantedEmail(data: AccessGrantedBody): Promise<void> {
  await transporter.sendMail({
    from: ACADEMY_FROM,
    to: data.email,
    subject: `Tu acceso a "${data.courseName}" ya está habilitado`,
    html: renderTemplate('access-granted', {
      name: data.name,
      courseName: data.courseName,
      modality: data.modality,
    }),
  });
}

export async function sendCourseUpdatedEmail(data: CourseUpdatedBody): Promise<void> {
  await transporter.sendMail({
    from: ACADEMY_FROM,
    to: data.email,
    subject: `Actualizamos "${data.courseName}"`,
    html: renderTemplate('course-updated', {
      name: data.name,
      courseName: data.courseName,
      changeSummary: data.changeSummary,
    }),
  });
}

export async function sendAccessExpiringEmail(data: AccessExpiringBody): Promise<void> {
  await transporter.sendMail({
    from: ACADEMY_FROM,
    to: data.email,
    subject: `Tu acceso a "${data.courseName}" vence en ${data.daysLeft} día(s)`,
    html: renderTemplate('access-expiring', {
      name: data.name,
      courseName: data.courseName,
      expiresAt: data.expiresAt,
      daysLeft: data.daysLeft,
    }),
  });
}

export async function sendLoginAlertEmail(data: LoginAlertBody): Promise<void> {
  await transporter.sendMail({
    from: env.mail.fromName ? `"${env.mail.fromName}" <${env.mail.fromAddress}>` : ACADEMY_FROM,
    to: data.email,
    subject: 'Nuevo inicio de sesión - Academy by Dentarios',
    html: renderTemplate('login-alert', {
      name: data.name,
      when: data.when,
      ip: data.ip,
      userAgent: data.userAgent,
    }),
  });
}
