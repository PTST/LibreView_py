from dataclasses import dataclass
from typing import List, Dict
from uuid import UUID
from LibreView.models._base import Model
from LibreView.models import Device, Practice


@dataclass
class User(Model):
    """Represents a LibreView user account.

    Contains user profile information, preferences, associated devices,
    and connected practices.
    """

    id: UUID
    first_name: str
    last_name: str
    email: str
    country: str
    ui_language: str
    communication_language: str
    account_type: str
    uom: int
    date_format: int
    time_format: int
    email_day: List[int]
    created: int
    last_login: int
    date_of_birth: int
    practices: Dict[UUID, Practice]
    devices: Dict[str, Device]
