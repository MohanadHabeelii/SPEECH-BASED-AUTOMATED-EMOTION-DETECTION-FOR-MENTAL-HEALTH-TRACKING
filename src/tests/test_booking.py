from app.models import Booking, db

def test_booking_and_confirmation(login_user, login_doctor, app):
    """
    1. Normal user submits the booking form.
    2. Booking appears in DB with status='pending'.
    3. Doctor marks it 'treated' via AJAX endpoint.
    4. Status flips to 'treated'.
    """

    # ---------- step-1  user books ----------------------------------------
    with app.app_context():
        form_data = {
            "date": "2030-01-01",
            "time": "10:00"
        }
    resp = login_user.post("/book", data=form_data, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Booking confirmed" in resp.data

    # ---------- step-2  DB check ------------------------------------------
    with app.app_context():
        booking = Booking.query.first()
        assert booking is not None
        assert booking.status == "pending"

        booking_id = booking.id

    # ---------- step-3  doctor confirms -----------------------------------
    resp = login_doctor.post(
        f"/doctor/confirm/{booking_id}",
        json={},               # we only need the URL; body ignored
        headers={"X-Requested-With": "XMLHttpRequest"}
    )
    assert resp.status_code == 200
    assert resp.is_json and resp.json["ok"] is True

    # ---------- step-4  final DB check ------------------------------------
    with app.app_context():
        booking = Booking.query.get(booking_id)
        assert booking.status == "treated"
