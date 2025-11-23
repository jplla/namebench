# Quick Start Guide

Get up and running with eBay Listing Automation in 5 minutes!

## Prerequisites

- Python 3.9+ installed
- eBay account
- 5 minutes of your time

## 1. Install Dependencies

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Configure API Credentials

```bash
cp .env.example .env
```

Edit `.env` and add your eBay Developer credentials:
- Get them from: https://developer.ebay.com
- See [SETUP.md](SETUP.md) for detailed instructions

## 3. Initialize Database

```bash
python -m app.init_db
```

## 4. Start the Service

```bash
python -m app.main
```

## 5. Open the API Dashboard

Visit: **http://localhost:8000/docs**

## Example: Add a Listing

Click on `POST /api/listings` → "Try it out" → Enter:

```json
{
  "listing_id": "YOUR_EBAY_LISTING_ID",
  "auto_update_price": true,
  "auto_update_inventory": true,
  "auto_relist": true,
  "target_price": 29.99,
  "target_quantity": 10
}
```

Click "Execute" - Done! 🎉

## What Happens Now?

The service will automatically:
- ✅ Update listing price to $29.99 daily at 2 AM
- ✅ Update inventory to 10 units daily at 2 AM
- ✅ Re-list the item if it ends (at 3 AM daily)

## Common Tasks

### View All Listings
```bash
GET http://localhost:8000/api/listings
```

### Manually Update a Listing
```bash
POST http://localhost:8000/api/listings/{id}/update
```

### Import Bulk Listings
```bash
POST http://localhost:8000/api/listings/import
# Upload: sample_listings.csv
```

### Export All Listings
```bash
GET http://localhost:8000/api/listings/export
```

## Customize Schedules

Edit `.env`:

```env
UPDATE_SCHEDULE=0 2 * * *   # Daily at 2 AM
RELIST_SCHEDULE=0 3 * * *   # Daily at 3 AM
```

## Need Help?

- **Full Setup**: See [SETUP.md](SETUP.md)
- **API Docs**: See [README.md](README.md)
- **Troubleshooting**: Check logs in terminal

---

**Ready for more?** Check out the full [README.md](README.md) for advanced features!
