# FlatFinder MVP

FlatFinder is an AI-powered apartment hunting platform that automates the entire rental search process, from discovery to landlord outreach.

## Features

### 🏠 Core MVP Features

- **User Authentication**: Secure registration and login system
- **Dream Flat Profile**: Detailed user preferences for personalized matching
- **Listing Ingestion**: Automated web scraping from Craigslist and other platforms
- **FlatFinder Shield**: AI-powered scam detection with multi-layer protection
- **Gem Score Matching**: Intelligent scoring algorithm that matches listings to user preferences
- **Automated Outreach**: AI-generated personalized emails to landlords
- **Real-time Dashboard**: Modern React interface for managing matches and outreach

### 🛡️ FlatFinder Shield Protection

- Price anomaly detection
- NLP-based scam language analysis  
- Contact information validation
- Image reverse search capabilities
- Behavioral pattern analysis

### 🎯 Smart Matching System

The Gem Score algorithm evaluates listings across 5 dimensions:
- **Price Match (30%)**: Budget compatibility
- **Location Match (25%)**: Neighborhood preferences
- **Commute Score (20%)**: Distance to work
- **Requirements Match (15%)**: Must-haves and dealbreakers
- **Vibe Match (10%)**: Keyword and sentiment analysis

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.9+ (for local development)
- Node.js 18+ (for frontend development)

### Using Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd flatfinder
   ```

2. **Start the services**
   ```bash
   docker-compose up -d
   ```

3. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Local Development Setup

#### Backend Setup

1. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Start PostgreSQL** (using Docker)
   ```bash
   docker run --name flatfinder-postgres -e POSTGRES_DB=flatfinder -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=password -p 5432:5432 -d postgres:15
   ```

5. **Run the backend**
   ```bash
   cd backend
   uvicorn main:app --reload
   ```

#### Frontend Setup

1. **Install dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Start development server**
   ```bash
   npm run dev
   ```

## Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/flatfinder

# Security
SECRET_KEY=your-secret-key-here

# Email Configuration (for outreach)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
FROM_NAME=FlatFinder

# Scraping Configuration
ENABLE_SCRAPING=false
SCRAPING_CITIES=new york,san francisco,toronto
```

### Email Setup for Outreach

To enable automated outreach emails:

1. **Gmail Setup**: 
   - Enable 2-factor authentication
   - Generate an app-specific password
   - Use the app password in `EMAIL_PASSWORD`

2. **Other SMTP Providers**:
   - Update `SMTP_SERVER` and `SMTP_PORT`
   - Provide appropriate credentials

## API Usage

### Authentication

```bash
# Register
curl -X POST http://localhost:8000/auth/register \\
  -H "Content-Type: application/json" \\
  -d '{"email": "user@example.com", "password": "password123"}'

# Login
curl -X POST http://localhost:8000/auth/login \\
  -H "Content-Type: application/json" \\
  -d '{"email": "user@example.com", "password": "password123"}'
```

### Profile Management

```bash
# Create profile
curl -X POST http://localhost:8000/profiles/ \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "target_city": "New York",
    "monthly_income": 8000,
    "desired_bedrooms": 2,
    "neighborhoods": ["Manhattan", "Brooklyn"],
    "must_haves": ["pet_friendly", "laundry"],
    "vibe_check_keywords": ["natural light", "modern"]
  }'
```

### Matching and Outreach

```bash
# Refresh matches
curl -X POST http://localhost:8000/matches/refresh \\
  -H "Authorization: Bearer YOUR_TOKEN"

# Send outreach
curl -X POST http://localhost:8000/outreach/send \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{
    "listing_id": "LISTING_UUID",
    "personalized_message": "I'm particularly interested in this property..."
  }'
```

## Architecture

### Backend Structure
```
backend/
├── main.py              # FastAPI application entry point
├── models.py            # SQLAlchemy models and Pydantic schemas
├── database.py          # Database configuration
├── auth.py              # Authentication utilities
├── routers/             # API endpoint routers
├── ai/                  # AI services
│   ├── scam_detection.py
│   └── matching_engine.py
├── scrapers/            # Web scraping services
└── outreach/            # Email outreach services
```

### Frontend Structure
```
frontend/
├── src/
│   ├── pages/           # Next.js pages
│   ├── components/      # Reusable components
│   ├── lib/            # Utilities and API client
│   └── styles/         # CSS styles
└── public/             # Static assets
```

## Production Deployment

### Using Docker

1. **Build production images**
   ```bash
   docker-compose -f docker-compose.prod.yml build
   ```

2. **Deploy with proper environment variables**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

### Manual Deployment

1. **Backend**: Deploy using Gunicorn + Nginx
2. **Frontend**: Build and deploy static files
3. **Database**: Use managed PostgreSQL service
4. **Background Jobs**: Set up separate worker processes for scraping

## Security Considerations

- Change default `SECRET_KEY` in production
- Use environment variables for sensitive data
- Enable HTTPS in production
- Implement rate limiting for API endpoints
- Regular security updates for dependencies

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For questions or issues:
- Open a GitHub issue
- Check the API documentation at `/docs`
- Review the application logs for debugging

---

**FlatFinder** - Making apartment hunting effortless with AI 🏠✨