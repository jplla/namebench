# Setup Guide

This guide will walk you through setting up the eBay Listing Automation Service from scratch.

## Step 1: Install Python

Ensure you have Python 3.9 or higher installed:

```bash
python --version
```

If you need to install Python, visit [python.org](https://www.python.org/downloads/)

## Step 2: Clone and Setup Project

```bash
# Navigate to project directory
cd namebench

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 3: Get eBay Developer Credentials

### 3.1 Create eBay Developer Account

1. Go to [https://developer.ebay.com](https://developer.ebay.com)
2. Click "Join" or "Sign In"
3. Use your existing eBay account or create a new one
4. Complete the developer registration form

### 3.2 Create an Application

1. Once logged in, go to "My Account" → "Applications"
2. Click "Create Application" or "Create a keyset"
3. Choose application type:
   - **Sandbox Keys**: For testing (recommended to start)
   - **Production Keys**: For live listings

4. Fill in application details:
   - **Application Title**: "Listing Automation" (or your choice)
   - **Application Type**: Choose "Web Application"
   - **Grant Type**: Select "Client Credentials"

5. Click "Create Application"

### 3.3 Get Your Credentials

After creating the application, you'll see three important credentials:

```
App ID (Client ID):     MyApp-12345-67890-abcde-fghij
Dev ID:                 1234567890abcdefghij
Cert ID (Client Secret): PRD-1234567890ab-cdef-ghij-klmn-opqr
```

**Important**: Keep these credentials secure and never commit them to version control!

### 3.4 Configure OAuth Scopes

Make sure your application has these OAuth scopes enabled:
- `https://api.ebay.com/oauth/api_scope` - For inventory management
- `https://api.ebay.com/oauth/api_scope/sell.inventory` - For inventory API

## Step 4: Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use any text editor
```

Update the following values in `.env`:

```env
# Replace with your actual credentials from Step 3
EBAY_APP_ID=MyApp-12345-67890-abcde-fghij
EBAY_CERT_ID=PRD-1234567890ab-cdef-ghij-klmn-opqr
EBAY_DEV_ID=1234567890abcdefghij

# Start with SANDBOX for testing
EBAY_ENVIRONMENT=SANDBOX

# US marketplace (change if needed)
EBAY_MARKETPLACE=EBAY_US
```

## Step 5: Initialize Database

```bash
python -m app.init_db
```

You should see:
```
Initializing database...
✓ Database tables created successfully!
```

## Step 6: Start the Service

```bash
python -m app.main
```

The service should start and show:
```
Starting eBay Listing Automation Service...
Environment: SANDBOX
Marketplace: EBAY_US
Starting server on 0.0.0.0:8000
```

## Step 7: Test the API

Open your browser and visit:
- **Interactive API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Step 8: Add Your First Listing

### Using the Web Interface

1. Go to http://localhost:8000/docs
2. Click on "POST /api/listings"
3. Click "Try it out"
4. Enter your listing details:

```json
{
  "listing_id": "123456789",
  "auto_update_price": true,
  "auto_update_inventory": true,
  "auto_relist": true,
  "target_price": 29.99,
  "target_quantity": 10
}
```

5. Click "Execute"

### Using curl

```bash
curl -X POST "http://localhost:8000/api/listings" \
  -H "Content-Type: application/json" \
  -d '{
    "listing_id": "123456789",
    "auto_update_price": true,
    "auto_update_inventory": true,
    "auto_relist": true,
    "target_price": 29.99,
    "target_quantity": 10
  }'
```

## Step 9: Configure Schedules (Optional)

Edit the schedule in `.env`:

```env
# Run updates every day at 2 AM
UPDATE_SCHEDULE=0 2 * * *

# Run re-listing every day at 3 AM
RELIST_SCHEDULE=0 3 * * *

# Disable scheduler if you only want manual control
ENABLE_SCHEDULER=false
```

Cron format: `minute hour day month day_of_week`

Common examples:
- `0 2 * * *` - Every day at 2 AM
- `0 */6 * * *` - Every 6 hours
- `30 14 * * 1-5` - Weekdays at 2:30 PM
- `0 0 1 * *` - First day of every month at midnight

## Step 10: Switch to Production (When Ready)

**Important**: Only switch to production when you're confident everything works!

1. Get Production credentials from eBay Developer Portal
2. Update `.env`:

```env
EBAY_ENVIRONMENT=PRODUCTION
EBAY_APP_ID=your_production_app_id
EBAY_CERT_ID=your_production_cert_id
EBAY_DEV_ID=your_production_dev_id
```

3. Restart the service
4. Test with a single non-critical listing first!

## Troubleshooting

### "eBay API credentials not configured"
- Check that your `.env` file exists
- Verify all three credentials are set (APP_ID, CERT_ID, DEV_ID)
- Make sure there are no extra spaces or quotes around values

### "Authentication failed"
- Verify credentials are correct
- Check that you're using the right environment (SANDBOX vs PRODUCTION)
- Ensure your eBay developer account is active
- Check that OAuth scopes are properly configured

### "Database locked" errors
- Close any other processes using the database
- Restart the service

### "Listing not found"
- Verify the listing ID is correct
- Check that the listing exists in your eBay account
- Ensure you're using the correct environment (Sandbox listings don't exist in Production)

## Next Steps

- Read the main [README.md](README.md) for API documentation
- Test with sandbox listings before going live
- Set up bulk imports with CSV files
- Configure automated schedules

## Support

For issues or questions:
- Check the [README.md](README.md) for common solutions
- Review eBay Developer documentation: https://developer.ebay.com/docs
- Open an issue on GitHub

## Security Best Practices

1. **Never commit `.env` file** - It's in `.gitignore` for a reason
2. **Keep credentials secure** - Don't share or expose them
3. **Use HTTPS in production** - Set up a reverse proxy (nginx, Apache)
4. **Regular backups** - Backup your database regularly
5. **Monitor API usage** - Stay within eBay's rate limits
