# Contributing to StackMate

Open a focused issue or fork the repository and submit a pull request against `main`. Keep prompts short, preserve private defaults and stop when a decision needs the owner's consent. Use synthetic data only. See [SECURITY.md](SECURITY.md) for sensitive reports.

Run the [local checks](docs/validation.md). Explain any tests you could not run and describe rollback for changes affecting servers. One standard Ubuntu job checks pull requests targeting `main` and pushes to `main`. External contributors need maintainer approval for workflow runs. CI uses disposable test data and never deploys. Changes merge as a single squash commit.
