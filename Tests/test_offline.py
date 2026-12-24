"""Tests that run without credentials or network access."""

from datetime import datetime
from uuid import UUID

import pytest

from LibreView.models import Connection, User
from LibreView.utils.API import API, AuthenticationError, TermsNotAcceptedError

ID = "11111111-2222-3333-4444-555555555555"

MEASUREMENT = {
    "FactoryTimestamp": "1/2/2026 3:04:05 PM",
    "Timestamp": "1/2/2026 4:04:05 PM",
    "type": 1,
    "ValueInMgPerDl": 100,
    "TrendArrow": 3,
    "TrendMessage": None,
    "MeasurementColor": 1,
    "GlucoseUnits": 0,
    "Value": 5.5,
    "isHigh": False,
    "isLow": False,
}

CONNECTION = {
    "id": ID,
    "patientId": ID,
    "country": "DK",
    "status": 2,
    "firstName": "Jane",
    "lastName": "Doe",
    "targetLow": 70,
    "targetHigh": 180,
    "uom": 0,
    "sensor": {
        "deviceId": "d",
        "sn": "s",
        "a": 1,
        "w": 60,
        "pt": 4,
        "s": True,
        "lj": False,
    },
    "glucoseMeasurement": MEASUREMENT,
    "somethingNew": "ignored",
}


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self.body


def fake_login(*bodies):
    """Return an API whose login calls answer with the given bodies in order."""
    api = API("user@example.com", "not-a-real-password")
    calls = []

    def post(url, **_):
        calls.append(url)
        return FakeResponse(bodies[min(len(calls), len(bodies)) - 1])

    api.client.post = post
    return api, calls


def test_parse_connection():
    connection = Connection.from_list([CONNECTION])[0]
    assert connection.id == UUID(ID)
    assert connection.sensor.device_id == "d"
    assert connection.glucose_measurement.value_in_mg_per_dl == 100
    assert connection.glucose_measurement.factory_timestamp == datetime(
        2026, 1, 2, 15, 4, 5
    )


def test_missing_field_is_reported():
    body = {k: v for k, v in CONNECTION.items() if k != "sensor"}
    with pytest.raises(ValueError, match="sensor"):
        Connection.from_dict(body)


def test_parse_user():
    user = User.from_dict(
        {
            "id": ID,
            "firstName": "Jane",
            "lastName": "Doe",
            "email": "user@example.com",
            "country": "DK",
            "uiLanguage": "da-DK",
            "communicationLanguage": "da-DK",
            "accountType": "pat",
            "uom": 0,
            "dateFormat": 2,
            "timeFormat": 2,
            "emailDay": [1],
            "created": 1,
            "lastLogin": 2,
            "dateOfBirth": 3,
            "practices": {
                ID: {
                    "id": ID,
                    "practiceId": "p",
                    "name": "n",
                    "address1": "a",
                    "city": "c",
                    "state": "s",
                    "zip": "z",
                    "phoneNumber": "1",
                }
            },
            "devices": {
                "x": {"id": ID, "nickname": "n", "sn": ID, "type": 1, "uploadDate": 2}
            },
        }
    )
    assert user.practices[UUID(ID)].address2 is None
    assert user.devices["x"].sn == UUID(ID)


def test_terms_raise_after_one_request():
    api, calls = fake_login({"status": 4, "data": {"authTicket": {"token": "t"}}})
    with pytest.raises(TermsNotAcceptedError):
        api.authenticate()
    assert len(calls) == 1


def test_bad_credentials():
    api, _ = fake_login({"status": 2, "error": {"message": "notAuthenticated"}})
    with pytest.raises(AuthenticationError, match="notAuthenticated"):
        api.authenticate()


def test_region_redirect():
    api, calls = fake_login(
        {"status": 0, "data": {"redirect": True, "region": "eu"}},
        {"status": 0, "data": {"user": {"id": ID}, "authTicket": {"token": "t"}}},
    )
    api.authenticate()
    assert calls[-1] == "https://api-eu.libreview.io/llu/auth/login"
    assert api.client.headers["Authorization"] == "Bearer t"


def test_redirect_loop_is_bounded():
    api, calls = fake_login({"status": 0, "data": {"redirect": True, "region": "eu"}})
    with pytest.raises(AuthenticationError):
        api.authenticate()
    assert len(calls) == 3
