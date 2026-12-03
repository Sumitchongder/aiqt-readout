.PHONY: install test lint smoke killtest figures clean
install:
	pip install torch --index-url https://download.pytorch.org/whl/cpu
	pip install -e ".[dev,qpu]"
test:
	pytest -q
lint:
	ruff check src tests
smoke:
	aiqtr all configs/smoke.yaml
killtest:
	aiqtr all configs/burgers_1d_killtest.yaml
clean:
	rm -rf results/smoke data/*smoke* .pytest_cache
