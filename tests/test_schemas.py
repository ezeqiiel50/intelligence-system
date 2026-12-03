import pytest
from pydantic import ValidationError

from intelligence.schemas import (
    CalculateInput,
    ChatRequest,
    RAGSearchInput,
    SupervisorDecision,
)


def test_chat_request_genera_thread_id():
    req = ChatRequest(message="  hola  ")
    assert req.message == "hola"
    assert req.thread_id


def test_chat_request_rechaza_mensaje_vacio():
    with pytest.raises(ValidationError):
        ChatRequest(message="   ")


def test_chat_request_rechaza_thread_id_invalido():
    with pytest.raises(ValidationError):
        ChatRequest(message="hola", thread_id="../etc/passwd")


def test_rag_input_limita_top_k():
    with pytest.raises(ValidationError):
        RAGSearchInput(query="algo", top_k=50)


def test_calculate_rechaza_codigo():
    with pytest.raises(ValidationError):
        CalculateInput(expression="__import__('os').system('ls')")
    assert CalculateInput(expression="(2 + 3) * 4").expression == "(2 + 3) * 4"


def test_supervisor_solo_acepta_workers_validos():
    d = SupervisorDecision(next="FINISH", instruction="n/a", reason="listo")
    assert d.next == "FINISH"
    with pytest.raises(ValidationError):
        SupervisorDecision(next="hacker", instruction="x", reason="x")
