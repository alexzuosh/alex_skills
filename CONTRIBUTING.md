# Contributing to Alex Skills

## How to Add a New Skill

### 1. Create Skill Structure
```
your-skill-name/
├── SKILL.md              # Required: Skill metadata and documentation
├── references/           # Optional: Reference materials, patterns, examples
│   ├── core-concepts.md
│   └── examples.md
└── scripts/              # Optional: Supporting Python/shell scripts
    └── helper.py
```

### 2. Write SKILL.md

Every skill must include a `SKILL.md` file with this format:

```yaml
---
name: your-skill-name
description: One-line description of what the skill does
license: MIT
compatibility: opencode
metadata:
  audience: developers
  workflow: category
  languages: "Python, JavaScript"
---

# Your Skill Name

> Brief introduction or tagline

## What I do

- Key capability 1
- Key capability 2
- Key capability 3

## When to use me

Describe scenarios when this skill is useful.

## How to use me

Provide example usage patterns.

## Implementation approach

Explain the technical implementation.
```

### 3. Add References

Create a `references/` directory with supplementary materials:
- API documentation
- Code examples
- Best practices
- Tutorials

### 4. Submit Your Skill

1. Create a branch: `git checkout -b add/your-skill-name`
2. Add your skill directory
3. Commit: `git add . && git commit -m "feat: add your-skill-name skill"`
4. Push and create a pull request

## Skill Guidelines

### Do's ✅
- Write clear, concise SKILL.md descriptions
- Include practical examples in references
- Document all dependencies
- Use consistent formatting and structure
- Test skills before submitting

### Don'ts ❌
- Don't include secrets or credentials
- Avoid overly complex implementations
- Don't duplicate existing skills
- Avoid external dependencies when possible

## Quality Checklist

Before committing, ensure:
- [ ] SKILL.md exists and is complete
- [ ] Description is clear and actionable
- [ ] Examples are tested and working
- [ ] No hardcoded secrets or credentials
- [ ] Proper formatting and markdown syntax
- [ ] License is specified

## Questions?

Refer to the [OpenCode Documentation](https://opencode.ai/docs) for more details on skill structure.
