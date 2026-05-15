from app.services import geocoding


def test_fallback_resolves_north_okkalapa_before_district_overlap():
    township = geocoding._fallback_yangon_township(16.89209488961747, 96.15390648796057)

    assert township == "North Okkalapa Township"


def test_fallback_resolves_mingaladon():
    township = geocoding._fallback_yangon_township(17.00181963935574, 96.1466372919497)

    assert township == "Mingaladon Township"


def test_fallback_resolves_mayangone_for_northern_west_yangon_overlap():
    township = geocoding._fallback_yangon_township(16.880990505063433, 96.13789220553241)

    assert township == "Mayangone Township"


def test_fallback_resolves_hlaing_near_hlaing_reference_center():
    township = geocoding._fallback_yangon_township(16.8406, 96.1158)

    assert township == "Hlaing Township"


def test_fallback_resolves_all_trusted_yangon_reference_points():
    for township, latitude, longitude in geocoding.YANGON_TOWNSHIP_REFERENCES:
        assert geocoding._fallback_yangon_township(latitude, longitude) == township


def test_resolve_township_prefers_local_yangon_match_without_network(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("Nominatim should not be called for locally supported Yangon township coordinates")

    monkeypatch.setattr(geocoding.requests, "get", fail_if_called)

    assert geocoding.resolve_township(17.00181963935574, 96.1466372919497) == "Mingaladon Township"
    assert geocoding.resolve_township(16.89209488961747, 96.15390648796057) == "North Okkalapa Township"
    assert geocoding.resolve_township(16.880990505063433, 96.13789220553241) == "Mayangone Township"


def test_township_candidate_accepts_known_name_without_township_suffix():
    assert geocoding._township_candidate("Mingaladon") == "Mingaladon Township"
    assert geocoding._township_candidate("North Okkalapa") == "North Okkalapa Township"


def test_resolve_township_ignores_district_level_reverse_geocode(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "address": {
                    "city_district": "Mayangone District",
                    "state_district": "Yangon North District",
                },
                "display_name": "North Okkalapa Awine Bus Station, Yangon North District, Yangon",
            }

    monkeypatch.setattr(geocoding.requests, "get", lambda *args, **kwargs: FakeResponse())

    township = geocoding.resolve_township(16.50, 95.90)

    assert township is None
