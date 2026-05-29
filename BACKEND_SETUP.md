# NAVERA HOTELS Backend Setup

This project uses a Python Flask backend with MySQL storage for rooms, bookings, enquiries, CMS content, offers, amenities, gallery images, and admin login.

## Project Structure

```text
app.py                Flask website and admin panel
init_db.py            Creates MySQL database, tables, and seed data
db.py                 MySQL helper functions
config.py             Environment and database config
public/               Static HTML pages
static/css/           Website styling
static/js/            Website JavaScript
```

## 1. Install Python Packages

From this folder:

```powershell
pip install -r requirements.txt
```

## 2. Configure MySQL

Create `.env` in this folder. Use the same MySQL values from your working cake website, but set the database name to `navera_hotels`:

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=navera_hotels
```

You can also use:

```env
MYSQL_URL=mysql://root:your_mysql_password@127.0.0.1:3306/navera_hotels
```

Do not share `.env` publicly.

## 3. Create Database and Tables

Make sure MySQL is running, then run:

```powershell
python init_db.py
```

This creates the database if needed, creates tables, and seeds sample NAVERA HOTELS content.

## 4. Start The Server

Run this from the project folder, same style as the Cake Theory site:

```powershell
python app.py
```

Then open:

```text
http://localhost:5000
```

## Admin

```text
http://localhost:5000/admin
http://localhost:5000/admin.html
```

Default login:

```text
username: admin
password: admin123
```

Change this password before using the site seriously.

## Railway Notes

Set these environment variables in Railway. If Railway gives you `MYSQL_URL`, you can use only that. If it gives separate values, the app supports both Railway-style names and local names.

```text
MYSQL_URL=

or

MYSQLHOST=
MYSQLPORT=
MYSQLUSER=
MYSQLPASSWORD=
MYSQLDATABASE=

or

MYSQL_HOST=
MYSQL_PORT=
MYSQL_USER=
MYSQL_PASSWORD=
MYSQL_DATABASE=
```

Railway can run the app with:

```text
python app.py
```

After connecting the MySQL service, run this once in Railway or from a terminal pointed at the Railway database:

```text
python init_db.py
```

## Razorpay-style Payment Save

This follows the same lightweight pattern as the Cake Theory project. After a frontend Razorpay payment succeeds, send the payment id to:

```text
POST /api/bookings/pay
```

JSON body:

```json
{
  "booking_id": 1,
  "payment_id": "pay_xxxxx"
}
```

The backend marks the booking as `approved`, sets `payment_status` to `paid`, and stores the Razorpay payment id.
