
# tests/test_events_and_eventgroups.py
# """Tests for Events and Eventgroups (adapted to the new unique-check and Event API)."""

# import pytest
# from pydantic import ValidationError
# from flync.model.flync_4_someip import (
#     events_unique_id,
#     events_unique_e2e_data_id,
#     Event,
#     Parameters,  # concrete parameter element type used by Event.parameters
#     E2EConfig,        # public constructor for E2EConfig (as shown in your usage example)
#     # Eventgroup,  # enable if/when needed
# )


# ---------- Tests for unique checks (id / e2e.data_id) ----------

# def test_events_unique_id_raises_on_duplicate_ids():
#     """Duplicates by id must raise ValueError."""
#     e1 = Event(
#         name="t",
#         id=0x0001,
#         #e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345678),
#         parameters=[Parameters(name="p1", type="uint8")],
#     )
#     e2 = Event(
#         name="t",
#         id=0x0001,
#         #e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345679),
#         parameters=[Parameters(name="p2", type="uint8")],
#     )

#     # The error message should include the formatted id and both names.
#     with pytest.raises(ValueError, match=r"id=0x0001 appears 2 times: t, t"):
#         events_unique_id([e1, e2])


# def test_events_unique_id_ok_for_unique_ids():
#     """For unique IDs, no error should occur and the list should remain unchanged."""
#     e1 = Event(
#         name="a",
#         id=0x0001,
#         #e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345678),
#         parameters=[Parameters(name="pa", type="uint8")],
#     )
#     e2 = Event(
#         name="b",
#         id=0x0002,
#         #e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345679),
#         parameters=[Parameters(name="pb", type="uint8")],
#     )

#     out = events_unique_id([e1, e2])
#     assert out == [e1, e2]


# # def test_events_unique_e2e_data_id_raises_on_duplicate_data_id():
# #     """Duplicates in e2e.data_id must raise ValueError."""
# #     e1 = Event(
# #         name="t1",
# #         id=0x0001,
# #         #e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345678),
# #         parameters=[Parameters(name="p1", type="uint8")],
# #     )
# #     e2 = Event(
# #         name="t2",
# #         id=0x0002,
# #         #e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345678),
# #         parameters=[Parameters(name="p2", type="uint8")],
# #     )

# #     with pytest.raises(ValueError, match=r"e2e\.data_id=0x12345678 appears 2 times: t1, t2"):
# #         events_unique_e2e_data_id([e1, e2])


# def test_event_e2e_is_optional():
#     """Creating an Event without e2e should raise a ValidationError when the model requires e2e."""
#     Event(
#             name="t1",
#             id=0x0001,
#             #e2e=None, 
#             parameters=[Parameters(name="p1", type="uint8")],
#         )

# def test_event_parameter_is_not_optional():
#     """Creating an Event without parameters should raise a ValidationError when the model requires parameters."""
#     with pytest.raises(ValidationError):
#         Event(
#                 name="t1",
#                 id=0x0001,
#                 #e2e=E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345678),
#                 parameters=None,  # not allowed by the current model
#             )

# def test_e2e_profile_accepts_enum_values():
#     e1 = E2EConfig(profile="AUTOSAR-Profile-4", data_id=0x12345678)
#     assert e1.profile.value == "AUTOSAR-Profile-4"

# def test_e2e_profile_not_accept_case_insensitive_enum():
#     with pytest.raises(ValidationError):
#         E2EConfig(profile="autosar-profile-4", data_id=0x12345678)

# def test_e2e_profile_rejects_values_not_in_enum():
#     """Unknown profiles should be rejected with a clear message."""
#     with pytest.raises((ValidationError, ValueError)):
#         E2EConfig(profile="Profile-X", data_id=0x12345678)


