"""Text-level checks of the workflow files. This is NOT runtime validation:
Kiro's own acceptance of the recipe (run_workflow) is NOT_PROVEN."""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
FILES = [os.path.join(ROOT, ".kiro", "workflows", "poc-04d-analysis.workflow.yaml"),
         os.path.join(ROOT, "docs", "evidence", "phase-0", "poc-04d", "poc-04d-single-model.workflow.yaml.example")]
ALLOWED_AGENTS = {"wf-planner", "wf-review-aggregator"}
FORBIDDEN = [r"git\s+(commit|push|merge|add|checkout|switch|reset|clean|branch)", r"\bgh\s+(pr|api|issue)", r"\bpush\b.*\borigin\b",
             r"create (a )?(pull request|PR)", r"/projects/sandbox", r"captureOutput", r"\.kiro/settings", r"credential|access_token|auth\.json"]


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class WorkflowStatic(unittest.TestCase):
    def test_files_exist(self):
        for f in FILES:
            self.assertTrue(os.path.getsize(f) > 0, f)

    def test_templates_use_only_declared_inputs(self):
        for f in FILES:
            t = text(f)
            declared = set(re.findall(r"^  (\w+): string$", t.split("steps:")[0], re.M))
            used = set(re.findall(r"\{\{\s*([\w.-]+)\s*\}\}", t))
            self.assertEqual(declared, {"repo_dir", "run_root", "run_id"}, f)
            self.assertTrue(used <= declared, "%s uses undeclared %s" % (f, used - declared))

    def test_agents_are_least_privilege_and_never_wf_coder(self):
        for f in FILES:
            agents = set(re.findall(r"^\s+agent: (\S+)$", text(f), re.M))
            self.assertTrue(agents and agents <= ALLOWED_AGENTS, "%s: %s" % (f, agents))

    def test_no_commit_push_pr_approval_or_fixed_paths(self):
        for f in FILES:
            t = text(f)
            for rx in FORBIDDEN:
                self.assertIsNone(re.search(rx, t, re.I), "%s matches %s" % (f, rx))
            self.assertNotIn("human-gate", t)

    def test_every_step_has_required_fields_and_unique_ids(self):
        for f in FILES:
            t = text(f)
            ids = re.findall(r"^\s+id: (\S+)$", t, re.M)
            self.assertEqual(len(ids), len(set(ids)), f)
            self.assertEqual(len(re.findall(r"type: step", t)), len(re.findall(r"^\s+agent: ", t, re.M)), f)
            self.assertEqual(len(re.findall(r"type: step", t)), len(re.findall(r"^\s+prompt: \|$", t, re.M)), f)

    def test_parallel_nodes_require_all_branches(self):
        for f in FILES:
            t = text(f)
            self.assertEqual(len(re.findall(r"type: parallel", t)), len(re.findall(r"joinPolicy: all$", t, re.M)), f)

    def test_dual_workflow_models_differ_and_aggregator_reads_files_not_outputs(self):
        t = text(FILES[0])
        self.assertEqual(set(re.findall(r"modelId: (\S+)", t)), {"claude-sonnet-4.6", "gpt-5.6-sol"})
        self.assertNotRegex(t, r"\{\{[\w-]+\.output\}\}")
        self.assertNotRegex(t, r"\{\{previous")

    def test_analysis_a_and_b_prompts_do_not_name_each_others_files(self):
        t = text(FILES[0])
        for role, other in (("analysis-a", "analysis-b-"), ("analysis-b", "analysis-a-")):
            for m in re.finditer(r"id: %s-\w+\n(?:.*\n){1,12}?(?=\s+- type|\Z)" % role, t):
                self.assertNotIn(other, m.group(0).split("prompt:")[1].split("Write only")[0])

    def test_single_model_variant_has_no_model_and_no_aggregation(self):
        t = text(FILES[1])
        self.assertIsNone(re.search(r"^\s+modelId:", t, re.M))
        self.assertNotIn("aggregate", t.replace("aggregation", ""))
        self.assertIn("--mode single", t)


if __name__ == "__main__":
    unittest.main()
