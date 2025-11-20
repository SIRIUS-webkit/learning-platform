# Offline Learning Platform

A Flask-based web application for an offline learning platform designed to run on a Raspberry Pi. Teachers can upload educational content (PDFs, videos, images, audio) and students can browse, preview, and download lessons.

## Features

- 🔐 **Role-Based Login System** - Separate authentication for Teachers and Students with Flask sessions
- 👨‍🏫 **Teacher Features:**
  - 📤 **File Upload** - Upload PDFs, images, videos, and audio files (max 100MB)
  - 📚 **Lecture Management** - View and manage all uploaded lectures
- 👨‍🎓 **Student Features:**
  - 📖 **Browse Lectures** - View all available educational content
  - 🔍 **Search Functionality** - Search lectures by title or filename
  - 👁️ **Preview & Download** - Preview files in browser or download them for offline learning
- 📱 **Responsive Design** - Works on desktop, tablet, and mobile devices
- 🎨 **Kid-Friendly UI** - Bright, colorful, and accessible interface

## Project Structure

```
learning-platform/
├── app.py                 # Flask application
├── requirements.txt        # Python dependencies
├── learning_platform.db   # SQLite database (created automatically)
├── uploads/               # Uploaded files directory (created automatically)
├── templates/
│   └── index.html        # Main HTML template
└── static/
    ├── css/
    │   └── style.css     # Stylesheet
    └── js/
        └── script.js     # Frontend JavaScript
```

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or download this repository**

2. **Install Python dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Flask application:**

   ```bash
   python app.py
   ```

4. **Access the application:**
   - Open your web browser
   - Navigate to `http://localhost:5000` (local access)
   - Or `http://<raspberry-pi-ip>:5000` (network access)

## Default Login Credentials

### Teacher Account

- **Username:** `teacher`
- **Password:** `raspberry`
- **Access:** Full access including file upload

### Student Account

- **Username:** `student`
- **Password:** `learn123`
- **Access:** Browse, search, preview, and download lectures only

⚠️ **Important:** Change these credentials in production by modifying `LOGIN_CREDENTIALS` in `app.py` and updating the secret key!

## Usage

### For Teachers

1. **Login** with teacher credentials (`teacher` / `raspberry`)
2. **Upload Lectures:**
   - Click the "Upload" button in the navigation bar (only visible to teachers)
   - Enter an optional title (defaults to filename)
   - Select a file (PDF, image, video, or audio)
   - Click "Upload File"
3. **Manage Content:**
   - View all uploaded lectures on the main page
   - Use the search bar to find specific lectures
   - Click "Preview" to view files in the browser
   - Click "Download" to download files

### For Students

1. **Login** with student credentials (`student` / `learn123`)
2. **Browse Lectures:**
   - View all available educational content on the main page
   - Use the search bar to find specific lectures
3. **Learn:**
   - Click "Preview" to view files directly in the browser
   - Click "Download" to save files for offline learning
   - Note: Students cannot upload files (upload button is hidden)

### Supported File Types

- **Documents:** PDF
- **Images:** PNG, JPG, JPEG, GIF
- **Videos:** MP4, AVI, MOV
- **Audio:** MP3, WAV, OGG

**Maximum file size:** 50MB (optimized for Raspberry Pi)

## API Endpoints

- `GET /` - Main page
- `POST /login` - Login (JSON: `{username, password}`)
- `GET /logout` - Logout
- `GET /check_session` - Check login status
- `GET /lectures` - Get all lectures (JSON)
- `POST /upload` - Upload file (multipart/form-data)
- `GET /download/<file_id>` - Download file
- `GET /preview/<file_id>` - Preview file

## Database Schema

The SQLite database (`learning_platform.db`) contains a `lectures` table with:

- `id` - Primary key (auto-increment)
- `filename` - Original filename
- `title` - Lecture title
- `filetype` - File type (pdf, image, video, audio, other)
- `upload_date` - ISO format timestamp

## Configuration

### Change Port

Edit `app.py` and modify the last line:

```python
app.run(host='0.0.0.0', port=5000, debug=True)
```

### Change Upload Directory

Modify `UPLOAD_FOLDER` in `app.py`:

```python
UPLOAD_FOLDER = 'uploads'  # Change to your preferred path
```

### Change Maximum File Size

Modify `MAX_FILE_SIZE` in `app.py`:

```python
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB in bytes (Raspberry Pi optimized)
# Increase if using external storage (e.g., USB drive)
```

### Health Check Endpoint

Monitor Raspberry Pi status:

```bash
curl http://localhost:5000/health
```

Returns storage information, lecture count, and system warnings.

## Raspberry Pi Deployment

### ⚠️ Important Considerations

When hosting on Raspberry Pi, be aware of these challenges:

1. **Storage Space**

   - SD cards have limited capacity (typically 8-64GB)
   - Current limit: 50MB per file (reduced from 100MB)
   - System requires at least 500MB free space
   - **Solution**: Use external USB drive for uploads (see below)

2. **Performance**

   - Large file uploads can be slow
   - Multiple concurrent users may cause slowdowns
   - **Solution**: Limit concurrent uploads, use wired Ethernet

3. **SD Card Wear**

   - Frequent writes reduce SD card lifespan
   - **Solution**: Store uploads on external USB drive

4. **Power Supply**
   - Use official Raspberry Pi power supply (5V, 3A)
   - Insufficient power can cause corruption during uploads

### Using External USB Drive

To store uploads on external USB drive:

1. Mount USB drive:

   ```bash
   sudo mkdir /mnt/usb
   sudo mount /dev/sda1 /mnt/usb  # Adjust device as needed
   ```

2. Update `app.py`:

   ```python
   UPLOAD_FOLDER = '/mnt/usb/uploads'  # External drive path
   ```

3. Make it permanent (add to `/etc/fstab`):
   ```
   /dev/sda1 /mnt/usb ext4 defaults 0 0
   ```

### Monitoring

Check system health:

```bash
curl http://localhost:5000/health
```

Or visit: `http://<raspberry-pi-ip>:5000/health`

The health endpoint shows:

- Available storage space
- Upload folder size
- Lecture count
- System warnings

### Production Deployment

For production on Raspberry Pi:

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Set environment variables (optional):

   ```bash
   export SECRET_KEY="your-secret-key-here"
   export DEBUG="False"
   # See app.py for all available environment variables
   ```

3. Run with Gunicorn (recommended):

   ```bash
   gunicorn -w 2 -b 0.0.0.0:5000 app:create_app
   ```

4. Or run with Flask (development):
   ```bash
   python app.py
   ```

### Production Features

✅ **Environment Variables** - Configuration via environment variables  
✅ **Logging** - Console logging  
✅ **Health Monitoring** - `/health` endpoint  
✅ **Security** - Configurable secret keys and passwords via environment variables

## Security Notes

⚠️ **For Production Use:**

1. Set `SECRET_KEY` environment variable (use `python3 -c 'import secrets; print(secrets.token_hex(32))'`)
2. Update login credentials via environment variables (`TEACHER_PASSWORD`, `STUDENT_PASSWORD`)
3. Set `DEBUG=False` environment variable
4. Enable HTTPS if accessing over network (consider using nginx reverse proxy)
5. Use Gunicorn or another production WSGI server
6. Implement proper file validation and virus scanning (future enhancement)
7. Add rate limiting for uploads (future enhancement)
8. Consider authentication improvements (password hashing, etc.) (future enhancement)

## Troubleshooting

### Port Already in Use

If port 5000 is already in use, change the port in `app.py`:

```python
app.run(host='0.0.0.0', port=8080, debug=True)
```

### Permission Errors

Ensure the application has write permissions for:

- `uploads/` directory
- Database file location

### Files Not Uploading

- Check file size (max 100MB)
- Verify file extension is allowed
- Check `uploads/` directory exists and is writable

## Development

### Running in Debug Mode

The app runs in debug mode by default. To disable:

```python
app.run(host='0.0.0.0', port=5000, debug=False)
```

### Database Reset

To reset the database, delete `learning_platform.db` and restart the app.

## License

This project is designed for educational use on Raspberry Pi.

## Support

For issues or questions, check the code comments in `app.py` for detailed explanations of each function.
