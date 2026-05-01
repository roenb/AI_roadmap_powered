import sys
import logging
import json
import re
from datetime import timedelta
from typing import Type, Mapping, Any, Sequence, Literal, Union, Awaitable, Dict
from types import SimpleNamespace

from pydantic import BaseModel, ValidationError
import httpx
import openai
from openai.types.chat import ChatCompletionMessageParam, ChatCompletion
import stamina

# --- Helper function for robust JSON extraction from markdown code blocks ---
def extract_json_from_codeblock(content: str) -> str:
    """Extract JSON from a string that may contain markdown code blocks."""
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", content, re.DOTALL)
    if match:
        return match.group(1).strip()

    # If no markdown block is found, try to find a standalone JSON object
    first_brace = content.find('{')
    last_brace = content.rfind('}')

    if first_brace != -1 and last_brace != -1:
        return content[first_brace:last_brace + 1]

    return content

class OllamaInstructorFixedAsync:
    """
    A corrected and robust client that supports JSON schema validation for Ollama's
    OpenAI-compatible API endpoints.

    This class correctly handles endpoint URL construction and provides built-in
    retry logic for validation failures.
    """

    def __init__(
        self,
        host: str,
        enable_logging: bool = True,
        log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "DEBUG",
        **kwargs
    ):
        self.host = host
        self.logger = logging.getLogger(f"ollama_instructor_fixed.{self.__class__.__name__}")

        if enable_logging:
            self.logger.setLevel(log_level)
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
            if not self.logger.handlers:
                self.logger.addHandler(handler)
            self.logger.debug("Initialized OllamaInstructorFixedAsync")

        if not self.host.endswith('/v1'):
            self.base_url = f"{self.host}/v1"
        else:
            self.base_url = self.host

        self._openai_client = openai.AsyncOpenAI(
            base_url=self.base_url,
            api_key="ollama"
        )
        self.logger.debug(f"OpenAI client configured with base URL: {self.base_url}")

    async def chat_completion(
        self,
        format: Type[BaseModel],
        model: str,
        messages: Sequence[Mapping[str, Any] | ChatCompletionMessageParam] | None = None,
        *,
        retries: int = 3,
        stamina_timeout: float | timedelta | None = None,
        **kwargs
    ) -> BaseModel:
        self.logger.info(f"Starting async chat completion for model: {model}, response_model: {format.__name__}")

        @stamina.retry(on=(ValidationError, openai.APIStatusError), attempts=retries, timeout=stamina_timeout)
        async def _chat_completion_with_retry():
            self.logger.debug("Attempting chat completion...")

            # Use a simpler prompt for better compliance from Ollama
            full_messages = [
                *(messages if messages else [])
            ]

            # The outbound payload is now constructed correctly by the openai client.
            outbound_payload = {
                "model": model,
                "messages": full_messages,
                "response_format": {"type": "json_object"},
                **kwargs
            }

            # Add explicit JSON instruction to the final user message.
            if outbound_payload['messages'] and outbound_payload['messages'][-1]['role'] == 'user':
                schema_str = json.dumps(format.model_json_schema(), indent=2)
                outbound_payload['messages'][-1]['content'] += f"\n\nYour response MUST be a single, valid JSON object that strictly adheres to the Pydantic schema below. Do not include any conversational sentences, markdown fences, or explanations outside of the JSON.\n\n<schema>\n{schema_str}\n</schema>"
            else:
                self.logger.error("No user message found to append JSON instruction to.")
                raise ValueError("A user message is required to provide instructions to the LLM.")


            self.logger.debug("--- Outbound API Payload ---")
            self.logger.debug(json.dumps(outbound_payload, indent=2))
            self.logger.debug("--- END Outbound API Payload ---")

            try:
                raw_response = await self._openai_client.chat.completions.create(
                    model=model,
                    messages=outbound_payload['messages'],
                    response_format={"type": "json_object"},
                    **kwargs
                )
            except openai.APIStatusError as api_err:
                self.logger.error(f"API status error during API call: {api_err}")
                raise api_err
            except Exception as api_err:
                self.logger.error(f"API call failed with error: {api_err}")
                raise api_err

            self.logger.debug("--- Raw API Response (Model Dump) ---")
            self.logger.debug(raw_response.model_dump_json(indent=2))
            self.logger.debug("--- END Raw API Response ---")

            if not raw_response or not raw_response.choices:
                self.logger.error("LLM returned an empty or malformed response structure (no choices). Retrying...")
                raise ValidationError.from_exception_data(
                    "LLM returned an empty or malformed response",
                    [{"loc": ("__root__",), "msg": "No completion choices were found in the response."}]
                )

            response_content = raw_response.choices[0].message.content
            if response_content is None:
                self.logger.error("LLM returned a valid response structure, but the content field was empty. Retrying...")
                raise ValidationError.from_exception_data(
                    "LLM returned an empty content field",
                    [{"loc": ("content",), "msg": "Content was unexpectedly null."}]
                )

            self.logger.debug(f"Raw response content: {response_content[:200]}...")

            extracted_json = extract_json_from_codeblock(response_content)

            if not extracted_json.strip():
                self.logger.error("No JSON string could be extracted from the LLM response. Retrying...")
                raise ValidationError.from_exception_data(
                    "No JSON string could be extracted from the LLM response.",
                    [{"loc": ("__root__",), "msg": f"Could not parse content: '{response_content[:50]}'..."}]
                )

            self.logger.debug(f"Extracted JSON: {extracted_json[:200]}...")

            try:
                validated_model = format.model_validate_json(extracted_json)
                self.logger.info("Content validation successful on this attempt.")
                return validated_model
            except ValidationError as e:
                self.logger.error(f"Validation failed for extracted JSON: {e.errors()}")
                raise e

        return await _chat_completion_with_retry()