# eBay Listing Automation Service

Automate your eBay listings with scheduled price/inventory updates, automatic re-listing, and bulk management capabilities.

## Features

- 🔄 **Automated Price & Inventory Updates** - Keep your listings current with scheduled updates
- 🔁 **Auto Re-listing** - Automatically re-list ended items
- 📊 **Bulk Management** - Manage multiple listings via CSV import/export
- 🌐 **Web API** - RESTful API for programmatic control
- ⏰ **Scheduled Jobs** - Set it and forget it with configurable schedules
- 💾 **Database Tracking** - Keep history of all changes and updates

## Prerequisites

- Python 3.9 or higher
- eBay Developer Account with API credentials

## Getting eBay API Credentials

1. Go to [eBay Developers Program](https://developer.ebay.com)
2. Sign in or create an account
3. Navigate to "My Account" → "Application Keys"
4. Create a new application (choose "Production" for live listings)
5. Note down your:
   - App ID (Client ID)
   - Dev ID
   - Cert ID (Client Secret)

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd namebench
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your eBay API credentials
   ```

5. **Initialize the database**
   ```bash
   python -m app.init_db
   ```

## Configuration

Edit the `.env` file with your settings:

```env
# eBay API credentials from developer.ebay.com
EBAY_APP_ID=your_app_id_here
EBAY_CERT_ID=your_cert_id_here
EBAY_DEV_ID=your_dev_id_here

# Start with SANDBOX for testing, switch to PRODUCTION when ready
EBAY_ENVIRONMENT=SANDBOX

# Schedule format: minute hour day month day_of_week
UPDATE_SCHEDULE=0 2 * * *    # 2 AM daily
RELIST_SCHEDULE=0 3 * * *    # 3 AM daily
```

## Usage

### Starting the Service

```bash
# Run the web API and scheduler
python -m app.main
```

The API will be available at `http://localhost:8000`

### Web API Endpoints

#### Health Check
```bash
GET /health
```

#### List All Tracked Listings
```bash
GET /api/listings
```

#### Add a Listing to Track
```bash
POST /api/listings
Content-Type: application/json

{
  "listing_id": "123456789",
  "auto_update_price": true,
  "auto_update_inventory": true,
  "auto_relist": true,
  "target_price": 29.99,
  "target_quantity": 10
}
```

#### Update a Listing
```bash
PUT /api/listings/{listing_id}
Content-Type: application/json

{
  "target_price": 34.99,
  "target_quantity": 15
}
```

#### Manually Trigger Update
```bash
POST /api/listings/{listing_id}/update
```

#### Manually Trigger Re-list
```bash
POST /api/listings/{listing_id}/relist
```

#### Bulk Import from CSV
```bash
POST /api/listings/import
Content-Type: multipart/form-data

file: listings.csv
```

CSV Format:
```csv
listing_id,auto_update_price,auto_update_inventory,auto_relist,target_price,target_quantity
123456789,true,true,true,29.99,10
987654321,true,false,true,49.99,5
```

#### Export to CSV
```bash
GET /api/listings/export
```

#### View Update History
```bash
GET /api/listings/{listing_id}/history
```

### Interactive API Documentation

Visit `http://localhost:8000/docs` for interactive Swagger UI documentation.

## Architecture

```
namebench/
├── app/
│   ├── __init__.py
│   ├── main.py              # Application entry point
│   ├── config.py            # Configuration management
│   ├── database.py          # Database connection
│   ├── models.py            # SQLAlchemy models
│   ├── schemas.py           # Pydantic schemas
│   ├── init_db.py           # Database initialization
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py        # API endpoints
│   │   └── dependencies.py  # Dependency injection
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ebay_client.py   # eBay API integration
│   │   ├── listing_service.py    # Listing operations
│   │   ├── update_service.py     # Update logic
│   │   └── relist_service.py     # Re-listing logic
│   └── scheduler/
│       ├── __init__.py
│       └── jobs.py          # Scheduled tasks
├── uploads/                 # CSV upload directory
├── .env                     # Environment configuration
├── .env.example            # Example configuration
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Scheduled Jobs

The service runs two main scheduled jobs:

1. **Price/Inventory Updates** - Updates all listings marked for auto-update
2. **Re-listing** - Automatically re-lists ended items marked for auto-relist

Configure schedules in `.env` using cron expressions.

## Development

### Running Tests
```bash
pytest
```

### Database Migrations
```bash
# Create a migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

## Troubleshooting

### "Authentication failed" errors
- Verify your eBay API credentials in `.env`
- Ensure you're using the correct environment (SANDBOX vs PRODUCTION)
- Check that your eBay developer account is active

### Listings not updating
- Check the logs for errors
- Verify the listing IDs are correct
- Ensure listings are active on eBay
- Check your eBay API rate limits

### Scheduler not running
- Ensure `ENABLE_SCHEDULER=true` in `.env`
- Check cron expression syntax
- Review logs for scheduling errors

## License

MIT License

## Support

For issues and questions, please open an issue on GitHub.
