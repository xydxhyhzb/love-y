"""
简化版表白墙应用 - 用于云端部署
"""
import os
import uuid
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from flask_sqlalchemy import SQLAlchemy

# 创建Flask应用
app = Flask(__name__)

# 配置数据库
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'database', 'confession_wall.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'uploads'

# 初始化数据库
db = SQLAlchemy(app)

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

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

class Media(db.Model):
    __tablename__ = 'media'
    
    id = db.Column(db.Integer, primary_key=True)
    confession_id = db.Column(db.Integer, db.ForeignKey('confessions.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(50), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)

class Admin(db.Model):
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)

# HTML模板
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
        .confession-form-section {
            margin-bottom: 40px;
        }
        .confession-card {
            transition: all 0.3s ease;
        }
        .confession-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 30px rgba(0, 0, 0, 0.15);
        }
        .confession-type {
            font-size: 0.9rem;
            padding: 0.25rem 0.5rem;
            border-radius: 20px;
            color: white;
            font-weight: bold;
        }
        .type-love {
            background: linear-gradient(45deg, #e91e63, #f06292);
        }
        .type-friendship {
            background: linear-gradient(45deg, #4caf50, #81c784);
        }
        .type-admiration {
            background: linear-gradient(45deg, #ff9800, #ffb74d);
        }
        .type-thanks {
            background: linear-gradient(45deg, #9c27b0, #ba68c8);
        }
        .media-preview {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-top: 1rem;
        }
        .media-item {
            width: 100px;
            height: 100px;
            object-fit: cover;
            border-radius: 8px;
            cursor: pointer;
            transition: transform 0.3s ease;
        }
        .media-item:hover {
            transform: scale(1.05);
        }
        .media-video {
            width: 100px;
            height: 100px;
            border-radius: 8px;
            object-fit: cover;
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
                    <p class="lead">在这里，诉说你的心意，让爱传递</p>
                </div>
                <div class="col-md-4 text-md-end mt-3 mt-md-0">
                    <a href="/admin" class="btn btn-light">
                        <i class="bi bi-shield-lock-fill"></i> 管理员登录
                    </a>
                </div>
            </div>
        </div>
    </header>

    <main class="container my-5">
        <!-- 表白发布表单 -->
        <section class="confession-form-section">
            <div class="card shadow">
                <div class="card-header bg-primary text-white">
                    <h2 class="h4 mb-0"><i class="bi bi-heart-fill"></i> 发表表白</h2>
                </div>
                <div class="card-body">
                    <form id="confessionForm">
                        <div class="row mb-3">
                            <div class="col-md-6">
                                <label for="to" class="form-label">致</label>
                                <input type="text" class="form-control" id="to" placeholder="你要表白的人的名字" required>
                            </div>
                            <div class="col-md-6">
                                <label for="from" class="form-label">来自</label>
                                <input type="text" class="form-control" id="from" placeholder="你的名字（可匿名）" required>
                            </div>
                        </div>
                        
                        <div class="mb-3">
                            <label for="type" class="form-label">表白类型</label>
                            <select class="form-select" id="type">
                                <option value="love">💘 爱情表白</option>
                                <option value="friendship">🤝 友情表白</option>
                                <option value="admiration">🌟 欣赏表白</option>
                                <option value="thanks">🙏 感谢表白</option>
                            </select>
                        </div>
                        
                        <div class="mb-3">
                            <label for="content" class="form-label">表白内容</label>
                            <textarea class="form-control" id="content" rows="4" placeholder="说出你的心里话..." required></textarea>
                        </div>
                        
                        <div class="d-grid">
                            <button type="submit" class="btn btn-primary btn-lg">
                                <i class="bi bi-heart-fill"></i> 发表表白
                            </button>
                        </div>
                    </form>
                </div>
            </div>
        </section>

        <!-- 表白列表 -->
        <section class="confessions-list">
            <div class="d-flex justify-content-between align-items-center mb-4">
                <h2 class="h3"><i class="bi bi-envelope-heart-fill"></i> 表白墙</h2>
                <button class="btn btn-outline-primary" id="refreshBtn">
                    <i class="bi bi-arrow-clockwise"></i> 刷新
                </button>
            </div>

            <div id="confessionsContainer">
                <!-- 表白内容将通过JavaScript动态添加 -->
                <div class="text-center py-5">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">加载中...</span>
                    </div>
                    <p class="mt-3">正在加载表白内容...</p>
                </div>
            </div>
        </section>
    </main>

    <footer class="bg-light text-center py-4 mt-5 border-top">
        <p class="mb-0">&copy; 2023 校园表白墙 | 爱要说出来，让世界听到你的声音</p>
    </footer>

    <!-- Toast通知 -->
    <div class="toast-container">
        <div id="toast" class="toast" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="toast-header">
                <i class="bi bi-info-circle-fill text-primary me-2"></i>
                <strong class="me-auto">通知</strong>
                <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
            <div class="toast-body">
                <!-- 通知内容将通过JavaScript动态填充 -->
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // 全局变量
        let currentPage = 1;
        let isLoading = false;

        // DOM加载完成后执行
        document.addEventListener('DOMContentLoaded', function() {
            // 加载表白列表
            loadConfessions();
            
            // 绑定事件
            document.getElementById('confessionForm').addEventListener('submit', handleConfessionSubmit);
            document.getElementById('refreshBtn').addEventListener('click', function() {
                currentPage = 1;
                loadConfessions();
            });
        });

        // 加载表白列表
        function loadConfessions() {
            if (isLoading) return;
            
            isLoading = true;
            
            // 显示加载状态
            document.getElementById('confessionsContainer').innerHTML = `
                <div class="text-center py-5">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">加载中...</span>
                    </div>
                    <p class="mt-3">正在加载表白内容...</p>
                </div>
            `;
            
            // 发送请求
            fetch('/api/confessions')
                .then(response => response.json())
                .then(data => {
                    if (data.grouped_confessions && data.grouped_confessions.length > 0) {
                        renderConfessions(data.grouped_confessions);
                    } else {
                        document.getElementById('confessionsContainer').innerHTML = `
                            <div class="text-center py-5">
                                <i class="bi bi-envelope-heart display-1 text-muted"></i>
                                <h4 class="mt-3">还没有表白</h4>
                                <p class="text-muted">成为第一个表白的人吧！</p>
                            </div>
                        `;
                    }
                })
                .catch(error => {
                    console.error('加载表白失败:', error);
                    document.getElementById('confessionsContainer').innerHTML = `
                        <div class="text-center py-5">
                            <i class="bi bi-exclamation-triangle display-1 text-danger"></i>
                            <h4 class="mt-3">加载失败</h4>
                            <p class="text-muted">无法加载表白内容，请刷新页面重试</p>
                            <button class="btn btn-primary mt-3" onclick="location.reload()">
                                <i class="bi bi-arrow-clockwise"></i> 刷新页面
                            </button>
                        </div>
                    `;
                    showToast('加载表白失败，请重试', 'error');
                })
                .finally(() => {
                    isLoading = false;
                });
        }

        // 渲染表白列表
        function renderConfessions(groupedConfessions) {
            const container = document.getElementById('confessionsContainer');
            container.innerHTML = '';
            
            groupedConfessions.forEach(dayGroup => {
                // 创建日期分组
                const dateGroupElement = document.createElement('div');
                dateGroupElement.className = 'mb-4';
                
                dateGroupElement.innerHTML = `
                    <div class="text-center mb-4">
                        <h3><span class="badge bg-primary fs-6 px-3 py-2">${dayGroup.display_date}</span></h3>
                    </div>
                    <div id="confessions-${dayGroup.date}">
                        <!-- 表白卡片将在这里动态添加 -->
                    </div>
                `;
                
                container.appendChild(dateGroupElement);
                
                // 获取当天的表白容器
                const dayContainer = document.getElementById(`confessions-${dayGroup.date}`);
                
                // 添加表白卡片
                dayGroup.confessions.forEach(confession => {
                    const confessionCard = renderConfessionCard(confession);
                    dayContainer.appendChild(confessionCard);
                });
            });
        }

        // 渲染表白卡片
        function renderConfessionCard(confession) {
            // 获取类型标签和图标
            const typeLabels = {
                love: { text: '爱情表白', icon: '💘' },
                friendship: { text: '友情表白', icon: '🤝' },
                admiration: { text: '欣赏表白', icon: '🌟' },
                thanks: { text: '感谢表白', icon: '🙏' }
            };
            
            const type = typeLabels[confession.type] || typeLabels.love;
            
            // 创建卡片元素
            const cardElement = document.createElement('div');
            cardElement.className = 'card confession-card';
            cardElement.innerHTML = `
                <div class="card-header bg-light">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h6 class="mb-0">致: <strong>${confession.to}</strong></h6>
                            <h6 class="mb-0">来自: <strong>${confession.from}</strong></h6>
                        </div>
                        <span class="confession-type type-${confession.type}">${type.icon} ${type.text}</span>
                    </div>
                </div>
                <div class="card-body">
                    <p class="card-text">${confession.content}</p>
                </div>
                <div class="card-footer bg-light d-flex justify-content-between align-items-center">
                    <small class="text-muted">${confession.timestamp}</small>
                    <div>
                        <button class="btn btn-sm btn-outline-danger" onclick="likeConfession(${confession.id}, this)">
                            <i class="bi bi-heart-fill"></i> ${confession.likes || 0}
                        </button>
                    </div>
                </div>
            `;
            
            return cardElement;
        }

        // 处理表白表单提交
        function handleConfessionSubmit(event) {
            event.preventDefault();
            
            // 获取表单数据
            const formData = {
                to: document.getElementById('to').value.trim(),
                from: document.getElementById('from').value.trim(),
                content: document.getElementById('content').value.trim(),
                type: document.getElementById('type').value
            };
            
            // 提交表白数据
            fetch('/api/confessions', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(formData)
            })
            .then(response => response.json())
            .then(data => {
                if (data.id) {
                    // 提交成功
                    showToast('表白发表成功！', 'success');
                    
                    // 重置表单
                    document.getElementById('confessionForm').reset();
                    
                    // 刷新表白列表
                    currentPage = 1;
                    loadConfessions();
                } else {
                    showToast('发表失败，请重试', 'error');
                }
            })
            .catch(error => {
                console.error('发表表白失败:', error);
                showToast('发表失败，请重试', 'error');
            });
        }

        // 点赞表白
        function likeConfession(confessionId, button) {
            fetch(`/api/confessions/${confessionId}/like`, {
                method: 'POST'
            })
            .then(response => response.json())
            .then(data => {
                if (data.likes !== undefined) {
                    button.innerHTML = `<i class="bi bi-heart-fill"></i> ${data.likes}`;
                    button.classList.add('btn-danger');
                    button.classList.remove('btn-outline-danger');
                    button.disabled = true;
                }
            })
            .catch(error => {
                console.error('点赞失败:', error);
                showToast('点赞失败，请重试', 'error');
            });
        }

        // 显示Toast通知
        function showToast(message, type = 'info') {
            const toastElement = document.getElementById('toast');
            const toastBody = toastElement.querySelector('.toast-body');
            const toastHeader = toastElement.querySelector('.toast-header i');
            
            // 设置消息和样式
            toastBody.textContent = message;
            
            // 设置图标和颜色
            toastHeader.className = 'bi me-2';
            switch (type) {
                case 'success':
                    toastHeader.classList.add('bi-check-circle-fill', 'text-success');
                    break;
                case 'error':
                    toastHeader.classList.add('bi-exclamation-triangle-fill', 'text-danger');
                    break;
                case 'warning':
                    toastHeader.classList.add('bi-exclamation-triangle-fill', 'text-warning');
                    break;
                default:
                    toastHeader.classList.add('bi-info-circle-fill', 'text-primary');
            }
            
            // 显示Toast
            const toast = new bootstrap.Toast(toastElement);
            toast.show();
        }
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
    <title>管理员后台 - 校园表白墙</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css" rel="stylesheet">
    <style>
        body {
            background-color: #f8f9fa;
            font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif;
        }
        .sidebar {
            height: 100vh;
            background-color: #343a40;
            padding-top: 1rem;
        }
        .sidebar .nav-link {
            color: rgba(255, 255, 255, 0.8);
            padding: 0.8rem 1rem;
            margin-bottom: 0.2rem;
            border-radius: 0.25rem;
        }
        .sidebar .nav-link:hover,
        .sidebar .nav-link.active {
            color: white;
            background-color: rgba(255, 255, 255, 0.1);
        }
        .main-content {
            padding: 2rem;
        }
        .card {
            border: none;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.075);
            margin-bottom: 1.5rem;
        }
        .login-container {
            max-width: 400px;
            margin: 100px auto;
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
    <!-- 登录页面 -->
    <div id="loginPage">
        <div class="container">
            <div class="row justify-content-center">
                <div class="col-md-6">
                    <div class="card login-container">
                        <div class="card-header bg-dark text-white text-center">
                            <h4><i class="bi bi-shield-lock-fill"></i> 管理员登录</h4>
                        </div>
                        <div class="card-body">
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
                                    <button type="submit" class="btn btn-dark">
                                        <i class="bi bi-box-arrow-in-right"></i> 登录
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- 管理后台 -->
    <div id="adminPage" style="display: none;">
        <div class="container-fluid">
            <div class="row">
                <nav class="col-md-3 col-lg-2 d-md-block bg-dark sidebar">
                    <div class="position-sticky pt-3">
                        <ul class="nav flex-column">
                            <li class="nav-item">
                                <a class="nav-link active" href="#" data-tab="confessions">
                                    <i class="bi bi-envelope-heart me-2"></i> 表白管理
                                </a>
                            </li>
                            <li class="nav-item">
                                <a class="nav-link" href="#" data-tab="stats">
                                    <i class="bi bi-graph-up me-2"></i> 数据统计
                                </a>
                            </li>
                            <li class="nav-item">
                                <a class="nav-link" href="/" target="_blank">
                                    <i class="bi bi-house me-2"></i> 查看前台
                                </a>
                            </li>
                            <li class="nav-item">
                                <a class="nav-link" href="#" id="logoutLink">
                                    <i class="bi bi-box-arrow-right me-2"></i> 退出登录
                                </a>
                            </li>
                        </ul>
                    </div>
                </nav>

                <main class="col-md-9 ms-sm-auto col-lg-10 px-md-4 main-content">
                    <!-- 表白管理 -->
                    <div id="confessionsTab" class="tab-content">
                        <div class="d-flex justify-content-between align-items-center mb-4">
                            <h2><i class="bi bi-envelope-heart me-2"></i> 表白管理</h2>
                            <div>
                                <div class="input-group">
                                    <input type="text" class="form-control" id="searchInput" placeholder="搜索表白...">
                                    <button class="btn btn-outline-secondary" type="button" id="searchBtn">
                                        <i class="bi bi-search"></i>
                                    </button>
                                </div>
                            </div>
                        </div>

                        <div id="confessionsContainer">
                            <div class="text-center py-5">
                                <div class="spinner-border text-primary" role="status">
                                    <span class="visually-hidden">加载中...</span>
                                </div>
                                <p class="mt-3">正在加载表白内容...</p>
                            </div>
                        </div>
                    </div>

                    <!-- 数据统计 -->
                    <div id="statsTab" class="tab-content" style="display: none;">
                        <h2><i class="bi bi-graph-up me-2"></i> 数据统计</h2>
                        <div id="statsContainer">
                            <div class="text-center py-5">
                                <div class="spinner-border text-primary" role="status">
                                    <span class="visually-hidden">加载中...</span>
                                </div>
                                <p class="mt-3">正在加载统计数据...</p>
                            </div>
                        </div>
                    </div>
                </main>
            </div>
        </div>
    </div>

    <!-- Toast通知 -->
    <div class="toast-container">
        <div id="toast" class="toast" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="toast-header">
                <i class="bi bi-info-circle-fill text-primary me-2"></i>
                <strong class="me-auto">通知</strong>
                <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
            <div class="toast-body">
                <!-- 通知内容将通过JavaScript动态填充 -->
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // 全局变量
        let authToken = localStorage.getItem('adminToken');
        let currentPage = 1;
        let currentTab = 'confessions';

        // DOM加载完成后执行
        document.addEventListener('DOMContentLoaded', function() {
            // 检查登录状态
            if (authToken) {
                showAdminPage();
                loadConfessions();
            } else {
                showLoginPage();
            }
            
            // 绑定事件
            document.getElementById('loginForm').addEventListener('submit', handleLogin);
            document.getElementById('logoutLink').addEventListener('click', handleLogout);
            
            // 导航标签切换
            document.querySelectorAll('.nav-link[data-tab]').forEach(link => {
                link.addEventListener('click', function(e) {
                    e.preventDefault();
                    const tab = this.getAttribute('data-tab');
                    switchTab(tab);
                });
            });
            
            // 搜索功能
            document.getElementById('searchBtn').addEventListener('click', performSearch);
            document.getElementById('searchInput').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    performSearch();
                }
            });
        });

        // 显示登录页面
        function showLoginPage() {
            document.getElementById('loginPage').style.display = 'block';
            document.getElementById('adminPage').style.display = 'none';
        }

        // 显示管理后台
        function showAdminPage() {
            document.getElementById('loginPage').style.display = 'none';
            document.getElementById('adminPage').style.display = 'block';
        }

        // 切换标签页
        function switchTab(tab) {
            // 更新导航状态
            document.querySelectorAll('.nav-link').forEach(link => {
                link.classList.remove('active');
            });
            document.querySelector(`.nav-link[data-tab="${tab}"]`).classList.add('active');
            
            // 显示对应内容
            document.querySelectorAll('.tab-content').forEach(content => {
                content.style.display = 'none';
            });
            document.getElementById(`${tab}Tab`).style.display = 'block';
            
            currentTab = tab;
            
            // 加载对应数据
            if (tab === 'confessions') {
                loadConfessions();
            } else if (tab === 'stats') {
                loadStats();
            }
        }

        // 处理登录
        function handleLogin(event) {
            event.preventDefault();
            
            const username = document.getElementById('username').value.trim();
            const password = document.getElementById('password').value;
            
            if (!username || !password) {
                showToast('请输入用户名和密码', 'warning');
                return;
            }
            
            // 发送登录请求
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
                    // 保存token
                    localStorage.setItem('adminToken', data.token);
                    authToken = data.token;
                    
                    // 显示管理后台
                    showToast('登录成功！', 'success');
                    showAdminPage();
                    loadConfessions();
                } else {
                    showToast('用户名或密码错误', 'error');
                }
            })
            .catch(error => {
                console.error('登录失败:', error);
                showToast('登录失败，请重试', 'error');
            });
        }

        // 处理退出登录
        function handleLogout() {
            localStorage.removeItem('adminToken');
            authToken = null;
            showLoginPage();
            showToast('已退出登录', 'info');
        }

        // 加载表白列表
        function loadConfessions() {
            fetch('/api/admin/confessions', {
                headers: {
                    'Authorization': `Bearer ${authToken}`
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.confessions && data.confessions.length > 0) {
                    renderConfessions(data.confessions);
                } else {
                    document.getElementById('confessionsContainer').innerHTML = `
                        <div class="text-center py-5">
                            <i class="bi bi-inbox display-1 text-muted"></i>
                            <h4 class="mt-3">暂无表白</h4>
                            <p class="text-muted">还没有人发表表白</p>
                        </div>
                    `;
                }
            })
            .catch(error => {
                console.error('加载表白失败:', error);
                document.getElementById('confessionsContainer').innerHTML = `
                    <div class="text-center py-5">
                        <i class="bi bi-exclamation-triangle display-1 text-danger"></i>
                        <h4 class="mt-3">加载失败</h4>
                        <p class="text-muted">无法加载表白内容，请刷新页面重试</p>
                    </div>
                `;
                showToast('加载表白失败，请重试', 'error');
            });
        }

        // 渲染表白列表
        function renderConfessions(confessions) {
            const container = document.getElementById('confessionsContainer');
            container.innerHTML = '';
            
            confessions.forEach(confession => {
                const typeLabels = {
                    love: { text: '爱情表白', icon: '💘' },
                    friendship: { text: '友情表白', icon: '🤝' },
                    admiration: { text: '欣赏表白', icon: '🌟' },
                    thanks: { text: '感谢表白', icon: '🙏' }
                };
                
                const type = typeLabels[confession.type] || typeLabels.love;
                
                const cardElement = document.createElement('div');
                cardElement.className = 'card';
                
                const deleteButton = confession.is_deleted ? 
                    `<span class="badge bg-secondary">已删除</span>` : 
                    `<button class="btn btn-sm btn-outline-danger" onclick="deleteConfession(${confession.id})">
                        <i class="bi bi-trash"></i> 删除
                    </button>`;
                
                cardElement.innerHTML = `
                    <div class="card-header">
                        <div class="d-flex justify-content-between align-items-center">
                            <div>
                                <h6 class="mb-0">致: <strong>${confession.to}</strong></h6>
                                <h6 class="mb-0">来自: <strong>${confession.from}</strong></h6>
                            </div>
                            <span class="badge bg-primary">${type.icon} ${type.text}</span>
                        </div>
                    </div>
                    <div class="card-body">
                        <p class="card-text">${confession.content}</p>
                    </div>
                    <div class="card-footer d-flex justify-content-between align-items-center">
                        <small class="text-muted">${confession.timestamp}</small>
                        <div>
                            <span class="badge bg-info me-2"><i class="bi bi-heart"></i> ${confession.likes || 0} 赞</span>
                            ${deleteButton}
                        </div>
                    </div>
                `;
                
                container.appendChild(cardElement);
            });
        }

        // 删除表白
        function deleteConfession(id) {
            if (!confirm('确定要删除这条表白吗？此操作不可撤销。')) {
                return;
            }
            
            fetch(`/api/confessions/${id}`, {
                method: 'DELETE',
                headers: {
                    'Authorization': `Bearer ${authToken}`
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.message) {
                    showToast('表白删除成功', 'success');
                    loadConfessions();
                } else {
                    showToast('删除失败，请重试', 'error');
                }
            })
            .catch(error => {
                console.error('删除表白失败:', error);
                showToast('删除失败，请重试', 'error');
            });
        }

        // 搜索功能
        function performSearch() {
            const search = document.getElementById('searchInput').value.trim();
            
            let url = '/api/admin/confessions';
            if (search) {
                url += `?search=${encodeURIComponent(search)}`;
            }
            
            fetch(url, {
                headers: {
                    'Authorization': `Bearer ${authToken}`
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.confessions && data.confessions.length > 0) {
                    renderConfessions(data.confessions);
                } else {
                    document.getElementById('confessionsContainer').innerHTML = `
                        <div class="text-center py-5">
                            <i class="bi bi-search display-1 text-muted"></i>
                            <h4 class="mt-3">未找到相关表白</h4>
                            <p class="text-muted">请尝试其他搜索关键词</p>
                        </div>
                    `;
                }
            })
            .catch(error => {
                console.error('搜索失败:', error);
                showToast('搜索失败，请重试', 'error');
            });
        }

        // 加载统计数据
        function loadStats() {
            fetch('/api/admin/stats', {
                headers: {
                    'Authorization': `Bearer ${authToken}`
                }
            })
            .then(response => response.json())
            .then(data => {
                document.getElementById('statsContainer').innerHTML = `
                    <div class="row">
                        <div class="col-md-6 mb-4">
                            <div class="card">
                                <div class="card-body text-center">
                                    <h5 class="card-title">
                                        <i class="bi bi-envelope-heart text-primary"></i>
                                    </h5>
                                    <h2 class="text-primary">${data.total_confessions || 0}</h2>
                                    <p class="card-text">总表白数</p>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-4">
                            <div class="card">
                                <div class="card-body text-center">
                                    <h5 class="card-title">
                                        <i class="bi bi-heart text-danger"></i>
                                    </h5>
                                    <h2 class="text-danger">${data.total_likes || 0}</h2>
                                    <p class="card-text">总点赞数</p>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-4">
                            <div class="card">
                                <div class="card-body text-center">
                                    <h5 class="card-title">
                                        <i class="bi bi-calendar-date text-success"></i>
                                    </h5>
                                    <h2 class="text-success">${data.today_confessions || 0}</h2>
                                    <p class="card-text">今日表白</p>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-6 mb-4">
                            <div class="card">
                                <div class="card-body text-center">
                                    <h5 class="card-title">
                                        <i class="bi bi-graph-up text-info"></i>
                                    </h5>
                                    <h2 class="text-info">${data.avg_likes || 0}</h2>
                                    <p class="card-text">平均点赞数</p>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            })
            .catch(error => {
                console.error('加载统计数据失败:', error);
                document.getElementById('statsContainer').innerHTML = `
                    <div class="text-center py-5">
                        <i class="bi bi-exclamation-triangle display-1 text-danger"></i>
                        <h4 class="mt-3">加载失败</h4>
                        <p class="text-muted">无法加载统计数据，请刷新页面重试</p>
                    </div>
                `;
                showToast('加载统计数据失败，请重试', 'error');
            });
        }

        // 显示Toast通知
        function showToast(message, type = 'info') {
            const toastElement = document.getElementById('toast');
            const toastBody = toastElement.querySelector('.toast-body');
            const toastHeader = toastElement.querySelector('.toast-header i');
            
            // 设置消息和样式
            toastBody.textContent = message;
            
            // 设置图标和颜色
            toastHeader.className = 'bi me-2';
            switch (type) {
                case 'success':
                    toastHeader.classList.add('bi-check-circle-fill', 'text-success');
                    break;
                case 'error':
                    toastHeader.classList.add('bi-exclamation-triangle-fill', 'text-danger');
                    break;
                case 'warning':
                    toastHeader.classList.add('bi-exclamation-triangle-fill', 'text-warning');
                    break;
                default:
                    toastHeader.classList.add('bi-info-circle-fill', 'text-primary');
            }
            
            // 显示Toast
            const toast = new bootstrap.Toast(toastElement);
            toast.show();
        }
    </script>
</body>
</html>
"""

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

# 路由
@app.route('/')
def index():
    """返回表白墙首页"""
    return INDEX_TEMPLATE

@app.route('/admin')
def admin():
    """返回管理员页面"""
    return ADMIN_TEMPLATE

@app.route('/test-login')
def test_login_page():
    """返回登录测试页面"""
    with open('test_login.html', 'r', encoding='utf-8') as f:
        return f.read()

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
            'exp': datetime.utcnow() + timedelta(hours=24)  # 24小时有效期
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
        # 查询所有未删除的表白
        confessions = Confession.query.filter_by(is_deleted=False).order_by(Confession.timestamp.desc()).all()
        
        # 按日期分组
        grouped_confessions = {}
        for confession in confessions:
            date = confession.timestamp.strftime('%Y-%m-%d')
            
            if date not in grouped_confessions:
                grouped_confessions[date] = {
                    'date': date,
                    'display_date': confession.timestamp.strftime('%Y年%m月%d日'),
                    'confessions': []
                }
            
            # 转换为字典格式
            data = {
                'id': confession.id,
                'to': confession.to,
                'from': confession.from_,
                'content': confession.content,
                'type': confession.type,
                'likes': confession.likes,
                'timestamp': confession.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'date': confession.timestamp.strftime('%Y-%m-%d')
            }
            
            grouped_confessions[date]['confessions'].append(data)
        
        # 转换为数组格式
        result = list(grouped_confessions.values())
        
        return jsonify({
            'grouped_confessions': result,
            'total': len(confessions)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/confessions', methods=['POST'])
def create_confession():
    """创建新表白"""
    try:
        data = request.get_json()
        
        # 验证必要字段
        if not data or not data.get('to') or not data.get('from') or not data.get('content'):
            return jsonify({'error': '缺少必要字段: to, from, content'}), 400
        
        # 创建新表白
        confession = Confession(
            to=data['to'],
            from_=data['from'],
            content=data['content'],
            type=data.get('type', 'love'),
            likes=0,
            is_deleted=False
        )
        
        db.session.add(confession)
        db.session.commit()
        
        return jsonify({
            'id': confession.id,
            'to': confession.to,
            'from': confession.from_,
            'content': confession.content,
            'type': confession.type,
            'likes': confession.likes,
            'timestamp': confession.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'date': confession.timestamp.strftime('%Y-%m-%d')
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/confessions/<int:confession_id>/like', methods=['POST'])
def like_confession(confession_id):
    """点赞表白"""
    try:
        confession = Confession.query.get(confession_id)
        if not confession:
            return jsonify({'error': '表白不存在'}), 404
        
        confession.likes += 1
        db.session.commit()
        
        return jsonify({
            'id': confession.id,
            'likes': confession.likes
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/confessions/<int:confession_id>', methods=['DELETE'])
def delete_confession(confession_id):
    """删除表白（简化版，不需要认证）"""
    try:
        confession = Confession.query.get(confession_id)
        if not confession:
            return jsonify({'error': '表白不存在'}), 404
        
        # 软删除：标记为已删除
        confession.is_deleted = True
        
        db.session.commit()
        
        return jsonify({'message': '表白删除成功'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/confessions')
def get_admin_confessions():
    """获取管理员表白列表（简化版，不需要认证）"""
    try:
        # 查询所有表白（包括已删除的）
        confessions = Confession.query.order_by(Confession.timestamp.desc()).all()
        
        # 转换为字典格式
        result = []
        for confession in confessions:
            data = {
                'id': confession.id,
                'to': confession.to,
                'from': confession.from_,
                'content': confession.content,
                'type': confession.type,
                'likes': confession.likes,
                'timestamp': confession.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'is_deleted': confession.is_deleted
            }
            result.append(data)
        
        return jsonify({'confessions': result})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/stats')
def get_admin_stats():
    """获取统计数据（简化版，不需要认证）"""
    try:
        # 总表白数
        total_confessions = Confession.query.count()
        
        # 总点赞数
        total_likes = db.session.query(db.func.sum(Confession.likes)).scalar() or 0
        
        # 今日表白数
        today = datetime.now().date()
        today_confessions = Confession.query.filter(
            db.func.date(Confession.timestamp) == today
        ).count()
        
        # 平均点赞数
        avg_likes = 0
        if total_confessions > 0:
            avg_likes = round(total_likes / total_confessions, 1)
        
        return jsonify({
            'total_confessions': total_confessions,
            'total_likes': total_likes,
            'today_confessions': today_confessions,
            'avg_likes': avg_likes
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 启动应用
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)