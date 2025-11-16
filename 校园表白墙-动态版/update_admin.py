import sqlite3
import os
from werkzeug.security import generate_password_hash

# 数据库路径
db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database', 'confession_wall.db')
print(f'数据库路径: {db_path}')

if os.path.exists(db_path):
    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='admins'")
    table_exists = cursor.fetchone()
    
    if table_exists:
        # 查询现有管理员
        cursor.execute('SELECT id, username FROM admins')
        admins = cursor.fetchall()
        print(f'现有管理员账户: {admins}')
        
        if admins:
            # 更新第一个管理员的用户名和密码
            admin_id = admins[0][0]
            hashed_password = generate_password_hash('120113')
            cursor.execute('UPDATE admins SET username = ?, password = ? WHERE id = ?', 
                          ('Xky', hashed_password, admin_id))
            conn.commit()
            print(f'已更新管理员账户: ID={admin_id}, 用户名=Xky, 密码=120113')
        else:
            # 创建新管理员
            cursor.execute('INSERT INTO admins (username, password, is_active) VALUES (?, ?, ?)', 
                          ('Xky', generate_password_hash('120113'), True))
            conn.commit()
            print('已创建新管理员账户: 用户名=Xky, 密码=120113')
    else:
        print('admins表不存在')
    
    conn.close()
else:
    print('数据库文件不存在')