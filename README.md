# StockSync Inventory Management

StockSync is a Python/Streamlit inventory application. It runs as a single server-rendered app and supports either local JSON inventory storage or shared inventory state in Supabase. It does not currently have a separate React frontend or a REST API.

## Run locally

Install Python 3.9 or later, then open PowerShell in this folder:

```powershell
py -m pip install -r requirements.txt
py bootstrap_admin.py --name "Owner Name" --email owner@company.com
py -m streamlit run app.py
```

The bootstrap command prompts for the initial administrator password without echoing it. It refuses to create an administrator if any user account already exists. There are no default or hardcoded credentials. When `DATABASE_URL` is set, auth and audit tables are created in PostgreSQL; without it, local development uses `backend/manuflow.sqlite3`.

The local-only `.streamlit/secrets.toml` selects local mode. In local mode, authentication, inventory, and audit records use `backend/manuflow.sqlite3`. On the first local startup, the app copies the existing `backend/inventory_data.json` into a new SQLite `inventory_state` table, leaving both the JSON file and any legacy SQLite `app_state` row untouched. If JSON is absent, the old SQLite fallback state is copied instead. SQLite becomes authoritative after that import. Conflicting later edits to the legacy JSON are preserved and reported for manual reconciliation.

## Roles and account management

- **Admin / Owner:** has access to the existing inventory, materials, orders, reports, settings, employee management, and audit-log screens. The existing app's save and delete paths re-check the active administrator on the server.
- **Factory Employee:** can view the stock dashboard, search products, view product categories, and view stock-change history. Product/raw-material edit controls, costs, financial reports, business analytics, and administrator navigation are not exposed.
- New employee accounts are created by an administrator in **Employee Management**. The app generates a temporary password, displays it once, and requires the employee to change it at first sign-in. Admins can deactivate/reactivate employee accounts or issue a new temporary password.
- Passwords use bcrypt hashes. Five failed attempts lock an email account for 15 minutes. Inactive accounts cannot sign in. Forgot-password requests must go through the administrator; there is no public password-reset endpoint.
- **Remember me** extends the idle timeout for the current Streamlit app session from 30 minutes to 12 hours. It does not persist authentication after the browser/app session is closed.
- The previous Google OIDC settings and email allow-list are no longer used for sign-in; account roles are managed in the application database.

## Cloud storage and centralized authentication

The following configuration describes non-staging cloud use. For Render staging, use the isolated configuration in [Render staging configuration](#render-staging-configuration).

Cloud mode shares inventory through the Supabase `app_state` table. User accounts, login lockouts, inventory audit events, and cloud inventory updates use PostgreSQL through `DATABASE_URL`. Local mode uses the existing SQLite database for those records even if a cloud `DATABASE_URL` is also present.

1. Create a Supabase project and run [`supabase/schema.sql`](supabase/schema.sql) in its SQL editor.
2. Set `.streamlit/secrets.toml` to `mode = "cloud"` and provide the Supabase project URL and service-role key under `[supabase]`.
3. Set `DATABASE_URL` in `backend/.env` for local runs, using [`backend/.env.example`](backend/.env.example) as a template. URL-encode special characters in the database password. On Streamlit hosting, add it as `[database].url` in the host's server-side secrets; other hosts can provide it as an environment variable. The application uses SQLAlchemy with the psycopg driver and a bounded connection pool. Never commit or share the real URL.
4. Before switching existing accounts to PostgreSQL, back up `backend/manuflow.sqlite3`, then run this once from the project folder:

   ```powershell
   py migrate_auth_to_postgres.py --confirm-auth-upload
   ```

   The command copies user records (including bcrypt hashes), lockout records, and audit logs in one transaction. It refuses to import into non-empty PostgreSQL auth tables and leaves the SQLite source untouched. It reports record counts for verification.
5. To copy the current local JSON inventory into an empty cloud table, run this only after you have explicitly decided to upload that data:

   ```powershell
   py migrate_inventory.py --confirm-cloud-upload
   ```

   The inventory import refuses to overwrite a cloud table that already contains inventory.
6. Create the initial admin with the bootstrap command only for a new, empty auth database. Existing users should log in with their existing accounts after migration; create or reset employee accounts through the Admin screen.
7. For non-staging hosting, configure `[database].url`, `[app].mode`, and the `[supabase]` values in the host's server-side secret settings. For Render staging, use the staging-specific variables below. All users must access the same deployed app URL.

## Render staging configuration

Staging must use its own Supabase project and is cloud-only. Set these Render environment variables (or configure the matching values in the host's server-side secret manager):

| Variable | Required value |
|---|---|
| `STOCKSYNC_ENV` | `staging` |
| `STOCKSYNC_APP_MODE` | `cloud` |
| `STOCKSYNC_STAGING_PROJECT_REF` | The project reference of the dedicated staging Supabase project |
| `STOCKSYNC_STAGING_DATABASE_URL` | PostgreSQL connection URL for that staging project |
| `STOCKSYNC_STAGING_SUPABASE_URL` | HTTPS project URL for that same staging project |
| `STOCKSYNC_STAGING_SUPABASE_SERVICE_ROLE_KEY` | Server-side service-role key for that staging project |
| `STOCKSYNC_STAGING_SSLROOTCERT` | Optional path to a mounted trusted CA certificate file |

Staging accepts the staging-prefixed database and Supabase settings only; it does not fall back to `DATABASE_URL`, `[database].url`, generic Supabase settings, SQLite, or JSON. The PostgreSQL URL must explicitly include `sslmode=verify-full`; weaker modes and additional URL query parameters are rejected. The engine also explicitly passes `sslmode=verify-full` to psycopg so a connection argument cannot weaken the URL setting. Optionally mount a trusted CA certificate file and set `STOCKSYNC_STAGING_SSLROOTCERT` to its path (or `[staging].sslrootcert` in Streamlit secrets). Without it, libpq uses its default root certificate file; if certificate verification cannot succeed, the connection fails rather than falling back to weaker TLS. The Supabase API URL must be exactly the configured project's HTTPS root URL. The database URL accepts Supabase direct connections (`db.<project-ref>.supabase.co:5432`, user `postgres`), the documented dedicated pooler (`db.<project-ref>.supabase.co:6543`, user `postgres`), and shared session/transaction poolers (`aws-<index>-<region>.pooler.supabase.com` on 5432/6543 with a project-qualified username such as `postgres.<project-ref>` or `<role>.<project-ref>`). Automatic Psycopg prepared statements are disabled only for shared transaction-pooler URLs on port 6543; they remain enabled for direct, session-pooler, and dedicated-pooler connections. These checks run before database schema initialization. Missing or inconsistent settings stop startup before authentication or inventory initialization. Set `STOCKSYNC_ENV` explicitly in Render (`staging` for staging); startup fails if Render is detected and the variable is missing. If using Streamlit secrets for the other values, use `[staging]` keys shown in `.streamlit/secrets.toml.example`.

For local development, leave `STOCKSYNC_ENV` unset or set it to `local`, then select `local` or `cloud` using `STOCKSYNC_APP_MODE` or `[app].mode`. Existing local SQLite/JSON behavior is preserved in local mode. Never commit secrets, paste them into source files, or expose them through browser-side code. Do not copy production credentials into staging; create a dedicated staging database and verify its project reference before entering the settings.

## Security and feature boundaries

This repository currently has no independent HTTP API. The role checks protect the Streamlit server's rendered routes and mutation handlers; they do not represent authorization middleware for a REST API that does not exist. If API endpoints are added later, each must authenticate the caller and enforce roles server-side before accessing inventory. Login lockout is per email address; place an additional network-level rate limit at the reverse proxy in production.

The existing inventory model does not yet include stock transaction records, transfers, approval-based adjustments, storage-location balances, editable category/location tables, or AI counting. Stock history in this release records product/material quantity changes made after audit logging was introduced; it is not a full stock ledger. Existing financial reports and analytics are admin-only.

Inventory changes and their corresponding audit events are committed in one database transaction in both modes. Cloud mode performs the version-checked `app_state` update and audit inserts on the same PostgreSQL connection. Local mode keeps SQLite state and audit rows together in one transaction. The local JSON file is retained as a legacy snapshot after its initial import; conflicting later edits to that file are not imported automatically. The service-role key and database URL must stay server-side; protect them and schedule database backups before production use.

## Tests

```powershell
py -m unittest discover -s tests -v
```

Private local files are excluded by `.gitignore`; do not commit actual secrets, local inventory JSON, or SQLite database files.
