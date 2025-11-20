"""
Offline Learning Platform - Flask Web Server
Raspberry Pi compatible, fully offline
"""

import os
import sqlite3
import shutil
import logging
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
from werkzeug.utils import secure_filename

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, skip

# ============================================
# CONFIGURATION
# ============================================

app = Flask(__name__)

# ============================================
# ENVIRONMENT VARIABLES (Production Support)
# ============================================

# Secret key (MUST be set in production via environment variable)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Upload configuration (can be overridden via environment variables)
UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'uploads')
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi', 'mov', 'mp3', 'wav', 'ogg'}
# Reduced to 50MB for Raspberry Pi (can be increased if using external storage)
MAX_FILE_SIZE = int(os.environ.get('MAX_FILE_SIZE', 50 * 1024 * 1024))  # Default 50MB
MIN_FREE_SPACE = int(os.environ.get('MIN_FREE_SPACE', 500 * 1024 * 1024))  # Default 500MB

# Flask configuration for Raspberry Pi
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE  # Limit request size
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Database configuration
DATABASE = os.environ.get('DATABASE', 'learning_platform.db')

# Server configuration
HOST = os.environ.get('HOST', '0.0.0.0')
PORT = int(os.environ.get('PORT', 5000))
DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'

# Hardcoded login credentials with roles (can be overridden via environment variables)
LOGIN_CREDENTIALS = {
    'teacher': {
        'username': os.environ.get('TEACHER_USERNAME', 'teacher'),
        'password': os.environ.get('TEACHER_PASSWORD', 'raspberry'),
        'role': 'teacher'
    },
    'student': {
        'username': os.environ.get('STUDENT_USERNAME', 'student'),
        'password': os.environ.get('STUDENT_PASSWORD', 'learn123'),
        'role': 'student'
    }
}

# ============================================
# LOGGING CONFIGURATION
# ============================================

# Configure logging to console only
logging.basicConfig(
    level=logging.INFO if not DEBUG else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()  # Log to console only
    ]
)

logger = logging.getLogger(__name__)

# Ensure uploads directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ============================================
# DATABASE FUNCTIONS
# ============================================

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with lectures table"""
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS lectures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            title TEXT NOT NULL,
            filetype TEXT NOT NULL,
            upload_date TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def get_file_icon(filetype):
    """Get emoji icon based on file type"""
    icons = {
        'pdf': '📄',
        'image': '🖼️',
        'video': '🎥',
        'audio': '🎵',
        'default': '📎'
    }
    
    if filetype.lower() == 'pdf':
        return icons['pdf']
    elif filetype.lower() in ['png', 'jpg', 'jpeg', 'gif']:
        return icons['image']
    elif filetype.lower() in ['mp4', 'avi', 'mov']:
        return icons['video']
    elif filetype.lower() in ['mp3', 'wav', 'ogg']:
        return icons['audio']
    else:
        return icons['default']

# ============================================
# UTILITY FUNCTIONS
# ============================================

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_type(filename):
    """Determine file type from extension"""
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    
    if ext == 'pdf':
        return 'pdf'
    elif ext in ['png', 'jpg', 'jpeg', 'gif']:
        return 'image'
    elif ext in ['mp4', 'avi', 'mov']:
        return 'video'
    elif ext in ['mp3', 'wav', 'ogg']:
        return 'audio'
    else:
        return 'other'

def get_free_space(path):
    """Get free disk space in bytes"""
    try:
        stat = shutil.disk_usage(path)
        return stat.free
    except Exception:
        # Fallback: return a large number if we can't determine
        return 10 * 1024 * 1024 * 1024  # 10GB default

def check_storage_space(file_size):
    """Check if there's enough free space for the file"""
    free_space = get_free_space(UPLOAD_FOLDER)
    
    if free_space < MIN_FREE_SPACE:
        return False, f'Low storage space. Only {free_space / (1024*1024):.1f}MB free. Need at least {MIN_FREE_SPACE / (1024*1024):.1f}MB.'
    
    if free_space < file_size:
        return False, f'Not enough space. Need {file_size / (1024*1024):.1f}MB, but only {free_space / (1024*1024):.1f}MB available.'
    
    return True, None

def require_login(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or not session['logged_in']:
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

def require_teacher(f):
    """Decorator to require teacher role for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or not session['logged_in']:
            return jsonify({'error': 'Unauthorized'}), 401
        if session.get('role') != 'teacher':
            return jsonify({'error': 'Teacher access required'}), 403
        return f(*args, **kwargs)
    return decorated_function

# ============================================
# ROUTES
# ============================================

@app.route('/')
def index():
    """Serve main page"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle login for both teachers and students"""
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        # Check teacher credentials
        if username == LOGIN_CREDENTIALS['teacher']['username'] and \
           password == LOGIN_CREDENTIALS['teacher']['password']:
            session['logged_in'] = True
            session['username'] = username
            session['role'] = 'teacher'
            return jsonify({
                'success': True, 
                'message': 'Login successful',
                'role': 'teacher'
            })
        
        # Check student credentials
        elif username == LOGIN_CREDENTIALS['student']['username'] and \
             password == LOGIN_CREDENTIALS['student']['password']:
            session['logged_in'] = True
            session['username'] = username
            session['role'] = 'student'
            return jsonify({
                'success': True, 
                'message': 'Login successful',
                'role': 'student'
            })
        else:
            return jsonify({'success': False, 'message': 'Invalid username or password'}), 401
    
    # GET request - check if already logged in
    if 'logged_in' in session and session['logged_in']:
        return jsonify({
            'logged_in': True,
            'role': session.get('role', ''),
            'username': session.get('username', '')
        })
    return jsonify({'logged_in': False})

@app.route('/logout')
def logout():
    """Handle logout"""
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/check_session')
def check_session():
    """Check if user is logged in and return role"""
    if 'logged_in' in session and session['logged_in']:
        return jsonify({
            'logged_in': True, 
            'username': session.get('username', ''),
            'role': session.get('role', '')
        })
    return jsonify({'logged_in': False})

@app.route('/lectures', methods=['GET'])
@require_login
def get_lectures():
    """Get list of all lectures"""
    conn = get_db_connection()
    lectures = conn.execute(
        'SELECT id, filename, title, filetype, upload_date FROM lectures ORDER BY upload_date DESC'
    ).fetchall()
    conn.close()
    
    # Convert to list of dictionaries
    lectures_list = []
    for lecture in lectures:
        lectures_list.append({
            'id': lecture['id'],
            'filename': lecture['filename'],
            'title': lecture['title'],
            'filetype': lecture['filetype'],
            'upload_date': lecture['upload_date'],
            'icon': get_file_icon(lecture['filetype'])
        })
    
    return jsonify({'lectures': lectures_list})

@app.route('/upload', methods=['GET', 'POST'])
@require_teacher
def upload_file():
    """Handle file upload"""
    if request.method == 'GET':
        return render_template('index.html')
    
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file provided'}), 400
    
    file = request.files['file']
    title = request.form.get('title', '').strip()
    
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'success': False, 'message': 'File type not allowed'}), 400
    
    # Check file size
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)
    
    if file_size > MAX_FILE_SIZE:
        return jsonify({
            'success': False, 
            'message': f'File too large (max {MAX_FILE_SIZE / (1024*1024):.0f}MB). File size: {file_size / (1024*1024):.1f}MB'
        }), 400
    
    # Check available storage space (Raspberry Pi optimization)
    has_space, error_msg = check_storage_space(file_size)
    if not has_space:
        return jsonify({'success': False, 'message': error_msg}), 507  # 507 Insufficient Storage
    
    # Secure filename and save
    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    # Handle duplicate filenames
    counter = 1
    base_name, ext = os.path.splitext(filename)
    while os.path.exists(filepath):
        filename = f"{base_name}_{counter}{ext}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        counter += 1
    
    file.save(filepath)
    
    # Use title if provided, otherwise use filename without extension
    if not title:
        title = os.path.splitext(filename)[0]
    
    # Determine file type
    filetype = get_file_type(filename)
    
    # Save to database
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO lectures (filename, title, filetype, upload_date) VALUES (?, ?, ?, ?)',
        (filename, title, filetype, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': 'File uploaded successfully',
        'lecture': {
            'filename': filename,
            'title': title,
            'filetype': filetype
        }
    })

@app.route('/download/<int:file_id>')
@require_login
def download_file(file_id):
    """Download a file by ID"""
    conn = get_db_connection()
    lecture = conn.execute(
        'SELECT filename FROM lectures WHERE id = ?', (file_id,)
    ).fetchone()
    conn.close()
    
    if not lecture:
        return jsonify({'error': 'File not found'}), 404
    
    filename = lecture['filename']
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found on server'}), 404
    
    return send_file(filepath, as_attachment=True, download_name=filename)

@app.route('/preview/<int:file_id>')
@require_login
def preview_file(file_id):
    """Preview a file by ID"""
    conn = get_db_connection()
    lecture = conn.execute(
        'SELECT filename, filetype FROM lectures WHERE id = ?', (file_id,)
    ).fetchone()
    conn.close()
    
    if not lecture:
        return jsonify({'error': 'File not found'}), 404
    
    filename = lecture['filename']
    filetype = lecture['filetype']
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found on server'}), 404
    
    # For images, PDFs, videos, and audio, serve directly
    if filetype in ['image', 'pdf', 'video', 'audio']:
        return send_file(filepath)
    else:
        # For other types, force download
        return send_file(filepath, as_attachment=True)

@app.route('/health')
def health_check():
    """Health check endpoint for monitoring Raspberry Pi status"""
    try:
        free_space = get_free_space(UPLOAD_FOLDER)
        total_space = shutil.disk_usage(UPLOAD_FOLDER).total
        used_space = total_space - free_space
        
        # Calculate upload folder size
        upload_size = 0
        if os.path.exists(UPLOAD_FOLDER):
            for dirpath, dirnames, filenames in os.walk(UPLOAD_FOLDER):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    try:
                        upload_size += os.path.getsize(filepath)
                    except OSError:
                        pass
        
        # Count lectures
        conn = get_db_connection()
        lecture_count = conn.execute('SELECT COUNT(*) FROM lectures').fetchone()[0]
        conn.close()
        
        # Determine status
        status = 'healthy'
        warnings = []
        
        if free_space < MIN_FREE_SPACE:
            status = 'warning'
            warnings.append('Low storage space')
        
        if free_space < 100 * 1024 * 1024:  # Less than 100MB
            status = 'critical'
            warnings.append('Critical: Very low storage space')
        
        return jsonify({
            'status': status,
            'storage': {
                'free_mb': round(free_space / (1024 * 1024), 1),
                'total_mb': round(total_space / (1024 * 1024), 1),
                'used_mb': round(used_space / (1024 * 1024), 1),
                'used_percent': round((used_space / total_space) * 100, 1) if total_space > 0 else 0,
                'uploads_mb': round(upload_size / (1024 * 1024), 1)
            },
            'lectures': {
                'count': lecture_count
            },
            'limits': {
                'max_file_size_mb': MAX_FILE_SIZE / (1024 * 1024),
                'min_free_space_mb': MIN_FREE_SPACE / (1024 * 1024)
            },
            'warnings': warnings
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

# ============================================
# INITIALIZATION
# ============================================

def create_app():
    """Application factory for production use"""
    # Initialize database
    init_db()
    
    # Log startup information
    logger.info("=" * 60)
    logger.info("Offline Learning Platform - Raspberry Pi Edition")
    logger.info("=" * 60)
    logger.info(f"Upload folder: {os.path.abspath(UPLOAD_FOLDER)}")
    logger.info(f"Max file size: {MAX_FILE_SIZE / (1024*1024):.0f}MB")
    logger.info(f"Min free space required: {MIN_FREE_SPACE / (1024*1024):.0f}MB")
    logger.info(f"Database: {DATABASE}")
    logger.info(f"Debug mode: {DEBUG}")
    
    free_space = get_free_space(UPLOAD_FOLDER)
    logger.info(f"Available storage: {free_space / (1024*1024):.1f}MB")
    
    if free_space < MIN_FREE_SPACE:
        logger.warning("⚠️  WARNING: Low storage space detected!")
    else:
        logger.info("✓ Storage space OK")
    
    logger.info("=" * 60)
    
    return app

if __name__ == '__main__':
    app = create_app()
    
    logger.info("Starting development server...")
    logger.info(f"Access at: http://{HOST}:{PORT}")
    logger.info(f"Health check: http://{HOST}:{PORT}/health")
    logger.info("=" * 60)
    
    # Run Flask app (development mode)
    app.run(host=HOST, port=PORT, debug=DEBUG, threaded=True)

