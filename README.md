# KhademYar | Volunteer Registration System

A Django-based web application for managing volunteer registration applications, reviewing submitted information, and handling the approval process through an administrative dashboard.

## Overview

**KhademYar** is a web-based application designed to simplify the process of registering and managing volunteer applications.

Applicants can submit their personal, educational, professional, and volunteer activity information through a multi-step form. Administrators can review applications, update their status, and manage the registration process through a customized Django Admin panel powered by Jazzmin.

## Features

### Application Registration
- Multi-step application form.
- Personal and contact information.
- Province and city selection using local JSON data.
- Educational background and employment information.
- Volunteer and cultural activity information.
- Optional PDF resume upload.
- Identity document upload (national ID card or birth certificate).
- Application preview before final submission.

### Application Management
- Centralized application management.
- Application status tracking:
  - Submitted
  - Under Review
  - Accepted
  - Rejected
- Application status history.
- Rejection reason management.
- Separate identity document records.

### Admin Dashboard
- Customized Django Admin interface using Jazzmin.
- Application statistics and status overview.
- Recent administrative activities.
- Application review and management.
- Role-based access control through Django permissions.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Django | Web framework |
| MySQL | Database |
| HTML5 | Page structure |
| CSS3 | Styling and responsive design |
| JavaScript | Client-side interactions |
| Jazzmin | Django Admin customization |

## Project Structure

```text
KhademYar/
│
├── applications/
│   ├── migrations/
│   ├── services/
│   │   └── application_service.py
│   ├── admin.py
│   ├── constants.py
│   ├── date_utils.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   ├── views.py
│   └── tests.py
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── ...
│
├── static/
│   ├── css/
│   ├── js/
│   ├── data/
│   └── fonts/
│
├── templates/
│   ├── applications/
│   └── ...
│
├── manage.py
├── requirements.txt
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/mohammad1753/KhademYar.git
cd KhademYar
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root and configure your database and Django settings.

Example:

```env
SECRET_KEY=your-secret-key
DEBUG=True

DB_NAME=khademyar
DB_USER=root
DB_PASSWORD=your-database-password
DB_HOST=127.0.0.1
DB_PORT=3306
```

Make sure the variable names match those used in your Django settings.

### 5. Create the database

Create a MySQL database:

```sql
CREATE DATABASE khademyar
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

### 6. Apply migrations

```bash
python manage.py migrate
```

### 7. Create an administrator account

```bash
python manage.py createsuperuser
```

### 8. Collect static files

```bash
python manage.py collectstatic
```

### 9. Run the development server

```bash
python manage.py runserver
```

The application will be available at:

```text
http://127.0.0.1:8000/
```

Admin panel:

```text
http://127.0.0.1:8000/admin/
```

## Application Workflow

1. The applicant opens the registration form.
2. Personal, educational, professional, and other required information is submitted through multiple steps.
3. The applicant reviews the entered information.
4. The application is submitted and stored in the database.
5. Administrators review the application through the admin panel.
6. The application status is updated and its history is recorded.

## Security Notes

- Keep your `.env` file out of version control.
- Never expose your Django `SECRET_KEY` or database credentials.
- Set `DEBUG=False` in production.
- Configure `ALLOWED_HOSTS` appropriately before deployment.
- Validate uploaded files and configure appropriate upload limits.

## License

This project is currently provided for demonstration and portfolio purposes. Licensing and redistribution terms can be specified by the project owner.

---

**Developed with Python and Django.**
