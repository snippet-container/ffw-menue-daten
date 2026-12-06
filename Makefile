.PHONY: check lint test validate

check lint test validate:
	./scripts/check.sh $@
