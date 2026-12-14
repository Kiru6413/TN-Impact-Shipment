# backend/email_config.py
# Email configuration settings - UPDATED WITH YOUR APP PASSWORD

# For Gmail (using App Password)
GMAIL_CONFIG = {
    'MAIL_SERVER': 'smtp.gmail.com',
    'MAIL_PORT': 587,
    'MAIL_USE_TLS': True,
    'MAIL_USERNAME': 'kiruthi6413@gmail.com',
    'MAIL_PASSWORD': 'qjecrthjqjznnwbb',      # 🔴 YOUR GENERATED APP PASSWORD (without spaces)
    'MAIL_DEFAULT_SENDER': 'kiruthi6413@gmail.com'
}

# For Outlook/Hotmail
OUTLOOK_CONFIG = {
    'MAIL_SERVER': 'smtp-mail.outlook.com',
    'MAIL_PORT': 587,
    'MAIL_USE_TLS': True,
    'MAIL_USERNAME': 'your-email@outlook.com',
    'MAIL_PASSWORD': 'your-password',
    'MAIL_DEFAULT_SENDER': 'your-email@outlook.com'
}

# For testing - Print emails to console instead of sending
TEST_CONFIG = {
    'MAIL_SERVER': 'localhost',
    'MAIL_PORT': 1025,
    'MAIL_USE_TLS': False,
    'MAIL_USERNAME': None,
    'MAIL_PASSWORD': None,
    'MAIL_DEFAULT_SENDER': 'kiruthi6413@gmail.com'
}

# ✅ ACTIVATE GMAIL CONFIG WITH APP PASSWORD
ACTIVE_CONFIG = GMAIL_CONFIG   # Using Gmail with App Password
# ACTIVE_CONFIG = OUTLOOK_CONFIG # For Outlook
# ACTIVE_CONFIG = TEST_CONFIG    # For testing (prints to console)