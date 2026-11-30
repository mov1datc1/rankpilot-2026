"""One structured call to a Claude model with the same prompt invoke_role sends to OpenAI.

v1.0.131: the final stage can route a section to Claude (RANKPILOT_FINALE_C2_MODEL /
RANKPILOT_FINALE_B9_MODEL = claude-...). Same role base, task, reasoning guidance,
fact-sheet rule and JSON payload; strict JSON-schema output; streaming, so a long
answer does not hit a request timeout. Needs ANTHROPIC_API_KEY.
"""
import json
import os
import time

PRICES = {'claude-opus-5-5': (4, 20), 'claude-sonnet-5-5': (2, 10)}  # USD per million tokens (input, output)


def invoke_claude(state, role, schema, instruction, payload, model):
    import anthropic
    from openai.lib._pydantic import to_strict_json_schema
    from core import fact_sheet
    from core.editorial_reasoning import reasoning_guidance, REASONING_VERSION
    from core.editorial_role_policy import role_base
    from core.review_graph import BASE, SOURCE_REFERENCE_NOTE, EditorialResponseError, role_payload
    instruction += '\n' + reasoning_guidance(role)
    sheet = fact_sheet.for_call(state, role, payload)
    if sheet:
        payload = {**payload, 'fact_sheet': sheet}
        instruction += '\n' + fact_sheet.RULE
    remaining = state.get('stage_deadline', float('inf')) - time.monotonic()
    if remaining < 20:
        raise TimeoutError('Editorial stage budget exhausted before next call')
    started = time.monotonic()
    entry = {'role': role, 'model': model, 'provider': 'anthropic', 'reasoning_version': REASONING_VERSION if reasoning_guidance(role) else None}
    try:
        client = anthropic.Anthropic(timeout=min(600.0, remaining - 5), max_retries=2)
        with client.beta.messages.stream(
                model=model, max_tokens=16000,
                system=role_base(role, BASE) + SOURCE_REFERENCE_NOTE + '\nTASK:\n' + instruction,
                messages=[{'role': 'user', 'content': json.dumps(role_payload(payload, role), ensure_ascii=False, separators=(',', ':'))}],
                output_config={'effort': os.environ.get('RANKPILOT_FINALE_CLAUDE_EFFORT', 'high'),
                               'format': {'type': 'json_schema', 'schema': to_strict_json_schema(schema)}},
                betas=['server-side-fallback-2026-07-01'], fallbacks='default') as stream:
            response = stream.get_final_message()
    except Exception as error:
        # The request may have reached the provider: never manufacture zero tokens.
        failure = EditorialResponseError('provider outcome unknown', {**entry, 'seconds': round(time.monotonic() - started, 3),
                                                                      'usage': {'unknown_calls': 1}, 'usage_status': 'unknown'})
        failure.trace_history = list(state.get('trace', [])) + [failure.trace]
        raise failure from error
    u = response.usage
    price = PRICES.get(model, (0, 0))
    entry.update({'seconds': round(time.monotonic() - started, 3), 'served_model': response.model,
                  'usage': {'input_tokens': u.input_tokens, 'output_tokens': u.output_tokens, 'total_tokens': u.input_tokens + u.output_tokens},
                  'cost_usd': round((u.input_tokens * price[0] + u.output_tokens * price[1]) / 1e6, 6),
                  'finish_reason': response.stop_reason, 'provider_request_id': response.id})
    trace = list(state.get('trace', [])) + [entry]
    text = ''.join(block.text for block in response.content if block.type == 'text')
    try:
        if response.stop_reason != 'end_turn':
            raise ValueError(f'stop_reason {response.stop_reason}')
        return schema.model_validate_json(text).model_dump(), trace
    except Exception as error:
        message = 'max_output_tokens: incomplete response' if response.stop_reason == 'max_tokens' else 'structured response unavailable'
        failure = EditorialResponseError(message, entry)
        failure.trace_history = trace
        raise failure from error
