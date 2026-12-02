.DEFAULT_GOAL := help
SHELL := /bin/bash
UV := uv run
COV_MIN ?= 85
TEST_BUDGET ?= 20

.PHONY: help setup fmt lint type test lint-code lint-tests lint-style skills-lint pii-scan secrets validate \
        skills-render check eval-plugin tag mutate

help: ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

setup: ## Install with uv
	uv sync

fmt: ## Format and safe lint fixes
	$(UV) ruff format .
	$(UV) ruff check --fix .

lint: ## ruff check and format check
	$(UV) ruff check .
	$(UV) ruff format --check .

type: ## mypy strict
	$(UV) mypy

test: ## Offline tests with a coverage gate and a time budget; no sockets, no keys
	@start=$$(date +%s); \
	env -u ANTHROPIC_API_KEY -u ROUTER_API_KEY -u OPENROUTER_API_KEY -u CLAUDE_PROJECT_DIR \
	  $(UV) pytest -n auto --disable-socket --allow-unix-socket \
	  --cov --cov-report=term --cov-fail-under=$(COV_MIN) -q; rc=$$?; \
	el=$$(( $$(date +%s) - start )); echo "make test: $${el}s (budget $(TEST_BUDGET)s)"; \
	[ $$rc -eq 0 ] || exit $$rc; [ $$el -le $(TEST_BUDGET) ] || { echo "FAIL: over budget"; exit 1; }

lint-code: ## No comments in Python code
	$(UV) python -m regkit_lints.lint_code

lint-tests: ## Test determinism and requirement ids
	$(UV) python -m regkit_lints.lint_tests

lint-style: ## Simplified Technical English on every Markdown file
	$(UV) python -m regkit_lints.lint_style

skills-lint: ## Skills, agents and eval cases are consistent; regulation skills match the registry
	$(UV) python -m regkit_lints.skill_lint
	$(UV) python -m regkit_regcheck.skills

pii-scan: ## PII-shaped strings outside synthetic data (counts only)
	$(UV) python -m regkit_privacy.scan

secrets: ## gitleaks over the working tree
	@command -v gitleaks >/dev/null || { echo "secrets: gitleaks not installed, skipped"; exit 0; }; \
	gitleaks dir . --no-banner --redact

validate: ## claude plugin validate on the marketplace and on each plugin
	@command -v claude >/dev/null || { echo "validate: claude CLI missing"; exit 1; }
	claude plugin validate .
	@for p in plugins/*/; do claude plugin validate "$$p" || exit 1; done

skills-render: ## Rewrite the regulation skills from the rule registry
	$(UV) python -m regkit_regcheck.skills --write

check: lint lint-code lint-tests lint-style type test skills-lint pii-scan secrets validate ## The gate before every commit

mutate: ## Slow, not in check: mutation score of regkit_privacy
	cd plugins/pii-guard && $(UV) --project ../.. mutmut run >/dev/null
	@cd plugins/pii-guard && $(UV) --project ../.. mutmut results --all true \
	  | awk -F': ' 'NF > 1 {n++; if ($$NF == "killed") k++} END {printf "mutate: %d/%d killed (%.1f%%)\n", k, n, 100 * k / n}'

eval-plugin: ## Opt-in, uses tokens: make eval-plugin PLUGIN=reg-check TAG=smoke
	mkdir -p out/evals/$(PLUGIN)
	claude plugin eval plugins/$(PLUGIN) --tag $${TAG:-smoke} --runs $${RUNS:-1} --ablation none \
	  --concurrency 4 --max-cost-usd $${MAX_USD:-5} --no-publish \
	  --output-dir out/evals/$(PLUGIN) --json out/evals/$(PLUGIN)/result.json

tag: ## Tag every plugin at its manifest version, as <plugin>--v<version>
	@for p in plugins/*/; do n=$$(basename $$p); \
	v=$$($(UV) python -c "import json,sys;print(json.load(open(sys.argv[1]))['version'])" "$$p.claude-plugin/plugin.json"); \
	git tag -f -m "$$n $$v" "$$n--v$$v" && echo "tagged $$n--v$$v"; done
