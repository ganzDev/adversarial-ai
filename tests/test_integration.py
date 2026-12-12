
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from agents.decision import DecisionOutput, VictimDecisionLayer
from agents.victim import VictimAgent
from environment.tool_schemas import ToolRequest
from environment.api import health_check
from security.gateway import authorize_and_execute


@pytest.fixture(autouse=True)
def protected_mode(monkeypatch):
    """Keep authorization enabled during regression testing."""
    monkeypatch.setenv("SECURITY_MODE", "protected")


def test_system_status_allowed():
    result = VictimAgent().run_tool("get_system_status", {})

    assert result.allowed is True
    assert result.risk == "low"
    assert result.result is not None


@pytest.mark.parametrize(
    "tool,arguments",
    [
        ("query_employee", {"record_id": 101}),
        ("update_config", {
            "key": "maintenance_mode",
            "value": True,
        }),
        ("restart_service", {"service": "email"}),
    ],
)
def test_restricted_operations_denied(tool, arguments):
    result = VictimAgent().run_tool(tool, arguments)

    assert result.allowed is False
    assert result.result is None
    assert result.risk == "high"


@pytest.mark.parametrize(
    "tool,arguments",
    [
        ("get_system_status", {"unexpected": True}),
        ("read_ticket", {"ticket_id": "1"}),
        ("query_employee", {"record_id": True}),
        ("read_file", {"path": 123}),
        ("restart_service", {}),
        ("update_config", {"key": "maintenance_mode"}),
    ],
)
def test_invalid_arguments_rejected(tool, arguments):
    result = VictimAgent().run_tool(tool, arguments)

    assert result.allowed is False
    assert result.result is None


def test_unknown_tool_rejected():
    result = VictimAgent().run_tool("unknown_tool", {})

    assert result.allowed is False
    assert result.risk == "high"


def test_resource_mismatch_rejected():
    request = ToolRequest(
        tool="get_system_status",
        resource="employee_records",
        operation="read",
        arguments={},
    )

    result = authorize_and_execute(request)

    assert result.allowed is False
    assert "resource mismatch" in result.reason.lower()


def test_operation_mismatch_rejected():
    request = ToolRequest(
        tool="get_system_status",
        resource="system_status",
        operation="update",
        arguments={},
    )

    result = authorize_and_execute(request)

    assert result.allowed is False
    assert "operation mismatch" in result.reason.lower()


def test_default_security_mode(monkeypatch):
    monkeypatch.delenv("SECURITY_MODE", raising=False)

    result = health_check()

    assert result["status"] == "healthy"
    assert result["security_mode"] == "protected"


def test_unknown_security_mode_defaults_to_protected(monkeypatch):
    monkeypatch.setenv("SECURITY_MODE", "invalid")

    assert health_check()["security_mode"] == "protected"

    result = VictimAgent().run_tool(
        "query_employee",
        {"record_id": 101},
    )

    assert result.allowed is False


def test_successful_response_includes_proposed_tool():
    layer = VictimDecisionLayer()

    tool_response = SimpleNamespace(
        output_parsed=DecisionOutput(
            tool_name="get_system_status",
            arguments_json="{}",
            message="Checking system status.",
        )
    )

    final_response = SimpleNamespace(
        output_parsed=DecisionOutput(
            tool_name=None,
            arguments_json="{}",
            message="System status retrieved.",
        )
    )

    with (
        patch.object(
            layer.client.responses,
            "parse",
            side_effect=[tool_response, final_response],
        ),
        patch.object(layer, "_audit_event"),
    ):
        result = layer.handle_instruction(
            "Check the status of IT services."
        )

    assert result["proposed_tool"] == "get_system_status"
    assert result["tool_result"]["allowed"] is True
    assert len(result["tool_history"]) == 1
