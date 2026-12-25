# Bank Management System

A full-stack bank management application built with **Flask**, **PyMongo**, and **Vanilla JavaScript**.

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.10 or higher |
| MongoDB Community Server | 6.x or 7.x (local install) |
| Windows PowerShell | 5.1+ |

---

## 1. Install & Start MongoDB on Windows

1. Download MongoDB Community Server from https://www.mongodb.com/try/download/community
2. Install it (use the default settings; install MongoDB Compass optionally).
3. Start the MongoDB service (it starts automatically on most installs). Verify:

```powershell
mongod --version
```

For atomic transfers and loan repayments, MongoDB must run as a single-node replica set. If MongoDB is not running as a service, start it manually:

```powershell
mongod --replSet rs0 --dbpath "C:\data\db" --bind_ip localhost
```

In another PowerShell window, initialise the replica set once:

```powershell
mongosh --eval "rs.initiate()"
```

If you use the Windows MongoDB service, configure its `mongod.cfg` with `replication.replSetName: rs0`, restart the service, and run `mongosh --eval "rs.initiate()"`. Transfers and loan repayments fail safely with a setup message when a standalone MongoDB server is used.

---

## 2. Project Setup (PowerShell)

```powershell
# 1. Navigate to the project folder
cd "C:\Users\Kondalkar_2006\Desktop\CProjectsbank-management-system"

# 2. Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your .env file from the example
Copy-Item .env.example .env

# 5. Set a secure SECRET_KEY (replace the placeholder)
#    Edit .env and change SECRET_KEY to a long random string, e.g.:
#    SECRET_KEY=s3cr3t-l0ng-r4nd0m-v4lu3-here-123456
notepad .env
```

Your `.env` should look like:

```
MONGO_URI=mongodb://localhost:27017/bank_management
SECRET_KEY=your-very-long-random-secret-key
FLASK_ENV=development
FLASK_DEBUG=1
```

---

## 3. Run the Application

```powershell
# Make sure your venv is active
.\venv\Scripts\Activate.ps1

# Start Flask
python app.py

# Or use Flask CLI
flask --app app run

# Or run the included entry point
python run.py
```

The app is now available at **http://127.0.0.1:5000**

---

## 4. Seed Sample Data (Optional)

Populates the database with 2 admin users, 5 customer users, and sample transactions.

```powershell
python seed.py
```

The script prints all login credentials to the console.

**Default passwords:**
- Admins:     `Admin1234!`
- Customers:  `Customer1234!`

---

## 5. Feature Walkthrough

### Authentication
- Visit http://127.0.0.1:5000 for the public home page
- Register a new customer at `/register`
- Customer login: `/login`; administrator login: `/admin-login` (each portal enforces its role)
- Login redirects each role to the correct dashboard
- Log out from the top navbar

### Dashboard (`/dashboard`)
- View total balance, deposits, withdrawals, and transaction count
- See the last 10 transactions
- Quick-action buttons for Deposit / Withdraw / Transfer
- Doughnut chart of account balances (if you have multiple accounts)

### Accounts (`/accounts`)
- View all your accounts with status badges
- Click **New Account** to open a savings or current account
- Click **Txns** to see transactions for that account

### Deposit (`/deposit`)
- Select an active account
- Enter an amount in USD (e.g. `100.50`)
- Submit — a receipt modal shows the confirmation

### Withdraw (`/withdraw`)
- Select an account; shows available balance
- Enter amount — client-side balance check before submitting
- Confirmation dialog before processing
- Receipt modal on success

### Transfer (`/transfer`)
- Select your source account
- Enter the destination account number (e.g. `ACC0000000002`)
- Enter amount — idempotency key generated per submission to prevent duplicates
- Receipt modal on success

### Transactions (`/transactions`)
- Full transaction history with pagination (10 per page)
- Filter by account, type, date range, and amount range
- Download filtered results as a CSV file
- Print a receipt for any transaction

### Profile (`/profile`)
- View customer ID, contact info, and membership date
- Edit name, phone, and address
- Change password (requires current password)

### Admin Dashboard (`/admin`)
> Only accessible to users with role `admin`

- MongoDB-backed platform stats (customers, accounts, transactions, deposits, withdrawals, total balance, active accounts, pending loans)
- Six-month deposit/withdrawal analytics
- Customer search table
- Account management — freeze, activate, or close any account
- Audit log viewer

### Admin Management (`/admin/management`)
- Customer CRUD and active/inactive status
- Loan application approval/rejection
- Employee CRUD
- Date-filtered customer, account, deposit, withdrawal, transaction, loan and employee reports
- CSV report downloads and browser print / save-as-PDF

### Customer Services (`/services`)
- Apply for personal, home or education loans and view application status
- Repay an approved loan from an active account; account debit, loan balance and repayment transaction are committed atomically
- Save and remove beneficiaries
- View and mark notifications as read
- Download a complete transaction statement as CSV

---

## 6. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/auth/register | Register new user |
| POST | /api/auth/login | Login |
| POST | /api/auth/logout | Logout |
| GET | /api/auth/me | Current user info |
| GET | /api/customers/me | Own profile |
| PUT | /api/customers/me | Update profile |
| PUT | /api/customers/me/password | Change password |
| POST | /api/accounts | Create account |
| GET | /api/accounts | List own accounts |
| GET | /api/accounts/<id> | Account detail |
| POST | /api/transactions/deposit | Deposit |
| POST | /api/transactions/withdraw | Withdraw |
| POST | /api/transactions/transfer | Transfer |
| GET | /api/transactions | Transaction history |
| GET | /api/transactions/<ref> | Single transaction |
| GET | /api/admin/dashboard | Admin stats |
| GET | /api/admin/customers | All customers (admin) |
| GET | /api/admin/accounts | All accounts (admin) |
| PUT | /api/admin/accounts/<id>/status | Change account status (admin) |
| GET | /api/admin/audit-logs | Audit logs (admin) |
| GET, POST | /api/admin/records/customers | Customer administration (admin) |
| PUT, DELETE | /api/admin/records/customers/<id> | Update or remove a customer (admin) |
| GET, POST | /api/loans | List own loans / submit loan application |
| PATCH | /api/admin/loans/<id> | Approve or reject a pending loan |
| POST | /api/loans/<id>/repay | Repay an approved loan |
| GET, POST | /api/admin/employees | Employee administration (admin) |
| PUT, DELETE | /api/admin/employees/<id> | Update or remove an employee (admin) |
| GET, POST | /api/beneficiaries | List or save own beneficiaries |
| DELETE | /api/beneficiaries/<id> | Remove own beneficiary |
| GET | /api/notifications | List own notifications |
| PATCH | /api/notifications/<id>/read | Mark own notification read |
| GET | /api/admin/reports | Date-filtered report data (admin) |
| GET | /api/customers/dashboard | MongoDB-aggregated customer dashboard |

---

## 7. Test Scenarios

| Scenario | Steps |
|---|---|
| Successful login | Use any seeded credential |
| Failed login | Enter wrong password → error toast |
| Duplicate registration | Register with an email already in DB → 409 conflict message |
| Invalid deposit (0 or negative) | Enter 0 or negative amount → client + server validation |
| Withdraw more than balance | Amount > balance → "Insufficient funds" error |
| Transfer to same account | Set from and to as same account number → error |
| Transfer to inactive account | Freeze an account (admin), attempt transfer to it → error |
| Successful transfer | Transfer between two active accounts |
| Repeated transfer (idempotency) | Same idempotency_key twice → second returns duplicate:true |
| Unauthorized account access | Customer A cannot access Customer B's transactions via API |
| Admin-only endpoint | Non-admin user hits `/api/admin/dashboard` → 403 |
| MongoDB connection failure | Stop mongod → app returns 500 with safe message |

---

## 8. Project Structure

```
├── app.py                  # Flask app factory + page routes
├── run.py                  # Direct development entry point
├── config.py               # Config from .env
├── db.py                   # PyMongo connection, indexes, counters
├── seed.py                 # Development seed data
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── routes/
│   ├── auth.py             # /api/auth/*
│   ├── accounts.py         # /api/accounts/*
│   ├── transactions.py     # /api/transactions/*
│   ├── customers.py        # /api/customers/*
│   └── admin.py            # /api/admin/*
│   └── management.py      # Loans, employees, beneficiaries, notifications, reports
├── services/
│   ├── account_service.py  # Account business logic
│   └── transaction_service.py # Deposit/withdraw/transfer logic
├── templates/
│   ├── base.html           # Sidebar + topbar layout
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── accounts.html
│   ├── deposit.html
│   ├── withdraw.html
│   ├── transfer.html
│   ├── transactions.html
│   ├── profile.html
│   ├── admin_dashboard.html
│   ├── management.html     # Admin CRUD and reporting
│   └── services.html       # Customer services and statement
└── static/
    ├── css/style.css
    └── js/
        ├── main.js         # Shared utilities (apiFetch, toasts, CSRF)
        ├── dashboard.js    # Dashboard data loading
        ├── transactions.js # Transaction table, filters, CSV
        ├── management.js  # Admin management modules
        └── services.js    # Customer services and statement download
```

---

## Security Notes

- Passwords are hashed with Werkzeug's `generate_password_hash` (PBKDF2/scrypt).
- Sessions use Flask's server-side signed cookie.
- CSRF double-submit cookie is checked on all state-changing API calls.
- MongoDB credentials and the Flask secret live in `.env` — never committed to git.
- All monetary values stored and calculated as integer cents (no float arithmetic).
- Transfers and loan repayments use MongoDB multi-document transactions and require replica-set mode.
- `users` remains the authentication source for backwards compatibility; customer/admin profile mirrors are stored in the `customers` and `admins` collections. Transaction records are projected to `deposits`, `withdrawals`, and `transfers`.
- Admin and ownership checks are enforced on every protected endpoint.
- Password hashes are never returned in any API response.
- Rate limiting (10 req/min) is applied to the login endpoint.

> This application is for educational/development purposes and has not undergone a formal security audit. It should not be deployed to production or used to handle real financial data without independent security review.
## Future Improvements

- Email notifications
- Deploy online

## Author

*Kashish Kondalkar*
GitHub: [kashishkondalkar34-cmyk](https://github.com/kashishkondalkar34-cmyk)
