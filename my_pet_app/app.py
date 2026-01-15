import os
import random
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# --- 配置 Flask 应用程序 ---
app = Flask(__name__)
# ❗ 请设置一个复杂的密钥！
app.secret_key = 'your_super_secret_key_here_12345'
# 设置上传文件夹和允许的图片扩展名
app.config['UPLOAD_FOLDER'] = 'static/photos'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# 确保上传目录存在
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# --- 模拟数据库数据结构 (全局变量) ---

# 存储所有用户
USERS = {}
user_id_counter = 1  # 💥 全局计数器初始化

# 宠物物种和能量级别映射 (用于仪表板和设置)
ALL_SPECIES = {
    'dog': '狗 🐕',
    'cat': '猫 🐈',
    'bird': '鸟 🐦',
    'rodent': '啮齿动物 🐹',
    'reptile': '爬行动物 🐍',
    'other': '其他',
}

# 匹配记录 (存储谁喜欢了谁)
SWIPES = {}

# 聊天记录
CHATS = {}

# 商城商品列表 (用于 shop.html)
PRODUCTS = [
    {'id': 1, 'name': '高级猫薄荷玩具', 'price': 25.00, 'desc': '让猫咪疯狂的神奇玩具。', 'photo_url': 'products/toy1.jpg'},
    {'id': 2, 'name': '耐咬狗绳', 'price': 49.99, 'desc': '为大型犬设计的超强耐用狗绳。', 'photo_url': 'products/leash1.jpg'},
    {'id': 3, 'name': '智能喂食器', 'price': 199.00, 'desc': '定时定量，主人省心之选。', 'photo_url': 'products/feeder1.jpg'},
    {'id': 4, 'name': '豪华宠物床', 'price': 150.00, 'desc': '柔软舒适，给它一个好梦。', 'photo_url': 'products/bed1.jpg'},
]

# --- 辅助函数 ---

def allowed_file(filename):
    """检查文件扩展名是否在允许范围内"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    """装饰器：检查用户是否已登录"""
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录。', 'error')
            return redirect(url_for('login'))
        # 将当前用户数据加载到 g 对象
        g.user = USERS.get(session['user_id'])
        if not g.user:
            session.clear()
            flash('用户数据缺失，请重新登录。', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

def get_match_id(user1_id, user2_id):
    """生成一个唯一的匹配ID，与顺序无关"""
    return tuple(sorted((user1_id, user2_id)))

def get_user_matches(user_id):
    """获取所有匹配成功的列表"""
    matches = []
    
    # 遍历所有滑动记录，找到互赞的配对
    for swipe_key, swipe_type in SWIPES.items():
        id1, id2 = swipe_key
        
        # 确定当前用户的匹配对象
        matched_id = None
        if id1 == user_id and swipe_type == 'like' and SWIPES.get((id2, id1)) == 'like':
            matched_id = id2
        elif id2 == user_id and swipe_type == 'like' and SWIPES.get((id1, id2)) == 'like':
            matched_id = id1
        
        if matched_id and matched_id not in [m['matched_user_id'] for m in matches]:
            matched_user = USERS.get(matched_id)
            if matched_user:
                 matches.append({
                    'matched_user_id': matched_id,
                    'matched_username': matched_user['username'],
                    'pet_name': matched_user['pet_name'],
                    'pet_photo': matched_user['photo_url']
                })
    return matches

# --- 路由定义 ---

@app.route('/')
@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录路由"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = next((u for u in USERS.values() if u['username'] == username), None)
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['user_id']
            flash(f"欢迎回来，{user['pet_name']}的主人！", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('用户名或密码错误。', 'error')
            return render_template('login.html', error='用户名或密码错误')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """注册路由"""
    global user_id_counter
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        pet_name = request.form['pet_name']
        pet_species = request.form['pet_species']
        pet_energy = request.form['pet_energy']
        
        if 'pet_photo' not in request.files:
            flash('未选择照片。', 'error')
            return redirect(request.url)
        file = request.files['pet_photo']
        if file.filename == '':
            flash('未选择照片。', 'error')
            return redirect(request.url)
            
        if any(u['username'] == username for u in USERS.values()):
            flash('该用户名已被占用。', 'error')
            return redirect(request.url)

        if file and allowed_file(file.filename):
            # 存储文件
            filename = f"user_{user_id_counter}_{file.filename}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # 创建新用户
            new_user = {
                'user_id': user_id_counter,
                'username': username,
                'password_hash': generate_password_hash(password),
                'pet_name': pet_name,
                'species': pet_species,
                'energy_level': int(pet_energy),
                'photo_url': f"photos/{filename}"
            }
            USERS[user_id_counter] = new_user
            session['user_id'] = user_id_counter
            user_id_counter += 1
            
            flash(f"注册成功！欢迎您和{pet_name}加入！", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('照片格式不支持。', 'error')
            return redirect(request.url)

    return render_template('register.html')

@app.route('/logout')
def logout():
    """登出路由"""
    session.clear()
    flash('您已安全登出。', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    """滑动匹配主页路由"""
    user_id = g.user['user_id']
    filter_species = request.args.get('filter_species', 'all')
    
    candidates = []
    
    for other_id, other_user in USERS.items():
        if other_id == user_id:
            continue
        
        # 检查是否已经滑动过
        if SWIPES.get((user_id, other_id)) is not None:
            continue
            
        # 检查筛选条件
        if filter_species != 'all' and other_user['species'] != filter_species:
            continue
            
        candidates.append({
            'user_id': other_id,
            'username': other_user['username'],
            'name': other_user['pet_name'],
            'species': other_user['species'],
            'energy_level': other_user['energy_level'],
            'photo_url': other_user['photo_url']
        })

    random.shuffle(candidates)
    
    return render_template('dashboard.html',
                           username=g.user['username'],
                           pet_name=g.user['pet_name'],
                           pet_photo_url=g.user['photo_url'],
                           candidates=candidates,
                           all_species=ALL_SPECIES,
                           filter_species=filter_species)

@app.route('/swipe', methods=['POST'])
@login_required
def swipe():
    """处理滑动动作"""
    user_id = g.user['user_id']
    swiped_id = int(request.form['swiped_id'])
    swipe_type = request.form['swipe_type']
    
    # 记录滑动
    SWIPES[(user_id, swiped_id)] = swipe_type
    
    # 检查是否匹配成功 (互赞)
    if swipe_type == 'like' and SWIPES.get((swiped_id, user_id)) == 'like':
        matched_user = USERS.get(swiped_id)
        if matched_user:
            flash(f"🎉 恭喜！您和 {matched_user['pet_name']} 匹配成功了！快去聊天吧。", 'success')
            
    return redirect(url_for('dashboard'))

@app.route('/shop')
@login_required
def shop():
    """商城路由 (已修复 shop.html 的依赖)"""
    return render_template('shop.html', products=PRODUCTS)

@app.route('/chats')
@login_required
def chat_list():
    """对话列表路由 (已修复 'all_species' is undefined 错误)"""
    user_id = g.user['user_id']
    
    # 获取匹配列表
    matches = get_user_matches(user_id)
    
    # 💥 注意：chat_list.html 模板中不再引用 all_species，因此这里无需传递
    return render_template('chat_list.html', matches=matches)

@app.route('/chat/<int:matched_id>', methods=['GET', 'POST'])
@login_required
def chat(matched_id):
    """具体聊天页面路由"""
    user_id = g.user['user_id']
    matched_user = USERS.get(matched_id)
    match_id = get_match_id(user_id, matched_id)
    
    if not matched_user:
        flash('匹配对象不存在。', 'error')
        return redirect(url_for('chat_list'))

    if match_id not in CHATS:
        CHATS[match_id] = []
        
    if request.method == 'POST':
        content = request.form['message_content']
        if content:
            CHATS[match_id].append({
                'sender_id': user_id,
                'content': content,
                'timestamp': datetime.now().strftime('%H:%M')
            })
            return redirect(url_for('chat', matched_id=matched_id))

    return render_template('chat.html',
                           user_id=user_id,
                           matched_id=matched_id,
                           matched_username=matched_user['username'],
                           matched_pet_name=matched_user['pet_name'],
                           messages=CHATS[match_id])

@app.route('/unmatch/<int:matched_id>', methods=['POST'])
@login_required
def unmatch(matched_id):
    """解除匹配路由"""
    user_id = g.user['user_id']
    match_id = get_match_id(user_id, matched_id)
    matched_user = USERS.get(matched_id)

    SWIPES.pop((user_id, matched_id), None)
    SWIPES.pop((matched_id, user_id), None)
    
    CHATS.pop(match_id, None)
    
    flash(f"您已成功与 {matched_user['pet_name']} 解除匹配。", 'info')
    return redirect(url_for('chat_list'))

@app.route('/settings')
@login_required
def settings():
    """设置主页路由"""
    return render_template('settings.html',
                           username=g.user['username'],
                           pet_name=g.user['pet_name'],
                           pet_photo_url=g.user['photo_url'])

@app.route('/settings/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """编辑资料路由"""
    user_id = g.user['user_id']
    user_data = USERS[user_id]
    
    if request.method == 'POST':
        new_username = request.form['username']
        new_pet_name = request.form['pet_name']
        new_pet_species = request.form['pet_species']
        new_pet_energy = request.form['pet_energy']

        # 检查用户名是否被占用
        if new_username != user_data['username'] and \
           any(u['username'] == new_username for u in USERS.values() if u['user_id'] != user_id):
            flash('该用户名已被占用，请换一个。', 'error')
            return redirect(request.url)
            
        # 更新数据
        user_data['username'] = new_username
        user_data['pet_name'] = new_pet_name
        user_data['species'] = new_pet_species
        user_data['energy_level'] = int(new_pet_energy)
        
        flash('资料更新成功！', 'success')
        return redirect(url_for('settings'))

    return render_template('edit_profile.html',
                           current_username=user_data['username'],
                           current_pet_name=user_data['pet_name'],
                           current_pet_species=user_data['species'],
                           current_pet_energy=user_data['energy_level'],
                           all_species=ALL_SPECIES)

@app.route('/settings/account_settings')
@login_required
def account_settings():
    """账户安全路由"""
    return render_template('account_settings.html')

@app.route('/settings/delete_account', methods=['POST'])
@login_required
def delete_account():
    """删除账户路由"""
    user_id = g.user['user_id']
    
    # 1. 从 USERS 中删除
    USERS.pop(user_id, None)
    
    # 2. 删除所有相关的滑动和聊天记录
    for k in list(SWIPES.keys()):
        if user_id in k:
            SWIPES.pop(k, None)
            
    for k in list(CHATS.keys()):
        if user_id in k:
            CHATS.pop(k, None)

    # 3. 登出
    session.clear()
    
    flash('您的账户已永久删除。', 'info')
    return redirect(url_for('login'))


    # --- 运行 Flask 应用 ---
if __name__ == '__main__':
    # 自动生成一个测试用户，方便调试
    # 💥 重点修复：移除 'global user_id_counter' 这一行，
    #    因为它导致了 'assigned to before global declaration' 错误。
    #    我们在顶部的全局作用域已经定义了 user_id_counter = 1。

    # 使用全局变量 user_id_counter 时，如果只是读取，无需 global。
    # 但由于我们要递增它，这里允许 Python 将其视为全局变量的赋值。
    
    # 请确保您文件的顶部 (约第 34 行) 有这一行: user_id_counter = 1

    # --- 确保静态目录和测试图片存在 ---
    if not os.path.exists('static/photos'):
        os.makedirs('static/photos')
        print("请在 static/photos 文件夹中放置 test_dog.jpg 和 test_cat.jpg 文件。")
    # ---------------------------------
    
    # 测试用户 1 (狗)
    user1_id = user_id_counter
    USERS[user1_id] = {
        'user_id': user1_id,
        'username': 'owner_a',
        'password_hash': generate_password_hash('123456'),
        'pet_name': '旺财',
        'species': 'dog',
        'energy_level': 4,
        'photo_url': 'photos/test_dog.jpg'
    }
    user_id_counter += 1  # 👈 修正后，直接使用并递增

    # 测试用户 2 (猫)
    user2_id = user_id_counter
    USERS[user2_id] = {
        'user_id': user2_id,
        'username': 'owner_b',
        'password_hash': generate_password_hash('123456'),
        'pet_name': '喵呜',
        'species': 'cat',
        'energy_level': 2,
        'photo_url': 'photos/test_cat.jpg'
    }
    user_id_counter += 1 # 👈 修正后，直接使用并递增
    
    # 模拟匹配 (用户A和用户B互赞)
    SWIPES[(user1_id, user2_id)] = 'like'
    SWIPES[(user2_id, user1_id)] = 'like'
    
    # 模拟聊天记录
    match_id = get_match_id(user1_id, user2_id)
    CHATS[match_id] = [
        {'sender_id': user1_id, 'content': '你好，我是旺财的主人！', 'timestamp': '10:00'},
        {'sender_id': user2_id, 'content': '你好呀，我是喵呜的主人，很高兴认识你！', 'timestamp': '10:01'}
    ]
    
    print("-" * 50)
    print("Flask App 运行在 http://127.0.0.1:5000/")
    print("测试账号：用户名 owner_a / 密码 123456 (旺财)")
    print("测试账号：用户名 owner_b / 密码 123456 (喵呜)")
    print("-" * 50)
    
    app.run(debug=True)