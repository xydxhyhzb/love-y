# 校园表白墙系统

一个基于Flask的校园表白墙系统，支持表白发布、图片上传、按日期浏览表白和管理员管理功能。

## 功能特点

### 用户端功能
- 发布表白（致、来自、类型、内容）
- 上传图片（支持多张图片上传）
- 按日期浏览表白
- 点赞功能
- 美观的UI设计

### 管理员功能
- 管理员登录
- 查看所有表白记录
- 按日期管理表白
- 删除表白（单条或批量删除）

## 技术栈

- 后端：Python Flask
- 数据库：SQLite
- 前端：HTML5, CSS3, JavaScript
- UI框架：Bootstrap
- 其他：jQuery, Font Awesome

## 安装与运行

### 本地运行

1. 克隆仓库：
```bash
git clone https://github.com/yourusername/confession-wall.git
cd confession-wall
```

2. 创建虚拟环境：
```bash
python -m venv venv
source venv/bin/activate  # Windows上使用 venv\Scripts\activate
```

3. 安装依赖：
```bash
pip install -r requirements.txt
```

4. 运行应用：
```bash
python app.py
```

5. 访问应用：
   - 前端：http://localhost:5000
   - 管理后台：http://localhost:5000/admin

### Docker运行

1. 构建镜像：
```bash
docker build -t confession-wall .
```

2. 运行容器：
```bash
docker run -p 5000:5000 -v $(pwd)/uploads:/app/uploads confession-wall
```

## 部署到云服务器

### 1. 使用云部署平台（如Cloud Studio）

项目已配置好云部署功能，可以直接导入到云部署平台运行。

### 2. 传统服务器部署

1. 在服务器上安装Python和pip
2. 克隆仓库并安装依赖
3. 使用Gunicorn或uWSGI运行应用：
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

4. 配置Nginx反向代理

## 配置说明

- 默认管理员账号：Xky
- 默认管理员密码：120113
- 图片上传路径：uploads/
- 数据库路径：database/confession_wall.db

## 项目结构

```
├── app.py                    # 主应用文件
├── models.py                 # 数据模型
├── requirements.txt          # Python依赖
├── .gitignore               # Git忽略文件
├── database/                # 数据库目录
│   └── confession_wall.db   # SQLite数据库
├── static/                  # 静态文件
│   ├── css/                # CSS文件
│   ├── js/                 # JavaScript文件
│   └── images/             # 图片文件
├── templates/              # HTML模板
│   ├── confession.html     # 表白页面模板
│   └── admin.html          # 管理页面模板
├── uploads/                 # 上传文件目录
└── README.md               # 项目说明
```

## API接口

### 用户接口
- `GET /` - 主页
- `GET /api/confessions` - 获取表白列表
- `GET /api/confessions/by-date` - 按日期获取表白列表
- `POST /api/confessions` - 提交表白
- `POST /api/upload` - 上传图片

### 管理员接口
- `POST /api/admin/login` - 管理员登录
- `GET /api/admin/confessions` - 获取表白列表
- `GET /api/admin/confessions/by-date` - 按日期获取表白列表
- `DELETE /api/admin/confessions/<int:id>` - 删除表白
- `DELETE /api/admin/confessions/date/<date>` - 删除指定日期的所有表白

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。

## 许可证

MIT License