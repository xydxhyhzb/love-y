import subprocess
import time
import webbrowser
from threading import Timer

def open_browser():
    time.sleep(3)
    webbrowser.open('http://127.0.0.1:5000')

def start_server():
    # 在后台启动Flask服务器
    subprocess.Popen(['python', 'run.py'], cwd='.')
    
    # 设置定时器，3秒后打开浏览器
    Timer(3, open_browser).start()

if __name__ == '__main__':
    start_server()
    print("服务器正在启动中，浏览器将在3秒后打开...")
    print("按Ctrl+C停止服务器")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n服务器已停止")