## Image Search - Structured Layout

> 📚 **For detailed technical documentation**, see [TECHNICAL_DETAILS.md](./TECHNICAL_DETAILS.md) - covers step-by-step implementation, library deep-dives, and alternatives with pros/cons.

Folders
- `code/`: All Python modules and runners
  - `reverse_image_search.py`: wrapper around core search to write timestamped results
  - `image_compare.py`: pHash comparison utilities
  - `run.py`: run search (uses config URL)
  - `run_compare.py`: run comparison from latest or a given results file
  - `run_match_sellers.py`: match comparison results to sellers CSV
  - `util.py`: logging, slug/timestamp helpers, results path builders
  - `run_all.py`: orchestrates search → compare → match with delays
- `results/`: Timestamped outputs and `*_latest.json` aliases
  - `search/`, `compare/`, `match/` subfolders for each stage
- `config.py`: hardcoded URL
- `sellers_example.csv`: organization-format synthetic sellers for matching
- `requirements/requirements.txt`: dependencies for this package

Run commands

Search only:
```bash
python -m image_search.run --no-headless --wait-timeout 35 --scroll-steps 8 --scroll-pause 0.7 --max-images 100 --log-level INFO
```

Compare only:
```bash
python -m image_search.code.run_compare --results-file image_search/results/search/reverse_image_results_latest.json --top-k 3 --resolve-from-details --log-level INFO
```

Match only:
```bash
python -m image_search.code.run_match_sellers --comparison-file image_search/results/compare/comparison_results_latest.json --sellers-file image_search/sellers_example.csv --match-threshold 60 --log-level INFO
```

Orchestrate all:
```bash
python -m image_search.code.run_all --delay-seconds 2 --no-headless --log-level INFO --top-k 3 --resolve-from-details --match-threshold 60
```


