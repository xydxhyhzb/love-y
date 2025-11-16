# 部署指南

本文档介绍如何将校园表白墙系统部署到不同的平台。

## 目录

1. [GitHub部署](#github部署)
2. [云服务器部署](#云服务器部署)
3. [免费云平台部署](#免费云平台部署)
4. [Docker部署](#docker部署)

## GitHub部署

### 1. 创建GitHub仓库

1. 登录您的GitHub账户
2. 点击右上角的"+"号，选择"New repository"
3. 填写仓库名称（例如：`confession-wall`）
4. 选择公开（Public）或私有（Private）
5. 勾选"Add a README file"（可选）
6. 点击"Create repository"

### 2. 推送代码到GitHub

1. 在您的项目根目录打开Git Bash或终端

2. 初始化Git仓库（如果尚未初始化）：
```bash
git init
```

3. 添加远程仓库（替换为您的仓库URL）：
```bash
git remote add origin https://github.com/yourusername/confession-wall.git
```

4. 添加文件到暂存区：
```bash
git add .
```

5. 提交更改：
```bash
git commit -m "Initial commit"
```

6. 推送到GitHub：
```bash
git branch -M main
git push -u origin main
```

### 3. 使用GitHub Pages部署前端（仅适用于静态文件）

GitHub Pages主要适用于静态网站，但我们的项目是一个动态Web应用。不过，我们可以使用GitHub Actions进行自动化部署。

### 4. 使用GitHub Actions自动部署

创建`.github/workflows/deploy.yml`文件：

```yaml
name: Deploy to Server

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        # 添加您的测试命令

  deploy:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Deploy to server
      uses: appleboy/ssh-action@v0.1.4
      with:
        host: ${{ secrets.HOST }}
        username: ${{ secrets.USERNAME }}
        key: ${{ secrets.KEY }}
        script: |
          cd /path/to/your/app
          git pull origin main
          pip install -r requirements.txt
          sudo systemctl restart app.service
```

## 云服务器部署

### 1. 准备工作

1. 购买云服务器（如阿里云、腾讯云、华为云等）
2. 选择操作系统（推荐Ubuntu 20.04）
3. 配置安全组，开放80和443端口

### 2. 服务器环境搭建

1. SSH连接到服务器：
```bash
ssh root@your_server_ip
```

2. 更新系统：
```bash
apt update && apt upgrade -y
```

3. 安装必要软件：
```bash
# 安装Python和pip
apt install python3 python3-pip python3-venv -y

# 安装Nginx
apt install nginx -y

# 安装Supervisor（进程管理工具）
apt install supervisor -y
```

### 3. 部署应用

1. 创建应用目录：
```bash
mkdir -p /var/www/confession-wall
cd /var/www/confession-wall
```

2. 克隆代码：
```bash
git clone https://github.com/yourusername/confession-wall.git .
```

3. 创建虚拟环境：
```bash
python3 -m venv venv
source venv/bin/activate
```

4. 安装依赖：
```bash
pip install -r requirements.txt
```

5. 配置Nginx：
```bash
nano /etc/nginx/sites-available/confession-wall
```

添加以下内容：
```nginx
server {
    listen 80;
    server_name your_domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /uploads/ {
        alias /var/www/confession-wall/uploads/images/;
    }
}
```

启用站点：
```bash
ln -s /etc/nginx/sites-available/confession-wall /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx
```

6. 配置Supervisor：
```bash
nano /etc/supervisor/conf.d/confession-wall.conf
```

添加以下内容：
```ini
[program:confession-wall]
command=/var/www/confession-wall/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 app:app
directory=/var/www/confession-wall
user=www-data
autostart=true
autorestart=true
redirect_stderr=true
```

启动应用：
```bash
supervisorctl reread
supervisorctl update
supervisorctl start confession-wall
```

### 4. 配置SSL证书（可选）

使用Let's Encrypt免费SSL证书：
```bash
apt install certbot python3-certbot-nginx -y
certbot --nginx -d your_domain.com
```

## 免费云平台部署

### 1. 使用Heroku

1. 创建`Procfile`文件：
```
web: gunicorn app:app
```

2. 创建`runtime.txt`文件：
```
python-3.9.10
```

3. 安装Heroku CLI并登录：
```bash
heroku login
heroku create your-app-name
```

4. 推送代码：
```bash
git push heroku main
```

### 2. 使用PythonAnywhere

1. 注册PythonAnywhere账户
2. 创建Web应用
3. 配置Git仓库
4. 设置虚拟环境并安装依赖
5. 配置WSGI文件

### 3. 使用Render

1. 注册Render账户
2. 连接GitHub仓库
3. 选择Web Service
4. 配置构建命令和启动命令：
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`

## Docker部署

1. 创建`Dockerfile`：
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p uploads/images
RUN mkdir -p database

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

2. 创建`docker-compose.yml`：
```yaml
version: '3'

services:
  web:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./uploads:/app/uploads
      - ./database:/app/database
    environment:
      - FLASK_ENV=production
    restart: unless-stopped
```

3. 构建和运行：
```bash
docker-compose up -d
```

## 常见问题解决

### 1. 端口被占用

检查端口占用：
```bash
netstat -tulpn | grep :5000
```

### 2. 权限问题

确保应用有权限写入uploads和database目录：
```bash
chown -R www-data:www-data /var/www/confession-wall/uploads
chown -R www-data:www-data /var/www/confession-wall/database
```

### 3. 数据库问题

确保数据库目录存在且有权限：
```bash
mkdir -p /var/www/confession-wall/database
chmod 755 /var/www/confession-wall/database
```

## 安全建议

1. 修改默认的SECRET_KEY和JWT_SECRET_KEY
2. 更改默认管理员账号和密码
3. 启用HTTPS
4. 定期备份数据库
5. 限制文件上传大小和类型
6. 设置防火墙规则