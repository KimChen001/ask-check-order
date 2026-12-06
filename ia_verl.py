"""verl (0.9.x) agent loop for the interaction environment (design-zh.md section 5).

Registered through agent_loop_config_path (orcd/agent_loops.yaml):
    - name: ia_agent
      _target_: ia_verl.IAAgentLoop

It subclasses verl's ToolAgentLoop and changes only what the environment needs:
  - per-trajectory Episode (verl instantiates one agent loop per trajectory), built from extra_info.split /
    extra_info.scenario_id; the scenario's own tool schemas (SKU enum, costs in the descriptions) replace global tools;
  - every tool call goes to Episode.call: one call per turn (max_parallel_calls = 1), a call that cannot be parsed or
    names an unknown tool ends the episode with no order (design 3.3), not a retry message;
  - the loop stops right after place_order (or a failure); a reply without a tool call, or the response-length limit,
    ends the episode with no order;
  - reward_score = the table reward (-normalized regret - c_q * asks - c_c * checks), given at the end only.
The prompt in the dataset (ia_verl_data.py) is the same system + user text Episode renders. Environment text is
masked out of the loss by ToolAgentLoop (response_mask 0); only the agent's own tokens are trained.
"""

from __future__ import annotations

import json
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from verl.experimental.agent_loop.agent_loop import AgentLoopOutput  # noqa: E402
from verl.experimental.agent_loop.tool_agent_loop import AgentData, AgentState, ToolAgentLoop  # noqa: E402
from verl.tools.schemas import OpenAIFunctionToolSchema, ToolResponse  # noqa: E402

from ia_env import Episode  # noqa: E402

DATA_ROOT = Path(os.environ.get("IA_DATA_ROOT", str(HERE)))


@lru_cache(maxsize=8192)
def _load(split: str, sid: str, scen_dir: str = "scenarios", tab_dir: str = "tables") -> tuple[str, str]:
    s = (DATA_ROOT / scen_dir / split / f"{sid}.json").read_text(encoding="utf-8")
    t = (DATA_ROOT / tab_dir / split / f"{sid}.json").read_text(encoding="utf-8")
    return s, t


class _SchemaOnly:
    """What ToolAgentLoop needs from a tool object for parsing: a name and a schema."""

    def __init__(self, schema: dict):
        self.name = schema["function"]["name"]
        self.tool_schema = OpenAIFunctionToolSchema.model_validate(schema)


class IAAgentLoop(ToolAgentLoop):
    async def run(self, sampling_params: dict[str, Any], **kwargs) -> AgentLoopOutput:
        extra = kwargs.get("extra_info") or {}
        s, t = _load(extra["split"], extra["scenario_id"], extra.get("scen_dir") or "scenarios",
                     extra.get("tab_dir") or "tables")
        ep = Episode(json.loads(s), json.loads(t), preview=bool(extra.get("preview", True)))
        self._ia_ep = ep
        schemas = ep.tools()
        self.tools = {sc["function"]["name"]: _SchemaOnly(sc) for sc in schemas}
        self.tool_schemas = schemas
        out = await super().run(sampling_params, **kwargs)
        if not ep.done:
            ep.fail("reply without a valid tool call, or response length limit")
        res = ep.result()
        out.reward_score = float(res["reward"])
        out.extra_fields["ia_reward"] = float(res["reward"])
        out.extra_fields["ia_regret"] = float(res["regret_norm"])
        out.extra_fields["ia_asks"] = int(res["n_ask"])
        out.extra_fields["ia_checks"] = int(res["n_check"])
        out.extra_fields["ia_previews"] = int(res["n_preview"])
        out.extra_fields["ia_failed"] = int(res["failure"] is not None)
        out.extra_fields["ia_c_q"] = float(res["c_q"])
        return out

    async def _call_tool(self, tool_call, tools_kwargs, agent_data: AgentData):
        ep: Episode = self._ia_ep
        if ep.done:
            return ToolResponse(text="The episode is over."), 0.0, {}
        text = ep.call(tool_call.name, tool_call.arguments if tool_call.arguments is not None else "{}")
        return ToolResponse(text=text), 0.0, {}

    async def _handle_processing_tools_state(self, agent_data: AgentData) -> AgentState:
        state = await super()._handle_processing_tools_state(agent_data)
        return AgentState.TERMINATED if self._ia_ep.done else state
