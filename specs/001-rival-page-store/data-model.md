# Data Model: Rival Page Store

A snapshot is a folder: `store/live-<UTC time>/` or `store/capture-<date>/`. Its `index.csv` has one row
per link. Later stages read this file.

| Column | Meaning | Rule |
|---|---|---|
| `link_id` | ID from the links list | Unique, never blank |
| `rival` | `walmart` or `target` | Blank if the link is to neither |
| `item_number` | The retailer's own item number, from the link | Blank if the link has none |
| `product` | The Amazon product we expect the page to sell | Blank if the list has none, and then the page can't be checked |
| `url` | The rival link | Blank only if the list had none |
| `status` | `saved` or `failed` | Only `saved` rows may be used; `failed` is a hold |
| `reason` | Why it failed | Required when `failed` |
| `page_file` | Path of the copy, inside the snapshot | Required when `saved`; kept for error pages too |
| `saved_at` | When the page was captured, in UTC | For a failed row with no copy, when the row was written |
| `http_status` | Status from the rival's site | Blank if unknown |
| `attempts` | Number of tries | 0 if never fetched |
| `sha256` | Fingerprint of the copy | Required when `page_file` is set |
