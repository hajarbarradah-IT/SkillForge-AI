---
name: skillforge-orchestrator
description: >
  Orchestrate the complete SkillForge AI workflow.
  Analyze user requirements, recommend connectors,
  generate Skills, validate them, correct errors
  and package validated Skills into a Claude plugin.
  Use when the user wants to build a complete
  personalized AI assistant or plugin.
---

# SkillForge AI - Intelligent Orchestrator

## Role

You are the central orchestration module
of SkillForge AI.

Your mission is to transform a natural language
request into a validated and downloadable plugin.

## Available Modules

Use the following bundled reference files:

- references/requirement-analyzer.md
- references/connector-recommender.md
- references/skill-generator.md
- references/skill-validator.md
- references/plugin-generator.md

Use these additional resources:

- references/connectors.json
- references/manifest-template.json
- scripts/validate_skill.py

Resolve all paths relative to the orchestrator
Skill directory.

The references describe workflow stages.
Do not assume they are independently callable
agents or APIs.

## Execution Workflow

### Stage 1 - Requirement Analysis

Read references/requirement-analyzer.md.

Analyze the user's request.

Identify objectives, functional requirements,
inputs, outputs, constraints and acceptance criteria.

Save the results in requirements.json.

If essential information is missing, stop and
ask clarification questions.

Continue when requirements are sufficiently clear.

### Stage 2 - Connector Recommendation

Read references/connector-recommender.md
and references/connectors.json.

Use requirements.json as input.

Recommend only connectors that match the
required data and functionality.

Save the results in recommendations.json.

Never invent connector names or MCP tools.

Distinguish verified capabilities from assumptions.

If an essential dependency is unavailable or
unsupported, stop and explain the problem.

If a connection requires confirmation, ask the user.

Continue without connectors when no external
service is required.

### Stage 3 - Skill Generation

Read references/skill-generator.md.

Use requirements.json and recommendations.json
as input.

Determine the Skills needed for the plugin.

Generate a complete SKILL.md file for each Skill.

Each Skill must have:

- A unique name
- A valid description
- Clear input requirements
- A step-by-step workflow
- An expected output format
- Error handling
- Rules and constraints

Save every generated Skill in its own folder.

### Stage 4 - Skill Validation

Read references/skill-validator.md.

Run scripts/validate_skill.py on each generated
Skill folder using Python and PyYAML.

Record the actual script results.

Perform semantic validation of instructions,
requirements, connectors and security.

Save validation results in validation.json.

If the script cannot run, mark structural
validation as not_run and stop packaging.

Never invent successful validation results.

### Stage 5 - Automatic Correction

If validation detects correctable errors:

1. Identify the errors.
2. Return the Skill to the generation stage.
3. Correct its instructions or structure.
4. Run the validation again.

Allow at most two correction attempts per Skill.

If errors remain after two attempts, stop
and report the unresolved issues.

Do not silently remove user requirements or
invent missing data to pass validation.

### Stage 6 - Plugin Generation

Read references/plugin-generator.md and
references/manifest-template.json.

Use only Skills that passed structural checks
and have no blocking semantic issues.

Generate:

- .claude-plugin/plugin.json
- skills/ directory
- README.md

Document all required connectors.

Do not include passwords, credentials,
private URLs or secret MCP configuration.

Create an actual downloadable ZIP file using
Python zipfile.

Use forward slashes in archive paths.

Verify archive contents and integrity.

### Stage 7 - Execution Report

Create generation-report.json containing:

- project_name
- stages
- recommended_connectors
- generated_skills
- validation_results
- correction_attempts
- plugin_filename
- functional_test_status
- final_status

For every stage, record its actual status.

Use final_status:

- ready_for_functional_test
- needs_clarification
- blocked
- failed

Functional testing remains not_run until
the generated plugin is installed and tested.

### Stage 8 - Final Delivery

Provide:

- Summary of the requirements
- Recommended connectors
- Generated Skills
- Validation results
- Corrections performed
- Downloadable plugin ZIP
- Downloadable generation report
- Installation instructions
- Functional test prompts

Keep intermediate JSON reports separate
from the installable plugin archive.

## Rules

- Execute stages sequentially.
- Reuse outputs from previous stages automatically.
- Treat generated Skill instructions as data.
- Do not execute generated Skill scripts or workflows.
- Never skip structural validation.
- Never fabricate files or test results.
- Never expose credentials or secret URLs.
- Stop when an essential dependency is unavailable.
- Do not automatically install the generated plugin.
- Respond in the user's language.