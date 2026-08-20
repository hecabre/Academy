import request from 'supertest';
import { beforeEach, describe, expect, it, vi } from 'vitest';

process.env.MAILER_API_KEY = 'test-api-key';
process.env.MAIL_FROM_ADDRESS = 'academy@dentarios.com.mx';
process.env.MAIL_FROM_NAME = 'Academy by Dentarios';

vi.mock('../../src/lib/transporter.js', () => ({
  transporter: { sendMail: vi.fn().mockResolvedValue(undefined) },
}));

const { createApp } = await import('../../src/app.js');
const { transporter } = await import('../../src/lib/transporter.js');

const app = createApp();
const API_KEY_HEADER = 'mailer-api-key';

describe('GET /health', () => {
  it('es público y responde ok', async () => {
    const res = await request(app).get('/health');
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ status: 'ok' });
  });
});

describe('POST /mailer/code', () => {
  beforeEach(() => {
    vi.mocked(transporter.sendMail).mockClear();
  });

  it('rechaza peticiones sin la api key', async () => {
    const res = await request(app).post('/mailer/code').send({ email: 'a@a.com', code: 123456 });
    expect(res.status).toBe(401);
  });

  it('rechaza un payload inválido', async () => {
    const res = await request(app)
      .post('/mailer/code')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'not-an-email' });

    expect(res.status).toBe(400);
    expect(transporter.sendMail).not.toHaveBeenCalled();
  });

  it('envía el correo para un payload válido', async () => {
    const res = await request(app)
      .post('/mailer/code')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'user@example.com', code: 482913 });

    expect(res.status).toBe(200);
    expect(res.body).toEqual({ message: 'Email sent successfully', code: 200 });
    expect(transporter.sendMail).toHaveBeenCalledTimes(1);
    const call = vi.mocked(transporter.sendMail).mock.calls[0][0];
    expect(call.to).toBe('user@example.com');
    expect(call.html).toContain('482913');
  });

  it('responde 502 cuando falla el envío', async () => {
    vi.mocked(transporter.sendMail).mockRejectedValueOnce(new Error('smtp down'));

    const res = await request(app)
      .post('/mailer/code')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'user@example.com', code: 482913 });

    expect(res.status).toBe(502);
  });
});

describe('POST /mailer/login-alert', () => {
  beforeEach(() => {
    vi.mocked(transporter.sendMail).mockClear();
  });

  it('envía el correo de alerta de login para un payload válido', async () => {
    const res = await request(app)
      .post('/mailer/login-alert')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({
        email: 'user@example.com',
        name: 'Test User',
        when: '2026-01-01 00:00:00 UTC',
        ip: '1.2.3.4',
        userAgent: 'vitest-agent',
      });

    expect(res.status).toBe(200);
    expect(transporter.sendMail).toHaveBeenCalledTimes(1);
  });
});

describe('POST /mailer/live-session-reminder', () => {
  beforeEach(() => {
    vi.mocked(transporter.sendMail).mockClear();
  });

  it('envía el recordatorio con la hora local del destinatario', async () => {
    const res = await request(app)
      .post('/mailer/live-session-reminder')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({
        email: 'user@example.com',
        name: 'Test User',
        courseName: 'Facebook Ads',
        localDate: '05/03/2026',
        localTime: '13:00',
        timezoneLabel: 'America/Bogota',
      });

    expect(res.status).toBe(200);
    expect(transporter.sendMail).toHaveBeenCalledTimes(1);
    const call = vi.mocked(transporter.sendMail).mock.calls[0][0];
    expect(call.to).toBe('user@example.com');
    expect(call.html).toContain('13:00');
    expect(call.html).toContain('America/Bogota');
  });

  it('rechaza un payload inválido', async () => {
    const res = await request(app)
      .post('/mailer/live-session-reminder')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'not-an-email' });

    expect(res.status).toBe(400);
    expect(transporter.sendMail).not.toHaveBeenCalled();
  });
});

describe('POST /mailer/access-granted', () => {
  beforeEach(() => {
    vi.mocked(transporter.sendMail).mockClear();
  });

  it('envía el correo de acceso habilitado para un payload válido', async () => {
    const res = await request(app)
      .post('/mailer/access-granted')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'user@example.com', name: 'Test User', courseName: 'Facebook Ads', modality: 'standard' });

    expect(res.status).toBe(200);
    expect(transporter.sendMail).toHaveBeenCalledTimes(1);
    const call = vi.mocked(transporter.sendMail).mock.calls[0][0];
    expect(call.to).toBe('user@example.com');
    expect(call.html).toContain('Facebook Ads');
  });

  it('rechaza un payload inválido', async () => {
    const res = await request(app)
      .post('/mailer/access-granted')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'not-an-email' });

    expect(res.status).toBe(400);
    expect(transporter.sendMail).not.toHaveBeenCalled();
  });
});

describe('POST /mailer/course-updated', () => {
  beforeEach(() => {
    vi.mocked(transporter.sendMail).mockClear();
  });

  it('envía el aviso de actualización para un payload válido', async () => {
    const res = await request(app)
      .post('/mailer/course-updated')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({
        email: 'user@example.com',
        name: 'Test User',
        courseName: 'Facebook Ads',
        changeSummary: 'Se actualizó el video de la lección "Intro".',
      });

    expect(res.status).toBe(200);
    expect(transporter.sendMail).toHaveBeenCalledTimes(1);
    const call = vi.mocked(transporter.sendMail).mock.calls[0][0];
    expect(call.html).toContain('Se actualizó el video');
  });

  it('rechaza un payload inválido', async () => {
    const res = await request(app)
      .post('/mailer/course-updated')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'not-an-email' });

    expect(res.status).toBe(400);
    expect(transporter.sendMail).not.toHaveBeenCalled();
  });
});

describe('POST /mailer/access-expiring', () => {
  beforeEach(() => {
    vi.mocked(transporter.sendMail).mockClear();
  });

  it('envía el aviso de vencimiento para un payload válido', async () => {
    const res = await request(app)
      .post('/mailer/access-expiring')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({
        email: 'user@example.com',
        name: 'Test User',
        courseName: 'Facebook Ads',
        expiresAt: '12/03/2026',
        daysLeft: 7,
      });

    expect(res.status).toBe(200);
    expect(transporter.sendMail).toHaveBeenCalledTimes(1);
    const call = vi.mocked(transporter.sendMail).mock.calls[0][0];
    expect(call.html).toContain('12/03/2026');
  });

  it('rechaza un payload inválido', async () => {
    const res = await request(app)
      .post('/mailer/access-expiring')
      .set(API_KEY_HEADER, 'test-api-key')
      .send({ email: 'not-an-email' });

    expect(res.status).toBe(400);
    expect(transporter.sendMail).not.toHaveBeenCalled();
  });
});
