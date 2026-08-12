from src.services.ports.llm import LLMGateway, LLMResponse


class FakeLLMGateway:
    async def complete(
        self,
        *,
        model_alias: str,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        return LLMResponse(
            content=f"response for: {prompt}",
            model=model_alias,
            input_tokens=10,
            output_tokens=5,
        )


def test_fake_llm_gateway_satisfies_protocol() -> None:
    gateway = FakeLLMGateway()

    assert isinstance(gateway, LLMGateway)


def test_object_missing_complete_does_not_satisfy_protocol() -> None:
    class InvalidLLMGateway:
        pass

    gateway = InvalidLLMGateway()

    assert not isinstance(gateway, LLMGateway)


def test_llm_response_stores_usage_metadata() -> None:
    response = LLMResponse(
        content="FastAPI supports dependency injection.",
        model="docpilot-chat-fast",
        input_tokens=100,
        output_tokens=20,
    )

    assert response.model == "docpilot-chat-fast"
    assert response.input_tokens == 100
    assert response.output_tokens == 20