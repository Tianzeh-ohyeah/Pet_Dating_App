import sqlite3
import os

DATABASE = 'pet_dating.db'

def seed_data():
    """向 users, pets 和 matches 表中插入测试数据"""
    if not os.path.exists(DATABASE):
        print("错误：数据库文件 pet_dating.db 不存在。请先运行 app.py 来初始化数据库结构。")
        return

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        print("--- 正在清除现有数据 ---")
        cursor.execute("DELETE FROM messages")
        cursor.execute("DELETE FROM matches")
        cursor.execute("DELETE FROM swipes")
        cursor.execute("DELETE FROM pets")
        cursor.execute("DELETE FROM users")
        conn.commit()
        
        # 确保图片路径存在 (这里使用占位符，请确保 static/pet_photos 目录下有相应的图片)
        default_photo_path = 'pet_photos/placeholder_dog_1.jpg' 

        print("--- 正在插入 USERS 和 PETS 测试数据 ---")
        
        # 用户和宠物数据 (包含 species)
        users_data = [
            (1, 'Peter_Owner', '123'),
            (2, 'Alice_Owner', '123'),
            (3, 'Chris_Owner', '123'),
            (4, 'Dina_Owner', '123'),
            (5, 'Eve_Owner', '123'),
        ]
        
        pets_data = [
            (1, 'Buddy', 'pet_photos/placeholder_dog_1.jpg', 3, 'dog'),    # ID 1
            (2, 'Luna', 'pet_photos/placeholder_cat_1.jpg', 2, 'cat'),      # ID 2
            (3, 'Rocky', 'pet_photos/placeholder_hamster.jpg', 1, 'rodent'),# ID 3
            (4, 'Mia', 'pet_photos/placeholder_dog_2.jpg', 3, 'dog'),       # ID 4
            (5, 'Ziggy', 'pet_photos/placeholder_cat_2.jpg', 4, 'cat'),     # ID 5
        ]
        
        # 插入用户
        for id, username, password in users_data:
            cursor.execute("INSERT INTO users (id, username, password) VALUES (?, ?, ?)", (id, username, password))
            
        # 插入宠物
        for user_id, name, photo_url, energy_level, species in pets_data:
            cursor.execute("INSERT INTO pets (user_id, name, photo_url, energy_level, species) VALUES (?, ?, ?, ?, ?)",
                           (user_id, name, photo_url, energy_level, species))

        print("--- 正在插入匹配 (Peter_Owner 和 Alice_Owner 预匹配) ---")
        
        # 预先设置匹配关系 (Peter/Buddy (ID 1) 匹配 Alice/Luna (ID 2))
        user1 = min(1, 2)
        user2 = max(1, 2)
        cursor.execute("INSERT INTO matches (user1_id, user2_id) VALUES (?, ?)", (user1, user2))
        
        # 预先设置滑动记录 (确保匹配成立)
        cursor.execute("INSERT INTO swipes (swiper_id, swiped_id, swipe_type) VALUES (?, ?, ?)", (1, 2, 'like')) # 1 喜欢 2
        cursor.execute("INSERT INTO swipes (swiper_id, swiped_id, swipe_type) VALUES (?, ?, ?)", (2, 1, 'like')) # 2 喜欢 1
        
        print("--- 正在插入测试聊天消息 ---")
        cursor.execute("INSERT INTO messages (match_user1_id, match_user2_id, sender_id, content) VALUES (?, ?, ?, ?)", 
                       (user1, user2, 1, "你好 Luna，我是 Buddy！"))
        cursor.execute("INSERT INTO messages (match_user1_id, match_user2_id, sender_id, content) VALUES (?, ?, ?, ?)", 
                       (user1, user2, 2, "嗨 Buddy，很高兴认识你！你的主人 Peter 呢？"))

        conn.commit()
        print(f"\n✅ 数据填充完成！已创建 {len(users_data)} 个用户，并预设了 Peter_Owner (ID 1) 和 Alice_Owner (ID 2) 的匹配和聊天记录。")
        print("请使用 Peter_Owner/123 或 Alice_Owner/123 登录。")

    except sqlite3.Error as e:
        print(f"❌ 数据库操作失败: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == '__main__':
    seed_data()