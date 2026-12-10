# DriveFlex Prestige

Flask vehicle-rental website backed by TiDB Cloud (MySQL-compatible). Vehicle cards, filters, hub names, and vehicle detail pages read their values from TiDB; the application does not show hard-coded fleet data when the database is unavailable.

## Code is separated by purpose

- **Database upload:** `database/schema.sql` — tables for the website, four pickup hubs, and 19 initial vehicles with lower daily rates.
- **Website:** `app.py`, `db.py`, `templates/`, and `static/`.
- **Configuration:** copy `.env.example` to `.env`, then fill in your TiDB connection values. Do not upload `.env` to GitHub.

## TiDB Cloud setup

1. Create a TiDB Cloud cluster and a database user with permission to create tables and read/write the selected database.
2. Get the cluster's SQL host, port, user, and password from TiDB Cloud. Serverless clusters commonly use port `4000`.
3. Download the TiDB CA certificate from the cluster's connection instructions and set `DB_SSL_CA` to its local path. Certificate and hostname verification are enabled when this value is set.
4. Open `database/schema.sql` in TiDB Cloud's SQL editor, select the target cluster, and run it against a **new/empty database**. The script creates `driveflex_prestige`, tables, hubs, and starter vehicles. Do not rerun it on a live database as a schema-upgrade process.
5. Copy `.env.example` to `.env`. Fill in `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, and `DB_SSL_CA`. Set `SECRET_KEY` to a long random secret. Set `SESSION_COOKIE_SECURE=1` when using HTTPS.

The starter vehicle rates are INR 9,000–25,000 per day. Vehicle attributes and these rates are database records; edit them in TiDB to update what the website displays.

## Create your first administrator

1. Start the website and register an account from the **Apply for Membership** page.
2. In TiDB, grant admin role only to your own registered email:

   ```sql
   USE driveflex_prestige;
   UPDATE users
   SET role = 'admin'
   WHERE email = 'your-admin-email@example.com';
   ```

3. Sign out and sign back in. The application reloads the account role from TiDB on each request.

All accounts are stored in TiDB. Login state uses Flask's signed session cookie; passwords are stored as Werkzeug password hashes. There are no built-in demo credentials.

## Run the website locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your TiDB details and secret.
python app.py
```

Open `http://127.0.0.1:5000`. Keep `SESSION_COOKIE_SECURE=0` for local HTTP; enable it only behind HTTPS.

## Publish website code to GitHub

Upload the website source and the SQL separately in the same repository:

```text
app.py
db.py
requirements.txt
templates/
static/
database/schema.sql
README.md
.env.example
```

Do not upload `.env`, `.venv/`, uploaded KYC documents, or database credentials. The existing `.gitignore` excludes these local/private files. To publish from this folder, create a GitHub repository, then use its provided remote URL:

```powershell
git init
git add app.py db.py requirements.txt templates static database/schema.sql README.md .env.example .gitignore
git commit -m "Connect DriveFlex to TiDB"
git branch -M main
git remote add origin https://github.com/YOUR-USER/YOUR-REPOSITORY.git
git push -u origin main
```

## Payments and deployment

The demo payment endpoint is not a real payment gateway. Do not accept real payments or identity documents in production until a gateway, verified payment callbacks, CSRF protection, secure document storage, HTTPS, and deployment-grade monitoring are configured. Run Flask behind a production WSGI server rather than the built-in development server.
