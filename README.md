# Smart Hyderabad Water Management

A college mini-project prototype built with HTML, CSS, JavaScript, Python Flask and MySQL.

## Features
- Resident registration and login (passwords are hashed)
- Area-wise sample water status
- Water shortage, leakage and quality issue reports
- Tanker request submission and status tracking
- Admin dashboard to verify reports and update tanker requests
- JSON endpoint at `/api/areas` for future map/analytics integration

## Requirements
- Python 3.10+
- MySQL Server 8+
- A modern browser

## Setup (Windows)
1. Install Python and MySQL.
2. Open MySQL Workbench or command line and run `schema.sql`.
3. Open a terminal in this project folder:
   ```bash
   python -m venv venv
   venv\\Scripts\\activate
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and set your MySQL password. Alternatively set environment variables directly:
   ```cmd
   set SECRET_KEY=your-long-random-secret
   set DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost/water_management
   ```
5. Start the app:
   ```bash
   python app.py
   ```
6. Visit `http://127.0.0.1:5000/health` once to confirm the server is running.
7. Visit `http://127.0.0.1:5000/seed` once to create demonstration localities and the admin account.
8. Open `http://127.0.0.1:5000/`.

## Demo admin login
- Email: `admin@water.local`
- Password: `Admin@123`

Change this password and remove or disable `/seed` before any deployment beyond a local demonstration.

## Resident test
1. Register a resident account.
2. Log in.
3. Submit a water shortage report.
4. Submit a tanker request.
5. Log out and log in as admin.
6. Verify/update the report and update tanker status.
7. Log back in as resident and check the dashboard.

## Important prototype limitations
- Water status values are sample demonstration records, not live HMWSSB data.
- Tanker requests are stored in the database only; no real tanker is dispatched.
- Area reports are user-submitted and require administrator verification.
- The prototype does not verify phone numbers or provide SMS/email notifications.
- The app does not collect live IoT sensor readings.

## Suggested improvements
- Add CSRF protection (Flask-WTF), rate limiting and email/OTP verification.
- Add a map with Leaflet using `/api/areas` and real geocoded area records.
- Add audit logs and role permissions for field officers and suppliers.
- Connect only to authorized official water-supply data sources.
- Deploy with HTTPS, production WSGI server and secure environment variables.
