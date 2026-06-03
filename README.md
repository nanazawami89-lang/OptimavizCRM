# Optima CRM

Multi-brand CRM with email sequences, WhatsApp integration, call center, JWT authentication, and CSV/Excel upload with auto column suggestion.

## Features
- Multi-brand lead management (Optimaviz, TaskGo, IDAO, OptimaClean, NestWise)
- Flexible funnel stages per brand
- Custom columns per brand (with auto-suggest from CSV uploads)
- Lead notes, tags, custom fields
- Automated email sequences (drip campaigns) via Resend
- CSV/Excel lead upload with column preview & auto-create
- Click-to-call dialler
- WhatsApp integration (Twilio)
- JWT-based authentication
- Admin user management
- Beautiful oklch light-mode UI with brand logos

## Tech Stack
- Backend: FastAPI (Python) + MongoDB
- Frontend: React 19 + Tailwind CSS
- Auth: JWT with bcrypt
- Email: Resend
- WhatsApp/Voice: Twilio

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- MongoDB (running on localhost:27017)
- yarn

### Backend Setup
```bash
cd backend
pip install -r requirements.txt
# Edit .env with your credentials (see .env.example)
uvicorn server:app --reload --port 8001
```

### Frontend Setup
```bash
cd frontend
yarn install
# Set REACT_APP_BACKEND_URL in .env
yarn start
```

### Seed Sample Data
```bash
cd backend
python seed_data.py        # Brand funnels + sample leads
python seed_sequences.py   # Email sequences
```

### Default Admin Login
- Email: admin@optimacrm.com
- Password: ChangeMe123! (or whatever you set in .env)
- **CHANGE THIS IMMEDIATELY after first login**

## Configuration (backend/.env)

### Required
- `MONGO_URL` - MongoDB connection string
- `DB_NAME` - Database name
- `JWT_SECRET` - Generate with: `python -c "import secrets; print(secrets.token_hex(32))"`
- `ADMIN_EMAIL`, `ADMIN_PASSWORD` - Initial admin credentials
- `FRONTEND_URL` - Frontend URL for CORS

### Optional
- `RESEND_API_KEY` - From https://resend.com (email sending)
- `SENDER_EMAIL` - Verified sender email
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` - For WhatsApp/Voice
- `TWILIO_WHATSAPP_NUMBER` - WhatsApp-enabled Twilio number
- `TWILIO_PHONE_NUMBER` - Voice-enabled Twilio number

## API Documentation
Once running, visit http://localhost:8001/docs for interactive API docs.

## Key API Endpoints

### Auth
- `POST /api/auth/login` - Login
- `POST /api/auth/logout` - Logout
- `GET /api/auth/me` - Current user
- `POST /api/auth/users` - Create user (admin)

### Leads
- `GET /api/leads?brand_id={id}` - List leads
- `POST /api/leads` - Create lead
- `PUT /api/leads/{id}` - Update lead
- `POST /api/leads/upload` - Bulk upload CSV/Excel
- `POST /api/leads/upload/preview` - Preview CSV before upload
- `POST /api/leads/{id}/notes` - Add note

### Brand Columns
- `GET /api/brands/{id}/custom-fields` - List columns
- `POST /api/brands/{id}/custom-fields` - Create column

### Sequences
- `GET /api/sequences?brand_id={id}` - List sequences
- `POST /api/sequences` - Create sequence
- `POST /api/enrollments/bulk-enroll` - Enroll leads

### Communications
- `POST /api/emails/send` - Send email
- `POST /api/calls/log` - Log call
- `POST /api/whatsapp/send` - Send WhatsApp

## License
Proprietary - All rights reserved
