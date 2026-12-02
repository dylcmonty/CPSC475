"""Tests of the three advanced functions against a real PostgreSQL database."""
from almanac.ladder import AMBIGUOUS, NOT_FOUND, PROPOSED, Ladder


# --- Advanced Function 1: price roll-up -------------------------------------

def test_rollup_finds_every_priced_taxon_under_the_node(client):
    page = client.get("/rollup/1").get_data(as_text=True)
    assert "walked <strong>6</strong> taxa" in page
    assert "with auction prices per bag" in page     # the most common unit
    assert "onion" in page and "All of Asparagales" in page
    assert "$7.00" in page and "$10.00" in page and "$13.00" in page


def test_rollup_total_row_and_path_comparison_agree(client):
    page = client.get("/rollup/3", query_string={"unit": "lb"}).get_data(as_text=True)
    assert "garlic" in page and "All of Allium" in page
    assert "Both methods returned identical rows." in page


def test_rollup_breadcrumb_and_children(client):
    page = client.get("/rollup/3").get_data(as_text=True)
    assert "/rollup/1" in page and "/rollup/2" in page   # ancestors
    assert "/rollup/4" in page and "/rollup/5" in page   # priced children
    assert "1 more child taxa have no auction prices" in page  # wild garlic


def test_rollup_of_unpriced_taxon_and_unknown_taxon(client):
    assert "found none with auction prices" in client.get("/rollup/6").get_data(as_text=True)
    assert client.get("/rollup/999").status_code == 404
    assert client.get("/rollup").headers["Location"].endswith("/rollup/1")


# --- Advanced Function 2: crop decision engine ------------------------------

def decide(client, **args):
    params = {"from_month": "7", "from_day": "1", "to_month": "7", "to_day": "31",
              "root": "1", "min_lots": "1", "min_seasons": "1"}
    params.update(args)
    return client.get("/decide", query_string=params).get_data(as_text=True)


def test_decide_ranks_by_stability_score(client):
    page = decide(client)
    # Onions by the bag: mean $10.50 over two seasons, the steadiest high price.
    first = page.index("Yellow onion")
    assert page.index("Garlic") > first
    assert '<td class="num">1</td>' in page and "$10.50" in page


def test_decide_drops_thin_evidence(client):
    page = decide(client, min_seasons="2")
    assert "Yellow onion" in page and "Garlic" not in page


def test_decide_window_wraps_past_new_year(client):
    # December 1 to July 12 includes 2024-07-10 but not 2025-07-15.
    page = decide(client, from_month="12", to_month="7", to_day="12")
    assert "Garlic" in page
    row = page[page.index("Yellow onion"):]
    assert '<td>bag</td><td class="num">1</td>' in row


def test_decide_limits_to_a_farm_catalog(client):
    client.post("/farms/1/catalog/add", data={"taxon_id": "5"})
    page = decide(client, farm_id="1")
    assert "Garlic" in page and "Yellow onion" not in page
    assert "Test Farm (1 crop)" in page                     # not "1 crops"
    assert "Test Farm's catalog has 1 crop: garlic." in page
    assert "beneath garlic" not in page                     # nothing below garlic is priced


def test_decide_rejects_impossible_dates(client):
    page = decide(client, from_month="2", from_day="30")
    assert "Feb has no day 30." in page


# --- Advanced Function 3: resolution ladder ---------------------------------

PRODUCTS = [
    {"product_id": 1, "slug": "onions", "title": "Onions", "taxon_id": 4, "path": "1.2.3.4"},
    {"product_id": 2, "slug": "garlic", "title": "Garlic", "taxon_id": 5, "path": "1.2.3.5"},
    {"product_id": 3, "slug": "sweet-corn", "title": "Sweet corn", "taxon_id": 8, "path": "1.7.8"},
    {"product_id": 4, "slug": "ornamental-corn", "title": "Ornamental corn", "taxon_id": 8,
     "path": "1.7.8"},
]
TAXA = [
    {"taxon_id": 3, "path": "1.2.3", "scientific_name": "Allium", "common_name": None},
    {"taxon_id": 4, "path": "1.2.3.4", "scientific_name": "Allium cepa", "common_name": "onion"},
    {"taxon_id": 5, "path": "1.2.3.5", "scientific_name": "Allium sativum",
     "common_name": "garlic"},
    {"taxon_id": 6, "path": "1.2.3.6", "scientific_name": "Allium vineale",
     "common_name": "wild garlic"},
    {"taxon_id": 8, "path": "1.7.8", "scientific_name": "Zea mays", "common_name": "corn"},
]


def test_ladder_rungs_in_order():
    ladder = Ladder(PRODUCTS, TAXA)
    exact = ladder.resolve("garlic each")
    assert (exact["status"], exact["rung"]) == (PROPOSED, 1)
    title = ladder.resolve("onions mixed peck")
    assert (title["status"], title["rung"]) == (PROPOSED, 2)
    assert [p["title"] for p in title["products"]] == ["Onions"]
    sci = ladder.resolve("allium sativum bulbs")
    assert sci["status"] == PROPOSED and sci["products"][0]["title"] == "Garlic"


def test_ladder_stops_on_more_than_one_candidate():
    result = Ladder(PRODUCTS, TAXA).resolve("corn stalks bundle")
    assert (result["status"], result["rung"]) == (AMBIGUOUS, 3)
    assert {p["title"] for p in result["products"]} == {"Sweet corn", "Ornamental corn"}


def test_ladder_does_not_call_wild_garlic_garlic():
    result = Ladder(PRODUCTS, TAXA).resolve("wild garlic pot")
    assert result["status"] == AMBIGUOUS and "wild garlic" in result["reason"]


def test_ladder_reports_not_found():
    assert Ladder(PRODUCTS, TAXA).resolve("metal art each")["status"] == NOT_FOUND


def test_review_screen_approve_links_label(client, sql):
    page = client.get("/resolve", query_string={"status": "not found"}).get_data(as_text=True)
    assert "10 hanging basket" in page and "85.7" not in page
    client.post("/resolve/approve", data={"label_norm": "10 hanging basket",
                                          "product_id": "1", "rung": "2"})
    assert sql("SELECT product_id, match_rung FROM product_alias"
               " WHERE label_norm = '10 hanging basket'") == [(1, 2)]
    page = client.get("/").get_data(as_text=True)
    assert "100.0" in page  # both of source B's lots are now matched


def test_review_screen_reject_hides_label(client, sql):
    client.post("/resolve/reject", data={"label_norm": "10 hanging basket"})
    assert sql("SELECT label_norm FROM label_rejection") == [("10 hanging basket",)]
    page = client.get("/resolve", query_string={"status": "not found"}).get_data(as_text=True)
    assert 'value="10 hanging basket"' not in page


def test_review_screen_refuses_bad_input(client, sql):
    page = client.post("/resolve/approve", data={"label_norm": "no such label",
                                                 "product_id": "1", "rung": "2"},
                       follow_redirects=True).get_data(as_text=True)
    assert "No auction lot has that label." in page
    page = client.post("/resolve/approve", data={"label_norm": "10 hanging basket",
                                                 "product_id": "1", "rung": "9"},
                       follow_redirects=True).get_data(as_text=True)
    assert "breaks a data rule" in page
    assert sql("SELECT COUNT(*) FROM product_alias") == [(2,)]
