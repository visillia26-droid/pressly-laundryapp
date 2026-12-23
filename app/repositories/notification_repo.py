from app.db import query_all, query_one, execute


def create_notification(user_id, order_id, channel, title, message, sent_status="sent", conn=None):
    nid, _ = execute(
        """
        INSERT INTO notifications (user_id, order_id, channel, title, message, sent_status)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (user_id, order_id, channel, title, message, sent_status),
        conn=conn,
    )
    return nid


def list_notifications_for_user(user_id, limit=25):
    return query_all(
        """
        SELECT n.*, o.order_code
        FROM notifications n
        LEFT JOIN orders o ON o.id = n.order_id
        WHERE n.user_id = %s AND n.channel = 'in_app'
        ORDER BY n.created_at DESC
        LIMIT %s
        """,
        (user_id, int(limit)),
    )


def list_all_notifications(user_id=None, limit=50):
    if user_id:
        return query_all(
            """
            SELECT n.*, o.order_code
            FROM notifications n
            LEFT JOIN orders o ON o.id = n.order_id
            WHERE n.user_id = %s
            ORDER BY n.created_at DESC
            LIMIT %s
            """,
            (user_id, int(limit)),
        )
    return query_all(
        """
        SELECT n.*, o.order_code
        FROM notifications n
        LEFT JOIN orders o ON o.id = n.order_id
        ORDER BY n.created_at DESC
        LIMIT %s
        """,
        (int(limit),),
    )


def unread_count_for_user(user_id):
    row = query_one(
        "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = %s AND channel = 'in_app' AND is_read = 0",
        (user_id,),
    )
    return int(row["cnt"]) if row else 0


def mark_read(notification_id, user_id):
    execute(
        "UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s",
        (notification_id, user_id),
    )


def mark_all_read(user_id):
    execute(
        "UPDATE notifications SET is_read = 1 WHERE user_id = %s AND is_read = 0",
        (user_id,),
    )
