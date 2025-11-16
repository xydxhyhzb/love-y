"""
数据库初始化脚本 - 用于云端部署
"""
import os
from werkzeug.security import generate_password_hash

def init_db():
    # 导入应用和模型
    from app import app
    from models import db, Admin
    
    with app.app_context():
        # 创建所有表
        db.create_all()
        print("数据库表创建成功！")
        
        # 检查是否已有管理员账户
        admin_exists = Admin.query.filter_by(username='XKY').first()
        if not admin_exists:
            # 创建默认管理员账户
            admin = Admin(
                username='XKY',
                password=generate_password_hash('120113'),
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print("默认管理员账户创建成功！用户名: XKY, 密码: 120113")
        else:
            print("管理员账户已存在，跳过创建。")

if __name__ == '__main__':
    init_db()