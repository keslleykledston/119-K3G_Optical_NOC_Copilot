from __future__ import annotations

from typing import Any

from llm_client.prompts import normalize_locale

_FALLBACK = {
    "pt-BR": {
        "notice": "IA indisponível. Use correlação, runbook e evidências existentes.",
        "incident": "Incidente: {title} ({status}).",
        "correlation": "Correlação {ctype} ({conf}% confidence).",
        "alarm": "Alarme: {name}.",
        "timeline": "Consultar timeline e alarmes vinculados no dashboard.",
        "runbook": "Executar runbook {code}.",
        "runbook_recommended": "Runbook recomendado: {code}.",
        "review": "Revisar correlações e event groups no dashboard.",
        "follow_runbook": "Seguir runbook recomendado se disponível.",
    },
    "en-US": {
        "notice": "AI unavailable. Use correlation, runbook, and existing evidence.",
        "incident": "Incident: {title} ({status}).",
        "correlation": "Correlation {ctype} ({conf}% confidence).",
        "alarm": "Alarm: {name}.",
        "timeline": "Review timeline and linked alarms in the dashboard.",
        "runbook": "Execute runbook {code}.",
        "runbook_recommended": "Recommended runbook: {code}.",
        "review": "Review correlations and event groups in the dashboard.",
        "follow_runbook": "Follow the recommended runbook if available.",
    },
    "es-ES": {
        "notice": "IA no disponible. Use correlación, runbook y evidencias existentes.",
        "incident": "Incidente: {title} ({status}).",
        "correlation": "Correlación {ctype} ({conf}% confidence).",
        "alarm": "Alarma: {name}.",
        "timeline": "Consultar timeline y alarmas vinculadas en el dashboard.",
        "runbook": "Ejecutar runbook {code}.",
        "runbook_recommended": "Runbook recomendado: {code}.",
        "review": "Revisar correlaciones y event groups en el dashboard.",
        "follow_runbook": "Seguir el runbook recomendado si está disponible.",
    },
}


def _t(locale: str | None, key: str, **kwargs: Any) -> str:
    return _FALLBACK[normalize_locale(locale)][key].format(**kwargs)


def build_fallback_report(
    report_type: str,
    context: dict[str, Any],
    sources_used: list[str],
    locale: str | None = None,
) -> dict[str, Any]:
    notice = _t(locale, "notice")
    summary = notice
    analysis_parts = [notice]
    actions: list[str] = []

    dwdm_narrative = context.get("dwdm_narrative")
    if dwdm_narrative:
        analysis_parts.append(str(dwdm_narrative))

    incident = context.get("incident")
    if incident:
        title = incident.get("title") if isinstance(incident, dict) else getattr(incident, "title", "")
        status = incident.get("status") if isinstance(incident, dict) else getattr(incident, "status", "")
        summary = f"{notice} {_t(locale, 'incident', title=title, status=status)}"
        if dwdm_narrative:
            summary = f"{summary}\n\n{dwdm_narrative}"
        actions.append(_t(locale, "timeline"))
        runbook = context.get("recommended_runbook")
        if runbook:
            code = runbook.get("code") if isinstance(runbook, dict) else None
            if code:
                actions.append(_t(locale, "runbook", code=code))

    correlation = context.get("correlation_result") or context.get("correlation")
    if correlation:
        ctype = correlation.get("correlation_type", "UNKNOWN")
        conf = correlation.get("confidence", 0)
        summary = f"{notice} {_t(locale, 'correlation', ctype=ctype, conf=conf)}"
        rb = correlation.get("recommended_runbook_code")
        if rb:
            actions.append(_t(locale, "runbook_recommended", code=rb))

    alarm = context.get("alarm")
    if alarm and not incident:
        name = alarm.get("alarm_name") if isinstance(alarm, dict) else getattr(alarm, "alarm_name", "")
        summary = f"{notice} {_t(locale, 'alarm', name=name)}"

    if not actions:
        actions = [_t(locale, "review"), _t(locale, "follow_runbook")]

    return {
        "summary": summary,
        "analysis": "\n".join(analysis_parts),
        "recommended_actions": "\n".join(f"- {a}" for a in actions),
        "confidence": 0.0,
        "evidence_json": {"fallback": True, "notice": notice},
        "sources_used": sources_used,
        "llm_used": False,
        "model": "deterministic-fallback",
    }
