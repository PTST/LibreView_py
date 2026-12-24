from hashlib import sha256
from typing import Optional, Any, Callable
from uuid import UUID
import requests
from LibreView.models import User, Connection, GlucoseMeasurement

REQUEST_TIMEOUT = 30
MAX_REGION_REDIRECTS = 2


class LibreViewError(Exception):
    """Base class for errors raised by this library."""


class AuthenticationError(LibreViewError):
    """The login was rejected."""


class TermsNotAcceptedError(AuthenticationError):
    """The account has terms that must be accepted in the LibreLinkUp app."""


def reauth_on_fail(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator that retries a function with reauthentication on 401 errors.

    Args:
        func: The function to wrap. Expected to be a method of the API class.

    Returns:
        A wrapper function that catches 401 HTTPErrors and retries after authentication.
    """

    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except requests.HTTPError as e:
            if e.response.status_code == 401:
                api: API = args[0]
                api.authenticate()
                return func(*args, **kwargs)
            raise e

    return wrapper


class API:
    """Client for interacting with the LibreView API.

    Handles authentication, token management, and API requests for user data,
    connections, and glucose measurements.
    """

    def __init__(
        self, username: str, password: str, region: Optional[str] = None
    ) -> None:
        """Initialize the API client.

        Args:
            username: The email/username for API authentication.
            password: The password for API authentication.
            region: Optional region code (e.g., 'us', 'eu') for region-specific API endpoint.
        """
        self.base_url = "https://api.libreview.io"
        if region:
            self.base_url = f"https://api-{region}.libreview.io"
        self.client = requests.session()
        self.product = "llu.android"
        self.version = "4.16.0"
        self.username = username
        self.password = password
        self.client.headers["product"] = self.product
        self.client.headers["version"] = self.version

    @property
    def missing_auth_header(self) -> bool:
        """Check if the client is missing an Authorization header.

        Returns:
            True if Authorization header is missing, False otherwise.
        """
        return self.client.headers.get("Authorization") is None

    def authenticate(self) -> None:
        """Authenticate with the LibreView API and set authorization headers.

        Follows region redirects and sets the account ID and token.

        Raises:
            TermsNotAcceptedError: If terms must be accepted in the app first.
            AuthenticationError: If the login is rejected for any other reason.
            requests.HTTPError: If the API request fails.
        """
        for _ in range(MAX_REGION_REDIRECTS + 1):
            r = self.client.post(
                f"{self.base_url}/llu/auth/login",
                json={
                    "email": self.username,
                    "password": self.password,
                },
                timeout=REQUEST_TIMEOUT,
            )
            r.raise_for_status()
            content = r.json() or {}
            status = content.get("status")

            # status 4 == terms have to be accepted
            if status == 4:
                raise TermsNotAcceptedError(
                    "Open the LibreLinkUp app and accept the new terms, then retry"
                )

            # status 0 == login successful
            if status != 0:
                message = (content.get("error") or {}).get("message")
                raise AuthenticationError(
                    message or f"Authentication failed with status {status}"
                )

            data = content["data"]
            if data.get("redirect", False):
                self.base_url = f"https://api-{data['region']}.libreview.io"
                continue

            self.client.headers["account-id"] = sha256(
                data["user"]["id"].encode("utf-8")
            ).hexdigest()
            self.set_token(data["authTicket"]["token"])
            return

        raise AuthenticationError("Too many region redirects during authentication")

    def set_token(self, token: str) -> None:
        """Set the authorization token in the client headers.

        Args:
            token: The authentication token from the API.
        """
        self.client.headers["Authorization"] = f"Bearer {token}"

    @reauth_on_fail
    def get_user(self) -> User:
        """Get the authenticated user's information.

        Returns:
            A User object containing the user's data.

        Raises:
            requests.HTTPError: If the API request fails.
        """
        if self.missing_auth_header:
            self.authenticate()

        r = self.client.get(
            f"{self.base_url}/user",
            timeout=REQUEST_TIMEOUT,
        )
        r.raise_for_status()
        return User.from_dict(r.json()["data"]["user"])

    @reauth_on_fail
    def get_connections(self) -> list[Connection]:
        """Get all connections (patients) the user can access.

        Returns:
            A list of Connection objects.

        Raises:
            requests.HTTPError: If the API request fails.
        """
        if self.missing_auth_header:
            self.authenticate()

        r = self.client.get(
            f"{self.base_url}/llu/connections",
            timeout=REQUEST_TIMEOUT,
        )
        r.raise_for_status()
        return Connection.from_list(r.json()["data"])

    @reauth_on_fail
    def get_graph(self, patient_id: UUID) -> list[GlucoseMeasurement]:
        """Get glucose measurement data for a specific patient.

        Args:
            patient_id: The UUID of the patient to retrieve data for.

        Returns:
            A list of GlucoseMeasurement objects for the patient.

        Raises:
            requests.HTTPError: If the API request fails.
        """
        if self.missing_auth_header:
            self.authenticate()

        r = self.client.get(
            f"{self.base_url}/llu/connections/{patient_id}/graph",
            timeout=REQUEST_TIMEOUT,
        )
        r.raise_for_status()
        return [
            GlucoseMeasurement.from_dict(measurement)
            for measurement in r.json()["data"]["graphData"]
        ]
