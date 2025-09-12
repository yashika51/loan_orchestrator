.PHONY: lint fmt test

# Format code with black
black:
	black .

# Run tests with pytest
test:
	pytest -q --disable-warnings --maxfail=1