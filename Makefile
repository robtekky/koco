.PHONY: test lint format-check check

test:
	python -m unittest discover -s . -p 'test_*.py' -v

lint:
	ruff check .

format-check:
	ruff format --check .

check: test lint format-check
