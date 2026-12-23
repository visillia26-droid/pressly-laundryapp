from app.db import query_all, query_one, execute


def create_payment(order_id, method, amount, proof_url=None, notes=None, status="pending", verified_by=None, conn=None):
    verified_at_sql = "NOW()" if status == "verified" else "NULL"
    pid, _ = execute(
        f"""
        INSERT INTO payments (order_id, method, amount, proof_url, notes, status, verified_by, verified_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, {verified_at_sql})
        """,
        (order_id, method, amount, proof_url, notes, status, verified_by),
        conn=conn,
    )
    return pid


def get_payments_by_order(order_id):
    return query_all(
        """
        SELECT p.*, u.full_name AS verifier_name
        FROM payments p
        LEFT JOIN users u ON u.id = p.verified_by
        WHERE p.order_id = %s
        ORDER BY p.created_at DESC
        """,
        (order_id,),
    )


def get_payment_by_id(payment_id, conn=None):
    return query_one("SELECT * FROM payments WHERE id = %s", (payment_id,), conn=conn)


def verify_payment(payment_id, status, verified_by, conn):
    execute(
        "UPDATE payments SET status = %s, verified_by = %s, verified_at = NOW() WHERE id = %s",
        (status, verified_by, payment_id),
        conn=conn,
    )
