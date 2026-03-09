# Task: Example — add a CSS rule
File: frontend/src/App.css
Action: append

## Context
/* existing App.css ends here — last rule is @media tablet block */

## Instructions
Add a CSS class `.highlight-box` with a gold left border (3px solid #9A7B3A),
padding 0.75rem 1rem, background #FDFAF3, and border-radius 4px.

---
# Actions reference:
#   append  — qwen3 output is appended to end of file
#   replace — qwen3 outputs <<<OLD>>> / <<<NEW>>> / <<<END>>> blocks applied as substitutions
#   rewrite — qwen3 outputs the complete new file (use sparingly for large files)
#
# Run:
#   python run.py dev tasks/this_file.md
#   python run.py dev tasks/this_file.md --dry-run
