"""Shared pieces of the made-up FIT files: the start time and the file writer."""

from datetime import UTC, datetime, timedelta

from garmin_fit_sdk import Encoder, Profile

START = datetime(2026, 1, 5, 18, 0, tzinfo=UTC)
N = Profile["mesg_num"]
SEMI = 2**31 / 180  # semicircles per degree


def _at(seconds: float) -> datetime:
    return START + timedelta(seconds=seconds)


class _File:
    def __init__(self, file_type: str = "activity", developer: bool = False):
        self.enc = Encoder()
        self.enc.on_mesg(
            N["FILE_ID"],
            {"type": file_type, "manufacturer": "development", "product": 1, "serial_number": 1, "time_created": START},
        )
        if developer:
            app = {"developer_data_index": 0, "application_id": list(range(16)), "application_version": 7}
            text = {
                "developer_data_index": 0,
                "field_definition_number": 0,
                "fit_base_type_id": 7,  # string
                "field_name": "note",
                "units": "",
            }
            number = {
                "developer_data_index": 0,
                "field_definition_number": 1,
                "fit_base_type_id": 132,  # uint16
                "field_name": "made_up_power",
                "units": "watts",
                "native_mesg_num": N["RECORD"],
                "native_field_num": 7,  # record.power
            }
            self.enc.on_mesg(N["DEVELOPER_DATA_ID"], app)
            self.enc.on_mesg(N["FIELD_DESCRIPTION"], text)
            self.enc.on_mesg(N["FIELD_DESCRIPTION"], number)
            self.enc.add_developer_field(0, app, text)
            self.enc.add_developer_field(1, app, number)

    def add(self, message: str, /, **values) -> "_File":
        self.enc.on_mesg(N[message.upper()], values)
        return self

    def bytes(self) -> bytes:
        return self.enc.close()


def _timer(f: _File, at: float, kind: str) -> None:
    f.add("event", timestamp=_at(at), event="timer", event_type=kind)
