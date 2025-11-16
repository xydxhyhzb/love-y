# -*- coding: utf-8 -*-
"""
校园表白墙系统 - 主应用文件
支持表白发布、图片上传、按日期浏览表白和管理员管理功能
"""

import os
import uuid
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_from_directory, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, jwt_required, create_access_token, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image
import json

# 创建Flask应用
app = Flask(__name__)

# 配置应用
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'database', 'confession_wall.db')
uploads_path = os.path.join(basedir, 'uploads')

# 确保目录存在
os.makedirs(os.path.dirname(db_path), exist_ok=True)
os.makedirs(uploads_path, exist_ok=True)
os.makedirs(os.path.join(uploads_path, 'images'), exist_ok=True)

app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['JWT_SECRET_KEY'] = 'jwt-secret-string'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['UPLOAD_FOLDER'] = os.path.join(uploads_path, 'images')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# 初始化扩展
db = SQLAlchemy(app)
jwt = JWTManager(app)

# 数据模型
class Confession(db.Model):
    """表白模型"""
    id = db.Column(db.Integer, primary_key=True)
    to_who = db.Column(db.String(100), nullable=False)
    from_who = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    content = db.Column(db.Text, nullable=False)
    images = db.Column(db.Text)  # JSON格式存储图片路径
    likes = db.Column(db.Integer, default=0)
    is_deleted = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    date = db.Column(db.String(10), nullable=False)  # 格式: YYYY-MM-DD

    def to_dict(self):
        return {
            'id': self.id,
            'to_who': self.to_who,
            'from_who': self.from_who,
            'type': self.type,
            'content': self.content,
            'images': json.loads(self.images) if self.images else [],
            'likes': self.likes,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'date': self.date
        }

class Admin(db.Model):
    """管理员模型"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 工具函数
def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def resize_image(image_path, max_size=(800, 800)):
    """调整图片大小"""
    try:
        img = Image.open(image_path)
        img.thumbnail(max_size, Image.LANCZOS)
        img.save(image_path, optimize=True, quality=85)
        return True
    except Exception as e:
        print(f"Error resizing image: {e}")
        return False

# 初始化管理员账户
def init_admin():
    """初始化管理员账户"""
    with app.app_context():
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

# 路由定义
@app.route('/')
def index():
    """主页 - 返回表白墙页面"""
    return render_template('confession.html')

@app.route('/admin')
def admin():
    """返回管理员页面"""
    return render_template('admin.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """提供上传文件的访问"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# API路由
@app.route('/api/confessions', methods=['GET'])
def get_confessions():
    """获取表白列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10
        
        # 只获取未删除的表白，按创建时间倒序
        confessions = Confession.query.filter_by(is_deleted=False)\
            .order_by(Confession.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'confessions': [c.to_dict() for c in confessions.items],
            'has_next': confessions.has_next,
            'has_prev': confessions.has_prev,
            'total': confessions.total
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/confessions/by-date', methods=['GET'])
def get_confessions_by_date():
    """按日期获取表白列表"""
    try:
        # 获取所有表白的日期统计
        date_stats = db.session.query(
            Confession.date,
            db.func.count(Confession.id).label('count')
        ).filter_by(is_deleted=False)\
         .group_by(Confession.date)\
         .order_by(Confession.date.desc())\
         .all()
        
        # 获取指定日期的表白
        target_date = request.args.get('date')
        if target_date:
            page = request.args.get('page', 1, type=int)
            per_page = 10
            
            confessions = Confession.query.filter_by(
                date=target_date, is_deleted=False
            ).order_by(Confession.created_at.desc())\
             .paginate(page=page, per_page=per_page, error_out=False)
            
            confessions_data = [c.to_dict() for c in confessions.items]
            has_next = confessions.has_next
        else:
            # 返回所有表白，按日期分组
            all_confessions = Confession.query.filter_by(is_deleted=False)\
                .order_by(Confession.date.desc(), Confession.created_at.desc())\
                .all()
            
            # 按日期分组
            grouped_confessions = {}
            for c in all_confessions:
                date = c.date
                if date not in grouped_confessions:
                    grouped_confessions[date] = []
                grouped_confessions[date].append(c.to_dict())
            
            # 每个日期只返回前10条
            confessions_data = []
            for date in sorted(grouped_confessions.keys(), reverse=True):
                confessions_data.extend(grouped_confessions[date][:10])
            
            has_next = False  # 不支持分页加载更多
        
        return jsonify({
            'date_stats': [{'date': stat.date, 'count': stat.count} for stat in date_stats],
            'confessions': confessions_data,
            'has_next': has_next,
            'current_date': target_date
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/confessions', methods=['POST'])
def create_confession():
    """创建新的表白"""
    try:
        data = request.form
        images = request.files.getlist('images')
        
        # 处理图片上传
        image_paths = []
        for img in images:
            if img and allowed_file(img.filename):
                # 生成唯一文件名
                filename = str(uuid.uuid4()) + '.' + secure_filename(img.filename).rsplit('.', 1)[1]
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                img.save(filepath)
                
                # 调整图片大小
                resize_image(filepath)
                
                image_paths.append(filename)
        
        # 创建表白记录
        confession = Confession(
            to_who=data['to'],
            from_who=data['from'],
            type=data['type'],
            content=data['content'],
            images=json.dumps(image_paths) if image_paths else None,
            date=datetime.now().strftime('%Y-%m-%d')
        )
        
        db.session.add(confession)
        db.session.commit()
        
        return jsonify({'success': True, 'message': '表白发布成功！'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/confessions/<int:confession_id>/like', methods=['POST'])
def like_confession(confession_id):
    """点赞表白"""
    try:
        confession = Confession.query.get_or_404(confession_id)
        if confession.is_deleted:
            return jsonify({'error': '该表白已被删除'}), 404
        
        confession.likes += 1
        db.session.commit()
        
        return jsonify({
            'success': True,
            'likes': confession.likes
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 管理员API
@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    """管理员登录"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        admin = Admin.query.filter_by(username=username).first()
        if admin and admin.is_active and check_password_hash(admin.password, password):
            access_token = create_access_token(identity=admin.id)
            return jsonify({
                'success': True,
                'token': access_token,
                'username': admin.username
            })
        else:
            return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/confessions', methods=['GET'])
@jwt_required()
def get_admin_confessions():
    """管理员获取表白列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 20
        
        # 管理员可以查看所有表白，包括已删除的
        confessions = Confession.query.order_by(Confession.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'confessions': [c.to_dict() for c in confessions.items],
            'has_next': confessions.has_next,
            'has_prev': confessions.has_prev,
            'total': confessions.total
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/confessions/by-date', methods=['GET'])
@jwt_required()
def get_admin_confessions_by_date():
    """管理员按日期获取表白列表"""
    try:
        # 获取所有表白的日期统计
        date_stats = db.session.query(
            Confession.date,
            db.func.count(Confession.id).label('count'),
            db.func.sum(db.case([(Confession.is_deleted == False, 1)], else_=0)).label('active_count')
        ).group_by(Confession.date)\
         .order_by(Confession.date.desc())\
         .all()
        
        # 获取指定日期的表白
        target_date = request.args.get('date')
        if target_date:
            confessions = Confession.query.filter_by(date=target_date)\
                .order_by(Confession.created_at.desc())\
                .all()
            
            confessions_data = [c.to_dict() for c in confessions]
        else:
            confessions_data = []
        
        return jsonify({
            'date_stats': [{'date': stat.date, 'count': stat.count, 'active_count': stat.active_count} for stat in date_stats],
            'confessions': confessions_data,
            'current_date': target_date
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/confessions/<int:confession_id>', methods=['DELETE'])
@jwt_required()
def delete_confession(confession_id):
    """删除表白"""
    try:
        confession = Confession.query.get_or_404(confession_id)
        
        # 删除关联的图片文件
        if confession.images:
            image_paths = json.loads(confession.images)
            for img_path in image_paths:
                full_path = os.path.join(app.config['UPLOAD_FOLDER'], img_path)
                if os.path.exists(full_path):
                    os.remove(full_path)
        
        db.session.delete(confession)
        db.session.commit()
        
        return jsonify({'success': True, 'message': '表白已删除'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/confessions/date/<date>', methods=['DELETE'])
@jwt_required()
def delete_confessions_by_date(date):
    """删除指定日期的所有表白"""
    try:
        confessions = Confession.query.filter_by(date=date).all()
        
        # 删除所有关联的图片文件
        for confession in confessions:
            if confession.images:
                image_paths = json.loads(confession.images)
                for img_path in image_paths:
                    full_path = os.path.join(app.config['UPLOAD_FOLDER'], img_path)
                    if os.path.exists(full_path):
                        os.remove(full_path)
        
        # 删除数据库记录
        Confession.query.filter_by(date=date).delete()
        db.session.commit()
        
        return jsonify({'success': True, 'message': f'已删除 {date} 的所有表白'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 初始化数据库
@app.before_first_request
def create_tables():
    """创建数据库表"""
    db.create_all()
    init_admin()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_admin()
    app.run(host='0.0.0.0', port=5000, debug=True)