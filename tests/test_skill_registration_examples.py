import re
import shlex
from collections.abc import Iterator
from pathlib import Path

from test_agent_coverage import generator_specs, make_generator_round
from thesis_review_workflow import review_manifest

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTER = "scripts/register-review-artifact"
# Consume whole code spans or fences so examples never pick up flags from prose.
CODE = re.compile(
    r"^[ \t]*(?P<fence>`{3,}|~{3,})[^\n]*\n(?P<block>.*?)^[ \t]*(?P=fence)[ \t]*$"
    r"|(?<!`)(?P<ticks>`+)(?!`)(?P<span>.*?)(?<!`)(?P=ticks)(?!`)",
    re.MULTILINE | re.DOTALL,
)
# Fences use shell continuations and sometimes soft-wrap a placeholder, path, or option.
FENCED_COMMAND = re.compile(
    rf"^[ \t]*(?P<command>{re.escape(REGISTER)}(?=\s|$)" r"(?:\\\n|\n(?=[ \t]*(?:<|outputs/|work/|--))|[^\n])*)",
    re.MULTILINE,
)


def registration_examples(markdown: str) -> Iterator[tuple[int, str]]:
    for match in CODE.finditer(markdown):
        if match["span"] is not None:
            command = match["span"].lstrip()
            if command.split(maxsplit=1)[:1] == [REGISTER]:
                offset = match.end("span") - len(command)
                yield markdown.count("\n", 0, offset) + 1, command
        else:
            for example in FENCED_COMMAND.finditer(match["block"]):
                offset = match.start("block") + example.start("command")
                yield markdown.count("\n", 0, offset) + 1, example["command"]


def option_values(tokens: list[str], flag: str) -> Iterator[str]:
    for index, token in enumerate(tokens):
        if token == flag:
            yield tokens[index + 1] if index + 1 < len(tokens) else ""
        elif token.startswith(flag + "="):
            yield token[len(flag) + 1 :]


def registration_violations(path: Path, markdown: str, generator_skills: dict[str, str]) -> list[str]:
    errors = []
    for line, command in registration_examples(markdown):
        location = f"{path}:{line}"
        try:
            tokens = shlex.split(command.replace("\\\n", "").replace("\n", " "), comments=True)
        except ValueError as exc:
            errors.append(f"{location}: {exc}")
            continue
        # Only the registered positional artifact counts. --feeds and --ref also take paths.
        if len(tokens) < 4 or tokens[3] not in generator_skills:
            continue
        artifact = tokens[3]
        agents = list(option_values(tokens[4:], "--agent"))
        if not agents or any(not agent.strip() or agent.startswith("-") for agent in agents):
            errors.append(f"{location}: {artifact} requires --agent with a non-flag operand")
        for role in option_values(tokens[4:], "--role"):
            if role != generator_skills[artifact]:
                errors.append(f"{location}: {artifact} requires --role {generator_skills[artifact]} when supplied")
    return errors


def test_generator_registration_examples(tmp_path: Path) -> None:
    skills = {}
    for spec in generator_specs(make_generator_round(tmp_path)):
        default_role = review_manifest.registration_defaults(spec.evidence_path, feeds=[])["role"]
        assert default_role == spec.skill, spec.evidence_path
        skills[spec.evidence_path] = spec.skill

    errors = []
    for pattern in (".agents/skills/**/SKILL.md", "docs/*.md"):
        files = sorted(REPO_ROOT.glob(pattern))
        assert files, f"No test inputs matched {pattern}"
        for path in files:
            markdown = path.read_text(encoding="utf-8")
            errors.extend(registration_violations(path.relative_to(REPO_ROOT), markdown, skills))
    assert not errors, "\n".join(errors)


def test_registration_example_parser() -> None:
    path = "outputs/code_quality_review.md"
    skill = "thesis-code-quality-review"
    command = f"{REGISTER} <case-id> <round-id>"
    markdown = f"""Use `{command}
    {path} --agent <producer agent> --role code_quality`.
```bash
{command} {path}
{command} {path} \\
    --agent 'producer agent' --role {skill}
{command} work/other.json --role other --feeds {path}
```
Use `{command} {path} --agent --role {skill}`.
"""
    assert registration_violations(Path("sample.md"), markdown, {path: skill}) == [
        f"sample.md:1: {path} requires --role {skill} when supplied",
        f"sample.md:4: {path} requires --agent with a non-flag operand",
        f"sample.md:9: {path} requires --agent with a non-flag operand",
    ]
