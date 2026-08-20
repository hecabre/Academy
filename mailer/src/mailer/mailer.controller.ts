import type { Request, Response } from 'express';
import * as mailerService from './mailer.service.js';
import type { AccessExpiringBody } from './schemas/access-expiring.schema.js';
import type { AccessGrantedBody } from './schemas/access-granted.schema.js';
import type { CourseUpdatedBody } from './schemas/course-updated.schema.js';
import type { LiveSessionReminderBody } from './schemas/live-session-reminder.schema.js';
import type { LoginAlertBody } from './schemas/login-alert.schema.js';
import type { PresentialCourseBody } from './schemas/presential-course.schema.js';
import type { SaleCourseBody } from './schemas/sale-course.schema.js';
import type { WelcomeBody } from './schemas/welcome.schema.js';
import type { CodeBody } from './schemas/code.schema.js';

async function handle(res: Response, action: () => Promise<void>) {
  try {
    await action();
    return res.json({ message: 'Email sent successfully', code: 200 });
  } catch (error) {
    console.error('Error sending email:', (error as Error).message);
    return res.status(502).json({ error: 'No se pudo enviar el correo' });
  }
}

export async function sendWelcomeEmail(req: Request, res: Response) {
  const { email, name } = req.body as WelcomeBody;
  return handle(res, () => mailerService.sendWelcomeEmail(email, name));
}

export async function sendVerificationCode(req: Request, res: Response) {
  const { email, code } = req.body as CodeBody;
  return handle(res, () => mailerService.sendVerificationCode(email, code));
}

export async function sendSaleMail(req: Request, res: Response) {
  const body = req.body as SaleCourseBody;
  return handle(res, () => mailerService.sendSaleMail(body));
}

export async function sendPresentialCourseMail(req: Request, res: Response) {
  const body = req.body as PresentialCourseBody;
  return handle(res, () => mailerService.sendPresentialCourseMail(body));
}

export async function sendLoginAlertEmail(req: Request, res: Response) {
  const body = req.body as LoginAlertBody;
  return handle(res, () => mailerService.sendLoginAlertEmail(body));
}

export async function sendLiveSessionReminderEmail(req: Request, res: Response) {
  const body = req.body as LiveSessionReminderBody;
  return handle(res, () => mailerService.sendLiveSessionReminderEmail(body));
}

export async function sendAccessGrantedEmail(req: Request, res: Response) {
  const body = req.body as AccessGrantedBody;
  return handle(res, () => mailerService.sendAccessGrantedEmail(body));
}

export async function sendCourseUpdatedEmail(req: Request, res: Response) {
  const body = req.body as CourseUpdatedBody;
  return handle(res, () => mailerService.sendCourseUpdatedEmail(body));
}

export async function sendAccessExpiringEmail(req: Request, res: Response) {
  const body = req.body as AccessExpiringBody;
  return handle(res, () => mailerService.sendAccessExpiringEmail(body));
}
