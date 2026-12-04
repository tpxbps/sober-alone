"""Single source of truth for selectable chat models."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal

from app.core.config import LOCAL_DATA_DIR


@dataclass(frozen=True, slots=True)
class ModelSpec:
    id: str
    name: str
    provider: str
    provider_name: str
    disable_thinking_extra: str = ""
    reaction_output_method: Literal["json_schema", "json_mode", "function_calling"] = "json_schema"
    tier: Literal["standard", "frontier"] = "standard"
    backends: tuple[str, ...] = ("direct", "tokendance")
    reasoning_effort: str = ""


MODEL_SPECS = (
    ModelSpec(
        "minimax-m4",
        "minimax-m4",
        "minimax",
        "MiniMax",
        tier="frontier",
        backends=("tokendance",),
        reasoning_effort="low",
        reaction_output_method="function_calling",
    ),
    ModelSpec(
        "glm-5.4",
        "glm-5.4",
        "zhipuai",
        "Zhipu GLM",
        tier="frontier",
        backends=("tokendance",),
        reaction_output_method="function_calling",
    ),
    ModelSpec(
        "kimi-k3.1-pro",
        "kimi-k3.1-pro",
        "moonshot",
        "Kimi",
        tier="frontier",
        backends=("tokendance",),
        reasoning_effort="low",
    ),
    ModelSpec(
        "qwen4-max",
        "qwen4-max",
        "alibaba",
        "Qwen",
        tier="frontier",
        backends=("tokendance",),
        disable_thinking_extra="qwen",
        reaction_output_method="function_calling",
    ),
    ModelSpec(
        "hy4",
        "hy4",
        "hunyuan",
        "Tencent Hunyuan",
        tier="frontier",
        backends=("tokendance",),
        disable_thinking_extra="hunyuan",
        reaction_output_method="function_calling",
    ),
    ModelSpec(
        "qwen3.8-max-0902",
        "qwen3.8-max-0902",
        "alibaba",
        "Qwen",
        tier="frontier",
        backends=(),
    ),
    ModelSpec(
        "glm-5.3",
        "glm-5.3",
        "zhipuai",
        "Zhipu GLM",
        tier="frontier",
        backends=(),
    ),
    ModelSpec(
        "deepseek-v4-pro-0813",
        "deepseek-v4-pro-0813",
        "deepseek",
        "DeepSeek",
        tier="frontier",
        backends=(),
    ),
    ModelSpec("deepseek-flash", "deepseek-v4.1-flash", "deepseek", "DeepSeek"),
    ModelSpec(
        "minimax-m3.1-flash",
        "minimax-m3.1-flash",
        "minimax",
        "MiniMax",
        backends=("tokendance",),
        reasoning_effort="low",
        reaction_output_method="function_calling",
    ),
    ModelSpec("step-3.5-flash", "step-3.5-flash", "stepfun", "StepFun", backends=("direct",)),
    ModelSpec(
        "ling-3.0-flash",
        "ling-3.0-flash",
        "inclusionai",
        "Ling",
        backends=(),
        disable_thinking_extra="ling",
    ),
    ModelSpec(
        "qwen3.8-flash",
        "qwen3.8-flash",
        "alibaba",
        "Qwen",
        disable_thinking_extra="qwen",
    ),
    ModelSpec(
        "seed-2.0-lite",
        "seed-2.1-lite",
        "bytedance",
        "Doubao",
        disable_thinking_extra="doubao",
    ),
    ModelSpec("mimo-v2.5", "mimo-v2.5", "mimo", "Xiaomi MiMo", backends=()),
    ModelSpec("hy3", "hy3", "hunyuan", "Tencent Hunyuan"),
    ModelSpec(
        "hy4-flash",
        "hy4-flash",
        "hunyuan",
        "Tencent Hunyuan",
        backends=("tokendance",),
        disable_thinking_extra="hunyuan",
        reaction_output_method="function_calling",
    ),
    ModelSpec(
        "glm-5.3-flash",
        "glm-5.3-flash",
        "zhipuai",
        "Zhipu GLM",
        disable_thinking_extra="glm_low",
        reaction_output_method="json_mode",
    ),
)
MODEL_BY_ID = {spec.id: spec for spec in MODEL_SPECS}
DEFAULT_MODELS = {
    "deepseek": "deepseek-flash",
    "stepfun": "step-3.5-flash",
    "alibaba": "qwen3.8-flash",
    "bytedance": "seed-2.0-lite",
    "mimo": "mimo-v2.5",
    "hunyuan": "hy3",
    "zhipuai": "glm-5.3-flash",
}
PROBE_FILE = LOCAL_DATA_DIR / "model-probes.json"


MODEL_ALIASES = {
    "doubao-seed-2-0-lite-260215": "seed-2.0-lite",
    "kimi-k3": "kimi-k3.1-pro",
    "deepseek-v4.1-flash-1017": "deepseek-flash",
    "deepseek-v4.1-flash": "deepseek-flash",
    "deepseek-v4-flash": "deepseek-flash",
    "deepseek-v4-flash-vision-exp": "deepseek-flash",
    "doubao-seed-2-0-mini-260215": "seed-2.0-lite",
}

RETIRED_GAME_MODELS = {
    "qwen3.8-max-0902": "qwen3.8-flash",
    "glm-5.3": "glm-5.3-flash",
    "deepseek-v4-pro-0813": "deepseek-flash",
    "ling-3.0-flash": "deepseek-flash",
    "mimo-v2.5": "deepseek-flash",
}


def get_model_spec(model_id: str) -> ModelSpec:
    canonical_id = MODEL_ALIASES.get(model_id.lower(), model_id.lower())
    try:
        return MODEL_BY_ID[canonical_id]
    except KeyError as exc:
        raise ValueError(
            f"不支持的模型: {model_id}。支持的模型: {', '.join(sorted(MODEL_BY_ID))}"
        ) from exc


def public_model_spec(spec: ModelSpec) -> dict:
    return asdict(spec)


def resolve_game_model(model_id: str, backend: str) -> ModelSpec:
    """Resume saved games with a supported model and its matching provider.

    Keep retired specs available for historical metadata, but never dispatch to
    them. Cross-provider replacements belong here, not in credential aliases.
    """
    spec = get_model_spec(model_id)
    if spec.id == "step-3.5-flash" and backend == "tokendance":
        return get_model_spec("deepseek-flash")
    return MODEL_BY_ID[RETIRED_GAME_MODELS.get(spec.id, spec.id)]


def load_probe_results() -> dict[str, dict]:
    try:
        data = json.loads(PROBE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_probe_result(model_id: str, *, ok: bool, error: str = "") -> None:
    PROBE_FILE.parent.mkdir(parents=True, exist_ok=True)
    results = load_probe_results()
    results[model_id] = {
        "ok": ok,
        "error": error[:500],
        "checked_at": datetime.now().isoformat(),
    }
    temporary = PROBE_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(PROBE_FILE)
