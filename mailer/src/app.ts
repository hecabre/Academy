import cors from 'cors';
import express from 'express';
import { env } from './config/env.js';
import mailerRoutes from './mailer/mailer.routes.js';

export function createApp() {
  const app = express();
  app.use(express.json());
  app.use(
    cors({
      origin: (origin, callback) => {
        if (!origin || env.allowedOrigins.includes(origin)) {
          callback(null, true);
        } else {
          callback(new Error('No autorizado por CORS'));
        }
      },
    }),
  );

  app.get('/health', (_req, res) => {
    res.json({ status: 'ok' });
  });

  app.use('/mailer', mailerRoutes);

  return app;
}
