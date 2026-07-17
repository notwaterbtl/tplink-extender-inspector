.PHONY: doctor test compile build clean

doctor:
	python3 tplink_doctor.py

compile:
	python3 -m compileall -q .

test:
	python3 -m pytest -q

build:
	python3 -m build

clean:
	rm -rf build dist *.egg-info .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
