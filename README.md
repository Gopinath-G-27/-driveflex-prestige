# DriveFlex Prestige — Enhanced Vehicle Rental System

A Flask + MySQL vehicle-rental website using the existing DriveFlex Prestige dark obsidian and champagne-gold interface.

## Stack
- Python 3 / Flask
- MySQL (`mysql-connector-python`)
- HTML, Jinja templates, CSS and vanilla JavaScript

## Setup in VS Code

1. Extract the ZIP and open the `driveflex_prestige` folder in VS Code.
2. Create and activate a virtual environment:
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Create the database using MySQL Workbench or the MySQL terminal:
   ```sql
   SOURCE database/schema.sql;
   ```
   If you already have the original DriveFlex database and data, do **not** import the full schema again. Run the additive migration once instead:
   ```sql
   SOURCE database/upgrade_features.sql;
   ```
5. Copy `.env.example` to `.env`, then enter your own MySQL credentials and a long random `SECRET_KEY`.
6. Start the website:
   ```powershell
   python app.py
   ```
7. Open `http://127.0.0.1:5000`.

## Demo accounts (fresh schema)
- Customer: `member@driveflex.in` / `prestige123`
- Admin: `admin@driveflex.in` / `prestige123`

Change these credentials before deploying. The seeded password hashes in the fresh schema are valid Werkzeug PBKDF2 hashes.

## Added customer features
- Date/time-based booking with server-side date validation and database locking.
- Availability checking against overlapping active bookings and scheduled maintenance.
- Booking modification with overlap checks and payment/refund adjustments.
- Booking cancellation with ownership validation and refund review workflow.
- Payment and refund history.
- Favourite vehicles and loyalty points.
- Support tickets and admin replies.
- KYC document submission and admin verification.
- In-app pickup reminders (created when a customer opens the dashboard within 24 hours of pickup) and notifications.
- Downloadable HTML invoices (open/print, or save as PDF from the browser).
- Pickup/return damage records and customer disputes.
- Reviews submitted for moderation.

## Added admin features
- Customer and staff lists; create staff accounts.
- Vehicle pricing/status editing and safe deletion (vehicles with booking history must be retired).
- Booking status approval and date modification.
- Payment and refund review.
- KYC verification.
- Damage register and dispute review.
- Support ticket management and replies.
- Review moderation.
- Coupon creation and activation/deactivation.
- Maintenance scheduling and status updates.
- Monthly collected-payment revenue report and chart.

## Important payment and security notes
- Checkout creates a pending payment record. The **Simulate Successful Demo Payment** button is a development-only demonstration; it does not charge a card or move money.
- A real payment gateway (for example Razorpay or Stripe), verified server-side payment callbacks, webhook signature validation, and a real refund provider must be integrated before production use. Refund approval in this project is a database workflow, not a bank transfer.
- Uploaded KYC files are stored in the local `uploads` directory and are downloadable only by admin/staff through the protected route. Use private object storage, encryption, access logging, retention controls, and HTTPS before handling real identity documents.
- Set a strong random `SECRET_KEY`; do not commit `.env` or uploaded KYC files to source control.
- The additive migration is intended to be run once on an existing original DriveFlex database. Back up the database before applying it.
