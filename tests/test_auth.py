"""Browsing is open to everyone; every change needs the farmer sign-in."""
import pytest


@pytest.mark.parametrize("path", ["/", "/search?q=onion", "/taxa/4", "/farms/", "/farms/1",
                                  "/farms/1/catalog/", "/farms/1/events/",
                                  "/farms/1/harvest-prices", "/rollup/1", "/decide",
                                  "/resolve"])
def test_guest_can_browse(guest, path):
    response = guest.get(path)
    assert response.status_code == 200
    assert "Sign in" in response.get_data(as_text=True)


def test_guest_cannot_change_records(guest, sql):
    response = guest.post("/farms/1/plots/new", data={"name": "North", "area_sq_m": "100"},
                          headers={"Referer": "http://localhost/farms/1"})
    assert response.status_code == 302
    assert response.headers["Location"] == "/login?next=/farms/1"
    guest.post("/farms/1/catalog/add", data={"taxon_id": "4"})
    guest.post("/farms/new", data={"name": "Sneaky Farm", "region_id": "2"})
    guest.post("/resolve/reject", data={"label_norm": "10 hanging basket"})
    assert sql("SELECT COUNT(*) FROM plot")[0][0] == 0
    assert sql("SELECT COUNT(*) FROM crop_catalog")[0][0] == 0
    assert sql("SELECT COUNT(*) FROM farm")[0][0] == 2
    assert sql("SELECT COUNT(*) FROM label_rejection")[0][0] == 0


def test_guest_opening_a_form_is_sent_to_sign_in_and_back(guest):
    response = guest.get("/farms/1/plots/new")
    assert response.headers["Location"] == "/login?next=/farms/1/plots/new"
    page = guest.get(response.headers["Location"], follow_redirects=True).get_data(as_text=True)
    assert "Sign in to make changes" in page
    response = guest.post("/login", data={"username": "farmer", "password": "123",
                                          "next": "/farms/1/plots/new"})
    assert response.headers["Location"] == "/farms/1/plots/new"
    assert guest.get("/farms/1/plots/new").status_code == 200


def test_wrong_password_is_refused(guest):
    response = guest.post("/login", data={"username": "farmer", "password": "1234"})
    assert response.status_code == 401
    assert "do not match" in response.get_data(as_text=True)
    assert guest.get("/farms/1/plots/new").status_code == 302


def test_signed_in_farmer_can_change_records_then_sign_out(guest, sql):
    guest.post("/login", data={"username": "farmer", "password": "123"})
    assert "Signed in as farmer" in guest.get("/farms/1").get_data(as_text=True)
    guest.post("/farms/1/plots/new", data={"name": "North", "area_sq_m": "100"})
    assert sql("SELECT name FROM plot") == [("North",)]
    guest.post("/logout")
    guest.post("/farms/1/plots/new", data={"name": "South", "area_sq_m": "100"})
    assert sql("SELECT name FROM plot") == [("North",)]


@pytest.mark.parametrize("target", ["https://example.com/", "//example.com/", "javascript:alert(1)"])
def test_sign_in_never_sends_you_to_another_site(guest, target):
    response = guest.post("/login", data={"username": "farmer", "password": "123",
                                          "next": target})
    assert response.headers["Location"] == "/"
