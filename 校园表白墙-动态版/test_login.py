import os
import sys
from flask import Flask
from werkzeug.security import check_password_hash, generate_password_hash
from models import db, Admin

# 添加项目根目录到系统路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 创建Flask应用
app = Flask(__name__)

# 配置数据库
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'database', 'confession_wall.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 初始化数据库
db.init_app(app)

with app.app_context():
    # 查询管理员账户
    admin = Admin.query.filter_by(username='xky').first()
    
    if admin:
        print(f'找到管理员账户: ID={admin.id}, 用户名={admin.username}, 激活状态={admin.is_active}')
        
        # 检查密码
        is_valid = check_password_hash(admin.password, '120113')
        print(f'密码验证结果: {is_valid}')
        
        # 测试不同的密码哈希比较方式
        try:
            # 方式1: 直接比较
            test_password = '120113'
            direct_check = check_password_hash(admin.password, test_password)
            print(f'直接密码检查: {direct_check}')
            
            # 方式2: 尝试生成新的哈希并比较
            new_hash = generate_password_hash('120113')
            new_check = check_password_hash(new_hash, '120113')
            print(f'新生成的哈希检查: {new_check}')
            
            # 方式3: 显示哈希的前10个字符（用于调试）
            print(f'数据库中的密码哈希(前10字符): {admin.password[:10]}...')
            print(f'新生成的密码哈希(前10字符): {new_hash[:10]}...')
            
        except Exception as e:
            print(f'密码验证出错: {e}')
    else:
        print('未找到管理员账户')
        
        # 查询所有管理员
        all_admins = Admin.query.all()
        print(f'数据库中的所有管理员: {[(a.id, a.username, a.is_active) for a in all_admins]}')
        
        # 尝试查找旧的账户名
        old_admin = Admin.query.filter_by(username='XKY').first()
        if old_admin:
            print(f'发现旧的管理员账户: ID={old_admin.id}, 用户名={old_admin.username}')
            
            # 更新旧账户
            old_admin.username = 'xky'
            old_admin.password = generate_password_hash('120113')
            db.session.commit()
            print('已更新旧的管理员账户')
        else:
            # 创建新账户
            new_admin = Admin(
                username='xky',
                password=generate_password_hash('120113'),
                is_active=True
            )
            db.session.add(new_admin)
            db.session.commit()
            print('已创建新的管理员账户')