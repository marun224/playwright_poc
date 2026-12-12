# LeaseFlow Lite — App reference (for writing tests)

## Test users
| Username | Password | Role | Can |
|---|---|---|---|
| `admin` | `admin123` | admin | everything |
| `viewer` | `viewer123` | viewer | read only — write buttons hidden, write requests → 403 |

## Data
- Start-up (empty DB): 2 users + 12 customers (2 pages of 10) + 6 vehicles. Source: `backend/app/seed.py`.
- `POST /api/test/reset` → users only, no business data. `POST /api/test/seed` → reset + sample data.
  Only when `LF_ENABLE_TEST_API=true` (the e2e server always sets it).
- Seeded VW Golf costs €30,000 → 36 months / 20,000 km = **€559.17** per month.
- Numbers: quotes `Q-00001`, contracts `C-00001` (from the database id — they restart after a reset).

## Pages and test ids
Every page has `page-title`. Flash messages: `flash-success` / `flash-error` (text in `flash-message`, close `flash-close`).
Form fields: `<field>-input` or `<field>-select`, errors `<field>-error`, summary `form-error-summary`,
buttons `save-button` / `cancel-link`. Underscores become dashes (`fuel_type` → `fuel-type-select`).

| Page | URL | Key test ids |
|---|---|---|
| Login | `/login?next=…` | `username-input`, `password-input`, `login-button`, `login-error`, `username-error`, `password-error` |
| Header | all pages | `nav-dashboard`, `nav-customers`, `nav-vehicles`, `nav-quotes`, `nav-contracts`, `user-name`, `user-role`, `logout-button` |
| Dashboard | `/` | `count-customers`, `count-vehicles`, `count-open-quotes`, `count-active-contracts`, `tile-*`, `new-quote-button` |
| Customers | `/customers?q=&page=` | `search-input`, `search-button`, `clear-search-link`, `customers-table`, `customer-row` (`data-id`), `customer-name/email/phone/city`, `edit-customer-button`, `delete-customer-button` (native `confirm()`), `quote-customer-button`, `pagination-info` ("Page 1 of 2 · 12 customers"), `pagination-next`, `pagination-prev`, `customers-empty`, `new-customer-button` |
| Customer form | `/customers/new`, `/customers/{id}/edit` | `name-input`, `email-input`, `phone-input`, `city-input` |
| Vehicles | `/vehicles?fuel_type=` | `fuel-filter` (auto-submits), `vehicles-table`, `vehicle-row`, `vehicle-make/model/year/fuel/price`, `edit-vehicle-button`, `delete-vehicle-button` (native `confirm()`), `export-csv-button` (download `vehicles.csv`), `import-csv-button`, `new-vehicle-button`, `vehicles-count`, `vehicles-empty` |
| Vehicle form | `/vehicles/new`, `/vehicles/{id}/edit` | `make-input`, `model-input`, `year-input`, `fuel-type-select`, `price-input` |
| Vehicle import | `/vehicles/import` | `file-input`, `upload-button`, `file-error`, `import-result`, `imported-count`, `import-error-count`, `import-error` |
| Quotes | `/quotes?status=` | `status-filter`, `quotes-table`, `quote-row`, `quote-number` (link), `quote-customer/vehicle/term/km/monthly`, `status-badge`, `quotes-empty` |
| New quote | `/quotes/new?customer_id=` | `customer-select`, `vehicle-select`, `term-select`, `km-input`, `save-quote-button`, errors `customer-id-error`, `vehicle-id-error`, `term-months-error`, `km-per-year-error` |
| Live preview | (on new quote) | `preview-panel`, `preview-placeholder`, `preview-loading`, `preview-error`, `preview-result`, `preview-rv`, `preview-residual`, `preview-depreciation`, `preview-interest`, `preview-service`, `preview-monthly`. Calls `POST /api/quotes/preview` 300 ms after the last change |
| Quote detail | `/quotes/{id}` | `quote-number`, `status-badge`, `quote-price`, `quote-monthly`, `quote-residual`…, `convert-button`, `view-contract-link` |
| Contracts | `/contracts?status=` | `status-filter`, `contracts-table`, `contract-row`, `contract-number`, `contract-start/end/monthly`, `contracts-empty` |
| Contract detail | `/contracts/{id}` | `terminate-button` → `<dialog>` `terminate-dialog` with `reason-input`, `reason-error`, `confirm-terminate-button`, `cancel-terminate-button`; after: `contract-terminated-on`, `contract-termination-reason` |
| Errors | any | `error-message`, `error-status`, `back-home-link` (403 / 404) |
| Health | `/health` (public) | `health-app`, `health-db` |

## Validation messages (same in pages and API)
- Customer: "Name is required", "Name must be 2-100 characters", "Email is required", "Enter a valid email address",
  "A customer with this email already exists", "Phone may contain only digits, spaces and + - ( )"
- Vehicle: "Make is required", "Model is required", "Year must be between 2000 and <next year>", "Select a fuel type",
  "Price must be greater than 0 and at most 1,000,000", "Price can have at most 2 decimals"
- Quote: "Select a customer", "Select a vehicle", "Select a term", "Km per year must be between 5,000 and 60,000"
- Contract: "Enter a termination reason"
- Conflicts (flash-error / 409): "Customer has quotes and cannot be deleted", "Vehicle is used in quotes and cannot be deleted",
  "Only open quotes can be converted", "Contract is already terminated"
- CSV import: "Choose a CSV file to upload", "CSV header must be: make,model,year,fuel_type,price",
  "The CSV file has no data rows", row errors like "Row 3: Model is required"

## JSON API (`/docs` for the live list)
Login with `POST /api/auth/login {"username","password"}` → session cookie (same as the pages).
`GET /api/auth/me`, `POST /api/auth/logout`, `GET /api/dashboard`,
`/api/customers` (GET list `?q&page&size` → `{items,total,page,size,pages}`, POST), `/api/customers/{id}` (GET, PUT, DELETE),
`/api/vehicles` (GET `?fuel_type`, POST), `/api/vehicles/{id}` (GET, PUT, DELETE),
`POST /api/quotes/preview {"price","term_months","km_per_year"}`, `/api/quotes` (GET `?status`, POST),
`GET /api/quotes/{id}` (incl. `breakdown`), `POST /api/quotes/{id}/convert`,
`/api/contracts` (GET `?status`), `GET /api/contracts/{id}`, `POST /api/contracts/{id}/terminate {"reason"}`.
Status codes: 401 not logged in · 403 viewer write · 404 · 409 rule broken · 422 `{"detail","errors":{field: message}}`.
