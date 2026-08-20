from django.db import migrations

# Sin FK real hacia users_user: el trigger nunca debe fallar por una
# violación de constraint, y una fila de auditoría debe sobrevivir aunque
# la cuenta que hizo el cambio se borre después.
CREATE_TABLE_SQL = """
CREATE TABLE audit_log (
    id BIGSERIAL PRIMARY KEY,
    table_name TEXT NOT NULL,
    operation TEXT NOT NULL,
    row_id TEXT NOT NULL,
    changed_by_id BIGINT NULL,
    new_data JSONB NULL,
    old_data JSONB NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX audit_log_table_row_idx ON audit_log (table_name, row_id);
CREATE INDEX audit_log_changed_at_idx ON audit_log (changed_at DESC);
"""

DROP_TABLE_SQL = "DROP TABLE IF EXISTS audit_log;"

# Una sola función genérica para todas las tablas auditadas — el caso
# especial de users_user (nunca guardar el password, ni su hash) vive
# adentro como una rama condicional por TG_TABLE_NAME, no como una función
# aparte por tabla.
CREATE_FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION audit_log_trigger() RETURNS TRIGGER AS $$
DECLARE
    actor_id BIGINT;
    new_data JSONB;
    old_data JSONB;
    meta JSONB := '{}'::jsonb;
BEGIN
    actor_id := NULLIF(current_setting('audit.user_id', true), '')::bigint;

    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        new_data := to_jsonb(NEW);
    END IF;
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        old_data := to_jsonb(OLD);
    END IF;

    IF TG_TABLE_NAME = 'users_user' THEN
        IF TG_OP = 'UPDATE' AND OLD.password IS DISTINCT FROM NEW.password THEN
            meta := jsonb_build_object('password_changed', true);
        END IF;
        IF new_data IS NOT NULL THEN
            new_data := new_data - 'password';
        END IF;
        IF old_data IS NOT NULL THEN
            old_data := old_data - 'password';
        END IF;
    END IF;

    INSERT INTO audit_log (table_name, operation, row_id, changed_by_id, new_data, old_data, metadata)
    VALUES (
        TG_TABLE_NAME, TG_OP, COALESCE(NEW.id, OLD.id)::text, actor_id, new_data, old_data, meta
    );

    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;
"""

DROP_FUNCTION_SQL = "DROP FUNCTION IF EXISTS audit_log_trigger() CASCADE;"

CREATE_TRIGGERS_SQL = """
CREATE TRIGGER users_user_audit
AFTER INSERT OR UPDATE OR DELETE ON users_user
FOR EACH ROW EXECUTE FUNCTION audit_log_trigger();

CREATE TRIGGER courses_course_audit
AFTER INSERT OR UPDATE OR DELETE ON courses_course
FOR EACH ROW EXECUTE FUNCTION audit_log_trigger();
"""

DROP_TRIGGERS_SQL = """
DROP TRIGGER IF EXISTS users_user_audit ON users_user;
DROP TRIGGER IF EXISTS courses_course_audit ON courses_course;
"""


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('users', '0004_user_timezone'),
        ('courses', '0008_course_deleted_at'),
    ]

    operations = [
        migrations.RunSQL(CREATE_TABLE_SQL, reverse_sql=DROP_TABLE_SQL),
        migrations.RunSQL(CREATE_FUNCTION_SQL, reverse_sql=DROP_FUNCTION_SQL),
        migrations.RunSQL(CREATE_TRIGGERS_SQL, reverse_sql=DROP_TRIGGERS_SQL),
    ]
