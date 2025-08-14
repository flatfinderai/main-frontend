"""
FlatFinder Outreach Service
Automated system for contacting landlords and managing communication
"""

import smtplib
import logging
import re
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from email.utils import formataddr
import os

from sqlalchemy.orm import Session
from jinja2 import Template

from ..models import User, UserProfile, Listing, OutreachActivity


class OutreachService:
    """Service for automated outreach to landlords"""
    
    def __init__(self):
        self.logger = logging.getLogger("outreach_service")
        
        # Email configuration
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.email_username = os.getenv("EMAIL_USERNAME", "")
        self.email_password = os.getenv("EMAIL_PASSWORD", "")
        self.from_name = os.getenv("FROM_NAME", "FlatFinder")
        
        # Rate limiting
        self.max_emails_per_hour = 20
        self.max_emails_per_day = 100
    
    def send_initial_inquiry(
        self, 
        db: Session,
        user: User, 
        listing: Listing,
        personalized_message: str = None
    ) -> Dict[str, Any]:
        """Send initial inquiry email to landlord"""
        
        try:
            # Get user profile for personalization
            user_profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
            
            # Check if we've already contacted this listing
            existing_outreach = db.query(OutreachActivity).filter(
                OutreachActivity.user_id == user.id,
                OutreachActivity.listing_id == listing.id,
                OutreachActivity.activity_type == "email_sent"
            ).first()
            
            if existing_outreach:
                return {
                    "success": False,
                    "error": "Already contacted this listing",
                    "existing_outreach_id": existing_outreach.id
                }
            
            # Extract contact info
            contact_info = listing.contact_info or {}
            landlord_email = self._extract_email_from_listing(listing)
            
            if not landlord_email:
                return {
                    "success": False,
                    "error": "No contact email found for this listing"
                }
            
            # Generate personalized email
            email_content = self._generate_inquiry_email(user, user_profile, listing, personalized_message)
            
            # Send email
            success = self._send_email(
                to_email=landlord_email,
                subject=email_content["subject"],
                body=email_content["body"],
                user_email=user.email
            )
            
            # Log the outreach activity
            outreach_activity = OutreachActivity(
                user_id=user.id,
                listing_id=listing.id,
                activity_type="email_sent",
                status="sent" if success else "failed",
                message_content=email_content["body"],
                sent_at=datetime.now() if success else None
            )
            
            db.add(outreach_activity)
            db.commit()
            
            return {
                "success": success,
                "outreach_id": outreach_activity.id,
                "email_sent_to": landlord_email,
                "subject": email_content["subject"]
            }
            
        except Exception as e:
            self.logger.error(f"Error sending inquiry: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _extract_email_from_listing(self, listing: Listing) -> Optional[str]:
        """Extract email from listing contact info or description"""
        
        # Check contact_info first
        if listing.contact_info and "email" in listing.contact_info:
            return listing.contact_info["email"]
        
        # Search in description
        if listing.description:
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            matches = re.findall(email_pattern, listing.description)
            if matches:
                return matches[0]
        
        # Search in title (less common but possible)
        if listing.title:
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            matches = re.findall(email_pattern, listing.title)
            if matches:
                return matches[0]
        
        return None
    
    def _generate_inquiry_email(
        self,
        user: User,
        user_profile: UserProfile,
        listing: Listing,
        personalized_message: str = None
    ) -> Dict[str, str]:
        """Generate personalized inquiry email"""
        
        # Email template
        subject_template = "Inquiry about {{listing_title}} - {{user_name}}"
        
        body_template = """
Hello,

I hope this email finds you well. I'm writing to express my interest in your rental property: {{listing_title}}.

{{personal_intro}}

Here are some details about me:
{{tenant_details}}

{{specific_interest}}

I would love to schedule a viewing at your earliest convenience. Please let me know what times work best for you.

{{personalized_message}}

Thank you for your time, and I look forward to hearing from you soon.

Best regards,
{{user_name}}
{{user_email}}
{{user_phone}}
        """.strip()
        
        # Build template variables
        template_vars = {
            "listing_title": listing.title,
            "user_name": self._extract_user_name(user.email),
            "user_email": user.email,
            "user_phone": self._get_user_phone(user_profile),
            "personal_intro": self._generate_personal_intro(user_profile),
            "tenant_details": self._generate_tenant_details(user_profile),
            "specific_interest": self._generate_specific_interest(listing, user_profile),
            "personalized_message": personalized_message or ""
        }
        
        # Render templates
        subject = Template(subject_template).render(**template_vars)
        body = Template(body_template).render(**template_vars)
        
        # Clean up extra whitespace
        body = re.sub(r'\n\s*\n\s*\n', '\n\n', body)
        
        return {
            "subject": subject,
            "body": body
        }
    
    def _extract_user_name(self, email: str) -> str:
        """Extract user name from email"""
        # Simple extraction from email (before @)
        name_part = email.split('@')[0]
        
        # Clean up common patterns
        name_part = re.sub(r'[._-]', ' ', name_part)
        name_part = re.sub(r'\d+', '', name_part)  # Remove numbers
        
        # Title case
        return ' '.join(word.capitalize() for word in name_part.split())
    
    def _get_user_phone(self, user_profile: UserProfile) -> str:
        """Get user phone number (placeholder - would need to add to profile model)"""
        # This would need to be added to the UserProfile model
        return ""  # Placeholder
    
    def _generate_personal_intro(self, user_profile: UserProfile) -> str:
        """Generate personal introduction based on profile"""
        intros = [
            f"I'm currently looking for a {user_profile.desired_bedrooms}-bedroom apartment in {user_profile.target_city}.",
            f"I'm searching for a place in {user_profile.target_city} and your listing caught my attention.",
            f"I'm relocating to {user_profile.target_city} and am interested in your rental property."
        ]
        
        # Choose based on move-in date
        if user_profile.move_in_date:
            days_until_move = (user_profile.move_in_date - datetime.now().date()).days
            if days_until_move <= 30:
                return f"I'm urgently looking for a place in {user_profile.target_city} with a move-in date of {user_profile.move_in_date}."
        
        return intros[0]
    
    def _generate_tenant_details(self, user_profile: UserProfile) -> str:
        """Generate tenant qualification details"""
        details = []
        
        if user_profile.monthly_income:
            details.append(f"• Monthly income: ${user_profile.monthly_income:,}")
        
        if user_profile.desired_bedrooms:
            details.append(f"• Looking for: {user_profile.desired_bedrooms} bedroom(s)")
        
        # Add generic positive traits
        details.extend([
            "• Non-smoker, clean, and responsible tenant",
            "• Excellent rental history and references available",
            "• Ready to provide all necessary documentation"
        ])
        
        return '\n'.join(details)
    
    def _generate_specific_interest(self, listing: Listing, user_profile: UserProfile) -> str:
        """Generate specific reasons for interest in this listing"""
        reasons = []
        
        # Price fit
        if user_profile.budget_max and listing.price <= user_profile.budget_max:
            reasons.append("The price fits perfectly within my budget")
        
        # Neighborhood match
        if user_profile.neighborhoods and listing.neighborhood:
            for pref_neighborhood in user_profile.neighborhoods:
                if pref_neighborhood.lower() in listing.neighborhood.lower():
                    reasons.append(f"The {listing.neighborhood} location is exactly what I'm looking for")
                    break
        
        # Bedroom match
        if user_profile.desired_bedrooms and listing.bedrooms and listing.bedrooms >= user_profile.desired_bedrooms:
            reasons.append(f"The {listing.bedrooms}-bedroom layout meets my needs perfectly")
        
        # Vibe match
        if user_profile.vibe_check_keywords and listing.description:
            description_lower = listing.description.lower()
            matching_vibes = []
            for vibe in user_profile.vibe_check_keywords:
                if vibe.lower() in description_lower:
                    matching_vibes.append(vibe)
            
            if matching_vibes:
                reasons.append(f"I'm particularly interested in the {', '.join(matching_vibes)} you mentioned")
        
        if not reasons:
            reasons.append("Your listing stood out to me among many options")
        
        return f"What particularly interests me about your property:\n• " + '\n• '.join(reasons)
    
    def _send_email(self, to_email: str, subject: str, body: str, user_email: str) -> bool:
        """Send email using SMTP"""
        try:
            # Create message
            msg = MimeMultipart()
            msg['From'] = formataddr((self.from_name, self.email_username))
            msg['To'] = to_email
            msg['Subject'] = subject
            msg['Reply-To'] = user_email  # Replies go to the user
            
            # Attach body
            msg.attach(MimeText(body, 'plain'))
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_username, self.email_password)
                server.send_message(msg)
            
            self.logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send email to {to_email}: {e}")
            return False
    
    def check_rate_limits(self, db: Session, user: User) -> Dict[str, Any]:
        """Check if user has exceeded rate limits"""
        now = datetime.now()
        hour_ago = now - timedelta(hours=1)
        day_ago = now - timedelta(days=1)
        
        # Count emails sent in the last hour
        emails_last_hour = db.query(OutreachActivity).filter(
            OutreachActivity.user_id == user.id,
            OutreachActivity.activity_type == "email_sent",
            OutreachActivity.status == "sent",
            OutreachActivity.sent_at >= hour_ago
        ).count()
        
        # Count emails sent in the last day
        emails_last_day = db.query(OutreachActivity).filter(
            OutreachActivity.user_id == user.id,
            OutreachActivity.activity_type == "email_sent",
            OutreachActivity.status == "sent",
            OutreachActivity.sent_at >= day_ago
        ).count()
        
        return {
            "can_send": emails_last_hour < self.max_emails_per_hour and emails_last_day < self.max_emails_per_day,
            "emails_sent_hour": emails_last_hour,
            "emails_sent_day": emails_last_day,
            "hour_limit": self.max_emails_per_hour,
            "day_limit": self.max_emails_per_day
        }
    
    def get_outreach_history(
        self,
        db: Session,
        user: User,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get user's outreach history"""
        
        activities = db.query(OutreachActivity).filter(
            OutreachActivity.user_id == user.id
        ).order_by(OutreachActivity.created_at.desc()).limit(limit).all()
        
        history = []
        for activity in activities:
            # Get listing info
            listing = db.query(Listing).filter(Listing.id == activity.listing_id).first()
            
            history.append({
                "id": activity.id,
                "activity_type": activity.activity_type,
                "status": activity.status,
                "sent_at": activity.sent_at,
                "response_received_at": activity.response_received_at,
                "listing": {
                    "id": listing.id if listing else None,
                    "title": listing.title if listing else "Listing not found",
                    "price": listing.price if listing else None,
                    "address": listing.address if listing else None
                } if listing else None,
                "created_at": activity.created_at
            })
        
        return history
    
    def bulk_outreach(
        self,
        db: Session,
        user: User,
        listing_ids: List[str],
        personalized_message: str = None
    ) -> Dict[str, Any]:
        """Send outreach to multiple listings"""
        
        # Check rate limits
        rate_limit_check = self.check_rate_limits(db, user)
        if not rate_limit_check["can_send"]:
            return {
                "success": False,
                "error": "Rate limit exceeded",
                "rate_limit_info": rate_limit_check
            }
        
        results = {
            "total_requested": len(listing_ids),
            "successful": 0,
            "failed": 0,
            "errors": []
        }
        
        for listing_id in listing_ids:
            # Check if we can still send (rate limit check per listing)
            rate_check = self.check_rate_limits(db, user)
            if not rate_check["can_send"]:
                results["errors"].append(f"Rate limit reached after {results['successful']} emails")
                break
            
            # Get listing
            listing = db.query(Listing).filter(Listing.id == listing_id).first()
            if not listing:
                results["failed"] += 1
                results["errors"].append(f"Listing {listing_id} not found")
                continue
            
            # Send outreach
            outreach_result = self.send_initial_inquiry(
                db=db,
                user=user,
                listing=listing,
                personalized_message=personalized_message
            )
            
            if outreach_result["success"]:
                results["successful"] += 1
            else:
                results["failed"] += 1
                results["errors"].append(f"Failed to contact {listing.title}: {outreach_result['error']}")
        
        return results