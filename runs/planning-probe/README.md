# Four new Bedrock requests

These are fresh, unscored responses to the scout 2 prompts in the first pair. The earlier Qwen study retained only the visible final replies. Neither a later replay nor a provider explanation establishes the internal cause of an original decision.

[See the comparison](https://ptsteadman.github.io/shared-daughter/#replays). The provider_text field contains only [reasoningText.text](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_ReasoningContentBlock.html) explicitly returned by the Bedrock Converse API. No signatures or encrypted payloads are saved. Qwen returned ordinary text only. Kimi K3 returned separate reasoning and text blocks on both calls. The models had different output budgets. No inference is required to check the archived prompts with `python3 -m design.trace_probe`.
