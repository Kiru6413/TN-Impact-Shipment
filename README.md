# AI Customs Assistant

An intelligent system for customs and shipment management using Flask and modern web technologies.

## Project Structure

```
ai_customs_assistant/
├── backend/                 # Flask backend
│   ├── app.py             # Main Flask application
│   ├── auth.py            # Authentication functions
│   └── users.json         # User database
├── frontend/              # Frontend application
│   ├── pages/             # HTML pages
│   │   ├── login.html     # Login page
│   │   ├── signup.html    # Sign up page
│   │   └── dashboard.html # Dashboard page
│   ├── js/                # JavaScript files
│   │   ├── auth.js        # Authentication logic
│   │   └── dashboard.js   # Dashboard functionality
│   └── css/               # Stylesheets
│       └── style.css      # Main styles
├── uploads/               # File upload directory
└── requirements.txt       # Python dependencies
```

## Requirements

- Python 3.7+
- Flask 2.3.0
- Flask-CORS 4.0.0

## Installation

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

Start the Flask backend:
```bash
python backend/app.py
```

The server will run on `http://127.0.0.1:5000`

## Features

- User authentication (signup/login)
- Dashboard with shipment statistics
- Customs compliance tracking
- Role-based access control

## API Endpoints

- `POST /signup` - Register a new user
- `POST /login` - Authenticate user
- `GET /dashboard-stats` - Get dashboard statistics
- `GET /` - Health check endpoint

## Default Test Account

- Email: kiruthiga6413@gmail.com
- Password: 123
- Role: Admin
