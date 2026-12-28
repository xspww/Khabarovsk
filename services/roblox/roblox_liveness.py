from __future__ import annotations

import time
from typing import Any, NamedTuple

from core import Account, flog_kv
from domain._util import as_float as _entry_float
from domain._util import as_int as _entry_int
from runtime.state.runtime_state_manager import RuntimeStateManager
from services.process.process_proof_policy import score_resource_signals

_RUNTIME_STATE = RuntimeStateManager(logger=flog_kv)


class _ProcessCandidate(NamedTuple):
    pid: int
    owner: str
    windows: int
    cpu: float
    ram_mb: float
    identity: str
    browser_tracker_id: str
    hwnd: int
    name: str
    cmdline: str
    exe: str
    created: float


class _CandidateMatches(NamedTuple):
    pid_match: bool
    identity_match: bool
    tracker_match: bool
    owner_match: bool
    created_after_launch: bool


def _entry_text(entry: dict[str, Any], key: str) -> str:
    return str(entry.get(key) or "")


def _candidate_from_entry(entry: dict[str, Any]) -> _ProcessCandidate:
    return _ProcessCandidate(
        pid=_entry_int(entry, "pid"),
        owner=_entry_text(entry, "owner"),
        windows=_entry_int(entry, "windows"),
        cpu=_entry_float(entry, "cpu"),
        ram_mb=_entry_float(entry, "rss_mb"),
        identity=_entry_text(entry, "identity"),
        browser_tracker_id=_entry_text(entry, "browser_tracker_id"),
        hwnd=_entry_int(entry, "hwnd"),
        name=_entry_text(entry, "name"),
        cmdline=_entry_text(entry, "cmdline"),
        exe=_entry_text(entry, "exe"),
        created=_entry_float(entry, "created"),
    )


def _candidate_matches(
    candidate: _ProcessCandidate,
    preferred_pid: int | None,
    launched_after: float | None,
    owner_key: str,
    expected_identity: str,
    expected_browser_tracker_id: str,
) -> _CandidateMatches:
    pid_match = bool(preferred_pid and candidate.pid == preferred_pid)
    identity_match = bool(expected_identity and candidate.identity == expected_identity)
    tracker_match = bool(expected_browser_tracker_id and candidate.browser_tracker_id == expected_browser_tracker_id)
    owner_match = bool(owner_key and candidate.owner == owner_key)
    created_after_launch = bool(
        launched_after and candidate.created >= (float(launched_after) - 3.0)
    )
    return _CandidateMatches(pid_match, identity_match, tracker_match, owner_match, created_after_launch)


def _rejection_reason(
    candidate: _ProcessCandidate,
    match: _CandidateMatches,
    expected_browser_tracker_id: str,
    expected_identity: str,
) -> str:
    if expected_browser_tracker_id and candidate.browser_tracker_id and not match.tracker_match:
        return "browser_tracker_mismatch"
    if match.pid_match and expected_identity and not match.identity_match:
        return "identity_mismatch"
    return ""


def _rejected_candidate(
    candidate: _ProcessCandidate,
    match: _CandidateMatches,
    rejected: str,
) -> dict[str, Any]:
    if rejected == "browser_tracker_mismatch":
        fields = {"browser_tracker_match": False, "pid_match": match.pid_match}
    else:
        fields = {"identity_match": False, "pid_match": True}
    return {
        "pid": candidate.pid,
        "owner": candidate.owner,
        **fields,
        "created_after_launch": match.created_after_launch,
        "windows": candidate.windows,
        "hwnd": candidate.hwnd,
        "cpu": round(candidate.cpu, 2),
        "ram_mb": round(candidate.ram_mb, 1),
        "score": 0.0,
        "rejected": rejected,
    }


def _candidate_score(candidate: _ProcessCandidate, match: _CandidateMatches) -> float:
    score = 0.0
    if match.pid_match:
        score += 35.0
    if match.identity_match:
        score += 35.0
    if match.owner_match:
        score += 20.0
    if match.tracker_match:
        score += 40.0
    if match.created_after_launch:
        score += 12.0
    score += score_resource_signals(candidate.windows, candidate.ram_mb, candidate.cpu)
    if candidate.exe:
        score += 5.0
    if "roblox" in candidate.cmdline.lower():
        score += 3.0
    return score


def _candidate_record(candidate: _ProcessCandidate, match: _CandidateMatches, score: float) -> dict[str, Any]:
    return {
        "pid": candidate.pid,
        "owner": candidate.owner,
        "identity_match": match.identity_match,
        "browser_tracker_match": match.tracker_match,
        "pid_match": match.pid_match,
        "created_after_launch": match.created_after_launch,
        "windows": candidate.windows,
        "hwnd": candidate.hwnd,
        "cpu": round(candidate.cpu, 2),
        "ram_mb": round(candidate.ram_mb, 1),
        "score": round(score, 1),
    }


def _update_best_result(
    result: dict[str, Any],
    candidate: _ProcessCandidate,
    match: _CandidateMatches,
    score: float,
    confidence_level: str,
) -> None:
    result.update({
        "pid": candidate.pid,
        "name": candidate.name,
        "identity": candidate.identity,
        "confidence": round(score, 1),
        "confidence_level": confidence_level,
    })
    result["signals"].update({
        "pid_match": match.pid_match,
        "identity_match": match.identity_match,
        "created_after_launch": match.created_after_launch,
        "windows": candidate.windows,
        "hwnd": candidate.hwnd,
        "cpu": round(candidate.cpu, 2),
        "ram_mb": round(candidate.ram_mb, 1),
        "owner_match": match.owner_match,
        "browser_tracker_match": match.tracker_match,
    })


def multi_signal_validate(
    cls,
    preferred_pid: int | None = None,
    launched_after: float | None = None,
    owner_key: str = "",
    expected_identity: str = "",
    expected_browser_tracker_id: str = "",
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "pid": None,
        "name": "",
        "identity": "",
        "confidence": 0.0,
        "confidence_level": "UNTRUSTED",
        "signals": {
            "pid_match": False,
            "identity_match": False,
            "created_after_launch": False,
            "windows": 0,
            "hwnd": 0,
            "cpu": 0.0,
            "ram_mb": 0.0,
            "owner_match": False,
            "browser_tracker_match": False,
            "candidates": [],
        },
    }
    best_score = -1.0
    for entry in cls.list_live_game_processes(launched_after=launched_after):
        candidate = _candidate_from_entry(entry)
        if owner_key and candidate.owner and candidate.owner != owner_key:
            continue
        match = _candidate_matches(
            candidate,
            preferred_pid,
            launched_after,
            owner_key,
            expected_identity,
            expected_browser_tracker_id,
        )
        rejected = _rejection_reason(candidate, match, expected_browser_tracker_id, expected_identity)
        if rejected:
            result["signals"]["candidates"].append(_rejected_candidate(candidate, match, rejected))
            continue
        score = _candidate_score(candidate, match)
        result["signals"]["candidates"].append(_candidate_record(candidate, match, score))
        if score > best_score:
            best_score = score
            _update_best_result(result, candidate, match, score, cls.confidence_level(score))
    return result

class _OrphanCandidate(NamedTuple):
    pid: int
    confidence: float
    level: str
    signals: dict[str, Any]


def _orphan_candidate(validation: dict[str, Any], cls: Any) -> _OrphanCandidate:
    confidence = float(validation.get("confidence") or 0.0)
    return _OrphanCandidate(
        pid=int(validation.get("pid") or 0),
        confidence=confidence,
        level=str(validation.get("confidence_level") or cls.confidence_level(confidence)),
        signals=validation.get("signals") or {},
    )


def _orphan_result(validation: dict[str, Any], candidate: _OrphanCandidate) -> dict[str, Any]:
    return {
        "action": "ignore",
        "pid": candidate.pid or None,
        "name": str(validation.get("name") or ""),
        "identity": str(validation.get("identity") or ""),
        "confidence": candidate.confidence,
        "confidence_level": candidate.level,
        "validation": validation,
        "reason": "",
    }


def _mark_orphan_unbound(acc: Account, result: dict[str, Any]) -> None:
    with acc._lock:
        _RUNTIME_STATE.set_binding_status(acc, "unbound", reason="orphan_reconcile_no_candidate")
        acc.orphan_confidence = 0.0
    result["reason"] = "no_candidate"


def _restore_trusted_orphan(acc: Account, result: dict[str, Any], candidate: _OrphanCandidate) -> None:
    with acc._lock:
        _RUNTIME_STATE.set_binding_status(acc, "verified", reason="orphan_reconcile_trusted_restore")
        acc.orphan_confidence = candidate.confidence
        acc.orphan_pid = None
        acc.orphan_identity = ""
        acc.orphan_observed_at = 0.0
        acc.orphan_verify_after = 0.0
    result["action"] = "auto_bind"
    result["reason"] = "trusted_restore"


def _quarantine_orphan(
    acc: Account,
    result: dict[str, Any],
    candidate: _OrphanCandidate,
    validation: dict[str, Any],
    quarantine_seconds: float,
    now: float,
) -> None:
    identity = str(validation.get("identity") or "")
    with acc._lock:
        same_orphan = acc.orphan_pid == candidate.pid and acc.orphan_identity == identity
        if not same_orphan:
            acc.orphan_pid = candidate.pid
            acc.orphan_identity = identity
            acc.orphan_observed_at = now
            acc.orphan_verify_after = now + max(5.0, float(quarantine_seconds or 20.0))
        acc.orphan_confidence = candidate.confidence
        _RUNTIME_STATE.set_binding_status(acc, "orphan_pending_verification", reason="orphan_reconcile_pending")
        verify_after = acc.orphan_verify_after
    result["action"] = "quarantine" if now < verify_after else "monitor_only"
    result["reason"] = "medium_confidence_pending" if now < verify_after else "medium_confidence_unowned"


def _mark_untrusted_orphan(acc: Account, result: dict[str, Any], candidate: _OrphanCandidate) -> None:
    with acc._lock:
        acc.orphan_confidence = candidate.confidence
        _RUNTIME_STATE.set_binding_status(
            acc,
            "untrusted_orphan" if candidate.confidence > 0 else "unbound",
            reason="orphan_reconcile_low_confidence",
        )
    result["action"] = "monitor_only"
    result["reason"] = "low_confidence"


def staged_orphan_reconcile(
    cls,
    acc: Account,
    launched_after: float | None = None,
    quarantine_seconds: float = 20.0,
) -> dict[str, Any]:
    validation = cls.multi_signal_validate(
        preferred_pid=acc.pid,
        launched_after=launched_after,
        owner_key=acc._config_username,
        expected_identity=acc.bound_process_identity,
        expected_browser_tracker_id=acc.browser_tracker_id,
    )
    candidate = _orphan_candidate(validation, cls)
    now = time.time()
    result = _orphan_result(validation, candidate)
    if not candidate.pid:
        _mark_orphan_unbound(acc, result)
        return result

    signals = candidate.signals
    trusted_owner = bool(signals.get("owner_match"))
    trusted_identity = bool(signals.get("identity_match"))
    trusted_tracker = bool(signals.get("browser_tracker_match"))
    trusted_restore = trusted_owner or trusted_identity or trusted_tracker
    if candidate.level == "HIGH_CONFIDENCE" and trusted_restore:
        _restore_trusted_orphan(acc, result, candidate)
        return result

    if candidate.level == "MEDIUM_CONFIDENCE":
        _quarantine_orphan(acc, result, candidate, validation, quarantine_seconds, now)
        return result

    _mark_untrusted_orphan(acc, result, candidate)
    return result

class _LivenessSample(NamedTuple):
    cpu: float
    ram: float
    windows: int
    cpu_delta: float
    ram_delta: float
    responsive: bool


def _liveness_sample(
    cls: Any,
    validation: dict[str, Any],
    previous_cpu: float,
    previous_ram_mb: float,
    pid: int | None,
) -> _LivenessSample:
    cpu = float(validation.get("cpu") or 0.0)
    ram = float(validation.get("ram_mb") or 0.0)
    windows = int(validation.get("windows") or 0)
    cpu_delta = abs(cpu - float(previous_cpu or 0.0))
    ram_delta = abs(ram - float(previous_ram_mb or 0.0))
    responsive = windows > 0 and not cls.is_not_responding(pid)
    return _LivenessSample(cpu, ram, windows, cpu_delta, ram_delta, responsive)


def _cpu_active(sample: _LivenessSample, cpu_threshold: float) -> bool:
    threshold = float(cpu_threshold or 0.9)
    return sample.cpu >= threshold or sample.cpu_delta >= max(0.2, threshold / 2.0)


def _liveness_score(
    sample: _LivenessSample,
    net_online: bool,
    recovery_inflight: bool,
    cpu_threshold: float,
    ram_delta_threshold: float,
) -> float:
    score = 1.0
    if sample.responsive:
        score += 3.0
    if _cpu_active(sample, cpu_threshold):
        score += 2.0
    if sample.ram_delta >= max(1.0, float(ram_delta_threshold or 8.0)):
        score += 1.0
    if sample.ram >= 90.0:
        score += 1.0
    if net_online:
        score += 1.0
    if recovery_inflight:
        score -= 1.0
    return score


def _fallback_liveness_state(
    state: str,
    sample: _LivenessSample,
    score: float,
    in_game_for: float,
    loading_grace: float,
) -> tuple[str, str]:
    if state and state != "alive":
        return state, ""
    if in_game_for < max(30.0, float(loading_grace or 90.0)) and not sample.responsive and score <= 4.0:
        return "loading", ""
    if score >= 5.0:
        return "alive", ""
    if score >= 3.0:
        return "idle", ""
    return "suspect_frozen", ("watchdog_timeout" if sample.windows > 0 else "loading_freeze")


def assess_liveness(
    cls,
    pid: int | None,
    previous_cpu: float = 0.0,
    previous_ram_mb: float = 0.0,
    net_online: bool = True,
    recovery_inflight: bool = False,
    in_game_for: float = 0.0,
    loading_grace: float = 90.0,
    cpu_threshold: float = 0.9,
    ram_delta_threshold: float = 8.0,
) -> dict[str, Any]:
    validation = cls.validate_game_process(pid, min_ram_mb=0.0)
    if not validation.get("ok"):
        return {
            "state": "missing",
            "score": 0.0,
            "reason_key": "process_crash",
            "validation": validation,
            "cpu_delta": 0.0,
            "ram_delta": 0.0,
        }

    sample = _liveness_sample(cls, validation, previous_cpu, previous_ram_mb, pid)
    score = _liveness_score(sample, net_online, recovery_inflight, cpu_threshold, ram_delta_threshold)
    state, reason_key = _fallback_liveness_state("alive", sample, score, in_game_for, loading_grace)

    return {
        "state": state,
        "score": round(max(0.0, score), 1),
        "reason_key": reason_key,
        "validation": validation,
        "cpu_delta": round(sample.cpu_delta, 2),
        "ram_delta": round(sample.ram_delta, 1),
    }
