.PHONY: test lint format-check type-check check zip

test:
	python -m unittest discover -s . -p 'test_*.py' -v

lint:
	ruff check .

format-check:
	ruff format --check .

type-check:
	pyright

check: test lint format-check type-check

zip:
	rm -f koreader_collections.zip
	zip -r koreader_collections.zip \
		*.py \
		pyproject.toml \
		plugin-import-name-koreader_collections.txt \
		README.md \
		images/icon.png
