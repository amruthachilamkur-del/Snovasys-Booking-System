# Snovasys Event Booking System

A web-based event booking platform that allows users to browse events, temporarily reserve seats, confirm bookings, and manage their reservations. Organisers can create events with fixed seat capacities.

## Live Demo

- **Frontend:** https://snovasys-booking-system-1.onrender.com
- **Backend API:** https://snovasys-booking-system.onrender.com
- **GitHub Repository:** https://github.com/amruthachilamkur-del/Snovasys-Booking-System

## Features

### User Authentication
- User registration and login.
- JWT-based authentication.
- Role-based access for users and organisers.

### Event Management
- Organisers can create events.
- Users can browse available events.
- Display event details and available seats.

### Seat Booking
- Temporarily hold seats for 2 minutes.
- Automatically expire inactive holds.
- Confirm bookings using idempotency keys.
- Prevent duplicate bookings during confirmation retries.
- Restore seats when bookings are cancelled or holds expire.

### Booking Management
- View personal bookings.
- Cancel confirmed bookings.
- Check booking status.
- Verify booking ownership before allowing cancellation.

### Concurrency and Capacity Control
- Database-level locking and conditional seat updates.
- Prevent overselling when multiple users try to reserve seats simultaneously.
- Maintain event capacity during booking and cancellation operations.

## Technology Stack

**Frontend**
- HTML
- CSS
- JavaScript

**Backend**
- Python
- Flask
- Flask-CORS
- Flask-JWT-Extended

**Database**
- PostgreSQL
- Supabase
- SQLAlchemy

**Deployment**
- Render

## Project Structure

```text
Snovasys-Booking-System/
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   ├── routes/
│   │   ├── auth.py
│   │   ├── events.py
│   │   └── bookings.py
│   └── services/
│       └── hold_scheduler.py
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── requirements.txt
├── PROMPTS.md
├── .gitignore
└── README.md
```

## Local Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/amruthachilamkur-del/Snovasys-Booking-System.git
cd Snovasys-Booking-System
```

### 2. Create and activate a virtual environment

Windows:

```powershell
py -m venv v