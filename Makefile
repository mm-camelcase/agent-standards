.PHONY: check test audit-self audit

check: test audit-self

test:
	python3 -m unittest discover -s tests

audit-self:
	python3 -m audit --local . --tier B --stack python --strict

audit:
	python3 -m audit
