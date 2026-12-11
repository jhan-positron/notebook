"""Read the Codex 0.174.0 JSONL format without exporting model instructions."""

from dataclasses import dataclass, field


class Unsupported(ValueError):
    pass


class ChildSession(ValueError):
    pass


@dataclass
class Conversation:
    metadata: dict
    messages: list[dict] = field(default_factory=list)


def is_child(meta):
    source = meta.get("source")
    return bool(meta.get("parent_thread_id") or meta.get("agent_path") or
                source == "subagent" or isinstance(source, dict) and "subagent" in source)


def content(blocks, user=False):
    if not isinstance(blocks, list):
        raise Unsupported("content_not_list")
    text, attachments = [], []
    for block in blocks:
        kind = block.get("type")
        if kind in ({"text"} if user else {"output_text", "text"}):
            if not isinstance(block.get("text"), str):
                raise Unsupported("text_not_string")
            text.append(block["text"])
        elif user and kind in {"skill", "mention", "image", "localImage", "local_image"}:
            # Preserve references, never copy inline image bytes or expanded skills.
            ref = {k: block[k] for k in ("name", "path", "url") if k in block}
            if isinstance(ref.get("url"), str) and ref["url"].startswith("data:"):
                ref["url"] = "inline image (bytes not archived)"
            attachments.append({"type": kind, **ref})
        else:
            raise Unsupported("unknown_visible_content_type")
    return "".join(text), attachments


def read(records, session_id):
    if not records or records[0][1].get("type") != "session_meta":
        raise Unsupported("missing_session_metadata")
    meta = records[0][1]["payload"]
    if is_child(meta):
        raise ChildSession("child_session")
    if meta.get("id") != session_id:
        raise Unsupported("session_id_mismatch")
    if meta.get("cli_version") != "0.174.0":
        raise Unsupported("unsupported_client_version")
    result = Conversation(meta)
    current_turn = None
    seen = {}
    agent_events = {}
    response_ids = set()
    for position, record in records:
        category, payload = record.get("type"), record.get("payload")
        if not isinstance(payload, dict):
            raise Unsupported("invalid_record_payload")
        kind = payload.get("type")
        if category == "event_msg" and kind == "task_started":
            current_turn = payload.get("turn_id")
        if category == "event_msg" and kind == "item_completed":
            item = payload.get("item", {})
            if item.get("type") == "AgentMessage":
                agent_events[item.get("id")] = payload.get("turn_id")
            if item.get("type") == "UserMessage":
                text, attachments = content(item.get("content"), user=True)
                message = dict(identity=item.get("id"), speaker="user", kind="prompt",
                               text=text, attachments=attachments,
                               turn_id=payload.get("turn_id"))
            else:
                if item.get("type") not in {"AgentMessage", "CommandExecution", "Reasoning",
                                           "Extension", "FileChange", "ContextCompaction",
                                           "McpToolCall", "SubAgentActivity", "CollabAgentToolCall",
                                           "ImageView", "WebSearch", "Plan", "ImageGeneration",
                                           "Hook", "HookRun", "DynamicToolCall"}:
                    raise Unsupported("unknown_completed_item")
                continue
        elif category == "response_item" and kind == "message":
            if payload.get("role") != "assistant":
                continue
            text, attachments = content(payload.get("content"))
            phase = payload.get("phase")
            label = {"commentary": "progress", "final_answer": "final answer"}.get(phase)
            if label is None:
                raise Unsupported("unknown_assistant_phase")
            message = dict(identity=payload.get("id"), speaker="assistant", kind=label,
                           text=text, attachments=attachments, turn_id=current_turn)
            response_ids.add(payload.get("id"))
        elif category == "event_msg" and kind == "turn_aborted":
            message = dict(identity=f"interrupt:{position}", speaker="event",
                           kind="interruption", text="Turn interrupted.", attachments=[],
                           turn_id=payload.get("turn_id", current_turn))
        elif category in {"session_meta", "turn_context", "world_state", "compacted",
                          "token_usage_record", "inter_agent_communication_metadata"}:
            continue
        elif category in {"response_item", "event_msg"}:
            # Only explicitly known non-conversation records are ignored.
            ignored = {"additional_tools", "custom_tool_call", "custom_tool_call_output",
                       "function_call", "function_call_output", "reasoning",
                       "configuration_update", "agent_message", "task_started",
                       "task_complete", "token_count", "thread_settings_applied",
                       "item_started", "item_updated", "agent_reasoning", "warning",
                       "error", "context_compacted"}
            if kind not in ignored:
                raise Unsupported("unknown_record_type")
            continue
        else:
            raise Unsupported("unknown_record_category")
        identity = message["identity"]
        if not isinstance(identity, str) or not identity:
            raise Unsupported("missing_message_identity")
        if identity in seen:
            if seen[identity] != message:
                raise Unsupported("conflicting_message_identity")
            continue
        seen[identity] = message.copy()
        message.update(timestamp=record.get("timestamp"), source_position=position)
        result.messages.append(message)
    for message in result.messages:
        if message["identity"] in agent_events:
            event_turn = agent_events[message["identity"]]
            if message["turn_id"] and event_turn != message["turn_id"]:
                raise Unsupported("assistant_turn_mismatch")
            message["turn_id"] = event_turn
    # An event may arrive before its authoritative response record is flushed.
    result.metadata = {**meta, "unflushed_assistant_events":
                       len(set(agent_events) - response_ids)}
    return result
