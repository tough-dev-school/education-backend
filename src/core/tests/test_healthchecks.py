import pytest
from django.db import OperationalError

pytestmark = [pytest.mark.django_db]


@pytest.mark.parametrize("url", ["/api/v2/healthchecks/", "/api/v2/healthchecks/db/"])
def test(anon, url):
    assert anon.get(url) == {"db": True}


def test_503_when_database_is_down(anon, mocker):
    mocker.patch("django.db.connection.cursor", side_effect=OperationalError)

    assert anon.get("/api/v2/healthchecks/", expected_status_code=503) == {"db": False}
