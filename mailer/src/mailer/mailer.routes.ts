import { Router } from 'express';
import { requireApiKey } from '../middlewares/auth.middleware.js';
import { validateBody } from '../middlewares/validate.middleware.js';
import * as mailerController from './mailer.controller.js';
import { accessExpiringSchema } from './schemas/access-expiring.schema.js';
import { accessGrantedSchema } from './schemas/access-granted.schema.js';
import { codeSchema } from './schemas/code.schema.js';
import { courseUpdatedSchema } from './schemas/course-updated.schema.js';
import { liveSessionReminderSchema } from './schemas/live-session-reminder.schema.js';
import { loginAlertSchema } from './schemas/login-alert.schema.js';
import { presentialCourseSchema } from './schemas/presential-course.schema.js';
import { saleCourseSchema } from './schemas/sale-course.schema.js';
import { welcomeSchema } from './schemas/welcome.schema.js';

const router = Router();

router.use(requireApiKey);

router.post('/welcome', validateBody(welcomeSchema), mailerController.sendWelcomeEmail);
router.post('/code', validateBody(codeSchema), mailerController.sendVerificationCode);
router.post('/sale-course', validateBody(saleCourseSchema), mailerController.sendSaleMail);
router.post('/presential-course', validateBody(presentialCourseSchema), mailerController.sendPresentialCourseMail);
router.post('/login-alert', validateBody(loginAlertSchema), mailerController.sendLoginAlertEmail);
router.post(
  '/live-session-reminder',
  validateBody(liveSessionReminderSchema),
  mailerController.sendLiveSessionReminderEmail,
);
router.post('/access-granted', validateBody(accessGrantedSchema), mailerController.sendAccessGrantedEmail);
router.post('/course-updated', validateBody(courseUpdatedSchema), mailerController.sendCourseUpdatedEmail);
router.post('/access-expiring', validateBody(accessExpiringSchema), mailerController.sendAccessExpiringEmail);

export default router;
