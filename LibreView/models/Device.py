from dataclasses import dataclass
from uuid import UUID
from LibreView.models._base import Model


@dataclass
class Device(Model):
    """Represents a glucose monitoring device.

    Contains device identification, type, and upload timestamp.
    """

    id: UUID
    nickname: str
    sn: UUID
    type: int
    upload_date: int
