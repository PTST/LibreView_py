from dataclasses import dataclass
from uuid import UUID
from LibreView.models._base import Model


@dataclass
class Practice(Model):
    """Represents a medical practice or clinic.

    Contains practice identification, contact information, and address details.
    """

    id: UUID
    practice_id: str
    name: str
    address1: str
    city: str
    state: str
    zip: str
    phone_number: str
    address2: str | None = None
