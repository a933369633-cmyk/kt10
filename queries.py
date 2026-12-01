import sqlite3
from datetime import datetime, timedelta

# 1. Подключаемся к базе (создастся в памяти)
conn = sqlite3.connect(':memory:')
cursor = conn.cursor()

# 2. Создаем таблицы
cursor.executescript('''
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT
);

CREATE TABLE categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    category_id INTEGER,
    FOREIGN KEY (category_id) REFERENCES categories(id)
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER,
    order_date DATE,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE order_items (
    order_id INTEGER,
    product_id INTEGER,
    quantity INTEGER,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);
''')

# 3. Заполняем тестовыми данными
# Категории
cursor.executemany("INSERT INTO categories (id, name) VALUES (?, ?)", [
    (1, 'Электроника'), (2, 'Одежда'), (3, 'Книги')
])

# Клиенты
cursor.executemany("INSERT INTO customers (id, name, email) VALUES (?, ?, ?)", [
    (1, 'Иван', 'ivan@mail.ru'),
    (2, 'Анна', 'anna@mail.ru'),
    (3, 'Петр', 'petr@mail.ru'),
    (4, 'Мария', 'maria@mail.ru')
])

# Продукты
cursor.executemany("INSERT INTO products (id, name, price, category_id) VALUES (?, ?, ?, ?)", [
    (1, 'Ноутбук', 80000, 1),
    (2, 'Смартфон', 50000, 1),
    (3, 'Наушники', 5000, 1),
    (4, 'Футболка', 1500, 2),
    (5, 'Джинсы', 4000, 2),
    (6, 'Книга по Python', 1200, 3),
    (7, 'Книга по SQL', 1000, 3)
])

# Заказы (сегодня и в прошлом году)
today = datetime.now().date()
last_year = today.replace(year=today.year - 1)

cursor.executemany("INSERT INTO orders (id, customer_id, order_date) VALUES (?, ?, ?)", [
    (1, 1, str(today)),
    (2, 2, str(today)),
    (3, 3, str(last_year)),
    (4, 1, str(today))
])


# Позиции заказов (order_items)
cursor.executemany("INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)", [
    (1, 1, 1),   # Иван купил Ноутбук
    (1, 2, 1),   # Иван купил Смартфон
    (2, 3, 2),   # Анна купила 2 Наушников
    (3, 4, 1),   # Петр купил Футболку
    (4, 5, 1)    # Иван купил Джинсы
])
conn.commit()

print("=== БАЗА ДАННЫХ УСПЕШНО СОЗДАНА ===\n")

# --- ВЫПОЛНЕНИЕ ЗАПРОСОВ ---

def execute_query(title, query, params=()):
    print(f"--- {title} ---")
    cursor.execute(query, params)
    results = cursor.fetchall()
    if not results:
        print("(нет результатов)")
    else:
        for row in results:
            print(row)
    print()

# 1. Клиенты, сделавшие заказы в текущем месяце (сорт. по убыванию суммы)
query1 = '''
SELECT c.name, SUM(p.price * oi.quantity) as total_sum
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN order_items oi ON o.id = oi.order_id
JOIN products p ON oi.product_id = p.id
WHERE strftime('%Y-%m', o.order_date) = strftime('%Y-%m', 'now')
GROUP BY c.id
ORDER BY total_sum DESC;
'''
execute_query("1. Клиенты с заказами в текущем месяце", query1)

# 2. Продукты с ценой выше средней по категории (сорт. по возрастанию цены)
query2 = '''
SELECT p.name, p.price, c.name as category
FROM products p
JOIN categories c ON p.category_id = c.id
WHERE p.price > (
    SELECT AVG(price) FROM products WHERE category_id = p.category_id
)
ORDER BY p.price ASC;
'''
execute_query("2. Продукты дороже средней цены в категории", query2)

# 3. Заказы с продуктами из "Электроники" (сорт. по дате заказа)
query3 = '''
SELECT DISTINCT o.id, o.order_date
FROM orders o
JOIN order_items oi ON o.id = oi.order_id
JOIN products p ON oi.product_id = p.id
JOIN categories c ON p.category_id = c.id
WHERE c.name = 'Электроника'
ORDER BY o.order_date ASC;
'''
execute_query("3. Заказы с продуктами из 'Электроники'", query3)

# 4. Клиенты без заказов в прошлом году (сорт. по алфавиту)
# Для SQLite используем год: текущий год - 1
query4 = '''
SELECT c.name
FROM customers c
WHERE c.id NOT IN (
    SELECT o.customer_id 
    FROM orders o 
    WHERE strftime('%Y', o.order_date) = strftime('%Y', 'now', '-1 year')
)
ORDER BY c.name ASC;
'''
execute_query("4. Клиенты без заказов в прошлом году", query4)

# 5. Продукты, которые не были заказаны ни разу (сорт. по названию)
query5 = '''
SELECT p.name
FROM products p
LEFT JOIN order_items oi ON p.id = oi.product_id
WHERE oi.order_id IS NULL
ORDER BY p.name ASC;
'''
execute_query("5. Продукты, которые не были заказаны", query5)

conn.close()