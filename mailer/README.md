# mailer

Microservicio de correo (Express + TypeScript + Zod) que envuelve Brevo (SMTP) y
replica la API del `service-mailer` (NestJS) de referencia del equipo. Usado
internamente por `backend` y `celery-worker` — no está expuesto al público.

## Desarrollo local

```bash
npm install
npm run dev     # tsx watch, ```

Variables de entorno esperadas (ver `.env.dev` en la raíz del proyecto):

| Variable            | Descripción                                             |
|---------------------|-----------------------------------------------------------|
| `PORT`              | Puerto HTTP (`3000` por defecto)                          |
| `MAIL_HOST`         | Host SMTP                                                  |
| `MAIL_PORT`         | Puerto SMTP                                                |
| `MAIL_USERNAME`     | Usuario/login SMTP                                         |
| `MAIL_PASSWORD`     | SMTP key                                                    |
| `MAIL_ENCRYPTION`   | `tls` o `ssl`                                               |
| `MAIL_FROM_ADDRESS` | Remitente por defecto (login-alert)                        |
| `MAIL_FROM_NAME`    | Nombre remitente por defecto (login-alert)                 |
| `MAILER_API_KEY`    | Clave que deben enviar los clientes en el header `mailer-api-key` |
| `ALLOWED_ORIGINS`   | Orígenes permitidos por CORS, separados por comas          |

## Build / producción

```bash
npm run build    # compila TS -> dist/ y copia las plantillas .hbs
npm start        # node dist/server.js
```

El `Dockerfile` hace este build en un stage separado (`build`) y copia solo
`dist/` + `node_modules` de producción a la imagen final.

## Pruebas

```bash
npm test
```

Vitest + Supertest. `nodemailer` va mockeado (`vi.mock('../../src/lib/transporter.js')`)
para no depender de una conexión SMTP real.

## API

Todas las rutas de correo requieren el header `mailer-api-key: <MAILER_API_KEY>`.
`GET /health` es pública.

| Método | Ruta                       | Body                                                                                          |
|--------|----------------------------|-------------------------------------------------------------------------------------------------|
| GET    | `/health`                  | —                                                                                                |
| POST   | `/mailer/welcome`          | `{ email, name }`                                                                                |
| POST   | `/mailer/code`             | `{ email, code }` (`code` es **número**, no string)                                             |
| POST   | `/mailer/login-alert`      | `{ email, name, when, ip, userAgent }`                                                          |
| POST   | `/mailer/collaboration`    | `{ email, name, represent, collaboration, idea, social?, observations? }`                       |
| POST   | `/mailer/sale-course`      | `{ customerName, customerEmail, courses: [{ name, image, price }], total, paymentMethod }`      |
| POST   | `/mailer/presential-course`| `{ customerName, customerEmail, courseBanner, courseName, courseDate, courseHour, locationLink, location, benefits }` |

Respuesta de éxito: `200 { "message": "Email sent successfully", "code": 200 }`.
Errores: `401` (api key inválida/ausente), `400` (payload inválido, con detalle de
Zod), `502` (falló el envío SMTP, p. ej. credenciales de Brevo inválidas).

## Estructura

```
src/
├── app.ts                 # construye la app de Express (usado también en tests)
├── server.ts               # arranca el servidor (app.listen)
├── config/env.ts           # variables de entorno centralizadas
├── lib/
│   ├── transporter.ts      # cliente nodemailer (Brevo SMTP)
│   └── templates.ts        # compila y cachea las plantillas .hbs
├── mailer/
│   ├── mailer.routes.ts    # rutas -> middleware -> controller
│   ├── mailer.controller.ts
│   ├── mailer.service.ts   # arma el mensaje y llama al transporter
│   └── schemas/            # validación Zod por tipo de correo
├── middlewares/
│   ├── auth.middleware.ts  # valida el header mailer-api-key
│   └── validate.middleware.ts
└── templates/               # plantillas Handlebars (.hbs)
```

## Agregar un nuevo tipo de correo

1. Agregar la plantilla `.hbs` en `src/templates/`.
2. Crear el schema Zod en `src/mailer/schemas/`.
3. Agregar la función de envío en `mailer.service.ts`.
4. Exponer el handler en `mailer.controller.ts` y la ruta en `mailer.routes.ts`.
5. Agregar pruebas en `test/` (schema + ruta con Supertest).
