# Secure Share Application

A secure file and text sharing service built with FastAPI, similar to ShareSecret but with enhanced features.

## Features

- 📝 Share text content (code snippets, JSON, plain text)
- 📁 Share files (images, documents, Excel files, etc.)
- 🔒 Optional password protection
- ⏰ Customizable expiration times
- 👀 View count limits (one-time or multiple views)
- 🖼️ Image preview for uploaded images
- 📥 Secure file downloads
- 🗄️ Database version control with Alembic

## Setup Instructions
```bash
# 0. Create and activate virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

```bash
# 1. Install dependencies
pip install -r requirements.txt
```

```bash
# 2. Copy environment example file from app/ and update values
cp app/.env.example app/.env
```

```bash
# 3. Run the application
python run.py
```

```bash
# 4. Register admin user
python seed_admin.py
```
