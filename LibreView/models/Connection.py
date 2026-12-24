from dataclasses import dataclass
from uuid import UUID
from LibreView.models._base import Model

from LibreView.models.GlucoseMeasurement import GlucoseMeasurement
from LibreView.models.Sensor import Sensor


@dataclass
class Connection(Model):
    """Represents a connection to a patient/monitoring session.

    Contains information about the patient, their current glucose sensor,
    latest measurement, and target glucose ranges.
    """

    id: UUID
    patient_id: UUID
    country: str
    status: int
    first_name: str
    last_name: str
    target_low: int
    target_high: int
    uom: int
    sensor: Sensor
    glucose_measurement: GlucoseMeasurement
