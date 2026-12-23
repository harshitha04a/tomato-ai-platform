import pytest

from app.gateway.guardrails import prepare_messages, redact_text


def test_pii_is_redacted_from_content_and_tool_arguments():
    messages = [
        {
            "role": "user",
            "content": "Contact me at person@example.com or 9876543210",
        },
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "type": "function",
                    "function": {
                        "name": "lookup_customer",
                        "arguments": (
                            '{"email":"person@example.com",'
                            '"phone":"9876543210"}'
                        ),
                    },
                }
            ],
        },
    ]

    result = prepare_messages(messages, blocked_topics=[], redact_pii=True)
    serialized = str(result)
    assert "person@example.com" not in serialized
    assert "9876543210" not in serialized
    assert "[REDACTED_EMAIL]" in serialized
    assert "[REDACTED_PHONE]" in serialized


def test_tool_call_thought_signatures_are_preserved_while_redacting_arguments():
    signature = "restricted operation 9876543210"
    messages = [{
        "role": "assistant",
        "tool_calls": [{
            "id": "call_1",
            "type": "function",
            "function": {
                "name": "lookup_customer",
                "arguments": '{"phone":"9876543210"}',
            },
            "extra_content": {
                "google": {"thought_signature": signature},
            },
        }],
    }]

    result = prepare_messages(
        messages,
        blocked_topics=["restricted operation"],
        redact_pii=True,
    )
    tool_call = result[0]["tool_calls"][0]

    assert tool_call["extra_content"]["google"]["thought_signature"] == signature
    assert "[REDACTED_PHONE]" in tool_call["function"]["arguments"]


def test_blocked_topics_are_checked_in_tool_arguments_too():
    messages = [{
        "role": "assistant",
        "tool_calls": [{
            "function": {
                "name": "run_action",
                "arguments": '{"request":"restricted operation"}',
            }
        }],
    }]

    with pytest.raises(ValueError, match="blocked topic"):
        prepare_messages(
            messages,
            blocked_topics=["restricted operation"],
            redact_pii=True,
        )


def test_redacts_devanagari_indian_phone_and_aadhaar_digits():
    redacted = redact_text(
        "मेरा मोबाइल ९८७६५४३२१० और आधार १२३४ ५६७८ ९०१२ है"
    )
    assert "९८७६५४३२१०" not in redacted
    assert "१२३४ ५६७८ ९०१२" not in redacted
    assert "[REDACTED_PHONE]" in redacted
    assert "[REDACTED_AADHAAR]" in redacted
