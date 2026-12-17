import argparse
import glob
import json
import os
import string
from pathlib import Path


class _SafeFormatter(string.Formatter):
    def get_value(self, key, args, kwargs):
        if isinstance(key, str):
            return kwargs.get(key, f"{{{key}}}")
        return super().get_value(key, args, kwargs)


_formatter = _SafeFormatter()


def _resolve_entity_names(kb_dir: str) -> dict[int, str]:
    names = {}
    for path in sorted(glob.glob(os.path.join(kb_dir, "*.json"))):
        with open(path) as f:
            chunk = json.load(f)
        for user in chunk.get("users", []):
            names[user["id"]] = user["name"]
        subnet = chunk.get("subnet", {})
        for device in subnet.get("devices", []):
            for service in device.get("services", []):
                names[service["id"]] = service["name"]
    return names


def _format_request(text: str, message_blocks: dict, style: str) -> str:
    match style:
        case "concise":
            return text
        case "long":
            return f"{message_blocks['opening']}\n{text}\n{message_blocks['closing']}"
        case "cluttered":
            return f"{message_blocks['opening']}\n{message_blocks['distraction']} {text}\n{message_blocks['closing']}"


def _render(text: str, fmt_kwargs: dict) -> str:
    return _formatter.format(text, **fmt_kwargs)


def main():
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--knowledge-base", default=str(script_dir / "knowledge_base"))
    parser.add_argument("--input", default=str(script_dir / "policy_change_requests_input.json"))
    parser.add_argument("--output", default=str(script_dir / "policy_change_requests.jsonl"))
    parser.add_argument("--difficulties", nargs="+", default=None)
    parser.add_argument("--styles", nargs="+", default=None)
    args = parser.parse_args()

    entity_names = _resolve_entity_names(args.knowledge_base)

    all_styles = ["concise", "long", "cluttered"]
    styles = args.styles if args.styles is not None else all_styles

    with open(args.input) as f:
        requests = json.load(f)

    with open(args.output, "w") as out:
        for case_id, entry in enumerate(requests):
            ei = entry["expected_intent"]
            requesting_user_id = entry["requesting_user_id"]

            fmt_kwargs = {
                "requesting_user": entity_names[requesting_user_id],
                "source_id": ei["source_id"],
                "source_name": entity_names[ei["source_id"]],
                "destination_id": ei["destination_id"],
                "source_device_ids": ei["source_device_ids"] or [],
                "expiry_date": ei["expiry_date"],
                "time_of_day": ei["time_of_day"],
                "action": ei["action"],
            }

            src_chunk = ei["source_id"] // 1000
            dest_chunk = ei["destination_id"] // 1000

            for difficulty, text_in_diff in entry["requests"].items():
                if args.difficulties is not None and difficulty not in args.difficulties:
                    continue
                if text_in_diff is None:
                    continue

                for style in styles:
                    raw_text = _format_request(text_in_diff, entry["message_blocks"], style)
                    rendered_text = _render(raw_text, fmt_kwargs)
                    rendered_explanations = [
                        _render(ex, fmt_kwargs) for ex in entry["explanations"][difficulty]
                    ]
                    row = {
                        "case_id": case_id,
                        "requesting_user_id": requesting_user_id,
                        "relevant_src_chunk": src_chunk,
                        "relevant_dest_chunk": dest_chunk,
                        "difficulty": difficulty,
                        "style": style,
                        "text": rendered_text,
                        "explanations": rendered_explanations,
                        "expected_intent": ei,
                    }
                    out.write(json.dumps(row) + "\n")


main()
