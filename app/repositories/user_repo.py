from app.db import query_all, query_one, execute


def find_by_email(email):
    return query_one("SELECT * FROM users WHERE email = %s AND is_active = 1", (email,))


def find_by_id(user_id):
    return query_one(
        "SELECT id, full_name, email, phone, role, address, loyalty_points, is_active, created_at "
        "FROM users WHERE id = %s",
        (user_id,),
    )


def create_user(full_name, email, phone, password_hash, role="customer", address=None):
    user_id, _ = execute(
        "INSERT INTO users (full_name, email, phone, password_hash, role, address) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (full_name, email, phone, password_hash, role, address),
    )
    return user_id


def add_loyalty_points(user_id, points, conn=None):
    if not user_id or points <= 0:
        return
    execute(
        "UPDATE users SET loyalty_points = loyalty_points + %s WHERE id = %s",
        (points, user_id),
        conn=conn,
    )


def list_customers(search=""):
    sql = """
        SELECT u.id, u.full_name, u.email, u.phone, u.address, u.loyalty_points, u.created_at,
               COUNT(o.id) AS order_count,
               COALESCE(SUM(CASE WHEN o.current_status != 'dibatalkan' THEN o.actual_total ELSE 0 END), 0) AS total_spent
        FROM users u
        LEFT JOIN orders o ON o.user_id = u.id
        WHERE u.role = 'customer'
    """
    params = []
    if search:
        like = f"%{search}%"
        sql += " AND (u.full_name LIKE %s OR u.phone LIKE %s OR u.email LIKE %s OR u.address LIKE %s)"
        params.extend([like, like, like, like])
    sql += " GROUP BY u.id ORDER BY u.created_at DESC"
    return query_all(sql, tuple(params))
