from app.db import query_all, query_one, execute


def create_order_row(data, conn):
    order_id, _ = execute(
        """
        INSERT INTO orders (
            order_code, user_id, created_by_staff_id, source, customer_name,
            customer_phone, pickup_address, delivery_type, pickup_schedule,
            special_notes, current_status, estimated_total, actual_total,
            delivery_fee, payment_status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            data["order_code"],
            data.get("user_id"),
            data.get("created_by_staff_id"),
            data.get("source", "web"),
            data["customer_name"],
            data["customer_phone"],
            data.get("pickup_address"),
            data.get("delivery_type", "pickup_delivery"),
            data.get("pickup_schedule"),
            data.get("special_notes"),
            data.get("current_status", "menunggu_jemput"),
            data.get("estimated_total", 0),
            data.get("actual_total", 0),
            data.get("delivery_fee", 0),
            data.get("payment_status", "belum_bayar"),
        ),
        conn=conn,
    )
    return order_id


def add_order_item(order_id, service_id, estimated_qty, actual_qty, unit_price, subtotal, item_notes=None, conn=None):
    item_id, _ = execute(
        """
        INSERT INTO order_items (order_id, service_id, estimated_qty, actual_qty, unit_price, subtotal, item_notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (order_id, service_id, estimated_qty, actual_qty, unit_price, subtotal, item_notes),
        conn=conn,
    )
    return item_id


def add_status_log(order_id, status, note, changed_by=None, conn=None):
    log_id, _ = execute(
        "INSERT INTO order_status_logs (order_id, status, note, changed_by) VALUES (%s, %s, %s, %s)",
        (order_id, status, note, changed_by),
        conn=conn,
    )
    return log_id


def get_order_by_code(order_code):
    return query_one("SELECT * FROM orders WHERE order_code = %s", (order_code.strip().upper(),))


def get_order_by_id(order_id, conn=None):
    return query_one("SELECT * FROM orders WHERE id = %s", (order_id,), conn=conn)


def get_order_items(order_id, conn=None):
    return query_all(
        """
        SELECT oi.*, s.name AS service_name, s.unit_type, s.category, s.estimated_hours
        FROM order_items oi
        JOIN services s ON s.id = oi.service_id
        WHERE oi.order_id = %s
        ORDER BY oi.id ASC
        """,
        (order_id,),
        conn=conn,
    )


def get_order_logs(order_id):
    return query_all(
        """
        SELECT l.*, u.full_name AS changed_by_name
        FROM order_status_logs l
        LEFT JOIN users u ON u.id = l.changed_by
        WHERE l.order_id = %s
        ORDER BY l.created_at ASC, l.id ASC
        """,
        (order_id,),
    )


def list_orders_by_user(user_id):
    return query_all(
        """
        SELECT o.*,
               (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS item_count
        FROM orders o
        WHERE o.user_id = %s
        ORDER BY o.created_at DESC
        """,
        (user_id,),
    )


def list_orders_admin(status_filter="", payment_filter="", search="", limit=100):
    sql = """
        SELECT o.*,
               (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS item_count
        FROM orders o
        WHERE 1=1
    """
    params = []
    if status_filter:
        sql += " AND o.current_status = %s"
        params.append(status_filter)
    if payment_filter:
        sql += " AND o.payment_status = %s"
        params.append(payment_filter)
    if search:
        like = f"%{search}%"
        sql += " AND (o.order_code LIKE %s OR o.customer_name LIKE %s OR o.customer_phone LIKE %s)"
        params.extend([like, like, like])
    sql += " ORDER BY o.created_at DESC LIMIT %s"
    params.append(int(limit))
    return query_all(sql, tuple(params))


def update_order_item_actual(item_id, actual_qty, subtotal, conn):
    execute(
        "UPDATE order_items SET actual_qty = %s, subtotal = %s WHERE id = %s",
        (actual_qty, subtotal, item_id),
        conn=conn,
    )


def update_order_totals(order_id, actual_total, delivery_fee, payment_status, conn):
    execute(
        """
        UPDATE orders
        SET actual_total = %s, delivery_fee = %s, payment_status = %s, weighed_at = NOW()
        WHERE id = %s
        """,
        (actual_total, delivery_fee, payment_status, order_id),
        conn=conn,
    )


def update_order_status(order_id, new_status, conn):
    if new_status == "selesai":
        execute(
            "UPDATE orders SET current_status = %s, completed_at = NOW() WHERE id = %s",
            (new_status, order_id),
            conn=conn,
        )
    else:
        execute(
            "UPDATE orders SET current_status = %s WHERE id = %s",
            (new_status, order_id),
            conn=conn,
        )
