export const env = {
  port: Number(process.env.PORT) || 3000,
  apiKey: process.env.MAILER_API_KEY,
  allowedOrigins: (process.env.ALLOWED_ORIGINS || '').split(',').filter(Boolean),
  mail: {
    host: process.env.MAIL_HOST,
    port: Number(process.env.MAIL_PORT) || 587,
    secure: process.env.MAIL_ENCRYPTION === 'ssl',
    username: process.env.MAIL_USERNAME,
    password: process.env.MAIL_PASSWORD,
    fromAddress: process.env.MAIL_FROM_ADDRESS || 'noreply@dentarios.com.mx',
    fromName: process.env.MAIL_FROM_NAME || 'Academy by Dentarios',
  },
};
