#!/usr/bin/env python3
"""Validate a deterministic coverage-first debug plan."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


HYPOTHESIS_STATUSES = {
    "PENDING",
    "CONFIRMED",
    "REJECTED",
    "INCONCLUSIVE",
    "NOT_REACHED",
    "SUPERSEDED",
}
PROBE_ROLES = {
    "flow-start",
    "flow-terminal",
    "observation-checkpoint",
    "boundary",
    "branch",
    "state",
    "async",
    "external",
    "exception",
    "invariant",
    "observation",
}
SENTINEL_ROLES = {"flow-start", "flow-terminal", "observation-checkpoint"}
COMPLETION_MODES = {"flow-terminal", "observation-checkpoint"}
DELEGATION_SCOPES = {"single-run", "remaining-runs"}
DEBUGGER_MODES = {"attached", "unavailable", "unsafe"}
CAPTURE_GATES = {
    "firstPassBreakpointBatchReviewed",
    "observerCostReviewed",
    "privacyReviewed",
    "loggingPathChecked",
    "correlationChecked",
    "eventCardinalityReviewed",
}
COMMON_PLAN_FIELDS = {
    "run",
    "boundaries",
    "probes",
    "debuggerStrategy",
    "coverage",
}
CAPTURE_CONTRACT_STRINGS = ("objective", "trigger", "scope")
FAILURE_CONTRACT_STRINGS = (
    "expected",
    "observed",
    "trigger",
    "scope",
    "frequency",
    "timing",
    "lastKnownGood",
    "reproductionCost",
)
EXCLUDED_CAUSE_FAMILY_FIELDS = {"family", "reason"}
RUN_FIELDS = {
    "runId",
    "reproductionOwner",
    "reproductionDelegation",
    "steps",
    "completion",
}
REPRODUCTION_DELEGATION_FIELDS = {
    "target",
    "scope",
    "effectiveRunId",
    "currentUserDirective",
}
COMPLETION_FIELDS = {"mode", "condition"}
BOUNDARY_FIELDS = {"id", "invariant"}
HYPOTHESIS_FIELDS = {
    "id",
    "mechanism",
    "boundaryIds",
    "confirmedBy",
    "rejectedBy",
    "status",
}
DEBUGGER_STRATEGY_FIELDS = {"mode", "reason", "breakpoints"}
BREAKPOINT_FIELDS = {
    "breakpointId",
    "kind",
    "location",
    "activation",
    "rationale",
    "inspect",
    "boundaryIds",
    "hypothesisIds",
    "condition",
    "activateWhen",
    "deferReason",
    "sharedBoundaryRationale",
}
BREAKPOINT_ACTIVATIONS = {"initial", "deferred"}
BREAKPOINT_DEFER_REASONS = {
    "tool-unavailable",
    "observer-risk",
    "privacy-risk",
}
PROBE_FIELDS = {
    "probeId",
    "location",
    "event",
    "role",
    "boundaryIds",
    "hypothesisIds",
    "expectedOccurrence",
    "eventPolicy",
    "dataFields",
    "redactions",
}
EVENT_POLICY_FIELDS = {"mode", "payloadControl"}
PAYLOAD_CONTROL_FIELDS = {"maxEventBytes", "fieldBounds", "overflowPolicy"}
FIELD_BOUND_FIELDS = {"maxBytes", "maxItems", "maxDepth"}


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _positive_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _reject_unknown_fields(
    validator: _Validator,
    value: dict[str, Any],
    allowed_fields: set[str],
    path: str,
) -> None:
    unexpected_fields = sorted(set(value) - allowed_fields)
    if unexpected_fields:
        validator.error(
            path,
            "contains unsupported fields: " + ", ".join(unexpected_fields),
        )


def _normalize_source_location(value: str) -> str | None:
    path, separator, line = value.rpartition(":")
    if not separator or not path or not line.isdigit() or int(line) <= 0:
        return None
    normalized_path = path.replace("\\", "/")
    if normalized_path.startswith("/") or (
        len(normalized_path) >= 2
        and normalized_path[0].isalpha()
        and normalized_path[1] == ":"
    ):
        return None
    if not all(
        part not in {"", ".", ".."} for part in normalized_path.split("/")
    ):
        return None
    return f"{normalized_path}:{int(line)}"


def _valid_source_location(value: str) -> bool:
    return _normalize_source_location(value) is not None


def _sequential_breakpoint_deferral(value: str) -> bool:
    normalized = " ".join(value.lower().split())
    breakpoint_terms = ("breakpoint", "debugger stop", "debugger pause")
    insufficiency_terms = (
        "inconclusive",
        "insufficient",
        "not enough",
        "does not explain",
        "fails to explain",
    )
    return any(term in normalized for term in breakpoint_terms) and any(
        term in normalized for term in insufficiency_terms
    )


class _Validator:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, path: str, message: str) -> None:
        self.errors.append(f"{path}: {message}")

    def warning(self, path: str, message: str) -> None:
        self.warnings.append(f"{path}: {message}")

    def object_field(self, parent: dict[str, Any], key: str, path: str) -> dict[str, Any]:
        value = parent.get(key)
        field_path = f"{path}.{key}" if path else key
        if not isinstance(value, dict):
            self.error(field_path, "must be an object")
            return {}
        return value

    def string_field(self, parent: dict[str, Any], key: str, path: str) -> str:
        value = parent.get(key)
        field_path = f"{path}.{key}" if path else key
        if not _nonempty_string(value):
            self.error(field_path, "must be a non-empty string")
            return ""
        return value.strip()

    def string_list_field(
        self,
        parent: dict[str, Any],
        key: str,
        path: str,
        *,
        allow_empty: bool,
    ) -> list[str]:
        value = parent.get(key)
        field_path = f"{path}.{key}" if path else key
        if not isinstance(value, list):
            self.error(field_path, "must be an array of non-empty strings")
            return []
        if not value and not allow_empty:
            self.error(field_path, "must not be empty")

        result: list[str] = []
        seen: set[str] = set()
        for index, item in enumerate(value):
            item_path = f"{field_path}[{index}]"
            if not _nonempty_string(item):
                self.error(item_path, "must be a non-empty string")
                continue
            normalized = item.strip()
            if normalized in seen:
                self.error(item_path, f"duplicates {normalized!r}")
                continue
            seen.add(normalized)
            result.append(normalized)
        return result

    def hypothesis_ids(
        self,
        item: dict[str, Any],
        path: str,
        *,
        capture_only: bool,
        sentinel: bool = False,
    ) -> list[str]:
        if capture_only:
            if item.get("hypothesisIds") != []:
                self.error(f"{path}.hypothesisIds", "must be [] for a captureContract")
            return []
        return self.string_list_field(item, "hypothesisIds", path, allow_empty=sentinel)


def _indexed_objects(
    validator: _Validator,
    plan: dict[str, Any],
    key: str,
) -> list[tuple[int, dict[str, Any]]]:
    value = plan.get(key)
    if not isinstance(value, list):
        validator.error(key, "must be a non-empty array")
        return []
    if not value:
        validator.error(key, "must not be empty")
    result: list[tuple[int, dict[str, Any]]] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            validator.error(f"{key}[{index}]", "must be an object")
            continue
        result.append((index, item))
    return result


def _index_unique_ids(
    validator: _Validator,
    items: list[tuple[int, dict[str, Any]]],
    collection: str,
    id_key: str,
) -> dict[str, tuple[int, dict[str, Any]]]:
    result: dict[str, tuple[int, dict[str, Any]]] = {}
    for index, item in items:
        path = f"{collection}[{index}].{id_key}"
        value = item.get(id_key)
        if not _nonempty_string(value):
            validator.error(path, "must be a non-empty string")
            continue
        normalized = value.strip()
        if normalized in result:
            first_index = result[normalized][0]
            validator.error(path, f"duplicates {collection}[{first_index}].{id_key} {normalized!r}")
            continue
        result[normalized] = (index, item)
    return result


def _validate_references(
    validator: _Validator,
    refs: list[str],
    known: set[str],
    path: str,
    target_name: str,
) -> set[str]:
    valid: set[str] = set()
    for index, ref in enumerate(refs):
        if ref not in known:
            validator.error(f"{path}[{index}]", f"references unknown {target_name} {ref!r}")
        else:
            valid.add(ref)
    return valid


def _generic_mechanism(mechanism: str) -> bool:
    normalized = " ".join(mechanism.lower().replace("_", " ").replace("-", " ").split())
    return normalized in {
        "bug",
        "issue",
        "unknown",
        "state issue",
        "cache issue",
        "timing issue",
        "race",
        "race condition",
    }


def validate_plan(plan: Any) -> dict[str, Any]:
    """Return a stable validation report for a parsed plan."""
    validator = _Validator()
    if not isinstance(plan, dict):
        validator.error("plan", "must be a JSON object")
        return _report(validator, {})

    if len({"captureContract", "failureContract"}.intersection(plan)) != 1:
        validator.error("plan", "must contain exactly one of captureContract or failureContract")
        return _report(validator, {})
    capture_only = "captureContract" in plan
    if capture_only:
        contract_key = "captureContract"
        contract_strings = CAPTURE_CONTRACT_STRINGS
        plan_fields = COMMON_PLAN_FIELDS | {contract_key}
        gates = CAPTURE_GATES
    else:
        contract_key = "failureContract"
        contract_strings = FAILURE_CONTRACT_STRINGS
        plan_fields = COMMON_PLAN_FIELDS | {contract_key, "hypotheses", "excludedCauseFamilies"}
        gates = CAPTURE_GATES | {"causeFamiliesReviewed"}
    _reject_unknown_fields(validator, plan, plan_fields, "plan")
    contract = validator.object_field(plan, contract_key, "")
    _reject_unknown_fields(
        validator, contract, set(contract_strings) | {"constraints"}, contract_key
    )
    for key in contract_strings:
        validator.string_field(contract, key, contract_key)
    validator.string_list_field(contract, "constraints", contract_key, allow_empty=True)

    raw_exclusions = [] if capture_only else plan.get("excludedCauseFamilies")
    excluded_cause_family_count = 0
    if not isinstance(raw_exclusions, list):
        validator.error("excludedCauseFamilies", "must be an array")
    else:
        seen_families: set[str] = set()
        for index, exclusion in enumerate(raw_exclusions):
            path = f"excludedCauseFamilies[{index}]"
            if not isinstance(exclusion, dict):
                validator.error(path, "must be an object")
                continue
            _reject_unknown_fields(
                validator,
                exclusion,
                EXCLUDED_CAUSE_FAMILY_FIELDS,
                path,
            )
            family = validator.string_field(exclusion, "family", path)
            validator.string_field(exclusion, "reason", path)
            if family in seen_families:
                validator.error(f"{path}.family", f"duplicates excluded family {family!r}")
                continue
            if family:
                seen_families.add(family)
                excluded_cause_family_count += 1

    run = validator.object_field(plan, "run", "")
    _reject_unknown_fields(validator, run, RUN_FIELDS, "run")
    run_id = validator.string_field(run, "runId", "run")
    owner = validator.string_field(run, "reproductionOwner", "run")
    if owner and owner not in {"agent", "user", "external"}:
        validator.error("run.reproductionOwner", "must be one of: agent, user, external")
    delegation_present = "reproductionDelegation" in run
    raw_delegation = run.get("reproductionDelegation")
    if owner == "user" and delegation_present:
        validator.error(
            "run.reproductionDelegation",
            "must be omitted when run.reproductionOwner is user",
        )
    elif owner in {"agent", "external"}:
        if not isinstance(raw_delegation, dict):
            validator.error(
                "run.reproductionDelegation",
                "must be an object recording the current user's explicit delegation for non-user ownership",
            )
        else:
            _reject_unknown_fields(
                validator,
                raw_delegation,
                REPRODUCTION_DELEGATION_FIELDS,
                "run.reproductionDelegation",
            )
            target = validator.string_field(
                raw_delegation, "target", "run.reproductionDelegation"
            )
            scope = validator.string_field(
                raw_delegation, "scope", "run.reproductionDelegation"
            )
            effective_run_id = validator.string_field(
                raw_delegation, "effectiveRunId", "run.reproductionDelegation"
            )
            validator.string_field(
                raw_delegation,
                "currentUserDirective",
                "run.reproductionDelegation",
            )
            if target and target != owner:
                validator.error(
                    "run.reproductionDelegation.target",
                    "must match run.reproductionOwner",
                )
            if scope and scope not in DELEGATION_SCOPES:
                validator.error(
                    "run.reproductionDelegation.scope",
                    "must be one of: remaining-runs, single-run",
                )
            if effective_run_id and run_id and effective_run_id != run_id:
                validator.error(
                    "run.reproductionDelegation.effectiveRunId",
                    "must match run.runId",
                )
    validator.string_list_field(run, "steps", "run", allow_empty=False)
    completion_mode = "flow-terminal"
    raw_completion = run.get("completion")
    if raw_completion is not None:
        if not isinstance(raw_completion, dict):
            validator.error("run.completion", "must be an object")
        else:
            _reject_unknown_fields(
                validator,
                raw_completion,
                COMPLETION_FIELDS,
                "run.completion",
            )
            completion_mode = validator.string_field(raw_completion, "mode", "run.completion")
            if completion_mode and completion_mode not in COMPLETION_MODES:
                validator.error(
                    "run.completion.mode",
                    f"must be one of: {', '.join(sorted(COMPLETION_MODES))}",
                )
            if completion_mode == "observation-checkpoint":
                validator.string_field(raw_completion, "condition", "run.completion")

    debugger_strategy = validator.object_field(plan, "debuggerStrategy", "")
    _reject_unknown_fields(
        validator,
        debugger_strategy,
        DEBUGGER_STRATEGY_FIELDS,
        "debuggerStrategy",
    )
    debugger_mode = validator.string_field(
        debugger_strategy, "mode", "debuggerStrategy"
    )
    if debugger_mode and debugger_mode not in DEBUGGER_MODES:
        validator.error(
            "debuggerStrategy.mode",
            f"must be one of: {', '.join(sorted(DEBUGGER_MODES))}",
        )
    validator.string_field(debugger_strategy, "reason", "debuggerStrategy")
    raw_breakpoints = debugger_strategy.get("breakpoints")
    breakpoint_items: list[tuple[int, dict[str, Any]]] = []
    if not isinstance(raw_breakpoints, list):
        validator.error("debuggerStrategy.breakpoints", "must be an array")
    else:
        for index, breakpoint in enumerate(raw_breakpoints):
            if not isinstance(breakpoint, dict):
                validator.error(
                    f"debuggerStrategy.breakpoints[{index}]", "must be an object"
                )
                continue
            breakpoint_items.append((index, breakpoint))

    boundary_items = _indexed_objects(validator, plan, "boundaries")
    hypothesis_items = [] if capture_only else _indexed_objects(validator, plan, "hypotheses")
    probe_items = _indexed_objects(validator, plan, "probes")
    boundaries = _index_unique_ids(validator, boundary_items, "boundaries", "id")
    hypotheses = _index_unique_ids(validator, hypothesis_items, "hypotheses", "id")
    probes = _index_unique_ids(validator, probe_items, "probes", "probeId")
    breakpoints = _index_unique_ids(
        validator,
        breakpoint_items,
        "debuggerStrategy.breakpoints",
        "breakpointId",
    )

    for _, (index, boundary) in boundaries.items():
        path = f"boundaries[{index}]"
        _reject_unknown_fields(validator, boundary, BOUNDARY_FIELDS, path)
        validator.string_field(boundary, "invariant", path)

    hypothesis_boundary_refs: dict[str, list[str]] = {}
    for hypothesis_id, (index, hypothesis) in hypotheses.items():
        path = f"hypotheses[{index}]"
        _reject_unknown_fields(validator, hypothesis, HYPOTHESIS_FIELDS, path)
        mechanism = validator.string_field(hypothesis, "mechanism", path)
        if mechanism and _generic_mechanism(mechanism):
            validator.error(f"{path}.mechanism", "must name a concrete, falsifiable mechanism")
        hypothesis_boundary_refs[hypothesis_id] = validator.string_list_field(
            hypothesis,
            "boundaryIds",
            path,
            allow_empty=False,
        )
        validator.string_list_field(hypothesis, "confirmedBy", path, allow_empty=False)
        validator.string_list_field(hypothesis, "rejectedBy", path, allow_empty=False)
        status = validator.string_field(hypothesis, "status", path)
        if status and status not in HYPOTHESIS_STATUSES:
            allowed = ", ".join(sorted(HYPOTHESIS_STATUSES))
            validator.error(f"{path}.status", f"must be one of: {allowed}")

    breakpoint_boundary_refs: dict[str, list[str]] = {}
    breakpoint_hypothesis_refs: dict[str, list[str]] = {}
    breakpoint_sites: dict[str, tuple[int, str]] = {}
    breakpoint_site_activations: dict[str, str] = {}
    breakpoint_defer_reasons: dict[str, str] = {}
    for breakpoint_id, (index, breakpoint) in breakpoints.items():
        path = f"debuggerStrategy.breakpoints[{index}]"
        _reject_unknown_fields(validator, breakpoint, BREAKPOINT_FIELDS, path)
        breakpoint_kind = validator.string_field(breakpoint, "kind", path)
        if breakpoint_kind and breakpoint_kind != "pause":
            validator.error(
                f"{path}.kind",
                "must be 'pause'; evidence-bearing logpoints belong in probes",
            )
        location = validator.string_field(breakpoint, "location", path)
        if location and not _valid_source_location(location):
            validator.error(
                f"{path}.location",
                "must be a workspace-relative source path followed by a positive line number",
            )
        activation = validator.string_field(breakpoint, "activation", path)
        if activation and activation not in BREAKPOINT_ACTIVATIONS:
            validator.error(
                f"{path}.activation",
                f"must be one of: {', '.join(sorted(BREAKPOINT_ACTIVATIONS))}",
            )
        validator.string_field(breakpoint, "rationale", path)
        validator.string_list_field(breakpoint, "inspect", path, allow_empty=False)
        boundary_refs = validator.string_list_field(
            breakpoint, "boundaryIds", path, allow_empty=False
        )
        breakpoint_boundary_refs[breakpoint_id] = boundary_refs
        if len(boundary_refs) > 1:
            validator.string_field(breakpoint, "sharedBoundaryRationale", path)
        elif "sharedBoundaryRationale" in breakpoint:
            validator.error(
                f"{path}.sharedBoundaryRationale",
                "must be omitted unless boundaryIds contains multiple boundaries",
            )
        breakpoint_hypothesis_refs[breakpoint_id] = validator.hypothesis_ids(
            breakpoint, path, capture_only=capture_only
        )
        if "condition" in breakpoint:
            validator.string_field(breakpoint, "condition", path)
        normalized_location = _normalize_source_location(location) if location else None
        if normalized_location:
            duplicate = breakpoint_sites.get(normalized_location)
            if duplicate:
                duplicate_index, _ = duplicate
                validator.error(
                    f"{path}.location",
                    "duplicates the physical breakpoint at "
                    f"debuggerStrategy.breakpoints[{duplicate_index}]; combine any "
                    "conditions, merge boundaryIds and hypothesisIds into one entry, "
                    "and use sharedBoundaryRationale when it covers multiple boundaries",
                )
            else:
                breakpoint_sites[normalized_location] = (index, breakpoint_id)
                breakpoint_site_activations[normalized_location] = activation
        if activation == "deferred":
            activate_when = validator.string_field(breakpoint, "activateWhen", path)
            if activate_when and _sequential_breakpoint_deferral(activate_when):
                validator.error(
                    f"{path}.activateWhen",
                    "must name a tool, privacy, or observer-risk "
                    "condition; do not defer until an earlier breakpoint is inconclusive",
                )
            defer_reason = validator.string_field(breakpoint, "deferReason", path)
            breakpoint_defer_reasons[breakpoint_id] = defer_reason
            if defer_reason and defer_reason not in BREAKPOINT_DEFER_REASONS:
                validator.error(
                    f"{path}.deferReason",
                    "must be one of: "
                    + ", ".join(sorted(BREAKPOINT_DEFER_REASONS)),
                )
        elif activation == "initial":
            for deferred_field in ("activateWhen", "deferReason"):
                if deferred_field in breakpoint:
                    validator.error(
                        f"{path}.{deferred_field}",
                        "must be omitted for an initial breakpoint",
                    )
        else:
            if "activateWhen" in breakpoint:
                validator.string_field(breakpoint, "activateWhen", path)
            if "deferReason" in breakpoint:
                defer_reason = validator.string_field(breakpoint, "deferReason", path)
                if defer_reason and defer_reason not in BREAKPOINT_DEFER_REASONS:
                    validator.error(
                        f"{path}.deferReason",
                        "must be one of: "
                        + ", ".join(sorted(BREAKPOINT_DEFER_REASONS)),
                    )

    probe_boundary_refs: dict[str, list[str]] = {}
    probe_hypothesis_refs: dict[str, list[str]] = {}
    probe_roles: dict[str, str] = {}
    for probe_id, (index, probe) in probes.items():
        path = f"probes[{index}]"
        unexpected_probe_fields = sorted(
            set(probe) - PROBE_FIELDS - {"expectedEvents", "volumeControl"}
        )
        if unexpected_probe_fields:
            validator.error(
                path,
                "contains unsupported fields: " + ", ".join(unexpected_probe_fields),
            )
        if "expectedEvents" in probe:
            validator.error(
                f"{path}.expectedEvents",
                "legacy free-text occurrence policy is forbidden; use "
                "expectedOccurrence: 'every-execution'",
            )
        if "volumeControl" in probe:
            validator.error(
                f"{path}.volumeControl",
                "legacy event filtering is forbidden; remove this field",
            )
        location = validator.string_field(probe, "location", path)
        if location and not _valid_source_location(location):
            validator.error(
                f"{path}.location",
                "must be a workspace-relative source path followed by a positive line number",
            )
        validator.string_field(probe, "event", path)
        role = validator.string_field(probe, "role", path)
        probe_roles[probe_id] = role
        if role and role not in PROBE_ROLES:
            validator.error(f"{path}.role", f"must be one of: {', '.join(sorted(PROBE_ROLES))}")
        probe_boundary_refs[probe_id] = validator.string_list_field(
            probe,
            "boundaryIds",
            path,
            allow_empty=not capture_only or role in SENTINEL_ROLES,
        )
        probe_hypothesis_refs[probe_id] = validator.hypothesis_ids(
            probe,
            path,
            capture_only=capture_only,
            sentinel=role in SENTINEL_ROLES,
        )
        expected_occurrence = validator.string_field(
            probe, "expectedOccurrence", path
        )
        if expected_occurrence and expected_occurrence != "every-execution":
            validator.error(
                f"{path}.expectedOccurrence",
                "must be 'every-execution'; every source execution must emit one event",
            )
        data_fields = validator.string_list_field(
            probe, "dataFields", path, allow_empty=False
        )
        validator.string_list_field(probe, "redactions", path, allow_empty=True)

        event_policy = probe.get("eventPolicy")
        if not isinstance(event_policy, dict):
            validator.error(f"{path}.eventPolicy", "must be an object")
        else:
            unexpected_fields = sorted(set(event_policy) - EVENT_POLICY_FIELDS)
            if unexpected_fields:
                validator.error(
                    f"{path}.eventPolicy",
                    "must contain only: mode, payloadControl "
                    f"(unexpected: {', '.join(unexpected_fields)})",
                )
            event_mode = validator.string_field(
                event_policy,
                "mode",
                f"{path}.eventPolicy",
            )
            if event_mode and event_mode != "all-occurrences":
                validator.error(
                    f"{path}.eventPolicy.mode",
                    "must be 'all-occurrences'; active probe occurrences cannot be filtered",
                )
            payload_control = event_policy.get("payloadControl")
            payload_path = f"{path}.eventPolicy.payloadControl"
            if not isinstance(payload_control, dict):
                validator.error(payload_path, "must be an object")
            else:
                unexpected_payload_fields = sorted(
                    set(payload_control) - PAYLOAD_CONTROL_FIELDS
                )
                if unexpected_payload_fields:
                    validator.error(
                        payload_path,
                        "must contain only: fieldBounds, maxEventBytes, overflowPolicy "
                        f"(unexpected: {', '.join(unexpected_payload_fields)})",
                    )

                max_event_bytes = payload_control.get("maxEventBytes")
                if not _positive_integer(max_event_bytes):
                    validator.error(
                        f"{payload_path}.maxEventBytes",
                        "must be a positive integer",
                    )

                field_bounds = payload_control.get("fieldBounds")
                if not isinstance(field_bounds, dict):
                    validator.error(f"{payload_path}.fieldBounds", "must be an object")
                else:
                    data_field_set = set(data_fields)
                    for field_name, field_bound in field_bounds.items():
                        field_path = f"{payload_path}.fieldBounds[{field_name!r}]"
                        if not _nonempty_string(field_name):
                            validator.error(field_path, "field name must be non-empty")
                        elif field_name not in data_field_set:
                            validator.error(
                                field_path,
                                f"must name a field listed in {path}.dataFields",
                            )

                        if not isinstance(field_bound, dict):
                            validator.error(field_path, "must be an object")
                            continue
                        unexpected_bound_fields = sorted(
                            set(field_bound) - FIELD_BOUND_FIELDS
                        )
                        if unexpected_bound_fields:
                            validator.error(
                                field_path,
                                "must contain only: maxBytes, maxDepth, maxItems "
                                f"(unexpected: {', '.join(unexpected_bound_fields)})",
                            )
                        recognized_bounds = set(field_bound) & FIELD_BOUND_FIELDS
                        if not recognized_bounds:
                            validator.error(
                                field_path,
                                "must contain at least one of: maxBytes, maxDepth, maxItems",
                            )
                        for bound_name in sorted(recognized_bounds):
                            if not _positive_integer(field_bound[bound_name]):
                                validator.error(
                                    f"{field_path}.{bound_name}",
                                    "must be a positive integer",
                                )

                overflow_policy = validator.string_field(
                    payload_control,
                    "overflowPolicy",
                    payload_path,
                )
                if overflow_policy and overflow_policy != "reject-run":
                    validator.error(
                        f"{payload_path}.overflowPolicy",
                        "must be 'reject-run'; overflow cannot drop or reshape occurrences",
                    )

    boundary_ids = set(boundaries)
    hypothesis_ids = set(hypotheses)

    for hypothesis_id, (index, _) in hypotheses.items():
        _validate_references(
            validator,
            hypothesis_boundary_refs.get(hypothesis_id, []),
            boundary_ids,
            f"hypotheses[{index}].boundaryIds",
            "boundary",
        )

    breakpoint_boundary_ids: set[str] = set()
    breakpoint_hypothesis_ids: set[str] = set()
    for breakpoint_id, (index, _) in breakpoints.items():
        valid_boundaries = _validate_references(
            validator,
            breakpoint_boundary_refs.get(breakpoint_id, []),
            boundary_ids,
            f"debuggerStrategy.breakpoints[{index}].boundaryIds",
            "boundary",
        )
        if not valid_boundaries:
            validator.error(
                f"debuggerStrategy.breakpoints[{index}].boundaryIds",
                "must map to at least one existing boundary",
            )
        breakpoint_boundary_ids.update(valid_boundaries)
        if capture_only:
            continue
        valid_hypotheses = _validate_references(
            validator,
            breakpoint_hypothesis_refs.get(breakpoint_id, []),
            hypothesis_ids,
            f"debuggerStrategy.breakpoints[{index}].hypothesisIds",
            "hypothesis",
        )
        if not valid_hypotheses:
            validator.error(
                f"debuggerStrategy.breakpoints[{index}].hypothesisIds",
                "must map to at least one existing hypothesis",
            )
        breakpoint_hypothesis_ids.update(valid_hypotheses)

    initial_breakpoint_count = list(breakpoint_site_activations.values()).count("initial")
    deferred_breakpoint_count = list(breakpoint_site_activations.values()).count("deferred")
    if debugger_mode == "attached":
        if initial_breakpoint_count == 0:
            validator.error(
                "debuggerStrategy.breakpoints",
                "attached mode must include at least one initial breakpoint",
            )
    elif debugger_mode in {"unavailable", "unsafe"}:
        if initial_breakpoint_count:
            validator.error(
                "debuggerStrategy.breakpoints",
                f"{debugger_mode} mode must not include initial breakpoints",
            )
        if deferred_breakpoint_count == 0:
            validator.error(
                "debuggerStrategy.breakpoints",
                f"{debugger_mode} mode must include at least one deferred breakpoint",
            )

        compatible_defer_reasons = (
            {"tool-unavailable"}
            if debugger_mode == "unavailable"
            else {"observer-risk", "privacy-risk"}
        )
        for breakpoint_id, defer_reason in breakpoint_defer_reasons.items():
            if (
                defer_reason in BREAKPOINT_DEFER_REASONS
                and defer_reason not in compatible_defer_reasons
            ):
                breakpoint_index = breakpoints[breakpoint_id][0]
                validator.error(
                    f"debuggerStrategy.breakpoints[{breakpoint_index}].deferReason",
                    f"{defer_reason!r} is not permitted when "
                    f"debuggerStrategy.mode is {debugger_mode}",
                )

    if debugger_mode in DEBUGGER_MODES:
        for boundary_id, (index, _) in boundaries.items():
            if boundary_id not in breakpoint_boundary_ids:
                validator.error(
                    f"boundaries[{index}]",
                    "must be referenced by at least one concrete debugger breakpoint "
                    "boundaryIds entry; residualAmbiguities does not waive coverage",
                )
        for hypothesis_id, (index, _) in hypotheses.items():
            if hypothesis_id not in breakpoint_hypothesis_ids:
                validator.error(
                    f"hypotheses[{index}]",
                    "must be referenced by at least one concrete debugger breakpoint "
                    "hypothesisIds entry; residualAmbiguities does not waive coverage",
                )

    observed_boundary_ids: set[str] = set()
    observed_hypothesis_ids: set[str] = set()
    for probe_id, (index, _) in probes.items():
        valid_boundaries = _validate_references(
            validator,
            probe_boundary_refs.get(probe_id, []),
            boundary_ids,
            f"probes[{index}].boundaryIds",
            "boundary",
        )
        observed_boundary_ids.update(valid_boundaries)
        if capture_only:
            continue
        valid_hypotheses = _validate_references(
            validator,
            probe_hypothesis_refs.get(probe_id, []),
            hypothesis_ids,
            f"probes[{index}].hypothesisIds",
            "hypothesis",
        )
        if probe_roles.get(probe_id) not in SENTINEL_ROLES and not valid_hypotheses:
            validator.error(
                f"probes[{index}].hypothesisIds",
                "non-sentinel probes must map to at least one existing hypothesis",
            )
        observed_hypothesis_ids.update(valid_hypotheses)

    for boundary_id, (index, _) in boundaries.items():
        if boundary_id not in observed_boundary_ids:
            validator.error(
                f"boundaries[{index}]",
                "must be referenced by at least one probe boundaryIds entry",
            )

    for hypothesis_id, (index, _) in hypotheses.items():
        if hypothesis_id not in observed_hypothesis_ids:
            validator.error(
                f"hypotheses[{index}]",
                "must be referenced by at least one probe hypothesisIds entry",
            )

    role_values = list(probe_roles.values())
    if "flow-start" not in role_values:
        validator.error("probes", "must include at least one flow-start sentinel")
    if completion_mode == "observation-checkpoint":
        if "observation-checkpoint" not in role_values:
            validator.error(
                "probes",
                "must include at least one observation-checkpoint sentinel for run.completion.mode",
            )
    elif "flow-terminal" not in role_values:
        validator.error("probes", "must include at least one flow-terminal sentinel")

    coverage = validator.object_field(plan, "coverage", "")
    _reject_unknown_fields(validator, coverage, gates | {"residualAmbiguities"}, "coverage")
    for gate in sorted(gates):
        if coverage.get(gate) is not True:
            validator.error(f"coverage.{gate}", "must be true before reproduction")
    coverage_ambiguities = validator.string_list_field(
        coverage,
        "residualAmbiguities",
        "coverage",
        allow_empty=True,
    )
    if coverage_ambiguities:
        validator.warning(
            "coverage.residualAmbiguities",
            f"contains {len(coverage_ambiguities)} unresolved ambiguity item(s)",
        )
    probe_mappings = probe_boundary_refs if capture_only else probe_hypothesis_refs
    context = {
        "boundaryCount": len(boundary_items),
        "hypothesisCount": len(hypothesis_items),
        "probeCount": len(probe_items),
        "flowStartProbeCount": role_values.count("flow-start"),
        "flowTerminalProbeCount": role_values.count("flow-terminal"),
        "observationCheckpointProbeCount": role_values.count("observation-checkpoint"),
        "sharedProbeCount": sum(
            1 for refs in probe_mappings.values() if len(set(refs)) > 1
        ),
        "initialBreakpointCount": initial_breakpoint_count,
        "deferredBreakpointCount": deferred_breakpoint_count,
        "residualAmbiguityCount": len(coverage_ambiguities),
        "excludedCauseFamilyCount": excluded_cause_family_count,
    }
    return _report(validator, context)


def _report(validator: _Validator, counts: dict[str, int]) -> dict[str, Any]:
    normalized_counts = {
        "boundaries": counts.get("boundaryCount", 0),
        "hypotheses": counts.get("hypothesisCount", 0),
        "probes": counts.get("probeCount", 0),
        "flowStartProbes": counts.get("flowStartProbeCount", 0),
        "flowTerminalProbes": counts.get("flowTerminalProbeCount", 0),
        "observationCheckpointProbes": counts.get("observationCheckpointProbeCount", 0),
        "sharedProbes": counts.get("sharedProbeCount", 0),
        "initialBreakpoints": counts.get("initialBreakpointCount", 0),
        "deferredBreakpoints": counts.get("deferredBreakpointCount", 0),
        "residualAmbiguities": counts.get("residualAmbiguityCount", 0),
        "excludedCauseFamilies": counts.get("excludedCauseFamilyCount", 0),
    }
    ok = not validator.errors
    if ok:
        hypothesis_label = "hypothesis" if normalized_counts["hypotheses"] == 1 else "hypotheses"
        boundary_label = "boundary" if normalized_counts["boundaries"] == 1 else "boundaries"
        summary = (
            "PASS: debug coverage plan is valid "
            f"({normalized_counts['hypotheses']} {hypothesis_label}, "
            f"{normalized_counts['probes']} probes, "
            f"{normalized_counts['boundaries']} {boundary_label})"
        )
    else:
        summary = (
            f"FAIL: debug coverage plan has {len(validator.errors)} error(s) "
            f"and {len(validator.warnings)} warning(s)"
        )
    return {
        "ok": ok,
        "summary": summary,
        "counts": normalized_counts,
        "errors": validator.errors,
        "warnings": validator.warnings,
    }


def _format_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Debug Plan Validation",
        "",
        f"- Result: **{'PASS' if report['ok'] else 'FAIL'}**",
        f"- Summary: {report['summary']}",
        "",
        "## Counts",
        "",
        "| Metric | Count |",
        "| --- | ---: |",
    ]
    labels = {
        "boundaries": "Boundaries",
        "hypotheses": "Hypotheses",
        "probes": "Probes",
        "flowStartProbes": "Flow-start probes",
        "flowTerminalProbes": "Flow-terminal probes",
        "observationCheckpointProbes": "Observation-checkpoint probes",
        "sharedProbes": "Shared probes",
        "initialBreakpoints": "Initial breakpoints",
        "deferredBreakpoints": "Deferred breakpoints",
        "residualAmbiguities": "Residual ambiguities",
        "excludedCauseFamilies": "Excluded cause families",
    }
    for key, label in labels.items():
        lines.append(f"| {label} | {report['counts'][key]} |")
    for heading, key in (("Errors", "errors"), ("Warnings", "warnings")):
        lines.extend(["", f"## {heading}", ""])
        entries = report[key]
        if entries:
            lines.extend(f"- `{entry}`" for entry in entries)
        else:
            lines.append("- None")
    return "\n".join(lines) + "\n"


def _emit(report: dict[str, Any], output_format: str) -> None:
    if output_format == "markdown":
        sys.stdout.write(_format_markdown(report))
    else:
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")


def _load_plan(path: str) -> Any:
    if path == "-":
        return json.load(sys.stdin)
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _format_error_report(message: str) -> dict[str, Any]:
    validator = _Validator()
    validator.error("plan", message)
    return _report(validator, {})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate", help="validate a JSON debug plan")
    validate_parser.add_argument("plan", metavar="PLAN", help="JSON plan path, or - for stdin")
    validate_parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="report format (default: json)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        plan = _load_plan(args.plan)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        _emit(_format_error_report(f"could not read valid JSON: {exc}"), args.format)
        return 2

    report = validate_plan(plan)
    _emit(report, args.format)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
