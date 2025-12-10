Results directory

- This folder stores timestamped outputs produced by the runners:
  - reverse_image_results_YYYYMMDD_HHMMSS_slug.json
  - comparison_results_YYYYMMDD_HHMMSS_slug.json
  - seller_recommendations_YYYYMMDD_HHMMSS_slug.json
- For convenience, the runners also update alias files:
  - reverse_image_results_latest.json
  - comparison_results_latest.json
  - seller_recommendations_latest.json

Notes
- The slug is generated from the image URL host and path tail to keep files sortable and contextual.
- You can safely delete old timestamped files; the alias files always reflect the most recent run.


