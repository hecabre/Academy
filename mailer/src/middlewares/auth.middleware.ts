import type { NextFunction, Request, Response } from 'express';
import { env } from '../config/env.js';

export function requireApiKey(req: Request, res: Response, next: NextFunction) {
  const apiKey = req.get('mailer-api-key');

  if (!env.apiKey || apiKey !== env.apiKey) {
    return res.status(401).json({ error: 'unauthorized' });
  }

  return next();
}
