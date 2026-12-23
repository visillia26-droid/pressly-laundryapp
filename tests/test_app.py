import pytest
from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_homepage_loads_services(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Cuci Kering Lipat" in res.data
    assert b"Pressly" in res.data


def test_guest_order_and_tracking(client):
    res = client.post(
        "/order/new",
        data={
            "customer_name": "Test Tamu",
            "customer_phone": "081211112222",
            "pickup_address": "Jl. Uji Coba No. 1",
            "delivery_type": "pickup_delivery",
            "special_notes": "Jangan pakai pewangi menyengat",
            "service_id[]": ["1"],
            "qty[]": ["4"],
            "item_notes[]": ["Pisahkan putih"],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Test Tamu" in res.data
    assert b"Menunggu Jemput" in res.data


def test_track_seeded_order_and_api(client):
    res = client.get("/track/LND-2026-1001")
    assert res.status_code == 200
    assert b"Maya Lin" in res.data

    api_res = client.get("/api/track/LND-2026-1001")
    assert api_res.status_code == 200
    data = api_res.get_json()
    assert data["found"] is True
    assert data["order_code"] == "LND-2026-1001"


def test_digital_receipt(client):
    res = client.get("/receipt/LND-2026-1001")
    assert res.status_code == 200
    assert b"PRESSLY LAUNDRYAPP" in res.data


def test_customer_auth_and_role_guard(client):
    res = client.post(
        "/login",
        data={"email": "maya@laundryapp.id", "password": "customer123"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Maya Lin" in res.data

    # Customer should be blocked from /admin
    admin_res = client.get("/admin/", follow_redirects=False)
    assert admin_res.status_code == 302

    hist_res = client.get("/orders/history")
    assert hist_res.status_code == 200
    assert b"LND-2026-1001" in hist_res.data

    notif_res = client.get("/notifications")
    assert notif_res.status_code == 200


def test_admin_portal_full_flow(client):
    res = client.post(
        "/login",
        data={"email": "admin@laundryapp.id", "password": "admin123"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Portal Operasional" in res.data

    for path in [
        "/admin/",
        "/admin/orders",
        "/admin/orders/1",
        "/admin/services",
        "/admin/customers",
        "/admin/reports",
        "/admin/receipt/LND-2026-1001/thermal",
    ]:
        r = client.get(path)
        assert r.status_code == 200, f"Failed on {path}"
