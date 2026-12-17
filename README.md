# SciSentinel

Exploratory Python proof of concept for evidence-backed verification of scientific software maintenance. It distinguishes fault-enforcing tests, genuine regressions, authorised specification migration, unchanged behaviour and unresolved conflicts.

## Run

Python 3.11+ on CPU. Reference environment used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0.

```sh
python -m venv .venv
# Activate the environment, then:
python -m pip install -r requirements.txt
python SciSentinel_pilot.py --test
python SciSentinel_pilot.py
python SciSentinel_pilot.py --json > reproduced_results.json
```

## Evidence and scope

The pilot replays reported faulty outputs from [SciPy #18511](https://github.com/scipy/scipy/issues/18511), [#20797](https://github.com/scipy/scipy/issues/20797) and [#10317](https://github.com/scipy/scipy/issues/10317), evaluates current SciPy outputs, and uses [NumPy's documented complex sign specification change](https://numpy.org/doc/stable/reference/generated/numpy.sign.html). Historical binaries were not executed. Assertions are authored fixtures, not model-generated tests. All reference computations are input-specific; labels and gate rules were designed together. The pilot is not an independently validated model or general bug detector.

The archived results report 15/15 gate classifications, 6/15 conventional regression classifications, 13/15 reference-only classifications; 0 gate, 8 blind-update and 1 reference-only unsupported correction suggestions. Four unit tests passed. These are controlled feasibility results, not externally validated performance.

## Development roadmap

- External JSON evidence manifests and explicit provenance, applicability and approvals.
- Isolated execution of historical revision pairs; genuine AI-generated tests and independent adjudication.
- Pytest integration, human-reviewed test patch suggestions, equivalent-evidence baselines and held-out evaluation.
- Release original code and artifacts under approved open licences; respect third-party licences.

No model, paid API, GPU, proprietary dataset, or external network access is required to run the current pilot after installing dependencies. This repository is a standalone research-software project.
