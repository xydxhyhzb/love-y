import sqlite3
import os
from werkzeug.security import check_password_hash, generate_password_hash

# 检查数据库文件是否存在
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database', 'confession_wall.db')
print(f'数据库路径: {db_path}')
print(f'数据库文件是否存在: {os.path.exists(db_path)}')

if os.path.exists(db_path):
    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查admins表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='admins'")
    table_exists = cursor.fetchone()
    print(f'admins表是否存在: {bool(table_exists)}')
    
    if table_exists:
        # 查询管理员账户
        cursor.execute('SELECT id, username, password, is_active FROM admins')
        admins = cursor.fetchall()
        print(f'管理员账户数量: {len(admins)}')
        
        for admin in admins:
            id, username, password, is_active = admin
            print(f'管理员ID: {id}, 用户名: {username}, 激活状态: {is_active}')
            
            # 验证密码
            is_valid = check_password_hash(password, '120113')
            print(f'密码120113是否正确: {is_valid}')
    else:
        print('admins表不存在，需要初始化数据库')
    
    conn.close()
else:
    print('数据库文件不存在，需要创建')