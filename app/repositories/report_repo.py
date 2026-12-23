from app.db import query_all, query_one, is_sqlite


def get_kpi_summary():
    if is_sqlite():
        row = query_one(
            """
            SELECT
                COUNT(*) AS total_orders,
                SUM(CASE WHEN current_status IN ('menunggu_jemput', 'dicuci', 'disetrika') THEN 1 ELSE 0 END) AS active_orders,
                SUM(CASE WHEN current_status = 'siap_diantar_diambil' THEN 1 ELSE 0 END) AS ready_orders,
                SUM(CASE WHEN payment_status = 'menunggu_verifikasi' THEN 1 ELSE 0 END) AS pending_payments,
                COALESCE(SUM(CASE WHEN payment_status = 'lunas' AND DATE(created_at) = DATE('now', 'localtime') THEN actual_total ELSE 0 END), 0) AS today_revenue,
                COALESCE(SUM(CASE WHEN payment_status = 'lunas' AND strftime('%Y-%W', created_at) = strftime('%Y-%W', 'now', 'localtime') THEN actual_total ELSE 0 END), 0) AS week_revenue,
                COALESCE(SUM(CASE WHEN payment_status = 'lunas' AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now', 'localtime') THEN actual_total ELSE 0 END), 0) AS month_revenue
            FROM orders
            WHERE current_status != 'dibatalkan'
            """
        )
        return row or {}

    row = query_one(
        """
        SELECT
            COUNT(*) AS total_orders,
            SUM(CASE WHEN current_status IN ('menunggu_jemput', 'dicuci', 'disetrika') THEN 1 ELSE 0 END) AS active_orders,
            SUM(CASE WHEN current_status = 'siap_diantar_diambil' THEN 1 ELSE 0 END) AS ready_orders,
            SUM(CASE WHEN payment_status = 'menunggu_verifikasi' THEN 1 ELSE 0 END) AS pending_payments,
            COALESCE(SUM(CASE WHEN payment_status = 'lunas' AND DATE(created_at) = CURDATE() THEN actual_total ELSE 0 END), 0) AS today_revenue,
            COALESCE(SUM(CASE WHEN payment_status = 'lunas' AND YEARWEEK(created_at, 1) = YEARWEEK(CURDATE(), 1) THEN actual_total ELSE 0 END), 0) AS week_revenue,
            COALESCE(SUM(CASE WHEN payment_status = 'lunas' AND YEAR(created_at) = YEAR(CURDATE()) AND MONTH(created_at) = MONTH(CURDATE()) THEN actual_total ELSE 0 END), 0) AS month_revenue
        FROM orders
        WHERE current_status != 'dibatalkan'
        """
    )
    return row or {}


def get_daily_revenue(days=14):
    if is_sqlite():
        return query_all(
            """
            SELECT DATE(created_at) AS day_date,
                   COUNT(*) AS order_count,
                   COALESCE(SUM(CASE WHEN payment_status = 'lunas' THEN actual_total ELSE 0 END), 0) AS paid_revenue,
                   COALESCE(SUM(actual_total), 0) AS gross_total
            FROM orders
            WHERE current_status != 'dibatalkan'
              AND DATE(created_at) >= DATE('now', 'localtime', %s)
            GROUP BY DATE(created_at)
            ORDER BY day_date ASC
            """,
            (f"-{int(days)} days",),
        )
    return query_all(
        """
        SELECT DATE(created_at) AS day_date,
               COUNT(*) AS order_count,
               COALESCE(SUM(CASE WHEN payment_status = 'lunas' THEN actual_total ELSE 0 END), 0) AS paid_revenue,
               COALESCE(SUM(actual_total), 0) AS gross_total
        FROM orders
        WHERE current_status != 'dibatalkan'
          AND created_at >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
        GROUP BY DATE(created_at)
        ORDER BY day_date ASC
        """,
        (int(days),),
    )


def get_weekly_revenue(weeks=8):
    if is_sqlite():
        return query_all(
            """
            SELECT strftime('%Y-%W', created_at) AS yw,
                   MIN(DATE(created_at)) AS week_start,
                   COUNT(*) AS order_count,
                   COALESCE(SUM(CASE WHEN payment_status = 'lunas' THEN actual_total ELSE 0 END), 0) AS paid_revenue
            FROM orders
            WHERE current_status != 'dibatalkan'
              AND DATE(created_at) >= DATE('now', 'localtime', %s)
            GROUP BY yw
            ORDER BY yw ASC
            """,
            (f"-{int(weeks) * 7} days",),
        )
    return query_all(
        """
        SELECT YEARWEEK(created_at, 1) AS yw,
               MIN(DATE(created_at)) AS week_start,
               COUNT(*) AS order_count,
               COALESCE(SUM(CASE WHEN payment_status = 'lunas' THEN actual_total ELSE 0 END), 0) AS paid_revenue
        FROM orders
        WHERE current_status != 'dibatalkan'
          AND created_at >= DATE_SUB(CURDATE(), INTERVAL %s WEEK)
        GROUP BY YEARWEEK(created_at, 1)
        ORDER BY yw ASC
        """,
        (int(weeks),),
    )


def get_monthly_revenue(months=6):
    if is_sqlite():
        return query_all(
            """
            SELECT strftime('%Y-%m', created_at) AS ym,
                   COUNT(*) AS order_count,
                   COALESCE(SUM(CASE WHEN payment_status = 'lunas' THEN actual_total ELSE 0 END), 0) AS paid_revenue
            FROM orders
            WHERE current_status != 'dibatalkan'
              AND DATE(created_at) >= DATE('now', 'localtime', %s)
            GROUP BY ym
            ORDER BY ym ASC
            """,
            (f"-{int(months) * 30} days",),
        )
    return query_all(
        """
        SELECT DATE_FORMAT(created_at, '%%Y-%%m') AS ym,
               COUNT(*) AS order_count,
               COALESCE(SUM(CASE WHEN payment_status = 'lunas' THEN actual_total ELSE 0 END), 0) AS paid_revenue
        FROM orders
        WHERE current_status != 'dibatalkan'
          AND created_at >= DATE_SUB(CURDATE(), INTERVAL %s MONTH)
        GROUP BY DATE_FORMAT(created_at, '%%Y-%%m')
        ORDER BY ym ASC
        """,
        (int(months),),
    )


def get_payment_breakdown():
    return query_all(
        """
        SELECT payment_status, COUNT(*) AS cnt, COALESCE(SUM(actual_total), 0) AS total_amount
        FROM orders
        WHERE current_status != 'dibatalkan'
        GROUP BY payment_status
        """
    )


def get_top_services(limit=6):
    return query_all(
        """
        SELECT s.name, s.category, s.unit_type,
               COUNT(oi.id) AS times_ordered,
               COALESCE(SUM(COALESCE(oi.actual_qty, oi.estimated_qty)), 0) AS total_qty,
               COALESCE(SUM(oi.subtotal), 0) AS total_revenue
        FROM order_items oi
        JOIN services s ON s.id = oi.service_id
        JOIN orders o ON o.id = oi.order_id
        WHERE o.current_status != 'dibatalkan'
        GROUP BY s.id, s.name, s.category, s.unit_type
        ORDER BY total_revenue DESC
        LIMIT %s
        """,
        (int(limit),),
    )
