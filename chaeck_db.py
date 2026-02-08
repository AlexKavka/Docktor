import sqlite3
import pandas as pd

def view_database():
    conn = sqlite3.connect('data.db')

    print("=" * 50)
    print("ВСЕ ТАБЛИЦЫ В БАЗЕ:")

    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    for table in tables:
        table_name = table[0]
        print(f"\n📊 ТАБЛИЦА: {table_name}")
        print("-" * 30)

        df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)

        if df.empty:
            print("Таблица пуста")
        else:
            print(f"Количество строк: {len(df)}")
            print(df.to_string())

    conn.close()


if __name__ == "__main__":
    view_database()