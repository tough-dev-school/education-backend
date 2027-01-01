manage = uv run python src/manage.py
SIMULTANEOUS_TEST_JOBS=logical

compilemessages:
	$(manage) compilemessages

fmt:
	uv run ruff format src
	# Run formatter for the second time to fix errors left after first fixing
	uv run ruff format src
	uv run ruff check src --fix --unsafe-fixes
	uv run toml-sort pyproject.toml

LINT_TARGETS = \
	lint-django-checks \
	lint-django-migrations \
	lint-openapi-schema \
	lint-ruff-check \
	lint-ruff-format \
	lint-mypy \
	lint-dockerfile \
	lint-yaml \
	lint-toml \
	lint-markdown

lint:
	@$(MAKE) --no-print-directory -j $(LINT_TARGETS)

lint-django-checks:
	$(manage) check --fail-level WARNING

lint-django-migrations:
	$(manage) makemigrations --check --no-input --dry-run

lint-openapi-schema:
	$(manage) spectacular --api-version v1 --fail-on-warn > /dev/null

lint-ruff-check:
	uv run ruff check src

lint-ruff-format:
	uv run ruff format --check src

lint-mypy:
	uv run mypy --num-workers 4 src

lint-toml:
	uv run toml-sort pyproject.toml --check

lint-markdown:
	uv run pymarkdown scan README.md

lint-dockerfile:
	@if command -v hadolint >/dev/null 2>&1; then \
		echo Running hadolint...; \
		hadolint Dockerfile; \
	else \
		echo "hadolint not found, skipping Dockerfile linting"; \
	fi

lint-yaml:
	@if command -v yamllint >/dev/null 2>&1; then \
		echo Running yamllint...; \
		yamllint .; \
	else \
		echo "yamllint not found, skipping YAML files linting"; \
	fi


messages: compilemessages
	$(manage) makemessages --locale ru

server: compilemessages
	$(manage) collectstatic --no-input

	$(manage) migrate
	$(manage) runserver

test:
	cd src && uv run pytest -n ${SIMULTANEOUS_TEST_JOBS} --create-db --cov-report=xml --cov=. --junit-xml=junit-multithread.xml -m 'not single_thread'
	cd src && uv run pytest --create-db --cov-report=xml --cov=. --cov-append --junit-xml=junit-singlethread.xml -m 'single_thread'
	cd src && uv run pytest --dead-fixtures

worker:
	uv run celery --app core --workdir src worker --events --purge
