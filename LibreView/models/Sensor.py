from dataclasses import dataclass
from LibreView.models._base import Model


@dataclass
class Sensor(Model):
    """Represents a glucose sensor.

    Contains sensor identification, calibration parameters, and status flags.
    """

    device_id: str
    sn: str
    a: int
    w: int
    pt: int
    s: bool
    lj: bool
