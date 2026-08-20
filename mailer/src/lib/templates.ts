import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import Handlebars from 'handlebars';

const __dirname = dirname(fileURLToPath(import.meta.url));
const TEMPLATES_DIR = join(__dirname, '..', 'templates');

const compiled = new Map<string, Handlebars.TemplateDelegate>();

function getTemplate(name: string): Handlebars.TemplateDelegate {
  const cached = compiled.get(name);
  if (cached) return cached;

  const source = readFileSync(join(TEMPLATES_DIR, `${name}.hbs`), 'utf-8');
  const template = Handlebars.compile(source, { strict: true });
  compiled.set(name, template);
  return template;
}

export function renderTemplate(name: string, context: Record<string, unknown>): string {
  return getTemplate(name)(context);
}
