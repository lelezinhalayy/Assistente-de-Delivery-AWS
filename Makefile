PYTHON ?= python3

.PHONY: install test build validate deploy local-create clean

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

test:
	$(PYTHON) -m pytest

build:
	sam build

validate:
	sam validate --lint

deploy:
	sam deploy --guided

local-create:
	sam local invoke SubmitOrderFunction --event events/create-order.json

clean:
	find .aws-sam -type d -prune -exec rm -rf {} + 2>/dev/null || true
