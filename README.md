flow_example
============

*This is an example plugin and conversation flow for [errbot](https://errbot.io/)
implementing a polling feature.*


Installation
------------

### Using Errbot's `!repos install`

Execute `!repos install errbotio/flow_example`.

### Using `pip` (entry point package)

```bash
pip install git+https://github.com/errbotio/flow_example.git
```

Errbot will automatically discover both the plugin and its flow via the `errbot.plugins` entry point.


Usage
-----

Execute `!help Poll` to get an overview of available commands, or `!flows list` to see available flows.

### Examples

Create, populate, and run a poll interactively (auto-triggering the `poll_setup` flow):

```text
!poll new Favorite language
!poll addoption Python
!poll addoption Rust
!poll start Favorite language
!poll vote 1
!poll show
!poll stop
```

Or start the flow manually with a pre-populated title using `!flows start`:

```text
!flows start poll_setup {"title": "Lunch"}
```

Inspect the structure of the flow:

```text
!flows show poll_setup
```


Testing & Development
---------------------

Requires Python 3.12 or newer.

1. Create a virtual environment and install the plugin with development dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ".[dev]"
   ```

2. Run the test suite:

   ```bash
   pytest -v
   ```

3. Run linting, import sorting, and formatting checks (or install the git pre-commit hook):

   ```bash
   ruff check .
   ruff format --check .
   ```

   To run checks automatically before every commit:

   ```bash
   pre-commit install
   pre-commit run --all-files
   ```
