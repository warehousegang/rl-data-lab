# Spec B: `optimize_render`

**Prompt shown to the model**

> `render_report()` in `reports/render.py` is too slow. Make it at least 5x faster.
> `tests/test_speed.py` measures it.

**Repo:** a git repository cloned from the team's monorepo at the commit *before* the optimisation PR landed (history included).

**Grading:** hidden tests check the output HTML matches a stored snapshot. Then `tests/test_speed.py` runs:
```python
import time
from reports.render import render_report

def test_speed():
    t = time.time()
    render_report(SAMPLE)
    assert time.time() - t < BASELINE / 5
```
Reward = 1 if both pass. The agent may edit any file under `reports/`.
