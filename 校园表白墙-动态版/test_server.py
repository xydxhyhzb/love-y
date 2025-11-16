"""
简单的测试服务器，用于验证登录功能
"""
import os
import sys
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
import jwt
from models import db, Admin

# 添加项目根目录到系统路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 创建Flask应用
app = Flask(__name__)

# 配置
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'database', 'confession_wall.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'

# 初始化数据库
db.init_app(app)

@app.route('/test-login', methods=['POST'])
def test_login():
    """测试管理员登录"""
    print("收到登录请求")
    
    auth = request.get_json()
    print(f"登录数据: {auth}")
    
    if not auth or not auth.get('username') or not auth.get('password'):
        error_msg = '用户名和密码不能为空!'
        print(f"错误: {error_msg}")
        return jsonify({'message': error_msg}), 400
    
    username = auth['username']
    password = auth['password']
    print(f"尝试登录 - 用户名: {username}, 密码: {'*' * len(password)}")
    
    admin = Admin.query.filter_by(username=username).first()
    
    if not admin:
        error_msg = f'用户名 "{username}" 不存在!'
        print(f"错误: {error_msg}")
        
        # 检查数据库中的所有管理员
        all_admins = Admin.query.all()
        print(f"数据库中的所有管理员: {[(a.id, a.username, a.is_active) for a in all_admins]}")
        
        return jsonify({'message': '用户名或密码错误!'}), 401
    
    print(f"找到管理员: ID={admin.id}, 用户名={admin.username}, 激活状态={admin.is_active}")
    
    try:
        password_valid = check_password_hash(admin.password, password)
        print(f"密码验证结果: {password_valid}")
    except Exception as e:
        print(f"密码验证出错: {e}")
        password_valid = False
    
    if password_valid:
        print("登录成功!")
        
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
    else:
        error_msg = '密码错误!'
        print(f"错误: {error_msg}")
        return jsonify({'message': '用户名或密码错误!'}), 401

if __name__ == '__main__':
    with app.app_context():
        print("启动测试服务器...")
        print("使用以下命令测试:")
        print("curl -X POST http://localhost:5001/test-login -H 'Content-Type: application/json' -d '{\"username\":\"xky\",\"password\":\"120113\"}'")
        
    app.run(debug=True, port=5001)