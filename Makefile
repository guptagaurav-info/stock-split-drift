.PHONY: ingest run test
ingest:
	python -m ssd.ingest
run:
	python -m ssd.pipeline
test:
	python -m pytest -q tests
