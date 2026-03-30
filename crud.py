import psycopg2
from db_settings import db_name, db_user, db_password


def create_tables(cur):
    # удаление таблиц
    try:
        cur.execute(
            """
        DROP TABLE IF EXISTS communications;
        DROP TABLE IF EXISTS clients;
        """
        )

        # создание таблицы clients
        cur.execute(
            """
        CREATE TABLE IF NOT EXISTS clients(
            id SERIAL PRIMARY KEY,
            first_name VARCHAR(40) NOT NULL,
            last_name VARCHAR(100),
            second_name VARCHAR(100)
        );
        """
        )

        # создание таблицы коммуникации
        cur.execute(
            """
        CREATE TABLE IF NOT EXISTS communications(
            id SERIAL PRIMARY KEY,
            client_id INTEGER NOT NULL,
            type VARCHAR(10) NOT NULL,
            value VARCHAR(40) NOT NULL,
            foreign key (client_id) references clients (id) on delete cascade
        );
        """
        )
        cur.execute(
            """
        SELECT * FROM clients;
        """
        )
        cur.fetchall()

    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка создания таблиц в БД: {error}")
        return None


def add_client(cur, first_name, last_name, email=None, phones=None) -> int:
    try:
        cur.execute(
            """
        INSERT INTO clients(first_name, last_name) VALUES(%s, %s) RETURNING id;
        """,
            (first_name, last_name),
        )
        # Получим созданный ID
        row = cur.fetchone()
        if row:
            client_id = row[0]
            # Обновим переданный Email
            change_email(cur, client_id, email)
            # Обновим переданныt телефоны
            change_phones(cur, client_id, phones)
            return client_id
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка добавления клиента в БД: {error}")

    return None


def change_phones(cur, client_id, phones):
    try:
        cur.execute(
            """
        DELETE FROM communications WHERE client_id=%s AND type='PHONE' RETURNING id;
        """,
            (client_id,),
        )
        cur.fetchall()

        if phones:
            for phone in phones:
                cur.execute(
                    """
                    INSERT INTO communications(client_id, type, value) VALUES(%s,'PHONE',%s) RETURNING id;
                    """,
                    (client_id, phone),
                )
        # Получим созданный ID
        cur.fetchall()
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка добавления телефона в БД: {error}")

    return None


def change_email(cur, client_id, email):
    try:
        cur.execute(
            """
        DELETE FROM communications WHERE client_id=%s AND type='EMAIL' RETURNING id;
        """,
            (client_id,),
        )
        cur.fetchall()
        if email:
            cur.execute(
                """
                INSERT INTO communications(client_id, type, value) VALUES(%s,'EMAIL',%s) RETURNING id;
                """,
                (client_id, email),
            )
            # Получим созданный ID
            row_id = cur.fetchone()[0]
            return row_id
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка добавления email в БД: {error}")


def change_client(
    cur,
    client_id: int,
    first_name: str = None,
    last_name: str = None,
    email: str = None,
    phones: list = None,
) -> list:
    try:
        cur.execute(
            """
            UPDATE clients SET first_name=%s, last_name=%s
                WHERE client_id=%s RETURNING id
            """,
            (first_name, last_name, client_id),
        )
        client_id = cur.fetchone()[0]
        # Обновим переданный Email
        change_email(cur, client_id, email)
        # Обновим переданныt телефоны
        change_phones(cur, client_id, phones)
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка изменения клиента в БД: {error}")


def delete_phone(cur, client_id, phone):
    try:
        cur.execute(
            """
        DELETE FROM communications WHERE client_id=%s AND type='PHONE' and value=%s RETURNING id;
        """,
            (client_id, phone),
        )
        cur.fetchall()
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка удаления телефона из БД: {error}")


def add_phone(cur, client_id, phone):
    try:
        cur.execute(
            """
            INSERT INTO communications(client_id, type, value) VALUES(%s,'PHONE',%s) RETURNING id;
            """,
            (client_id, phone),
        )
        cur.fetchone()[0]
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка добавления телефона в БД: {error}")


def delete_client(cur, client_id):
    try:
        cur.execute(
            """
        DELETE FROM clients WHERE id=%s;
        """,
            (client_id,),
        )
        cur.fetchone()[0]
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка удаления клиента из БД: {error}")


def find_client(cur, first_name=None, last_name=None, email=None, phone=None):
    try:
        results = []
        query = """
            SELECT c.id as client_id, c.first_name as first_name, c.last_name as last_name, 
            com_e.value as email,com_p.value as phone
            FROM clients c                     
            JOIN communications com_e ON com_e.client_id = c.id and com_e.type='EMAIL'
            JOIN communications com_p ON com_p.client_id = c.id and com_p.type='PHONE'
            WHERE 1=1
        """
        params = []

        # Динамическое добавление условий
        if first_name:
            query += " AND first_name = %s"
            params.append(first_name)
        if last_name:
            query += " AND last_name= %s"
            params.append(last_name)
        if email:
            query += " AND com_e.value LIKE %s"
            params.append(f"%{email}%")
        if phone:
            query += " AND com_p.value LIKE %s"
            params.append(f"%{phone}%")

        # Выполнение запроса с параметрами
        cur.execute(query, params)
        results = cur.fetchall()
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Ошибка поиска клиента в БД: {error}")
    return results


with psycopg2.connect(database=db_name, user=db_user, password=db_password) as conn:
    with conn.cursor() as cur:
        create_tables(cur)
        client_id = add_client(
            cur, "Вася", "Пупкин", email=None, phones=["999932423423"]
        )
        print("client_id", client_id)
        change_email(cur, client_id, "my@mail.ru")
        add_phone(cur, client_id, "89993214324")
        client = find_client(cur, "Вася", None, None, None)
        print("clients by name:", client)
        client = find_client(cur, "Вася", None, None, "89993214324")
        print("clients by name and phone:", client)
        client = find_client(cur, "Вася", None, "mmmsd", "89993214324")
        print("clients by name, email and phone:", client)
conn.close()
