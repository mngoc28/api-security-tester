# Installation Guide - API Security Tester

## System Requirements

- Python 3.8 or higher
- pip (Python package manager)
- 100MB free disk space
- Internet connection (for initial setup)

## Installation

### Windows

#### Option 1: Automated Install (Recommended)

1. Download or clone the repository
2. Double-click `start_web.bat`
3. Script will automatically:
   - Check Python installation
   - Install dependencies
   - Start web server

#### Option 2: Manual Install

```cmd
# 1. Check Python version
python --version

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start web server
python web_app.py
```

### macOS/Linux

```bash
# 1. Check Python version
python3 --version

# 2. Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate     # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start web server
python web_app.py
```

### Docker (Coming Soon)

```bash
# Build image
docker build -t api-security-tester .

# Run container
docker run -p 5000:5000 api-security-tester
```

## Verify Installation

### 1. Check web server

Open browser and navigate to: `http://127.0.0.1:5000`

You should see the web interface.

### 2. Health check

```bash
curl http://127.0.0.1:5000/health
```

Expected response:
```json
{"status": "ok", "version": "2.0"}
```

### 3. Run demo

```bash
python demo.py
```

This will test the full workflow.

## Troubleshooting

### Python not found

**Windows:**
1. Download from https://www.python.org/downloads/
2. Install with "Add Python to PATH" checked
3. Restart terminal

**macOS:**
```bash
brew install python3
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install python3 python3-pip
```

### pip not found

```bash
# Windows
python -m ensurepip --upgrade

# macOS/Linux
python3 -m ensurepip --upgrade
```

### Port 5000 already in use

**Option 1: Kill the process**

Windows:
```cmd
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

macOS/Linux:
```bash
lsof -ti:5000 | xargs kill -9
```

**Option 2: Change port**

Edit `web_app.py`, line at the end:
```python
app.run(debug=True, host='0.0.0.0', port=5001)  # Change to 5001
```

### SSL/Certificate errors

```bash
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

### Permission denied

**Windows:** Run CMD as Administrator

**macOS/Linux:**
```bash
sudo pip install -r requirements.txt
```

### Module not found errors

```bash
# Reinstall all dependencies
pip uninstall -r requirements.txt -y
pip install -r requirements.txt
```

### Virtual environment issues

```bash
# Delete and recreate
rm -rf venv  # macOS/Linux
# rmdir /s venv  # Windows

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Dependencies

The tool requires these Python packages:

```
httpx>=0.24.1          # HTTP client
deepdiff>=6.0.0        # Deep comparison
python-dotenv>=1.0.0   # Environment variables
jinja2>=3.0            # Template engine
pyyaml>=6.0            # YAML parser
flask>=2.3.0           # Web framework
flask-cors>=4.0.0      # CORS support
requests>=2.31.0       # HTTP library
```

To check installed versions:
```bash
pip list
```

To update dependencies:
```bash
pip install --upgrade -r requirements.txt
```

## Configuration

### Environment Variables

Create `.env` file (optional):

```env
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=your-secret-key-here
MAX_UPLOAD_SIZE=10485760
```

### Settings

Edit `config/settings.py`:

```python
# API Configuration
BASE_URL = "http://127.0.0.1:8080/api/v1"

# Test Users
TEST_USERS = [
    {"email": "admin@gmail.com", "password": "123456", "role": "admin"},
    {"email": "user1@gmail.com", "password": "123456", "role": "user"},
]

# Login Configuration
LOGIN_FLOW = {
    "endpoint": "/auth/login",
    "method": "POST",
    "body_template": {"username": "", "password": ""},
    "token_path": ["data.token", "accessToken", "token"],
}
```

## Firewall Configuration

If you can't access the web interface:

**Windows Firewall:**
1. Open Windows Defender Firewall
2. Allow an app through firewall
3. Add Python
4. Allow both Private and Public networks

**Linux (ufw):**
```bash
sudo ufw allow 5000/tcp
sudo ufw reload
```

**macOS:**
```bash
# System Preferences > Security & Privacy > Firewall
# Add Python to allowed apps
```

## Production Deployment

### Using Gunicorn (Linux/macOS)

```bash
pip install gunicorn

gunicorn -w 4 -b 0.0.0.0:5000 web_app:app
```

### Using Waitress (Windows)

```bash
pip install waitress

waitress-serve --host=0.0.0.0 --port=5000 web_app:app
```

### Nginx Reverse Proxy

```nginx
server {
    listen 80;
    server_name api-security-tester.local;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Uninstallation

```bash
# Remove virtual environment
rm -rf venv

# Remove uploaded files and reports
rm -rf uploads/
rm -rf reports/html/*
rm -rf reports/json/*

# Uninstall Python packages
pip uninstall -r requirements.txt -y
```

## Next Steps

After successful installation:

1. Read [QUICK_START_WEB.md](QUICK_START_WEB.md)
2. Prepare your OpenAPI spec
3. Configure target API credentials
4. Start testing!

## Support

If you encounter any issues:

1. Check this installation guide
2. Review [WEB_INTERFACE_README.md](WEB_INTERFACE_README.md)
3. Check server logs in terminal
4. Create an issue on GitHub

---

**Happy Testing! 🔒**
