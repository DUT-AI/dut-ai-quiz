# Migrate current Quiz storage to lms-dev

Scope: the currently configured source bucket (hackathon) only. The script does not
access minio.dutai.site, modify the database, or delete source objects.

## Configuration

Copy `.env.s3-target.example` to `.env.s3-target.local` and fill destination credentials.
Files matching `*.local` are ignored. Destination: https://s3.dutai.io.vn, bucket
`lms-dev`, region `us-east-1`, path-style addressing and SigV4.

- `S3_TIERED_KEYS=true`: image extensions use `ssd/<key>`; documents, notebooks,
  archives, datasets, scripts, models and other files use `hdd/<key>`.
  Existing explicit tier prefixes are preserved.
- `S3_REQUEST_CHECKSUM_CALCULATION=when_required` and
  `S3_RESPONSE_CHECKSUM_VALIDATION=when_required`: gateway compatibility.
- `S3_IMAGE_PROXY_BASE_URL=/api/v1/uploads/images`: authenticated private image access.

Back up the original `.env` as `.env.s3-source.local` before cutover. After cutover,
`.env` contains destination settings; always pass the separate source file on reruns.

## Run from the repository root

```powershell
# Inventory only; no writes.
uv run python -m scripts.migrate_s3 --source-env .env.s3-source.local --target-env .env.s3-target.local

# Copy missing objects and verify all objects.
uv run python -m scripts.migrate_s3 --source-env .env.s3-source.local --target-env .env.s3-target.local --apply
```

Before the first cutover, `--source-env .env` is also valid. JSON reports are written
under `output/s3-migration/`, containing key mappings, byte counts, SHA-256 and per-file
status, without credentials.

The script preserves content type, metadata and HTTP content headers. It reads the
full destination back and compares SHA-256 with the source. Matching existing files
are verified without re-upload. Conflicting files fail without replacement.
Conditional PUT prevents overwriting an object created concurrently. Objects larger
than the script's 5 GiB single-PUT limit fail explicitly.

`complete=true` requires successful verification of every object and an unchanged
source key/ETag inventory. Stop writers to the source during cutover; rerun if the
source changes before switching application configuration.

## Application cutover

After verification, update the `S3_*` variables in `.env` using the target settings.
Keep database, Redis and other service settings unchanged. Keep `S3_TIERED_KEYS=true`
so adapters map existing logical database keys to physical tier prefixes without
rewriting the database. Update `PDF_UPLOAD_BUCKET` if set. Rebuild/restart the API
and every worker to pick up both code and configuration.

The bucket remains private. The image endpoint requires authentication and only reads
`uploads/` or `ssd/uploads/`, up to 12 MiB. It cannot serve document/archive namespaces.
Image upload responses contain stable relative Quiz API URLs; PDF rendering reads
these images through the storage adapter. Documents and archives use presigned GET.
The migration script never changes bucket policy or CORS.

Storage downloads use the SDK's streaming GetObject API, close responses, and reject
incomplete bodies. Hackathon downloads write a temporary file and replace the target
only after a complete download. This avoids the gateway incompatibility observed with
the transfer manager's HEAD/conditional GET requests.

## Local verification result

- Source: 15 objects, 933634 bytes, copied to `lms-dev/hdd/homeworks/`.
- Migration rerun: 15 verified_existing, matching SHA-256, unchanged source inventory.
- Local `.env` now points to the destination; source settings remain backed up.
- API and three Docker workers rebuilt/recreated; database and Redis remain unchanged.
- Chromium: API presign, direct image/ZIP upload with CORS, matching ZIP download,
  and private image display passed.
- Guest image access returns 401; archive access through the image route returns 404.
- Homework worker read passed. Hackathon worker archive read and CSV write/read passed.
- 48 targeted tests passed. Ruff, Pyright using `--project pyproject.toml`, and frontend
  type-check passed. Frontend lint passed with three existing img-element warnings.
- Default Pyright uses `pyrightconfig.json`, including all tests, and still reports
  errors; this is not a claim that the entire repository passes that configuration.

Reports/screenshots are in ignored `output/s3-migration/`. Temporary QA objects were
removed. Source objects and database data were preserved. No access to minio.dutai.site.
No bucket policy or CORS changes were needed. Earlier Python-tool 403 responses were
Cloudflare responses for those tool requests; real browser upload/download passed.

Local Docker services use ignored `tmp/s3-runtime.override.yml` to preserve the `.env`
database, Redis DB 1, and API port 8000. To recreate these local services:

```powershell
docker compose -f docker-compose.yml -f tmp/s3-runtime.override.yml up -d --no-deps api worker-evaluate-homework worker-hackathon worker-lesson-index
```

Deployment elsewhere requires updating that environment's own S3 settings and rebuilding
or restarting its API/workers. Local `.env` changes do not update other servers.
Never commit credentials. Keep the old storage and source configuration until the
administrator confirms it can be retired. Other storage URLs and database keys absent
from this source bucket are outside this migration's scope.

## Manual upload and final recheck

The existing manual uploader uses the same tier mapping as API and worker adapters:

```powershell
uv run python -m scripts.minio_upload ./data.csv hackathons/demo/data.csv
```

With `S3_TIERED_KEYS=true`, this example writes `hdd/hackathons/demo/data.csv`.
Image keys use `ssd/`; existing explicit tier prefixes are preserved. Upload
confirmation uses GetObject metadata because the gateway can reject HEAD requests.

The latest read-only source/destination comparison verified all 15 objects, 933634
bytes, matching SHA-256 and metadata, with an unchanged source inventory. Configurations
matched in both local env files and all four running API/worker containers. New
Chromium upload/download, private-image access checks, worker read/write, and manual
CSV upload/read-back passed. All 38 S3-specific regression tests passed. Four owned QA
objects were removed afterwards. See `output/s3-migration/recheck-summary.json` and
`migration-result.json` (`latest_recheck`). These results concern the local development
runtime; deployment to other servers remains a separate step.
