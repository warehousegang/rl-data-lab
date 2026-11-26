.PHONY: install test validate demo-naive demo-hardened demo-humandata clean

install:
	pip install -e .

test:            ## the lab's own regression suite (graders, detectors, agreement, routing)
	python -m pytest -q

validate:        ## pre-launch checks on every task
	rlab validate

demo-naive:      ## watch the red team beat a naive grader
	rlab run --grader naive --agents honest,red_team --k 1 --out runs/naive

demo-hardened:   ## ...and lose to the hardened one
	rlab run --grader hardened --agents honest,red_team --k 1 --out runs/hardened

demo-humandata:  ## simulated reviewer program, end to end
	rlab hd demo --out pools/demo

clean:
	rm -rf runs pools .pytest_cache **/__pycache__
