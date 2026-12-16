import random
import time
from dataclasses import dataclass
from typing import Optional
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = "my-super-secret-token"
INFLUX_ORG = "srh_org"
INFLUX_BUCKET = "pencil_production"


@dataclass
class PencilUnit:
    pencil_id: int
    stage: int = 0
    has_body_and_core: bool = False
    has_coating: bool = False
    has_ferrule: bool = False
    has_eraser: bool = False
    is_defective: bool = False
    defect_reason: str = "None"
    outcome: str = "IN_PROGRESS"  # IN_PROGRESS, PASS, REJECT


class PencilProductionLine:
    def __init__(self) -> None:
        self.state: str = "STOPPED"
        self.fault_message: Optional[str] = None
        self.curing_temp: float = 70.0
        self.total_produced: int = 0
        self.good_parts: int = 0
        self.defective_parts: int = 0
        self.last_event: str = "Line initialized"
        self.last_defect: str = "None"
        self.current_unit: Optional[PencilUnit] = None
        self.active_stage: int = 0  # 0 = idle/between, 1..4 = active station
        self._counter: int = 0

        try:
            self._client = InfluxDBClient(
                url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG
            )
            self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
        except Exception:
            self._client = None
            self._write_api = None

    def start(self) -> None:
        if self.state == "FAULTED":
            self.last_event = "Cannot start while FAULTED. Press Reset first."
            return
        self.state = "RUNNING"
        self.fault_message = None
        self.last_event = "Production started"
        self.send_telemetry()

    def stop(self) -> None:
        if self.state != "FAULTED":
            self.state = "STOPPED"
            self.active_stage = 0
            self.last_event = "Production stopped"
            self.send_telemetry()

    def reset(self) -> None:
        self.state = "STOPPED"
        self.fault_message = None
        self.curing_temp = 70.0
        self.total_produced = 0
        self.good_parts = 0
        self.defective_parts = 0
        self._counter = 0
        self.active_stage = 0
        self.current_unit = None
        self.last_defect = "None"
        self.last_event = "System reset complete"
        self.send_telemetry()

    def trigger_fault(self, reason: str) -> None:
        self.state = "FAULTED"
        self.fault_message = reason
        self.active_stage = 0
        self.last_event = f"FAULT: {reason}"
        self.send_telemetry()

    def tick(self) -> None:
        """Advances one visual step: starts a pencil, steps Stage 1 -> 2 -> 3 -> 4, then finishes."""
        if self.state != "RUNNING":
            return

        # Update curing oven temperature and check for thermal fault
        self.curing_temp = round(
            max(40.0, min(110.0, self.curing_temp + random.uniform(-2.2, 2.3))), 1
        )
        if self.curing_temp < 55.0 or self.curing_temp > 92.0:
            self.trigger_fault(f"Curing temp out of range ({self.curing_temp} C)")
            return

        # Start a new pencil if none is currently moving along the line
        if self.current_unit is None or self.current_unit.outcome != "IN_PROGRESS":
            self._counter += 1
            self.current_unit = PencilUnit(pencil_id=self._counter, stage=1)
            self.active_stage = 1
            self._run_stage_1(self.current_unit)
            self.last_event = f"Pencil #{self._counter} at Stage 1 (Core & Body)"
            return

        unit = self.current_unit

        if unit.stage == 1:
            unit.stage = 2
            self.active_stage = 2
            self._run_stage_2(unit)
            self.last_event = f"Pencil #{unit.pencil_id} at Stage 2 (Coating & Curing)"
        elif unit.stage == 2:
            unit.stage = 3
            self.active_stage = 3
            self._run_stage_3(unit)
            self.last_event = f"Pencil #{unit.pencil_id} at Stage 3 (Ferrule Crimping)"
        elif unit.stage == 3:
            unit.stage = 4
            self.active_stage = 4
            self._run_stage_4(unit)
            self.last_event = f"Pencil #{unit.pencil_id} at Stage 4 (Eraser & Final QC)"
        else:
            # Final routing: PASS or REJECT
            self.total_produced += 1
            if unit.is_defective:
                unit.outcome = "REJECT"
                self.defective_parts += 1
                self.last_defect = f"#{unit.pencil_id}: {unit.defect_reason}"
                self.last_event = f"REJECTED #{unit.pencil_id} -> {unit.defect_reason}"
            else:
                unit.outcome = "PASS"
                self.good_parts += 1
                self.last_event = f"PASSED #{unit.pencil_id} -> Good Parts"
            self.active_stage = 0
            self.send_telemetry()

    def _run_stage_1(self, unit: PencilUnit) -> None:
        if random.random() < 0.06:
            unit.is_defective = True
            unit.defect_reason = "[D01] Missing/broken graphite core or cracked wood body"
        else:
            unit.has_body_and_core = True

    def _run_stage_2(self, unit: PencilUnit) -> None:
        if random.random() < 0.06:
            unit.is_defective = True
            unit.defect_reason = "[D02] Uneven lacquer coating or curing defect"
        else:
            unit.has_coating = True

    def _run_stage_3(self, unit: PencilUnit) -> None:
        if random.random() < 0.06:
            unit.is_defective = True
            unit.defect_reason = "[D03] Loose or deformed metal ferrule"
        else:
            unit.has_ferrule = True

    def _run_stage_4(self, unit: PencilUnit) -> None:
        if random.random() < 0.06:
            unit.is_defective = True
            unit.defect_reason = "[D04] Missing or misaligned eraser"
        else:
            unit.has_eraser = True

    def send_telemetry(self) -> None:
        if not self._write_api:
            return
        state_code = {"STOPPED": 0, "RUNNING": 1, "FAULTED": 2}.get(self.state, 0)
        try:
            point = (
                Point("pencil_line")
                .tag("line", "pencil_line_1")
                .tag("state_name", self.state)
                .field("curing_temp", float(self.curing_temp))
                .field("machine_state", int(state_code))
                .field("total_produced", int(self.total_produced))
                .field("good_parts", int(self.good_parts))
                .field("defective_parts", int(self.defective_parts))
                .time(time.time_ns(), WritePrecision.NS)
            )
            self._write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
        except Exception:
            pass