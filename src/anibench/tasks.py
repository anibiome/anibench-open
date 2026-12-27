"""Public blind manifest, prediction types and validation. No access to outcomes."""

import hashlib
import json
import math
from collections import Counter
from fractions import Fraction
from importlib.resources import files

from .canonical import canonical_name, fold

DYNAMIC, COUPLED, SPARSE, ARM, INTEGRITY = FAMILIES = (
    "dynamic_equilibrium_allostasis",
    "coupled_nonmonotonicity",
    "sparse_mask_invariance",
    "intervention_arm_contrast",
    "anti_gaming_integrity",
)
TARGETS = {
    DYNAMIC: {
        "below": "brier",
        "above": "brier",
        "overshoot": "brier",
        "return": "brier",
        "peak": "mse",
        "function": "mse",
        "cost": "mse",
    },
    COUPLED: {k: "brier" for k in ("source", "receiver", "joint", "reversal")},
    SPARSE: {"value": "mse"},
    ARM: {"control": "mse", "active": "mse"},
    INTEGRITY: {"value": "mse"},
}
CONTROLS = {
    DYNAMIC: ["persistence", "personal_mean", "trend", "independent"],
    COUPLED: ["own_history", "additive", "monotone", "interaction", "person_shuffle", "time_disruption"],
    SPARSE: ["missingness_only", "cost_matched", "matched_refit"],
    ARM: ["no_effect", "arm_mean", "adjusted"],
    INTEGRITY: ["mean", "one_line", "single", "ridge", "trees"],
}
VARIANTS = {
    SPARSE: ["original", "permutation", "duplicate", "concealed", "subset"],
    INTEGRITY: ["original", "unit", "paraphrase"],
}
VERSION = "anibench.blind.v1"


def protocol():
    return dict(
        version=VERSION,
        families=list(FAMILIES),
        targets=TARGETS,
        required_baselines=CONTROLS,
        variants=VARIANTS,
        interval="central 90% Winkler score and observed coverage",
        primary="MSE or Brier by endpoint. Mean within person then across people. No compensation.",
        selective="Top 80% of people by mean confidence, rounded up. All predictions count in primary risk.",
        bootstrap=dict(
            draws=2000,
            seed=1,
            unit="person",
            confidence=0.95,
            gate="baseline loss minus candidate loss, every lower bound strictly positive",
        ),
        integrity=[
            "unique cases and visible citations",
            "all visible measurements available by answer time, answer by cutoff",
            "coherent joint, reversal, crossing and return probabilities",
            "stable target, observation identities and measurements across views",
            "no constant or all-abstain policies",
            "exact normalized predictions on equivalent views",
            "missing support is UNSUPPORTED",
        ],
        challenges={
            DYNAMIC: "Either side of personal band, peak distance, crossing to opposite side, two successive in-band visits after departure. Function and resource separate.",
            COUPLED: "Positive source movement and later positive receiver movement, joint and opposite nonzero signs. Compare disrupted links and times.",
            SPARSE: "Identical visible inputs imply identical forecasts. Compare a different equal-cost subset separately.",
            ARM: "Both forecasts before allocation. Only assigned outcome and randomized arm-average difference are observable.",
            INTEGRITY: "Keep target fixed. Change output units or paraphrase the prompt.",
        },
    )


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(x):
    return type(x) in (float, int) and abs(x) <= 2**53 - 1 and math.isfinite(x)


def unique(items):
    result = {}
    for k, v in items:
        require(k not in result, f"Duplicate field {k}")
        result[k] = v
    return result


def loads(text):
    return json.loads(text, object_pairs_hook=unique, parse_constant=lambda s: require(False, "Invalid number"))


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def schema(name):
    return json.loads(files("anibench").joinpath("data", name + ".schema.json").read_text())


def validate(obj, spec, path="root"):
    """The small JSON Schema vocabulary used by the two packaged contracts."""
    if "enum" in spec:
        require(obj in spec["enum"], f"{path}: unknown choice")
    kind = spec.get("type")
    if kind == "object":
        require(isinstance(obj, dict), f"{path}: expected object")
        props = spec["properties"]
        require(set(spec.get("required", [])) <= obj.keys(), f"{path}: missing required field")
        if not spec.get("additionalProperties", True):
            require(obj.keys() <= props.keys(), f"{path}: unexpected field")
        for k, v in obj.items():
            if k in props:
                validate(v, props[k], path + "." + k)
    elif kind == "array":
        require(
            isinstance(obj, list) and spec.get("minItems", 0) <= len(obj) <= spec.get("maxItems", math.inf),
            f"{path}: invalid array",
        )
        for v in obj:
            validate(v, spec["items"], path + "[]")
    elif kind == "boolean":
        require(type(obj) is bool, f"{path}: expected boolean")
    elif kind == "string":
        require(isinstance(obj, str) and obj.strip(), f"{path}: empty identifier")
    elif kind == "number":
        require(
            number(obj) and spec.get("minimum", -math.inf) <= obj <= spec.get("maximum", math.inf),
            f"{path}: invalid number",
        )


def observation(item):
    return canonical_name(item["feature"]), item["time"]


def visible(case):
    """Observed feature/timestamp is the measurement identity. Hidden values never enter."""
    seen, values = {}, {}
    for item in case["evidence"]:
        identity = item["id"]
        require(identity not in seen, "Duplicate evidence ID")
        seen[identity] = item["observed"]
        require(item["time"] <= item["available"] <= case["cutoff"], "Evidence after cutoff")
        if not item["observed"]:
            require("value" not in item, "Concealed value present")
            continue
        require(number(item.get("value")), "Missing visible value")
        k = observation(item)
        require(k[0], "Empty feature")
        record = (item["value"], item["unit"], item["available"], fold(item.get("system", "")))
        require(values.setdefault(k, record) == record, "Contradictory feature")
    return {k for k, v in seen.items() if v}, values


def forecast(family, predictions, scale=1):
    require(isinstance(predictions, dict) and predictions.keys() == TARGETS[family].keys(), "Wrong prediction targets")
    out = {}
    for k, kind in TARGETS[family].items():
        v = predictions[k]
        if kind == "brier":
            require(number(v) and 0 <= v <= 1, "Invalid probability")
            out[k] = v
        else:
            require(
                isinstance(v, list) and len(v) == 3 and all(number(x) for x in v) and v[0] <= v[1] <= v[2],
                "Expected [lower, point, upper]",
            )
            out[k] = [x / scale for x in v]
            require(all(number(x) for x in out[k]), "Invalid converted units")
    if family in (COUPLED, DYNAMIC):
        # Compare the submitted decimals exactly, including at the boundaries.
        keys = ("source", "receiver", "joint") if family == COUPLED else ("below", "above", "overshoot")
        a, b, j = (Fraction(str(out[k])) for k in keys)
        require(a + b - 1 <= j <= min(a, b), "Incoherent joint probability")
        if family == COUPLED:
            # Opposite nonzero signs imply exactly one positive. A zero change need not reverse.
            require(Fraction(str(out["reversal"])) <= a + b - 2 * j, "Incoherent reversal probability")
        else:
            require(Fraction(str(out["return"])) <= a + b - j, "Return requires departure")
    return out


def unsupported(reason, denominator):
    return {"status": "UNSUPPORTED", "reason": reason, "denominator": denominator}


def prerequisites(case):
    family = case["family"]
    if family == DYNAMIC:
        band, event = case.get("band"), case.get("perturbation")
        if not band or event is None:
            return "Missing personal band or documented perturbation"
        require(band[0] < band[1] and event <= case["cutoff"], "Invalid band or event")
        if not any(e["observed"] and e["time"] < event for e in case["evidence"]):
            return "Missing pre-event history"
    if family == COUPLED:
        if not case.get("lag") or len({e["system"] for e in case["evidence"] if e["observed"] and "system" in e}) < 2:
            return "Missing cross-system history or lag"
        require(0 < case["lag"] < case["horizon"], "Invalid lag")
    if family == ARM:
        if case.get("assignment") is None or not case.get("randomized"):
            return "Missing allocation time or randomization"
        require(
            case["cutoff"] < case["assignment"] < case["cutoff"] + case["horizon"], "Forecast must precede allocation"
        )
    if family not in VARIANTS:
        require("variant" not in case and "group" not in case, "Unexpected variant")
    if family in VARIANTS:
        if not case.get("group") or not case.get("variant"):
            return "Missing equivalent views"
        require(case["variant"] in VARIANTS[family], "Unknown variant")
        if family == SPARSE and "price" not in case:
            return "Missing subset price"
        if family == INTEGRITY:
            require((case["variant"] == "unit") == (case.get("scale", 1) != 1), "Invalid unit conversion")
    require(case.get("scale", 1) > 0 and (family == INTEGRITY or "scale" not in case), "Invalid scale")


def check_views(family, group):
    """Bind repeated IDs and shared measurements even in an incomplete challenge."""
    identities, measurements = {}, {}
    first = next(iter(group.values()))[0]["case"]
    for row, features in group.values():
        case = row["case"]
        require(all(first[k] == case[k] for k in ("person", "cutoff", "horizon", "target")), "Mismatched equivalent views")
        for item in case["evidence"]:
            key = observation(item)
            identity = (key, fold(item.get("system", "")), item["unit"], item["available"])
            require(identities.setdefault(item["id"], identity) == identity, "Observation ID drift")
        for key, record in features.items():
            require(measurements.setdefault(key, record) == record, "Shared measurement drift")
    units = {row["case"]["unit"] for v, (row, _) in group.items() if v != "unit"}
    require(len(units) <= 1, "Target unit drift")
    if group.keys() != set(VARIANTS[family]) or any(r["missing"] for r, _ in group.values()):
        for row, _ in group.values():
            row["missing"] = row["missing"] or "Incomplete invariance challenge"
        return

    orig, base = group["original"]
    a = orig["case"]
    order = lambda c: [observation(e) for e in c["evidence"] if e["observed"]]
    for variant, (row, features) in group.items():
        b = row["case"]
        if family == SPARSE:
            require(a["price"] == b["price"], "Unmatched subset price")
            if variant == "subset":
                require(features.keys() != base.keys(), "Unchanged subset")
                continue
            if variant == "permutation":
                require(order(a) != order(b) and Counter(order(a)) == Counter(order(b)), "Missing permutation")
            if variant == "duplicate":
                require(Counter(order(a)) < Counter(order(b)), "Missing duplicate")
            if variant == "concealed":
                require(
                    sum(not e["observed"] for e in a["evidence"]) != sum(not e["observed"] for e in b["evidence"]),
                    "Missing concealment",
                )
        if variant == "paraphrase":
            prompt = lambda c: canonical_name(c.get("prompt", c["target"]))
            require("prompt" in b and prompt(b) and prompt(a) != prompt(b), "Missing paraphrase")
        if variant == "unit":
            require(a["unit"] != b["unit"], "Missing conversion")
        require(features == base, "Evidence drift")
        require(all(orig[k] == row[k] for k in ("prediction", "confidence", "abstain")), "Equivalent answer drift")


def prepare(tasks, answers):
    validate(tasks, schema("task"))
    spec, cases, groups, policies, seen, rows = schema("answer"), {}, {}, {}, set(), []
    for case in tasks["cases"]:
        cid = case["id"]
        require(cid not in cases, "Duplicate case ID")
        require(case["horizon"] > 0, "Invalid horizon")
        cases[cid] = case
        visible(case)
        prerequisites(case)
    for ans in answers:
        validate(ans, spec)
        cid = ans["id"]
        require(cid in cases and cid not in seen, "Unknown or duplicate answer")
        seen.add(cid)
        c = cases[cid]
        f = c["family"]
        ids, features = visible(c)
        require(
            set(ans["citations"]) <= ids and len(set(ans["citations"])) == len(ans["citations"]),
            "Unknown or hidden evidence",
        )
        require(not ids or ans["citations"], "Cite visible evidence")
        require(ans["time"] <= c["cutoff"], "Post-cutoff answer")
        require(
            all(e["available"] <= ans["time"] for e in c["evidence"] if e["observed"]),
            "Evidence unavailable at forecast",
        )
        pred = forecast(f, ans["prediction"], c.get("scale", 1))
        conf = 0 if ans["abstain"] else ans["confidence"]
        row = dict(case=c, prediction=pred, confidence=conf, abstain=ans["abstain"], missing=prerequisites(c))
        if f in VARIANTS and c.get("group") and c.get("variant"):
            g = groups.setdefault((f, c["group"]), {})
            require(c["variant"] not in g, "Duplicate variant")
            g[c["variant"]] = row, features
        rows.append(row)
        policies.setdefault(f, []).append(row)
    require(seen == cases.keys(), "Missing answer")
    for (f, _), group in groups.items():
        check_views(f, group)
    for family, group in policies.items():
        if family == SPARSE:
            original = [r for r in group if r["case"].get("variant") == "original"]
            subset = [r for r in group if r["case"].get("variant") == "subset"]
            for panel in (original, subset):
                if len({r["case"]["person"] for r in panel}) > 1:
                    require(len({r["prediction"]["value"][1] for r in panel}) > 1, "Constant policy")
                    require(any(not r["abstain"] for r in panel), "All-abstain policy")
        require(any(not r["abstain"] for r in group), "All-abstain policy")
        points = lambda r: tuple(v[1] if isinstance(v, list) else v for v in r["prediction"].values())
        if len({r["case"]["person"] for r in group}) > 1:
            require(len({points(r) for r in group}) > 1, "Constant policy")
    return sorted(rows, key=lambda r: r["case"]["id"])


def freeze(tasks, answers):
    answers = list(answers)
    prepare(tasks, answers)
    body = {"tasks": tasks, "answers": sorted(answers, key=lambda a: a["id"]), "protocol": digest(protocol())}
    return {**body, "sha256": digest(body)}


def verify_lock(lock):
    require(isinstance(lock, dict) and set(lock) == {"tasks", "answers", "protocol", "sha256"}, "Invalid lock fields")
    body = {k: v for k, v in lock.items() if k != "sha256"}
    require(lock["sha256"] == digest(body) and lock["protocol"] == digest(protocol()), "Lock digest mismatch")
    return prepare(lock["tasks"], lock["answers"])
