from app.db import transaction
from app.repositories import order_repo, service_repo, user_repo
from app.services import notification_service
from app.utils.helpers import generate_order_code, effective_price, STATUS_LABELS


DELIVERY_FEE_MAP = {
    "pickup_delivery": 5000.00,
    "delivery_only": 3000.00,
    "drop_off_pickup": 0.00,
}


def create_order(
    customer_name,
    customer_phone,
    items_payload,
    user_id=None,
    created_by_staff_id=None,
    source="web",
    pickup_address=None,
    delivery_type="pickup_delivery",
    pickup_schedule=None,
    special_notes=None,
    initial_status="menunggu_jemput",
    is_weighed_now=False,
):
    """
    Create an order with its line items, initial status log, and notification inside a SQL transaction.
    items_payload: list of dicts {service_id, qty, item_notes}
    """
    if not items_payload:
        raise ValueError("Pilih minimal satu layanan laundry.")

    order_code = generate_order_code()
    delivery_fee = DELIVERY_FEE_MAP.get(delivery_type, 0.00)

    computed_items = []
    subtotal_sum = 0.0

    for entry in items_payload:
        svc = service_repo.get_service_by_id(int(entry["service_id"]))
        if not svc or not svc["is_active"]:
            raise ValueError("Layanan yang dipilih tidak tersedia.")
        qty = float(entry["qty"])
        if qty <= 0:
            raise ValueError("Jumlah/berat layanan harus lebih dari 0.")
        unit_price = effective_price(svc["price"], svc["discount_percent"])
        line_subtotal = round(unit_price * qty, 2)
        subtotal_sum += line_subtotal
        computed_items.append({
            "service_id": svc["id"],
            "estimated_qty": qty,
            "actual_qty": qty if is_weighed_now else None,
            "unit_price": unit_price,
            "subtotal": line_subtotal,
            "item_notes": entry.get("item_notes"),
        })

    estimated_total = round(subtotal_sum + delivery_fee, 2)
    actual_total = estimated_total if is_weighed_now else estimated_total

    with transaction() as conn:
        order_id = order_repo.create_order_row(
            {
                "order_code": order_code,
                "user_id": user_id,
                "created_by_staff_id": created_by_staff_id,
                "source": source,
                "customer_name": customer_name.strip(),
                "customer_phone": customer_phone.strip(),
                "pickup_address": pickup_address.strip() if pickup_address else None,
                "delivery_type": delivery_type,
                "pickup_schedule": pickup_schedule or None,
                "special_notes": special_notes.strip() if special_notes else None,
                "current_status": initial_status,
                "estimated_total": estimated_total,
                "actual_total": actual_total,
                "delivery_fee": delivery_fee,
                "payment_status": "belum_bayar",
            },
            conn=conn,
        )

        for item in computed_items:
            order_repo.add_order_item(
                order_id=order_id,
                service_id=item["service_id"],
                estimated_qty=item["estimated_qty"],
                actual_qty=item["actual_qty"],
                unit_price=item["unit_price"],
                subtotal=item["subtotal"],
                item_notes=item["item_notes"],
                conn=conn,
            )

        note = "Pesanan walk-in dibuat di kasir." if source == "walk_in" else "Pesanan baru diterima."
        order_repo.add_status_log(
            order_id=order_id,
            status=initial_status,
            note=note,
            changed_by=created_by_staff_id or user_id,
            conn=conn,
        )

        notification_service.dispatch_order_notification(
            user_id=user_id,
            order_id=order_id,
            order_code=order_code,
            customer_phone=customer_phone,
            title=f"Pesanan #{order_code} Dibuat",
            message=f"Estimasi total {estimated_total:,.0f}. Gunakan kode #{order_code} untuk melacak cucian Anda.",
            include_external=False,
            conn=conn,
        )

    return order_repo.get_order_by_id(order_id)


def update_actual_weights(order_id, actual_qtys_map, delivery_fee, payment_status, staff_id):
    """
    Atomically update actual quantities/weights, recalculate subtotals & actual_total,
    and notify the customer.
    actual_qtys_map: {order_item_id: float_actual_qty}
    """
    with transaction() as conn:
        order = order_repo.get_order_by_id(order_id, conn=conn)
        if not order:
            raise ValueError("Pesanan tidak ditemukan.")

        items = order_repo.get_order_items(order_id, conn=conn)
        items_total = 0.0
        for item in items:
            item_id = item["id"]
            actual_qty = float(actual_qtys_map.get(item_id, item["actual_qty"] or item["estimated_qty"]))
            if actual_qty <= 0:
                raise ValueError("Berat/jumlah aktual harus lebih dari 0.")
            subtotal = round(float(item["unit_price"]) * actual_qty, 2)
            order_repo.update_order_item_actual(item_id, actual_qty, subtotal, conn=conn)
            items_total += subtotal

        delivery_fee = round(float(delivery_fee or 0), 2)
        actual_total = round(items_total + delivery_fee, 2)
        order_repo.update_order_totals(order_id, actual_total, delivery_fee, payment_status, conn=conn)

        order_repo.add_status_log(
            order_id=order_id,
            status=order["current_status"],
            note=f"Penimbangan aktual selesai. Total final: Rp {actual_total:,.0f}".replace(",", "."),
            changed_by=staff_id,
            conn=conn,
        )

        notification_service.dispatch_order_notification(
            user_id=order["user_id"],
            order_id=order_id,
            order_code=order["order_code"],
            customer_phone=order["customer_phone"],
            title=f"Berat Aktual #{order['order_code']} Diperbarui",
            message=f"Total tagihan final Anda sebesar Rp {actual_total:,.0f}. Silakan cek detail & lakukan pembayaran.".replace(",", "."),
            include_external=True,
            conn=conn,
        )


def change_order_status(order_id, new_status, note, staff_id):
    """
    Update order status, append order_status_logs, award loyalty points on completion,
    and send In-App + WhatsApp/Email hooks when laundry is ready or completed.
    """
    if new_status not in STATUS_LABELS:
        raise ValueError("Status tidak valid.")

    with transaction() as conn:
        order = order_repo.get_order_by_id(order_id, conn=conn)
        if not order:
            raise ValueError("Pesanan tidak ditemukan.")

        old_status = order["current_status"]
        order_repo.update_order_status(order_id, new_status, conn=conn)

        log_note = note.strip() if note else f"Status diubah menjadi {STATUS_LABELS[new_status]}"
        order_repo.add_status_log(order_id, new_status, log_note, changed_by=staff_id, conn=conn)

        # Award 1 loyalty point per Rp 10.000 when order finishes
        if new_status == "selesai" and old_status != "selesai" and order["user_id"]:
            pts = max(1, int(float(order["actual_total"] or 0) // 10000))
            user_repo.add_loyalty_points(order["user_id"], pts, conn=conn)

        send_external = new_status in ("siap_diantar_diambil", "selesai")
        if new_status == "siap_diantar_diambil":
            title = f"Cucian #{order['order_code']} Sudah Siap!"
            msg = "Laundry Anda telah selesai dicuci & disetrika dan siap diantar atau diambil."
        elif new_status == "selesai":
            title = f"Pesanan #{order['order_code']} Selesai"
            msg = "Terima kasih telah menggunakan LaundryApp! Poin loyalitas Anda telah ditambahkan."
        else:
            title = f"Update Status #{order['order_code']}"
            msg = f"Status cucian saat ini: {STATUS_LABELS[new_status]}. {log_note}"

        notification_service.dispatch_order_notification(
            user_id=order["user_id"],
            order_id=order_id,
            order_code=order["order_code"],
            customer_phone=order["customer_phone"],
            title=title,
            message=msg,
            include_external=send_external,
            conn=conn,
        )
