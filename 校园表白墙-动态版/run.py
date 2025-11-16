"""
表白墙系统启动脚本
"""
import os
import sys

# 添加项目根目录到系统路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入应用
from app import app

if __name__ == '__main__':
    # 确保上传目录存在
    uploads_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)
    
    # 确保数据库已初始化
    db_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database')
    os.makedirs(db_dir, exist_ok=True)
    
    # 启动应用 - 使用0.0.0.0使外部可以访问
    app.run(host='0.0.0.0', port=5000, debug=False)