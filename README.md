# NAVERA HOTELS

A Cake Theory-style Flask + MySQL hotel website. Public pages live in `public/`, JavaScript calls Flask API routes, and MySQL stores rooms, bookings, enquiries, CMS content, and admin data.

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and update your MySQL credentials.
4. Create the database in MySQL:

```sql
CREATE DATABASE navera_hotels CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

5. Initialize tables and seed content:

```powershell
python init_db.py
```

6. Run the site:

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

If MySQL shows `Access denied for user 'root'@'localhost'`, update `.env` with your real MySQL username/password, then run `python init_db.py` again. Public pages can show demo content before MySQL is configured, but admin features need the database.

This project also supports the same `MYSQL_URL` style used by your earlier Flask project:

```env
MYSQL_URL=mysql://root:your-password@127.0.0.1:3306/navera_hotels
```

## Admin

Admin URL: `http://127.0.0.1:5000/admin`
Static admin URL: `http://127.0.0.1:5000/admin.html`

Default login:

- Username: `admin`
- Password: `admin123`

Change the default password after first login.
