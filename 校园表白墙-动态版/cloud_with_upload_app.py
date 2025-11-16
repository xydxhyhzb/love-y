"""
支持图片上传的云端表白墙应用
"""
import os
import uuid
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template_string, send_from_directory, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import jwt
from flask_sqlalchemy import SQLAlchemy

# 创建Flask应用
app = Flask(__name__)

# 配置数据库 - 使用相对路径
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///confession_wall.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB限制

# 初始化数据库
db = SQLAlchemy(app)

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 允许的图片文件类型
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# 数据库模型
class Confession(db.Model):
    __tablename__ = 'confessions'
    
    id = db.Column(db.Integer, primary_key=True)
    to = db.Column(db.String(100), nullable=False)
    from_ = db.Column('from', db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(20), nullable=False, default='love')
    likes = db.Column(db.Integer, default=0)
    timestamp = db.Column(db.DateTime, default=datetime.now)
    is_deleted = db.Column(db.Boolean, default=False)
    
    # 关系
    media = db.relationship('Media', backref='confession', lazy=True, cascade='all, delete-orphan')

class Media(db.Model):
    __tablename__ = 'media'
    
    id = db.Column(db.Integer, primary_key=True)
    confession_id = db.Column(db.Integer, db.ForeignKey('confessions.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(50), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)

class Admin(db.Model):
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)

# 初始化数据库
with app.app_context():
    db.create_all()
    
    # 检查是否已有管理员账户
    admin_exists = Admin.query.filter_by(username='Xky').first()
    if not admin_exists:
        # 创建默认管理员账户
        admin = Admin(
            username='Xky',
            password=generate_password_hash('120113'),
            is_active=True
        )
        db.session.add(admin)
        db.session.commit()
        print("默认管理员账户创建成功！用户名: Xky, 密码: 120113")

# 主页模板
INDEX_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>校园表白墙</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css" rel="stylesheet">
    <style>
        body {
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif;
        }
        .card {
            border: none;
            border-radius: 15px;
            overflow: hidden;
            transition: transform 0.3s ease;
            box-shadow: 0 3px 10px rgba(0, 0, 0, 0.1);
            margin-bottom: 20px;
        }
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 20px rgba(0, 0, 0, 0.15);
        }
        .confession-type {
            font-size: 0.9rem;
            padding: 0.25rem 0.5rem;
            border-radius: 20px;
            color: white;
            font-weight: bold;
        }
        .type-love { background: linear-gradient(45deg, #e91e63, #f06292); }
        .type-friendship { background: linear-gradient(45deg, #4caf50, #81c784); }
        .type-admiration { background: linear-gradient(45deg, #ff9800, #ffb74d); }
        .type-thanks { background: linear-gradient(45deg, #9c27b0, #ba68c8); }
        .media-container {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 15px;
        }
        .media-item {
            width: 100px;
            height: 100px;
            object-fit: cover;
            border-radius: 8px;
            cursor: pointer;
            transition: transform 0.3s ease;
            border: 2px solid #eee;
        }
        .media-item:hover {
            transform: scale(1.05);
            border-color: #0d6efd;
        }
        .file-upload-wrapper {
            position: relative;
            overflow: hidden;
            display: inline-block;
            width: 100%;
        }
        .file-upload-input {
            position: absolute;
            left: -9999px;
        }
        .file-upload-label {
            display: block;
            padding: 8px 15px;
            background: #f8f9fa;
            border: 1px solid #ced4da;
            border-radius: 5px;
            cursor: pointer;
            text-align: center;
            transition: all 0.3s;
        }
        .file-upload-label:hover {
            background: #e9ecef;
        }
        .file-preview-container {
            margin-top: 10px;
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }
        .file-preview {
            position: relative;
            width: 80px;
            height: 80px;
            border-radius: 5px;
            overflow: hidden;
            border: 1px solid #ddd;
        }
        .file-preview img {
            width: 100%;
            height: 100%;
            object-fit: cover;
        }
        .file-preview-remove {
            position: absolute;
            top: 2px;
            right: 2px;
            background: rgba(255, 255, 255, 0.7);
            border: none;
            border-radius: 50%;
            width: 20px;
            height: 20px;
            font-size: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
        }
        /* 图片查看模态框 */
        .image-modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.9);
            animation: fadeIn 0.3s;
        }
        .modal-image {
            margin: auto;
            display: block;
            max-width: 80%;
            max-height: 80%;
            margin-top: 5%;
        }
        .modal-close {
            position: absolute;
            top: 15px;
            right: 35px;
            color: #f1f1f1;
            font-size: 40px;
            font-weight: bold;
            cursor: pointer;
        }
        @keyframes fadeIn {
            from {opacity: 0}
            to {opacity: 1}
        }
        .progress-container {
            margin-top: 10px;
            display: none;
        }
        .progress {
            height: 8px;
        }
        .toast-container {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1050;
        }
    </style>
</head>
<body>
    <header class="bg-primary text-white py-4">
        <div class="container">
            <div class="row">
                <div class="col-md-8">
                    <h1 class="display-4">💕 校园表白墙 💕</h1>
                    <p class="lead">分享你的心声，传递温暖的力量</p>
                </div>
                <div class="col-md-4 text-md-end">
                    <a href="/admin" class="btn btn-light btn-lg mt-3">
                        <i class="bi bi-shield-lock"></i> 管理员
                    </a>
                </div>
            </div>
        </div>
    </header>

    <main class="container py-5">
        <!-- 发布表白区域 -->
        <section class="confession-form-section">
            <div class="card shadow-lg">
                <div class="card-header bg-gradient text-white">
                    <h3 class="mb-0"><i class="bi bi-heart-fill"></i> 发布表白</h3>
                </div>
                <div class="card-body">
                    <form id="confessionForm" enctype="multipart/form-data">
                        <div class="row">
                            <div class="col-md-6 mb-3">
                                <label for="to" class="form-label">致</label>
                                <input type="text" class="form-control" id="to" required>
                            </div>
                            <div class="col-md-6 mb-3">
                                <label for="from" class="form-label">来自</label>
                                <input type="text" class="form-control" id="from" required>
                            </div>
                        </div>
                        
                        <div class="mb-3">
                            <label for="type" class="form-label">类型</label>
                            <select class="form-select" id="type">
                                <option value="love">💕 恋爱</option>
                                <option value="friendship">🤝 友谊</option>
                                <option value="admiration">👍 仰慕</option>
                                <option value="thanks">🙏 感谢</option>
                            </select>
                        </div>
                        
                        <div class="mb-3">
                            <label for="content" class="form-label">内容</label>
                            <textarea class="form-control" id="content" rows="4" required></textarea>
                        </div>
                        
                        <div class="mb-3">
                            <label for="images" class="form-label">图片上传（可选）</label>
                            <div class="file-upload-wrapper">
                                <input type="file" id="images" class="file-upload-input" multiple accept="image/*">
                                <label for="images" class="file-upload-label">
                                    <i class="bi bi-cloud-upload"></i> 点击选择图片或拖拽到此处
                                </label>
                            </div>
                            <div id="filePreviewContainer" class="file-preview-container"></div>
                            <div id="progressContainer" class="progress-container">
                                <div class="progress">
                                    <div id="uploadProgress" class="progress-bar progress-bar-striped progress-bar-animated" role="progressbar" style="width: 0%"></div>
                                </div>
                            </div>
                        </div>
                        
                        <div class="text-center">
                            <button type="submit" class="btn btn-primary btn-lg" id="submitBtn">
                                <i class="bi bi-send"></i> 发布表白
                            </button>
                        </div>
                    </form>
                </div>
            </div>
        </section>

        <!-- 表白列表 -->
        <section class="confession-list-section mt-5">
            <h2 class="mb-4"><i class="bi bi-chat-heart"></i> 表白墙</h2>
            <div id="confessionList" class="row">
                <!-- 表白卡片将通过JavaScript动态加载 -->
            </div>
        </section>
    </main>

    <footer class="bg-dark text-white py-4 mt-5">
        <div class="container text-center">
            <p>&copy; 2025 校园表白墙 - 让爱在校园中传递</p>
        </div>
    </footer>

    <!-- 图片查看模态框 -->
    <div id="imageModal" class="image-modal">
        <span class="modal-close">&times;</span>
        <img class="modal-image" id="modalImage">
    </div>

    <!-- Toast提示容器 -->
    <div class="toast-container"></div>

    <script>
        // 存储已选择的文件
        let selectedFiles = [];
        
        // DOM元素
        const fileInput = document.getElementById('images');
        const filePreviewContainer = document.getElementById('filePreviewContainer');
        const progressContainer = document.getElementById('progressContainer');
        const uploadProgress = document.getElementById('uploadProgress');
        const imageModal = document.getElementById('imageModal');
        const modalImage = document.getElementById('modalImage');
        const modalClose = document.querySelector('.modal-close');

        // 显示Toast提示
        function showToast(message, type = 'info') {
            const toastContainer = document.querySelector('.toast-container');
            const toast = document.createElement('div');
            toast.className = `toast align-items-center text-white bg-${type === 'success' ? 'success' : type === 'error' ? 'danger' : 'primary'} border-0`;
            toast.setAttribute('role', 'alert');
            toast.setAttribute('aria-live', 'assertive');
            toast.setAttribute('aria-atomic', 'true');
            
            toast.innerHTML = `
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
            `;
            
            toastContainer.appendChild(toast);
            
            // 显示toast
            toast.classList.add('show');
            
            // 3秒后自动隐藏
            setTimeout(() => {
                toast.classList.remove('show');
                setTimeout(() => {
                    toastContainer.removeChild(toast);
                }, 500);
            }, 3000);
        }

        // 文件选择事件
        fileInput.addEventListener('change', function(e) {
            handleFiles(e.target.files);
        });

        // 处理文件
        function handleFiles(files) {
            for (let i = 0; i < files.length; i++) {
                const file = files[i];
                
                // 检查文件类型
                if (!file.type.startsWith('image/')) {
                    showToast(`${file.name} 不是有效的图片文件`, 'error');
                    continue;
                }
                
                // 检查文件大小（50MB限制）
                if (file.size > 50 * 1024 * 1024) {
                    showToast(`${file.name} 超过50MB限制`, 'error');
                    continue;
                }
                
                // 添加到文件列表
                selectedFiles.push(file);
                
                // 创建预览
                createFilePreview(file, selectedFiles.length - 1);
            }
        }

        // 创建文件预览
        function createFilePreview(file, index) {
            const preview = document.createElement('div');
            preview.className = 'file-preview';
            preview.dataset.index = index;
            
            const img = document.createElement('img');
            img.src = URL.createObjectURL(file);
            
            const removeBtn = document.createElement('button');
            removeBtn.className = 'file-preview-remove';
            removeBtn.innerHTML = '&times;';
            removeBtn.addEventListener('click', function() {
                removeFile(index);
            });
            
            preview.appendChild(img);
            preview.appendChild(removeBtn);
            filePreviewContainer.appendChild(preview);
        }

        // 移除文件
        function removeFile(index) {
            selectedFiles.splice(index, 1);
            
            // 重新构建预览
            filePreviewContainer.innerHTML = '';
            selectedFiles.forEach((file, i) => {
                createFilePreview(file, i);
            });
        }

        // 拖拽上传
        const uploadLabel = document.querySelector('.file-upload-label');
        uploadLabel.addEventListener('dragover', function(e) {
            e.preventDefault();
            this.style.backgroundColor = '#e2e6ea';
        });
        
        uploadLabel.addEventListener('dragleave', function(e) {
            e.preventDefault();
            this.style.backgroundColor = '#f8f9fa';
        });
        
        uploadLabel.addEventListener('drop', function(e) {
            e.preventDefault();
            this.style.backgroundColor = '#f8f9fa';
            handleFiles(e.dataTransfer.files);
        });

        // 图片模态框
        document.addEventListener('click', function(e) {
            if (e.target.classList.contains('media-item')) {
                modalImage.src = e.target.src;
                imageModal.style.display = 'block';
            }
        });

        modalClose.addEventListener('click', function() {
            imageModal.style.display = 'none';
        });

        window.addEventListener('click', function(e) {
            if (e.target === imageModal) {
                imageModal.style.display = 'none';
            }
        });

        // 加载表白列表
        function loadConfessions() {
            fetch('/api/confessions')
                .then(response => response.json())
                .then(data => {
                    const confessionList = document.getElementById('confessionList');
                    confessionList.innerHTML = '';
                    
                    if (data.length === 0) {
                        confessionList.innerHTML = '<div class="col-12 text-center py-5"><p class="text-muted">暂无表白，快来发布第一条吧！</p></div>';
                        return;
                    }
                    
                    data.forEach(group => {
                        const dateSection = document.createElement('div');
                        dateSection.className = 'col-12 mb-4';
                        dateSection.innerHTML = `<h3 class="border-bottom pb-2">${group.display_date}</h3>`;
                        confessionList.appendChild(dateSection);
                        
                        group.confessions.forEach(confession => {
                            const card = document.createElement('div');
                            card.className = 'col-md-6 col-lg-4 mb-4';
                            
                            const typeClass = `type-${confession.type}`;
                            const typeText = {
                                'love': '恋爱',
                                'friendship': '友谊',
                                'admiration': '仰慕',
                                'thanks': '感谢'
                            }[confession.type];
                            
                            // 构建媒体预览
                            let mediaHtml = '';
                            if (confession.media && confession.media.length > 0) {
                                mediaHtml = '<div class="media-container">';
                                confession.media.forEach(media => {
                                    mediaHtml += `<img src="${media.file_path}" class="media-item" alt="媒体文件">`;
                                });
                                mediaHtml += '</div>';
                            }
                            
                            card.innerHTML = `
                                <div class="card h-100">
                                    <div class="card-body">
                                        <div class="d-flex justify-content-between align-items-center mb-2">
                                            <span class="confession-type ${typeClass}">${typeText}</span>
                                            <small class="text-muted">${confession.timestamp}</small>
                                        </div>
                                        <h5 class="card-title">致: ${confession.to}</h5>
                                        <h6 class="card-subtitle mb-2 text-muted">来自: ${confession.from}</h6>
                                        <p class="card-text">${confession.content}</p>
                                        ${mediaHtml}
                                    </div>
                                    <div class="card-footer bg-transparent">
                                        <button class="btn btn-outline-danger btn-sm like-btn" data-id="${confession.id}">
                                            <i class="bi bi-heart"></i> ${confession.likes || 0}
                                        </button>
                                    </div>
                                </div>
                            `;
                            confessionList.appendChild(card);
                        });
                    });
                })
                .catch(error => {
                    console.error('加载表白失败:', error);
                    showToast('加载表白失败，请刷新页面重试', 'error');
                });
        }

        // 发布表白
        document.getElementById('confessionForm').addEventListener('submit', function(e) {
            e.preventDefault();
            
            const submitBtn = document.getElementById('submitBtn');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> 发布中...';
            
            const formData = new FormData();
            formData.append('to', document.getElementById('to').value);
            formData.append('from', document.getElementById('from').value);
            formData.append('content', document.getElementById('content').value);
            formData.append('type', document.getElementById('type').value);
            
            // 添加选中的图片
            for (let i = 0; i < selectedFiles.length; i++) {
                formData.append('images', selectedFiles[i]);
            }
            
            progressContainer.style.display = 'block';
            
            fetch('/api/confessions', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-send"></i> 发布表白';
                progressContainer.style.display = 'none';
                
                if (data.success) {
                    // 重置表单
                    document.getElementById('confessionForm').reset();
                    filePreviewContainer.innerHTML = '';
                    selectedFiles = [];
                    
                    // 重新加载表白列表
                    loadConfessions();
                    showToast('表白发布成功！', 'success');
                } else {
                    showToast('发布失败：' + data.message, 'error');
                }
            })
            .catch(error => {
                console.error('发布表白失败:', error);
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-send"></i> 发布表白';
                progressContainer.style.display = 'none';
                showToast('发布失败，请重试', 'error');
            });
        });

        // 点赞功能
        document.addEventListener('click', function(e) {
            if (e.target.closest('.like-btn')) {
                const btn = e.target.closest('.like-btn');
                const id = btn.getAttribute('data-id');
                
                fetch(`/api/confessions/${id}/like`, {
                    method: 'POST'
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        btn.innerHTML = `<i class="bi bi-heart-fill text-danger"></i> ${data.likes}`;
                    }
                });
            }
        });

        // 页面加载时获取表白列表
        document.addEventListener('DOMContentLoaded', loadConfessions);
    </script>
</body>
</html>
"""

# 管理员页面模板
ADMIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>表白墙管理后台</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css" rel="stylesheet">
    <style>
        .admin-login {
            min-height: 100vh;
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .media-preview {
            max-width: 100px;
            max-height: 100px;
            object-fit: cover;
            border-radius: 5px;
            cursor: pointer;
            transition: transform 0.3s;
        }
        .media-preview:hover {
            transform: scale(1.05);
        }
        /* 图片查看模态框 */
        .image-modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.9);
            animation: fadeIn 0.3s;
        }
        .modal-image {
            margin: auto;
            display: block;
            max-width: 80%;
            max-height: 80%;
            margin-top: 5%;
        }
        .modal-close {
            position: absolute;
            top: 15px;
            right: 35px;
            color: #f1f1f1;
            font-size: 40px;
            font-weight: bold;
            cursor: pointer;
        }
        @keyframes fadeIn {
            from {opacity: 0}
            to {opacity: 1}
        }
    </style>
</head>
<body>
    <!-- 登录页面 -->
    <div id="loginPage" class="admin-login">
        <div class="container">
            <div class="row justify-content-center">
                <div class="col-md-6 col-lg-4">
                    <div class="card shadow">
                        <div class="card-body p-4">
                            <h1 class="text-center mb-4 text-primary">
                                <i class="bi bi-shield-lock-fill"></i> 后台登录
                            </h1>
                            <h5 class="text-center mb-4 text-muted">校园表白墙管理系统</h5>
                            
                            <form id="loginForm">
                                <div class="mb-3">
                                    <label for="username" class="form-label">用户名</label>
                                    <input type="text" class="form-control" id="username" required>
                                </div>
                                
                                <div class="mb-3">
                                    <label for="password" class="form-label">密码</label>
                                    <input type="password" class="form-control" id="password" required>
                                </div>
                                
                                <div class="d-grid">
                                    <button type="submit" class="btn btn-primary btn-lg">
                                        <i class="bi bi-box-arrow-in-right"></i> 登录
                                    </button>
                                </div>
                                
                                <div id="errorMessage" class="alert alert-danger mt-3 d-none"></div>
                            </form>
                            
                            <div class="text-center mt-4">
                                <a href="/" class="text-primary">
                                    <i class="bi bi-arrow-left"></i> 返回表白墙
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- 管理页面 -->
    <div id="dashboardPage" class="d-none">
        <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
            <div class="container-fluid">
                <a class="navbar-brand" href="#">
                    <i class="bi bi-shield-check"></i> 表白墙管理后台
                </a>
                <div class="navbar-nav ms-auto">
                    <span class="navbar-text me-3">
                        <i class="bi bi-person-circle"></i> <span id="adminUsername"></span>
                    </span>
                    <button class="btn btn-outline-light" id="logoutBtn">
                        <i class="bi bi-box-arrow-right"></i> 退出
                    </button>
                </div>
            </div>
        </nav>

        <div class="container-fluid mt-4">
            <div class="row">
                <div class="col-md-12">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">
                                <i class="bi bi-list-ul"></i> 表白管理
                            </h5>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-striped">
                                    <thead>
                                        <tr>
                                            <th>ID</th>
                                            <th>致</th>
                                            <th>来自</th>
                                            <th>类型</th>
                                            <th>内容</th>
                                            <th>图片</th>
                                            <th>时间</th>
                                            <th>操作</th>
                                        </tr>
                                    </thead>
                                    <tbody id="confessionTableBody">
                                        <!-- 表白数据将通过JavaScript加载 -->
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- 图片查看模态框 -->
    <div id="imageModal" class="image-modal">
        <span class="modal-close">&times;</span>
        <img class="modal-image" id="modalImage">
    </div>

    <script>
        let authToken = null;

        // 检查认证状态
        function checkAuth() {
            authToken = localStorage.getItem('adminToken');
            if (authToken) {
                showDashboard();
                loadConfessions();
            } else {
                showLoginPage();
            }
        }

        // 显示登录页面
        function showLoginPage() {
            document.getElementById('loginPage').classList.remove('d-none');
            document.getElementById('dashboardPage').classList.add('d-none');
        }

        // 显示管理页面
        function showDashboard() {
            document.getElementById('loginPage').classList.add('d-none');
            document.getElementById('dashboardPage').classList.remove('d-none');
            if (authToken) {
                const payload = JSON.parse(atob(authToken.split('.')[1]));
                document.getElementById('adminUsername').textContent = payload.username;
            }
        }

        // 处理登录
        document.getElementById('loginForm').addEventListener('submit', function(e) {
            e.preventDefault();
            
            const username = document.getElementById('username').value.trim();
            const password = document.getElementById('password').value;
            const errorMessage = document.getElementById('errorMessage');
            
            fetch('/api/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ username, password })
            })
            .then(response => response.json())
            .then(data => {
                if (data.token) {
                    authToken = data.token;
                    localStorage.setItem('adminToken', authToken);
                    document.getElementById('adminUsername').textContent = data.user.username;
                    showDashboard();
                    loadConfessions();
                } else {
                    errorMessage.textContent = data.message || '登录失败';
                    errorMessage.classList.remove('d-none');
                    setTimeout(() => {
                        errorMessage.classList.add('d-none');
                    }, 3000);
                }
            })
            .catch(error => {
                console.error('登录失败:', error);
                errorMessage.textContent = '登录失败，请重试';
                errorMessage.classList.remove('d-none');
            });
        });

        // 处理退出
        document.getElementById('logoutBtn').addEventListener('click', function() {
            localStorage.removeItem('adminToken');
            authToken = null;
            showLoginPage();
        });

        // 加载表白列表
        function loadConfessions() {
            if (!authToken) return;
            
            fetch('/api/admin/confessions', {
                headers: {
                    'Authorization': `Bearer ${authToken}`
                }
            })
            .then(response => response.json())
            .then(data => {
                const tableBody = document.getElementById('confessionTableBody');
                tableBody.innerHTML = '';
                
                if (data.length === 0) {
                    tableBody.innerHTML = '<tr><td colspan="8" class="text-center">暂无表白记录</td></tr>';
                    return;
                }
                
                data.forEach(confession => {
                    const typeText = {
                        'love': '恋爱',
                        'friendship': '友谊',
                        'admiration': '仰慕',
                        'thanks': '感谢'
                    }[confession.type];
                    
                    // 构建图片预览
                    let mediaHtml = '<td>';
                    if (confession.media && confession.media.length > 0) {
                        confession.media.forEach(media => {
                            mediaHtml += `<img src="${media.file_path}" class="media-preview me-1" alt="媒体文件">`;
                        });
                    } else {
                        mediaHtml += '无';
                    }
                    mediaHtml += '</td>';
                    
                    const row = document.createElement('tr');
                    row.innerHTML = `
                        <td>${confession.id}</td>
                        <td>${confession.to}</td>
                        <td>${confession.from}</td>
                        <td><span class="badge bg-info">${typeText}</span></td>
                        <td>${confession.content.substring(0, 50)}...</td>
                        ${mediaHtml}
                        <td>${confession.timestamp}</td>
                        <td>
                            <button class="btn btn-sm btn-outline-danger delete-btn" data-id="${confession.id}">
                                <i class="bi bi-trash"></i> 删除
                            </button>
                        </td>
                    `;
                    tableBody.appendChild(row);
                });
            })
            .catch(error => {
                console.error('加载表白失败:', error);
            });
        }

        // 删除表白
        document.addEventListener('click', function(e) {
            if (e.target.closest('.delete-btn')) {
                const btn = e.target.closest('.delete-btn');
                const id = btn.getAttribute('data-id');
                
                if (confirm('确定要删除这条表白吗？')) {
                    fetch(`/api/admin/confessions/${id}`, {
                        method: 'DELETE',
                        headers: {
                            'Authorization': `Bearer ${authToken}`
                        }
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            loadConfessions();
                            alert('删除成功！');
                        } else {
                            alert('删除失败：' + data.message);
                        }
                    })
                    .catch(error => {
                        console.error('删除表白失败:', error);
                        alert('删除失败，请重试');
                    });
                }
            }
        });

        // 图片模态框
        document.addEventListener('click', function(e) {
            if (e.target.classList.contains('media-preview')) {
                document.getElementById('modalImage').src = e.target.src;
                document.getElementById('imageModal').style.display = 'block';
            }
        });

        document.querySelector('.modal-close').addEventListener('click', function() {
            document.getElementById('imageModal').style.display = 'none';
        });

        window.addEventListener('click', function(e) {
            if (e.target === document.getElementById('imageModal')) {
                document.getElementById('imageModal').style.display = 'none';
            }
        });

        // 页面加载时检查认证状态
        document.addEventListener('DOMContentLoaded', checkAuth);
    </script>
</body>
</html>
"""

# 路由
@app.route('/')
def index():
    """返回表白墙首页"""
    return INDEX_TEMPLATE

@app.route('/admin')
def admin():
    """返回管理员页面"""
    return ADMIN_TEMPLATE

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """提供上传文件的访问"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/api/login', methods=['POST'])
def login():
    """管理员登录"""
    auth = request.get_json()
    
    if not auth or not auth.get('username') or not auth.get('password'):
        return jsonify({'message': '用户名和密码不能为空!'}), 400
    
    admin = Admin.query.filter_by(username=auth['username']).first()
    
    if not admin:
        return jsonify({'message': '用户名或密码错误!'}), 401
    
    if check_password_hash(admin.password, auth['password']):
        # 生成JWT令牌
        token = jwt.encode({
            'user_id': admin.id,
            'username': admin.username,
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.config['SECRET_KEY'], algorithm="HS256")
        
        return jsonify({
            'token': token,
            'user': {
                'id': admin.id,
                'username': admin.username
            }
        })
    
    return jsonify({'message': '用户名或密码错误!'}), 401

@app.route('/api/confessions', methods=['GET'])
def get_confessions():
    """获取表白列表（按日期分组）"""
    try:
        confessions = Confession.query.filter_by(is_deleted=False).order_by(Confession.timestamp.desc()).all()
        
        grouped_confessions = {}
        for confession in confessions:
            date = confession.timestamp.strftime('%Y-%m-%d')
            
            if date not in grouped_confessions:
                grouped_confessions[date] = {
                    'date': date,
                    'display_date': confession.timestamp.strftime('%Y年%m月%d日'),
                    'confessions': []
                }
            
            # 获取媒体文件
            media_list = []
            for media in confession.media:
                media_list.append({
                    'id': media.id,
                    'filename': media.filename,
                    'original_filename': media.original_filename,
                    'file_path': url_for('uploaded_file', filename=media.filename),
                    'file_type': media.file_type,
                    'file_size': media.file_size
                })
            
            grouped_confessions[date]['confessions'].append({
                'id': confession.id,
                'to': confession.to,
                'from': confession.from_,
                'content': confession.content,
                'type': confession.type,
                'likes': confession.likes,
                'timestamp': confession.timestamp.strftime('%H:%M'),
                'media': media_list
            })
        
        return jsonify(list(grouped_confessions.values()))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/confessions', methods=['POST'])
def create_confession():
    """发布表白"""
    try:
        # 获取表单数据
        to = request.form.get('to')
        from_ = request.form.get('from')
        content = request.form.get('content')
        type_ = request.form.get('type', 'love')
        
        if not all([to, from_, content]):
            return jsonify({'success': False, 'message': '缺少必要的字段'}), 400
        
        # 创建表白记录
        confession = Confession(
            to=to,
            from_=from_,
            content=content,
            type=type_
        )
        
        db.session.add(confession)
        db.session.flush()  # 刷新数据库以获取confession.id
        
        # 处理上传的图片
        if 'images' in request.files:
            files = request.files.getlist('images')
            for file in files:
                if file and file.filename and allowed_file(file.filename):
                    # 生成安全的文件名
                    original_filename = secure_filename(file.filename)
                    unique_id = str(uuid.uuid4())
                    file_extension = original_filename.rsplit('.', 1)[1].lower()
                    filename = f"{unique_id}.{file_extension}"
                    
                    # 保存文件
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(file_path)
                    
                    # 记录到数据库
                    media = Media(
                        confession_id=confession.id,
                        filename=filename,
                        original_filename=original_filename,
                        file_path=file_path,
                        file_type=file.content_type,
                        file_size=os.path.getsize(file_path)
                    )
                    db.session.add(media)
        
        db.session.commit()
        
        return jsonify({'success': True, 'id': confession.id})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/confessions/<int:id>/like', methods=['POST'])
def like_confession(id):
    """点赞表白"""
    try:
        confession = Confession.query.get(id)
        if confession:
            confession.likes += 1
            db.session.commit()
            return jsonify({'success': True, 'likes': confession.likes})
        return jsonify({'success': False, 'message': '表白不存在'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/admin/confessions', methods=['GET'])
def admin_get_confessions():
    """管理员获取表白列表"""
    try:
        # 验证JWT令牌
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'message': '缺少认证令牌!'}), 401
        
        token = auth_header.split(' ')[1]
        try:
            jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
        except:
            return jsonify({'message': '令牌无效!'}), 401
        
        confessions = Confession.query.order_by(Confession.timestamp.desc()).all()
        
        result = []
        for confession in confessions:
            # 获取媒体文件
            media_list = []
            for media in confession.media:
                media_list.append({
                    'id': media.id,
                    'filename': media.filename,
                    'original_filename': media.original_filename,
                    'file_path': url_for('uploaded_file', filename=media.filename),
                    'file_type': media.file_type,
                    'file_size': media.file_size
                })
            
            result.append({
                'id': confession.id,
                'to': confession.to,
                'from': confession.from_,
                'content': confession.content,
                'type': confession.type,
                'likes': confession.likes,
                'timestamp': confession.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'is_deleted': confession.is_deleted,
                'media': media_list
            })
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/confessions/<int:id>', methods=['DELETE'])
def admin_delete_confession(id):
    """管理员删除表白"""
    try:
        # 验证JWT令牌
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'message': '缺少认证令牌!'}), 401
        
        token = auth_header.split(' ')[1]
        try:
            jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
        except:
            return jsonify({'message': '令牌无效!'}), 401
        
        confession = Confession.query.get(id)
        if confession:
            # 删除关联的媒体文件
            for media in confession.media:
                try:
                    # 尝试删除文件
                    os.remove(media.file_path)
                except:
                    pass  # 忽略文件删除错误
            
            # 软删除表白（标记为已删除，但保留记录）
            confession.is_deleted = True
            db.session.commit()
            return jsonify({'success': True})
        return jsonify({'success': False, 'message': '表白不存在'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# 启动应用
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)