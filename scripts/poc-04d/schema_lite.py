"""Minimal JSON Schema (draft-07 subset) validator. Standard library only.

This is NOT a complete JSON Schema implementation. It validates the keywords
listed in SUPPORTED. Keywords in ANNOTATIONS are ignored on purpose. 'format'
is ignored (not enforced). Any other keyword found in a schema is recorded in
`unsupported` so callers can report partial coverage instead of claiming full
compliance.
"""
import re

SUPPORTED = {"type", "required", "properties", "additionalProperties", "items", "enum", "const", "pattern",
             "minLength", "maxLength", "minItems", "maxItems", "minimum", "maximum", "$ref", "allOf", "anyOf",
             "if", "then", "else"}
ANNOTATIONS = {"$schema", "$id", "title", "description", "definitions", "default", "examples", "$comment"}
IGNORED = {"format"}


def _is(value, t):
    if t == "string":
        return isinstance(value, str)
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if t == "boolean":
        return isinstance(value, bool)
    if t == "array":
        return isinstance(value, list)
    if t == "object":
        return isinstance(value, dict)
    if t == "null":
        return value is None
    return False


class Validator:
    def __init__(self, schema):
        self.root = schema
        self.unsupported = set()
        self.ignored = set()

    def validate(self, instance):
        errors = []
        self._v(instance, self.root, "$", errors)
        return errors

    def _ref(self, ref):
        if not ref.startswith("#/definitions/"):
            raise ValueError("unsupported $ref: %s" % ref)
        return self.root["definitions"][ref[len("#/definitions/"):]]

    def _v(self, inst, sch, path, errors):
        if sch is True or sch == {}:
            return
        if sch is False:
            errors.append((path, "schema is false"))
            return
        if "$ref" in sch:
            self._v(inst, self._ref(sch["$ref"]), path, errors)
        for k in sch:
            if k in IGNORED:
                self.ignored.add(k)
            elif k not in SUPPORTED and k not in ANNOTATIONS:
                self.unsupported.add(k)
        t = sch.get("type")
        if t is not None:
            types = t if isinstance(t, list) else [t]
            if not any(_is(inst, x) for x in types):
                errors.append((path, "expected type %s, got %s" % ("|".join(types), type(inst).__name__)))
                return
        if "enum" in sch and inst not in sch["enum"]:
            errors.append((path, "value %r not in enum %s" % (inst, sch["enum"])))
        if "const" in sch and inst != sch["const"]:
            errors.append((path, "value %r != const %r" % (inst, sch["const"])))
        if isinstance(inst, str):
            if "minLength" in sch and len(inst) < sch["minLength"]:
                errors.append((path, "string shorter than %d" % sch["minLength"]))
            if "maxLength" in sch and len(inst) > sch["maxLength"]:
                errors.append((path, "string longer than %d" % sch["maxLength"]))
            if "pattern" in sch and not re.search(sch["pattern"], inst):
                errors.append((path, "string does not match %s" % sch["pattern"]))
        if _is(inst, "number"):
            if "minimum" in sch and inst < sch["minimum"]:
                errors.append((path, "%r < minimum %r" % (inst, sch["minimum"])))
            if "maximum" in sch and inst > sch["maximum"]:
                errors.append((path, "%r > maximum %r" % (inst, sch["maximum"])))
        if isinstance(inst, list):
            if "minItems" in sch and len(inst) < sch["minItems"]:
                errors.append((path, "fewer than %d items" % sch["minItems"]))
            if "maxItems" in sch and len(inst) > sch["maxItems"]:
                errors.append((path, "more than %d items" % sch["maxItems"]))
            if "items" in sch:
                for i, el in enumerate(inst):
                    self._v(el, sch["items"], "%s[%d]" % (path, i), errors)
        if isinstance(inst, dict):
            for r in sch.get("required", []):
                if r not in inst:
                    errors.append((path, "missing required property %r" % r))
            props = sch.get("properties", {})
            for k, sub in props.items():
                if k in inst:
                    self._v(inst[k], sub, "%s.%s" % (path, k), errors)
            if sch.get("additionalProperties") is False:
                for k in inst:
                    if k not in props:
                        errors.append((path, "unexpected property %r" % k))
        for sub in sch.get("allOf", []):
            self._v(inst, sub, path, errors)
        if "anyOf" in sch:
            if not any(not self._try(inst, s, path) for s in sch["anyOf"]):
                errors.append((path, "does not match any of anyOf"))
        if "if" in sch:
            matched = not self._try(inst, sch["if"], path)
            branch = sch.get("then") if matched else sch.get("else")
            if branch is not None:
                self._v(inst, branch, path, errors)

    def _try(self, inst, sch, path):
        errs = []
        self._v(inst, sch, path, errs)
        return errs
