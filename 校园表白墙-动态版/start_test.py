"""
测试启动脚本
"""
import os
import sys
import subprocess

# 添加项目根目录到系统路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def check_database():
    """检查数据库状态"""
    print("=== 检查数据库状态 ===")
    from models import db, Admin
    from flask import Flask
    
    app = Flask(__name__)
    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(basedir, 'database', 'confession_wall.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    
    with app.app_context():
        admin = Admin.query.filter_by(username='Xky').first()
        if admin:
            print(f"✓ 管理员账户存在: 用户名={admin.username}, ID={admin.id}")
            from werkzeug.security import check_password_hash
            if check_password_hash(admin.password, '120113'):
                print("✓ 密码验证成功")
            else:
                print("✗ 密码验证失败")
        else:
            print("✗ 管理员账户不存在")

def test_login_directly():
    """直接测试登录逻辑"""
    print("\n=== 直接测试登录逻辑 ===")
    from models import db, Admin
    from werkzeug.security import check_password_hash
    from flask import Flask
    import jwt
    from datetime import datetime, timedelta
    
    app = Flask(__name__)
    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(basedir, 'database', 'confession_wall.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    db.init_app(app)
    
    with app.app_context():
        # 模拟登录请求
        username = 'Xky'
        password = '120113'
        
        admin = Admin.query.filter_by(username=username).first()
        
        if not admin:
            print(f"✗ 用户 '{username}' 不存在")
            return False
        
        if not check_password_hash(admin.password, password):
            print("✗ 密码不匹配")
            return False
        
        print("✓ 用户和密码验证成功")
        
        # 生成JWT令牌
        try:
            token = jwt.encode({
                'user_id': admin.id,
                'username': admin.username,
                'exp': datetime.utcnow() + timedelta(hours=24)
            }, app.config['SECRET_KEY'], algorithm="HS256")
            
            print("✓ JWT令牌生成成功")
            print(f"令牌(前50字符): {token[:50]}...")
            return True
        except Exception as e:
            print(f"✗ JWT令牌生成失败: {e}")
            return False

if __name__ == '__main__':
    print("开始系统检查...\n")
    
    # 检查数据库
    check_database()
    
    # 测试登录逻辑
    login_success = test_login_directly()
    
    print("\n=== 检查完成 ===")
    if login_success:
        print("所有检查通过，可以启动服务器")
        print("使用命令: python simple_app.py")
        print("然后访问: http://localhost:5000/test-login")
    else:
        print("存在问题，请修复后再试")