from flask import Flask, request, jsonify, redirect, url_for
from flask_cors import CORS
import hashlib
import os
import time

# 初始化Flask应用
app = Flask(__name__, static_folder='static', static_url_path='')
# 解决跨域问题，允许前端页面调用接口
CORS(app)

# 配置用户数据文件路径
USER_FILE = "users.txt"

# 初始化用户文件（不存在则创建空文件）
if not os.path.exists(USER_FILE):
    with open(USER_FILE, 'w', encoding='utf-8') as f:
        f.write("")

# ------------------- 工具函数 -------------------
def encrypt_password(password):
    """
    密码加密：使用MD5加密（适合小型系统，生产环境建议用bcrypt）
    :param password: 原始密码
    :return: 加密后的密码字符串
    """
    md5 = hashlib.md5()
    # 加盐值提升安全性（可自定义）
    salt = "book_system_2026"
    md5.update((password + salt).encode('utf-8'))
    return md5.hexdigest()

def get_current_time():
    """获取格式化的当前时间：YYYY-MM-DD HH:MM:SS"""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

# ------------------- 数据操作函数 -------------------
def read_all_users():
    """
    读取所有用户数据
    :return: 列表，每个元素是字典：{'username': '', 'password': '', 'email': '', 'create_time': ''}
    """
    users = []
    try:
        with open(USER_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            for line in lines:
                line = line.strip()
                # 跳过空行
                if not line:
                    continue
                # 按分隔符拆分字段
                parts = line.split('|')
                if len(parts) == 4:
                    users.append({
                        'username': parts[0],
                        'password': parts[1],
                        'email': parts[2],
                        'create_time': parts[3]
                    })
    except Exception as e:
        print(f"读取用户数据失败：{e}")
    return users

def check_username_exists(username):
    """
    检查用户名是否已存在
    :param username: 待检查的用户名
    :return: True/False
    """
    users = read_all_users()
    for user in users:
        if user['username'] == username:
            return True
    return False

def add_new_user(username, password, email):
    """
    添加新用户到TXT文件
    :param username: 用户名
    :param password: 原始密码（函数内加密）
    :param email: 邮箱
    :return: (是否成功, 提示信息)
    """
    # 先检查用户名是否重复
    if check_username_exists(username):
        return False, "用户名已存在，请更换"
    
    # 加密密码
    encrypted_pwd = encrypt_password(password)
    # 组装记录行
    create_time = get_current_time()
    user_line = f"{username}|{encrypted_pwd}|{email}|{create_time}\n"
    
    try:
        # 追加写入文件
        with open(USER_FILE, 'a', encoding='utf-8') as f:
            f.write(user_line)
        return True, "注册成功！"
    except Exception as e:
        return False, f"注册失败：服务器错误({e})"

def verify_user_login(username, password):
    """
    验证用户登录信息
    :param username: 用户名
    :param password: 原始密码
    :return: (是否成功, 提示信息, 用户信息字典/None)
    """
    users = read_all_users()
    encrypted_pwd = encrypt_password(password)
    
    for user in users:
        if user['username'] == username:
            if user['password'] == encrypted_pwd:
                # 登录成功，返回用户信息（不含密码）
                user_info = {
                    'username': user['username'],
                    'email': user['email'],
                    'create_time': user['create_time']
                }
                return True, "登录成功！", user_info
            else:
                return False, "密码错误，请重新输入", None
    
    # 用户名不存在
    return False, "用户名不存在，请先注册", None

# ------------------- API接口 -------------------
@app.route('/api/register', methods=['POST'])
def user_register():
    """用户注册接口"""
    # 获取前端提交的JSON数据
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    email = data.get('email', '').strip()
    
    # 数据合法性校验
    if not username:
        return jsonify({'code': 400, 'msg': '用户名不能为空'})
    if not password:
        return jsonify({'code': 400, 'msg': '密码不能为空'})
    if len(username) < 3 or len(username) > 16:
        return jsonify({'code': 400, 'msg': '用户名长度需在3-16位之间'})
    if len(password) < 6 or len(password) > 20:
        return jsonify({'code': 400, 'msg': '密码长度需在6-20位之间'})
    
    # 新增用户
    success, msg = add_new_user(username, password, email)
    code = 200 if success else 400
    return jsonify({'code': code, 'msg': msg})

@app.route('/api/login', methods=['POST'])
def user_login():
    """用户登录接口"""
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    # 数据合法性校验
    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'})
    
    # 验证登录
    success, msg, user_info = verify_user_login(username, password)
    if success:
        return jsonify({
            'code': 200,
            'msg': msg,
            'data': user_info  # 返回用户信息（不含密码）
        })
    else:
        return jsonify({'code': 400, 'msg': msg})

@app.route('/api/user/<username>', methods=['GET'])
def get_user_info(username):
    """查询用户信息接口（根据用户名）"""
    users = read_all_users()
    for user in users:
        if user['username'] == username:
            # 隐藏密码，只返回公开信息
            user_info = {
                'username': user['username'],
                'email': user['email'],
                'create_time': user['create_time']
            }
            return jsonify({'code': 200, 'data': user_info})
    return jsonify({'code': 400, 'msg': '用户不存在'})

# 首页路由：直接返回前端主页面
@app.route('/')
def index():
    return redirect(url_for('static', filename='index.html'))

# ------------------- 启动服务 -------------------
if __name__ == '__main__':
    # 启动Flask服务，host=0.0.0.0允许局域网访问，port=5000为端口
    app.run(host='0.0.0.0', port=5000, debug=True)