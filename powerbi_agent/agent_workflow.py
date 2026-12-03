"""Traceable agent planning; the deterministic bootstrap is never an agent result."""
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from .core import BuildError, read_json
from .report import DECORATIVE, SLICERS, effective_style

# The bootstrap demo's palette; an authored project must derive its own.
PRESET_CANVAS = "#F2F5F7"
PRESET_ACCENTS = {"#196A83", "#6550A3", "#215A63", "#4457A8", "#285D85"}


def design_system_errors(report):
    """The report must carry a project-derived design system and visibly group its content."""
    errors = []
    system = report.get("design_system")
    if not system:
        return ["Author report_plan.design_system (concept, derived_from, tokens, typography, grid, filter_strategy) from this project before laying out pages. See references/visual-design-system.md."]
    palette = {k: str(v).upper() for k, v in report["theme"]["palette"].items()}
    tokens = {k: str(v).upper() for k, v in system["tokens"].items()}
    if palette.get("canvas") == PRESET_CANVAS and palette.get("accent") in PRESET_ACCENTS or tokens.get("accent") in PRESET_ACCENTS and tokens.get("canvas") == PRESET_CANVAS:
        errors.append("The palette is the preset demo palette. Derive tokens from the project's brand, domain and audience.")
    themed_cards = any(entry.get("background", [{}])[0].get("show") for entry in report["theme"]["definition"].get("visualStyles", {}).get("*", {}).values())
    for page in report["pages"]:
        if page.get("hidden") or page.get("tooltip") or system.get("flat_layout_reason"):
            continue
        data = [v for v in page["visuals"] if v["type"] not in DECORATIVE and v["type"] not in SLICERS]
        if len(data) < 2:
            continue
        panels = [v for v in page["visuals"] if v.get("layer") == "background" and v["type"] in {"shape", "basicShape"}]
        def card(visual):
            authored = visual.get("container_objects", {}).get("background")
            if authored:
                return authored[0].get("properties", {}).get("show") != {"expr": {"Literal": {"Value": "false"}}}
            background = effective_style(visual, report).get("background")
            return bool(background) or background is None and themed_cards
        cards = all(card(v) for v in data)
        if not panels and not cards:
            errors.append(f"Page {page['title']}: content floats on the bare canvas. Group it with background-layer panel shapes or a card treatment (style.background), or state design_system.flat_layout_reason.")
    return errors


STAGES = ("descriptive", "diagnostic", "predictive", "prescriptive")
NARRATIVE_STAGES = {"diagnostic", "prescriptive"}
NARRATIVE_MIN_CHARS = 60  # A page heading is not a written finding.


def narrative_visual(visual):
    """Written findings on the canvas: a textbox with text, or a visual flagged as a DAX-driven narrative."""
    if visual["type"] == "textbox":
        return len(str(visual.get("text", "")).strip()) >= NARRATIVE_MIN_CHARS
    return visual.get("narrative") is True


def analytics_errors(brief, columns, report):
    """Descriptive, diagnostic, predictive and prescriptive stages must be evidenced, linked and surfaced as text."""
    errors, analytics = [], brief["analytics"]

    def evidence(stage, fields):
        for field in fields:
            if field["column"] not in columns.get(field["table"], set()):
                errors.append(f"{stage} analysis references missing source evidence: {field['table']}.{field['column']}")

    for metric in analytics["descriptive"]["metrics"]:
        evidence("Descriptive", metric["evidence"])
    ids = [d["id"] for d in analytics["diagnostic"]]
    if len(ids) != len(set(ids)):
        errors.append("Diagnostic finding IDs must be unique.")
    for finding in analytics["diagnostic"]:
        evidence("Diagnostic", finding["evidence"])
    predictive = analytics["predictive"]
    evidence("Predictive", predictive.get("evidence", []))
    for item in analytics["prescriptive"]:
        for source in item["based_on"]:
            if source == "predictive" and predictive["status"] != "forecast":
                errors.append(f"Recommendation '{item['action']}' cites a forecast, but the predictive stage is not_supported.")
            elif source != "predictive" and source not in ids:
                errors.append(f"Recommendation '{item['action']}' cites unknown diagnostic finding {source}.")
    covered = {stage for page in brief["pages"] for stage in page.get("stages", [])}
    missing = [stage for stage in STAGES if stage not in covered]
    if missing:
        errors.append(f"No report page serves the {', '.join(missing)} stage(s). Map pages to all four analytics stages; a predictive stage that is not supported is explained in text.")
    pages = {p["name"]: p for p in report["pages"]}
    for entry in brief["pages"]:
        page = pages.get(entry["page"])
        needed = NARRATIVE_STAGES.intersection(entry.get("stages", []))
        if page and needed and not any(narrative_visual(v) for v in page["visuals"]):
            errors.append(f"Page {page['title']} serves the {' and '.join(sorted(needed))} stage but has no written narrative. Add a textbox with the findings/recommendations, or a narrative-flagged visual bound to a DAX narrative measure.")
    return errors


def analysis_report(brief):
    """Render the brief's four analytics stages as a readable Markdown report."""
    analytics = brief.get("analytics")
    if not analytics:
        return None
    ref = lambda fields: ", ".join(f"`{f['table']}[{f['column']}]`" for f in fields)
    lines = ["# Analysis report", "", f"**Audience:** {brief['audience']}", "", "**Decisions supported:**", ""]
    lines += [f"- {d}" for d in brief["decisions"]]
    descriptive = analytics["descriptive"]
    lines += ["", "## 1. Descriptive: what happened", "", descriptive["summary"], "",
              "| Metric | Value | Scope | Comparison | Evidence |", "|---|---|---|---|---|"]
    lines += [f"| {m['name']} | {m['value']} | {m['scope']} | {m.get('comparison', '')} | {ref(m['evidence'])} |" for m in descriptive["metrics"]]
    lines += ["", "## 2. Diagnostic: why it happened", ""]
    for d in analytics["diagnostic"]:
        lines += [f"### {d['id']}. {d['question']}", "", d["detail"], "",
                  f"- **Drivers:** {'; '.join(d['drivers'])}", f"- **Method:** {d['method']}",
                  f"- **Confidence:** {d['confidence']}", f"- **Evidence:** {ref(d['evidence'])}"]
        lines += [f"- **Caveat:** {c}" for c in d.get("caveats", [])]
        lines.append("")
    predictive = analytics["predictive"]
    lines += ["## 3. Predictive: what is likely to happen", ""]
    if predictive["status"] == "forecast":
        lines += [f"**Method:** {predictive['method']}  ", f"**Horizon:** {predictive['horizon']}", "",
                  "| Metric | Projection | Range | Accuracy |", "|---|---|---|---|"]
        lines += [f"| {o['metric']} | {o['projection']} | {o['range']} | {o.get('accuracy', '')} |" for o in predictive["outputs"]]
        lines += ["", "**Assumptions:**", ""] + [f"- {a}" for a in predictive["assumptions"]] + ["", f"**Evidence:** {ref(predictive['evidence'])}"]
    else:
        lines += [f"No forecast is presented. {predictive['reason']}"]
        if predictive.get("data_needed"):
            lines += ["", f"**Data needed:** {predictive['data_needed']}"]
    lines += ["", "## 4. Prescriptive: what to do", ""]
    order = {"high": 0, "medium": 1, "low": 2}
    for n, r in enumerate(sorted(analytics["prescriptive"], key=lambda r: order[r["priority"]]), 1):
        lines += [f"### {n}. {r['action']}", "", r["rationale"], "",
                  f"- **Priority:** {r['priority']}", f"- **Based on:** {', '.join(r['based_on'])}",
                  f"- **Expected impact:** {r['expected_impact']}", f"- **KPI to monitor:** {r['kpi_to_monitor']}"]
        lines += [f"- **Owner:** {r['owner']}"] if r.get("owner") else []
        lines += [f"- **Confidence:** {r['confidence']}"] if r.get("confidence") else []
        lines += [f"- **Risk:** {x}" for x in r.get("risks", [])]
        lines.append("")
    if brief.get("assumptions"):
        lines += ["## Assumptions", ""] + [f"- {a}" for a in brief["assumptions"]] + [""]
    return "\n".join(lines)


def require_agent_inputs(request):
    if request.get("agent_mode", True) and not request.get("reasoning"):
        if not all(request.get(key) for key in ("analysis_brief", "model_plan", "report_plan")):
            raise BuildError("Agent mode requires analysis_brief, model_plan and report_plan authored from this dataset, or reasoning.command. Run plan to inspect data, then have your host agent author the plans. For a preset technical demo only, explicitly use --bootstrap or agent_mode:false.")


def validate_brief(brief, profiles, report):
    schema = read_json(Path(__file__).parent / "schemas/analysis-brief.json")
    errors = [f"{list(e.path)}: {e.message}" for e in Draft202012Validator(schema).iter_errors(brief)]
    if report.get("composition") == "bootstrap":
        errors.append("Preset bootstrap reports cannot be submitted as agent-authored designs. Author the report from the analytical brief.")
    if errors:
        return {"check": "agent_analysis", "status": "failed", "errors": errors}
    errors.extend(design_system_errors(report))
    columns = {p["name"]: {c["name"] for c in p["columns"]} for p in profiles}
    for grain in brief["grain"]:
        if grain["table"] not in columns:
            errors.append(f"Grain references unknown source table: {grain['table']}")
    if {g["table"] for g in brief["grain"]} != set(columns):
        errors.append("State the observed grain of every profiled source table.")
    for finding in brief["findings"]:
        for field in finding["evidence"]:
            if field["column"] not in columns.get(field["table"], set()):
                errors.append(f"Finding references missing source evidence: {field['table']}.{field['column']}")
    errors.extend(analytics_errors(brief, columns, report))
    page_names = [p["page"] for p in brief["pages"]]
    if set(page_names) != {p["name"] for p in report["pages"]} or len(page_names) != len(set(page_names)):
        errors.append("Each report page needs exactly one analysis-brief decision and justification.")
    # Catch literal duplicate analytical visuals, not valid repeated slicers/navigation.
    for page in report["pages"]:
        signatures = []
        for visual in page["visuals"]:
            if visual["type"] in {"slicer", "pageNavigator", "textbox", "actionButton", "shape", "image"}:
                continue
            import json
            signatures.append(json.dumps({key: visual.get(key) for key in ("type", "roles", "filters")}, sort_keys=True))
        if any(count > 1 for count in Counter(signatures).values()):
            errors.append(f"Page {page['title']} contains duplicate analytical visuals with identical fields and filters.")
    return {"check": "agent_analysis", "status": "failed" if errors else "passed", "errors": errors,
            "detail": "Source evidence, page decisions and the descriptive/diagnostic/predictive/prescriptive chain are traceable. This check cannot prove originality or business correctness; the host agent must review both."}
