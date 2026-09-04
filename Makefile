.PHONY: test lint format-check type-check check zip

test:
	python -m unittest discover -s . -p 'test_*.py' -v

lint:
	ruff check .

format-check:
	ruff format --check .

type-check:
	pyright

coverage:
	coverage erase
	coverage run -m unittest discover -s . -p 'test_*.py'
	coverage report -m

check: test lint format-check type-check coverage

zip:
	rm -f calibre-koreader-collections.zip
	zip -r calibre-koreader-collections.zip \
		*.py \
		plugin-import-name-koreader_collections.txt \
		images/icon.png

