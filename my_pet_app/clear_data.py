import sqlite3
import os

# 数据库文件路径，确保它与 app.py 中使用的 DATABASE 变量一致
DATABASE = 'pet_dating.db'

def clear_all_data():
    """
    停止 Flask 服务器后，运行此函数以彻底清空 USERS 和 PETS 表中的数据。
    """
    # 检查数据库文件是否存在
    if not os.path.exists(DATABASE):
        print(f"⚠️ 错误：数据库文件 '{DATABASE}' 不存在。可能已被删除，无需清理。")
        return

    conn = None
    try:
        # 尝试连接数据库
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        print("\n--- 数据库清理开始 ---")

        # 1. 删除所有宠物记录
        cursor.execute("DELETE FROM pets")
        print(f"✅ 清理完成：pets 表中 {cursor.rowcount} 条记录已删除。")

        # 2. 删除所有用户记录
        cursor.execute("DELETE FROM users")
        print(f"✅ 清理完成：users 表中 {cursor.rowcount} 条记录已删除。")

        # 提交更改到数据库文件
        conn.commit()
        print("--- 数据库清理成功！数据已重置。---\n")

    except sqlite3.OperationalError as e:
        if "database is locked" in str(e):
            print("\n❌ 清理失败：数据库被锁定！")
            print("请务必先停止运行 app.py (在终端按 Ctrl+C)，然后等待几秒后重试。")
        else:
            print(f"\n❌ 数据库操作错误: {e}")
            
    except Exception as e:
        print(f"\n❌ 发生未知错误: {e}")
        
    finally:
        # 无论成功还是失败，都确保关闭数据库连接
        if conn:
            conn.close()

if __name__ == '__main__':
    # 运行此脚本，执行数据清理
    clear_all_data()