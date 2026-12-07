"""Tiny local-JSON persistence (no database needed)."""
import json
from pathlib import Path

from sample_data import get_sample_tickets

DATA_FILE = Path(__file__).parent / "data" / "tickets.json"


def load_tickets() -> list[dict]:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    tickets = get_sample_tickets()
    save_tickets(tickets)
    return tickets


def save_tickets(tickets: list[dict]) -> None:
    try:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(tickets, indent=2), encoding="utf-8")
    except OSError:
        pass  # in-memory only is fine for a demo


def reset_tickets() -> list[dict]:
    tickets = get_sample_tickets()
    save_tickets(tickets)
    return tickets


def next_ticket_id(tickets: list[dict]) -> str:
    nums = [int(t["ticket_id"].split("-")[1]) for t in tickets if t["ticket_id"].startswith("TF-")]
    return f"TF-{(max(nums) if nums else 1000) + 1}"
