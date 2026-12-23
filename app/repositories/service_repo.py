from app.db import query_all, query_one, execute


def list_services(active_only=True, category=None):
    sql = "SELECT * FROM services WHERE 1=1"
    params = []
    if active_only:
        sql += " AND is_active = 1"
    if category and category != "all":
        sql += " AND category = %s"
        params.append(category)
    sql += " ORDER BY category ASC, id ASC"
    return query_all(sql, tuple(params))


def get_service_by_id(service_id):
    return query_one("SELECT * FROM services WHERE id = %s", (service_id,))


def create_service(name, category, unit_type, price, discount_percent, estimated_hours, description, image_url=None):
    sid, _ = execute(
        "INSERT INTO services (name, category, unit_type, price, discount_percent, estimated_hours, description, image_url) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (name, category, unit_type, price, discount_percent, estimated_hours, description, image_url),
    )
    return sid


def update_service(service_id, name, category, unit_type, price, discount_percent, estimated_hours, description, is_active):
    execute(
        "UPDATE services SET name = %s, category = %s, unit_type = %s, price = %s, "
        "discount_percent = %s, estimated_hours = %s, description = %s, is_active = %s "
        "WHERE id = %s",
        (name, category, unit_type, price, discount_percent, estimated_hours, description, is_active, service_id),
    )


def delete_service(service_id):
    # Soft delete if referenced by order_items, otherwise hard delete
    used = query_one("SELECT COUNT(*) AS cnt FROM order_items WHERE service_id = %s", (service_id,))
    if used and used["cnt"] > 0:
        execute("UPDATE services SET is_active = 0 WHERE id = %s", (service_id,))
        return "archived"
    execute("DELETE FROM services WHERE id = %s", (service_id,))
    return "deleted"
