import sqlite3

import sys

DATABASE_NAME="review_tasks.db"
print("数据库文件位置：", DATABASE_NAME, file=sys.stderr)

def get_connection():
    connection=sqlite3.connect(DATABASE_NAME)
    connection.row_factory=sqlite3.Row
    return connection

def initialize_database():
    with get_connection() as connection:
        connection.execute(
           """
            CREATE TABLE IF NOT EXISTS review_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event TEXT NOT NULL,
                action TEXT,
                pull_request_number INTEGER,
                status TEXT NOT NULL,
                review_result TEXT,
                created_at TEXT NOT NULL
            )
            """
        )

        columns=connection.execute(
            "PRAGMA table_info(review_tasks)"
        ).fetchall()

        column_names=[column["name"] for column in columns]

        if "repository" not in column_names:
            connection.execute(
                "ALTER TABLE review_tasks ADD COLUMN repository TEXT"
            )

        columns=connection.execute(
            "PRAGMA table_info(review_tasks)"
        ).fetchall()
        column_names=[column["name"] for column in columns]

        if "delivery_id" not in column_names:
            connection.execute(
                "ALTER TABLE review_tasks ADD COLUMN delivery_id TEXT"
            )

        columns=connection.execute(
            "PRAGMA table_info(review_tasks)"
        ).fetchall()
        column_names=[column["name"] for column in columns]

        if "review_result" not in column_names:
            connection.execute(
                "ALTER TABLE review_tasks ADD COLUMN review_result TEXT"
            )

        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_review_tasks_delivery_id
            ON review_tasks(delivery_id)
            """
        )

def update_task_status(task_id,status):
    with get_connection() as connection:
        connection.execute(
            "UPDATE review_tasks SET status=? where id=?",
            (status,task_id),
        )