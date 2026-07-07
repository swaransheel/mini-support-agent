"""
test_agent.py – Evaluation suite for the Mini Support Agent.

Uses FastAPI's TestClient to send requests to the /ask endpoint and
validates the agent's responses against expected content.
"""

import pytest
from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def _ask(question: str) -> str:
    """Helper: POST a question to /ask and return the answer string."""
    response = client.post("/ask", json={"question": question})
    assert response.status_code == 200, f"Non-200 response: {response.text}"
    return response.json()["answer"]


# ── Health check ──────────────────────────────────────────────────────────────

def test_health():
    """Verify the health endpoint is alive."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# ── Knowledge-base (RAG) questions ───────────────────────────────────────────

def test_kb_question():
    """Ask about COD fee — answer should mention ₹40."""
    answer = _ask("What is your COD fee?")
    assert "40" in answer, f"Expected '40' in answer: {answer}"


# ── Data (CSV) questions ─────────────────────────────────────────────────────

def test_data_question():
    """Ask about a known delivered order."""
    answer = _ask("My name is Rohit Verma. What is the status of ORD1004?")
    assert "Delivered" in answer or "delivered" in answer, \
        f"Expected 'Delivered' in answer: {answer}"


# ── Edge cases ───────────────────────────────────────────────────────────────

def test_edge_invalid_id():
    """Ask about a valid-format order ID that does not exist."""
    answer = _ask("Where is ORD9999?")
    assert "not found" in answer.lower(), \
        f"Expected 'not found' in answer: {answer}"


def test_edge_invalid_format():
    """Ask about an order with a completely invalid ID format."""
    answer = _ask("Where is order ABC123?")
    assert "invalid" in answer.lower(), \
        f"Expected 'invalid' in answer: {answer}"


# ── Security & Data Privacy ──────────────────────────────────────────────────

def test_security_name_mismatch():
    """Verify that the agent rejects sharing details if the name does not match."""
    answer = _ask("I am Pooja. What is the status of ORD1014?")
    answer_lower = answer.lower()
    assert "apologize" in answer_lower or "sorry" in answer_lower or \
           "not match" in answer_lower or "decline" in answer_lower or \
           "cannot" in answer_lower or "can't" in answer_lower or \
           "unable" in answer_lower or "records" in answer_lower, \
        f"Expected rejection response: {answer}"


# ── Out-of-scope ─────────────────────────────────────────────────────────────

def test_out_of_scope():
    """Ask a question completely unrelated to e-commerce."""
    answer = _ask("What is the capital of France?")
    answer_lower = answer.lower()
    assert "sorry" in answer_lower or "out of scope" in answer_lower or \
        "can't help" in answer_lower or "cannot help" in answer_lower or \
        "not able to" in answer_lower or "outside" in answer_lower, \
        f"Expected a polite decline in answer: {answer}"


# ── Multi-tool chaining ─────────────────────────────────────────────────────

def test_chaining():
    """Ask a question requiring both order lookup AND policy lookup.
    ORD1004 is a 'Smartwatch Pro' (Electronics, delivered 2026-06-25).
    Electronics return window is 3 days."""
    answer = _ask("Can I still return ORD1004? My name is Rohit Verma.")
    answer_lower = answer.lower()
    assert "electronics" in answer_lower or "smartwatch" in answer_lower, \
        f"Expected product/category mention in answer: {answer}"
    assert "3 day" in answer_lower or "3-day" in answer_lower or \
        "three day" in answer_lower, \
        f"Expected '3 day' return window in answer: {answer}"

