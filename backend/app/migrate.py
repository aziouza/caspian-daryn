"""Versioned migrations run with an owner account, never by the HTTP process."""
import os

from .db import Database, SCHEMA

VERSION = 1
CAPABILITIES = {
    "staff": "SELECT",
    "staff_mfa": "SELECT, UPDATE",
    "sessions": "SELECT, INSERT, DELETE",
    "certificates": "SELECT, INSERT, UPDATE",
    "audit_log": "SELECT, INSERT",
    "rate_limits": "SELECT, INSERT, UPDATE, DELETE",
}


def migrate(db):
    if not db.pg:
        raise RuntimeError("Deployment migrations require PostgreSQL")
    from psycopg import sql

    with db.connection() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(5010202026)")
        conn.execute("CREATE TABLE IF NOT EXISTS public.schema_version (version INTEGER PRIMARY KEY)")
        installed = conn.execute("SELECT MAX(version) AS current FROM public.schema_version").fetchone()["current"]
        if installed is not None and installed != VERSION:
            raise RuntimeError("Unexpected installed schema version")
        conn.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC, caspian_app")
        conn.execute("GRANT USAGE ON SCHEMA public TO caspian_app")
        for statement in SCHEMA:
            conn.execute(statement)
        # Also migrate legacy volumes: the old application role owned these tables.
        owner = sql.Identifier(conn.execute("SELECT current_user AS name").fetchone()["name"])
        for name, permissions in CAPABILITIES.items():
            table = sql.Identifier("public", name)
            conn.execute(sql.SQL("ALTER TABLE {} OWNER TO {}").format(table, owner))
            conn.execute(sql.SQL("REVOKE ALL ON TABLE {} FROM PUBLIC, caspian_app").format(table))
            conn.execute(sql.SQL("GRANT {} ON TABLE {} TO caspian_app").format(sql.SQL(permissions), table))
        conn.execute("REVOKE ALL ON TABLE public.schema_version FROM PUBLIC, caspian_app")
        conn.execute("GRANT SELECT ON TABLE public.schema_version TO caspian_app")
        conn.execute("INSERT INTO public.schema_version(version) VALUES (%s) ON CONFLICT DO NOTHING", (VERSION,))


def verify_runtime(db):
    with db.connection() as conn:
        if conn.execute("SHOW server_encoding").fetchone()["server_encoding"] != "UTF8":
            raise RuntimeError("Production database must use UTF8 for multilingual records")
        flags = conn.execute("""SELECT current_user = 'caspian_app' AS runtime,
             has_schema_privilege(current_user,'public','CREATE') AS may_create,
             has_table_privilege(current_user,'public.staff','UPDATE') AS may_modify_staff,
             has_table_privilege(current_user,'public.audit_log','DELETE') AS may_delete_audit,
             EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                     WHERE n.nspname='public' AND pg_has_role(current_user,c.relowner,'USAGE')) AS owns_objects
        """).fetchone()
        if not flags["runtime"] or any(flags[k] for k in ("may_create","may_modify_staff","may_delete_audit","owns_objects")):
            raise RuntimeError("Production database credentials exceed runtime permissions")
        # Check the complete table privilege contract, including inherited/Public grants.
        # A migration or grant drift must fail closed instead of broadening the runtime.
        role = conn.execute("""SELECT rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls AS elevated,
            EXISTS (SELECT 1 FROM pg_auth_members WHERE member=r.oid) AS member_of,
            has_database_privilege(current_user,current_database(),'CREATE') AS may_create_schema
            FROM pg_roles r WHERE rolname=current_user""").fetchone()
        if any(role.values()):
            raise RuntimeError("Production database credentials exceed runtime permissions")
        expected = {**CAPABILITIES, "schema_version": "SELECT"}
        all_privileges = ["SELECT","INSERT","UPDATE","DELETE","TRUNCATE","REFERENCES","TRIGGER"]
        if conn.info.server_version >= 170000:
            all_privileges.append("MAINTAIN")
        for table, allowed in expected.items():
            required=set(allowed.split(", "))
            for privilege in all_privileges:
                granted=conn.execute("SELECT has_table_privilege(current_user,%s,%s) AS allowed",
                    ("public."+table,privilege)).fetchone()["allowed"]
                if bool(granted) != (privilege in required):
                    raise RuntimeError("Production database table grants differ from approved runtime permissions")
        actual = conn.execute("SELECT MAX(version) AS current FROM public.schema_version").fetchone()["current"]
        if actual != VERSION:
            raise RuntimeError("Apply the deployment database migrations first")


if __name__ == "__main__":
    migrate(Database(os.environ["DATABASE_URL"]))
    print("Database migrations and runtime grants complete.")
