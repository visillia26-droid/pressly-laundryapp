from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.repositories import service_repo, order_repo, payment_repo, notification_repo
from app.services import order_service, payment_service
from app.utils.auth_decorators import login_required

customer_bp = Blueprint("customer", __name__)


@customer_bp.route("/order/new", methods=["GET", "POST"])
def order_new():
    services = service_repo.list_services(active_only=True)
    selected_service_id = request.args.get("service_id", type=int)

    if request.method == "POST":
        customer_name = request.form.get("customer_name", "").strip()
        customer_phone = request.form.get("customer_phone", "").strip()
        pickup_address = request.form.get("pickup_address", "").strip()
        delivery_type = request.form.get("delivery_type", "pickup_delivery")
        pickup_schedule = request.form.get("pickup_schedule", "").strip()
        special_notes = request.form.get("special_notes", "").strip()

        service_ids = request.form.getlist("service_id[]")
        qtys = request.form.getlist("qty[]")
        item_notes_list = request.form.getlist("item_notes[]")

        items_payload = []
        for idx, sid in enumerate(service_ids):
            if not sid:
                continue
            try:
                qty_val = float(qtys[idx]) if idx < len(qtys) and qtys[idx] else 0
            except ValueError:
                qty_val = 0
            if qty_val > 0:
                items_payload.append({
                    "service_id": int(sid),
                    "qty": qty_val,
                    "item_notes": item_notes_list[idx].strip() if idx < len(item_notes_list) else "",
                })

        if not customer_name or not customer_phone:
            flash("Nama dan nomor WhatsApp/telepon wajib diisi.", "error")
            return render_template("customer/order_new.html", services=services, selected_service_id=selected_service_id)

        user_id = session.get("user_id")
        source = "web" if user_id else "guest"

        try:
            order = order_service.create_order(
                customer_name=customer_name,
                customer_phone=customer_phone,
                items_payload=items_payload,
                user_id=user_id,
                source=source,
                pickup_address=pickup_address,
                delivery_type=delivery_type,
                pickup_schedule=pickup_schedule.replace("T", " ") if pickup_schedule else None,
                special_notes=special_notes,
            )
            flash(f"Pesanan #{order['order_code']} berhasil dibuat! Simpan kode ini untuk melacak cucian Anda.", "success")
            return redirect(url_for("customer.track_order", order_code=order["order_code"]))
        except ValueError as exc:
            flash(str(exc), "error")

    return render_template(
        "customer/order_new.html",
        services=services,
        selected_service_id=selected_service_id,
    )


@customer_bp.route("/track", methods=["GET"])
def track_lookup():
    code = request.args.get("code", "").strip().lstrip("#").upper()
    if code:
        return redirect(url_for("customer.track_order", order_code=code))
    return render_template("customer/track.html", order=None, items=[], logs=[], payments=[])


@customer_bp.route("/track/<order_code>", methods=["GET"])
def track_order(order_code):
    clean_code = order_code.strip().lstrip("#").upper()
    order = order_repo.get_order_by_code(clean_code)
    if not order:
        flash(f"Pesanan dengan kode #{clean_code} tidak ditemukan.", "error")
        return render_template("customer/track.html", order=None, items=[], logs=[], payments=[], searched_code=clean_code)

    items = order_repo.get_order_items(order["id"])
    logs = order_repo.get_order_logs(order["id"])
    payments = payment_repo.get_payments_by_order(order["id"])
    return render_template(
        "customer/track.html",
        order=order,
        items=items,
        logs=logs,
        payments=payments,
        searched_code=clean_code,
    )


@customer_bp.route("/payments/submit/<order_code>", methods=["POST"])
def submit_payment(order_code):
    order = order_repo.get_order_by_code(order_code)
    if not order:
        flash("Pesanan tidak ditemukan.", "error")
        return redirect(url_for("customer.track_lookup"))

    method = request.form.get("method", "transfer_bank")
    notes = request.form.get("notes", "").strip()
    proof_file = request.files.get("proof_file")

    try:
        payment_service.submit_payment(
            order_id=order["id"],
            method=method,
            amount=order["actual_total"],
            proof_file=proof_file,
            notes=notes,
        )
        flash("Informasi pembayaran berhasil dikirim!", "success")
    except ValueError as exc:
        flash(str(exc), "error")

    return redirect(url_for("customer.track_order", order_code=order["order_code"]))


@customer_bp.route("/orders/history")
@login_required
def history():
    orders = order_repo.list_orders_by_user(session["user_id"])
    return render_template("customer/history.html", orders=orders)


@customer_bp.route("/receipt/<order_code>")
def digital_receipt(order_code):
    order = order_repo.get_order_by_code(order_code)
    if not order:
        flash("Struk pesanan tidak ditemukan.", "error")
        return redirect(url_for("customer.track_lookup"))
    items = order_repo.get_order_items(order["id"])
    payments = payment_repo.get_payments_by_order(order["id"])
    return render_template("customer/receipt.html", order=order, items=items, payments=payments)


@customer_bp.route("/notifications")
@login_required
def notifications():
    notifs = notification_repo.list_all_notifications(user_id=session["user_id"], limit=50)
    notification_repo.mark_all_read(session["user_id"])
    return render_template("customer/notifications.html", notifications=notifs)
