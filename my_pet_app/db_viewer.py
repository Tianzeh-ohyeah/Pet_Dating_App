import sqlite3
import os

DATABASE = 'pet_dating.db'

def view_data():
    """连接到数据库并打印 USERS, PETS 和 SWIPES 表中的所有数据。"""
    
    if not os.path.exists(DATABASE):
        print(f"⚠️ 错误：数据库文件 '{DATABASE}' 不存在。请先运行 app.py。")
        return

    conn = None
    try:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        print("\n--- 👤 USERS 表数据 ---")
        cursor.execute("SELECT id, username, password FROM users")
        users = cursor.fetchall()
        for user in users:
            print(dict(user))

        print("\n--- 🐾 PETS 表数据 ---")
        cursor.execute("SELECT * FROM pets")
        pets = cursor.fetchall()
        for pet in pets:
            print(dict(pet))
            
        print("\n--- 💖 SWIPES 表数据 (滑动记录) ---")
        cursor.execute("SELECT swiper_id, swiped_id, swipe_type FROM swipes")
        swipes = cursor.fetchall()
        for swipe in swipes:
            print(dict(swipe))


    except sqlite3.Error as e:
        print(f"数据库操作错误: {e}")
        print("请确保 app.py 已停止运行，避免 'database is locked' 错误。")
        
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    view_data()