# TIA Provider-Neutral Model Runtime — Implementation Notes

**Status:** Model adapter contract, seven versioned role prompts and deterministic fake-adapter tests; no provider is configured.

## Implemented

- ModelAdapter defines one provider-neutral async structured-generation interface; no vendor SDK is imported into the TIA domain package.
- ModelRequest carries task/role/correlation IDs, versioned role instruction, input/output contract names, structured input payload, constraints, bounded output-token limit and task deadline. It contains no API key or unrestricted tool handles.
- ModelResponse normalizes provider/model identifiers, finish reason, structured payload, token usage, latency and provider usage metadata.
- PromptRegistry holds one active versioned prompt per logical role; the default registry includes all seven TIA roles.
- LLMRoleExecutor implements the existing AgentExecutor interface, checks prompt/contract compatibility, rejects incomplete model responses, invokes a scope-aware structured-output validator and returns a validated AgentTaskResult with usage metadata.
- No model-generated tool calls are accepted through this interface. Tool execution remains a separate ToolBroker operation after Foundation authorization.
- Unit tests use a deterministic fake model adapter and validator; they verify all role prompts, contract checks, incomplete-output rejection, evidence handoff and usage metadata.

## Deliberate non-goals

- No OpenAI, Gemini or other provider adapter is selected or connected.
- No provider credentials, billing account, model routing, fallback provider, embeddings or vector database is configured.
- No automatic paid fallback or spending authority is introduced.
- StructuredOutputValidator is an interface only; production schemas and evidence-service-backed validation still need to be implemented for every output contract.
- Usage metadata is preserved on the task result but is not yet settled against the Foundation quota/cost ledger by a production adapter.

**Acceptance boundary:** This increment verifies the model execution interface with fake adapters only. It does not demonstrate live model quality, real token costs, connected tools or operational agents.