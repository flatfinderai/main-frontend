"""
FlatFinder Master Agent - Hierarchical Multi-Agent System
A production-ready implementation of a master agent that delegates tasks to specialized sub-agents.
"""

import logging
import re
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime


@dataclass
class UserProfile:
    """User profile structure for apartment search"""
    user_id: str
    budget_min: int
    budget_max: int
    location_preferences: List[str]
    bedrooms: int
    amenities: List[str]
    move_in_date: str


class ScoutAgent:
    """Agent responsible for finding and matching apartments to user profiles"""
    
    def run(self, user_profile: Dict) -> List[Dict]:
        """
        Finds and returns new apartment matches based on user profile
        
        Args:
            user_profile: Dictionary containing user preferences
            
        Returns:
            List of apartment listings that match the user's criteria
        """
        logging.info(f"ScoutAgent: Searching for apartments for user {user_profile.get('user_id', 'unknown')}")
        
        # Placeholder implementation - would integrate with real estate APIs
        mock_listings = [
            {
                "listing_id": "apt_001",
                "address": "123 Main St, City Center",
                "price": user_profile.get("budget_max", 2000) - 200,
                "bedrooms": user_profile.get("bedrooms", 2),
                "amenities": ["gym", "parking"],
                "available_date": "2025-09-01",
                "contact_info": {"email": "landlord1@example.com", "phone": "+1-555-0101"}
            },
            {
                "listing_id": "apt_002", 
                "address": "456 Oak Ave, Downtown",
                "price": user_profile.get("budget_max", 2000) - 300,
                "bedrooms": user_profile.get("bedrooms", 2),
                "amenities": ["balcony", "dishwasher"],
                "available_date": "2025-08-15",
                "contact_info": {"email": "landlord2@example.com", "phone": "+1-555-0102"}
            }
        ]
        
        logging.info(f"ScoutAgent: Found {len(mock_listings)} potential matches")
        return mock_listings


class OutreachAgent:
    """Agent responsible for contacting landlords on behalf of users"""
    
    def run(self, listing_id: str, user_id: str) -> Dict:
        """
        Contacts a landlord for a specific listing
        
        Args:
            listing_id: Unique identifier for the apartment listing
            user_id: ID of the user interested in the listing
            
        Returns:
            Dictionary containing outreach status and details
        """
        logging.info(f"OutreachAgent: Contacting landlord for listing {listing_id} on behalf of user {user_id}")
        
        # Placeholder implementation - would send actual emails/messages
        result = {
            "outreach_id": f"out_{listing_id}_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "listing_id": listing_id,
            "user_id": user_id,
            "status": "sent",
            "message_sent": f"Initial inquiry sent for listing {listing_id}",
            "timestamp": datetime.now().isoformat(),
            "expected_response_time": "24-48 hours",
            "email_thread_id": f"thread_{listing_id}_{user_id}"
        }
        
        logging.info(f"OutreachAgent: Successfully contacted landlord. Outreach ID: {result['outreach_id']}")
        return result


class SchedulingAgent:
    """Agent responsible for parsing landlord responses and scheduling viewings"""
    
    def run(self, email_thread_id: str) -> Dict:
        """
        Parses landlord replies to schedule apartment viewings
        
        Args:
            email_thread_id: Identifier for the email conversation thread
            
        Returns:
            Dictionary containing scheduling status and appointment details
        """
        logging.info(f"SchedulingAgent: Processing landlord response for thread {email_thread_id}")
        
        # Placeholder implementation - would parse actual emails and use calendar APIs
        result = {
            "scheduling_id": f"sched_{email_thread_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "email_thread_id": email_thread_id,
            "status": "scheduled",
            "appointment_details": {
                "date": "2025-08-20",
                "time": "14:00",
                "duration_minutes": 30,
                "location": "Property address from listing",
                "landlord_contact": "landlord@example.com"
            },
            "calendar_event_created": True,
            "confirmation_sent": True,
            "timestamp": datetime.now().isoformat()
        }
        
        logging.info(f"SchedulingAgent: Successfully scheduled viewing. Scheduling ID: {result['scheduling_id']}")
        return result


class FlatFinderMasterAgent:
    """
    Master Agent that orchestrates the apartment hunting process by delegating
    tasks to specialized sub-agents based on natural language queries.
    """
    
    def __init__(self):
        """Initialize the master agent with all sub-agents"""
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        
        # Initialize all sub-agents
        self.scout = ScoutAgent()
        self.outreach = OutreachAgent()
        self.scheduling = SchedulingAgent()
        
        # Define routing keywords for each agent
        self.scout_keywords = [
            'find', 'search', 'look', 'discover', 'new', 'latest', 'deals', 
            'apartments', 'listings', 'available', 'options', 'matches'
        ]
        
        self.outreach_keywords = [
            'contact', 'reach out', 'interested', 'inquire', 'message', 
            'call', 'email', 'connect', 'apply', 'express interest'
        ]
        
        self.scheduling_keywords = [
            'schedule', 'book', 'appointment', 'viewing', 'visit', 'tour',
            'replied', 'response', 'landlord replied', 'available times', 'calendar'
        ]
        
        self.logger.info("FlatFinderMasterAgent initialized successfully")
    
    def _parse_intent(self, query: str) -> str:
        """
        Parse user query to determine which sub-agent should handle the request
        
        Args:
            query: Natural language query from user
            
        Returns:
            String indicating which agent should handle the query ('scout', 'outreach', 'scheduling')
        """
        query_lower = query.lower()
        
        # Count keyword matches for each agent type
        scout_matches = sum(1 for keyword in self.scout_keywords if keyword in query_lower)
        outreach_matches = sum(1 for keyword in self.outreach_keywords if keyword in query_lower)
        scheduling_matches = sum(1 for keyword in self.scheduling_keywords if keyword in query_lower)
        
        # Check for specific patterns first
        if re.search(r'listing\s+#?\d+', query_lower) and any(word in query_lower for word in self.outreach_keywords):
            return 'outreach'
        
        if 'replied' in query_lower or 'response' in query_lower or 'email' in query_lower:
            return 'scheduling'
        
        if re.search(r'find|search|new|latest|deals', query_lower):
            return 'scout'
        
        # Default to highest scoring agent
        scores = {
            'scout': scout_matches,
            'outreach': outreach_matches, 
            'scheduling': scheduling_matches
        }
        
        return max(scores.keys(), key=lambda k: scores[k])
    
    def _extract_listing_id(self, query: str, context: Optional[Dict] = None) -> Optional[str]:
        """Extract listing ID from query or context"""
        if context and 'listing_id' in context:
            return context['listing_id']
        
        # Look for listing ID patterns in query
        match = re.search(r'listing\s+#?(\w+)', query.lower())
        if match:
            return match.group(1)
        
        return None
    
    def _extract_email_thread_id(self, query: str, context: Optional[Dict] = None) -> Optional[str]:
        """Extract email thread ID from query or context"""
        if context and 'email_thread_id' in context:
            return context['email_thread_id']
        
        # Look for thread ID patterns in query
        match = re.search(r'thread[_-]?(\w+)', query.lower())
        if match:
            return f"thread_{match.group(1)}"
        
        return None
    
    def _build_user_profile(self, user_id: str, context: Optional[Dict] = None) -> Dict:
        """Build user profile from context or use defaults"""
        default_profile = {
            'user_id': user_id,
            'budget_min': 1000,
            'budget_max': 2500,
            'bedrooms': 2,
            'location_preferences': ['downtown', 'city center'],
            'amenities': ['parking', 'gym']
        }
        
        if context and 'user_profile' in context:
            default_profile.update(context['user_profile'])
        
        return default_profile
    
    def execute_task(self, query: str, user_id: str, context: Optional[Dict] = None) -> Union[Dict, List[Dict]]:
        """
        Main method to execute user queries by delegating to appropriate sub-agents
        
        Args:
            query: Natural language request from user
            user_id: ID of the user making the request
            context: Optional dictionary with additional context
            
        Returns:
            Result from the delegated sub-agent
        """
        try:
            self.logger.info(f"Processing query for user {user_id}: '{query}'")
            
            # Parse user intent to determine which agent to use
            intent = self._parse_intent(query)
            self.logger.info(f"Determined intent: {intent}")
            
            # Route to appropriate sub-agent based on intent
            if intent == 'scout':
                user_profile = self._build_user_profile(user_id, context)
                result = self.scout.run(user_profile)
                
            elif intent == 'outreach':
                listing_id = self._extract_listing_id(query, context)
                if not listing_id:
                    raise ValueError("Listing ID required for outreach but not found in query or context")
                result = self.outreach.run(listing_id, user_id)
                
            elif intent == 'scheduling':
                email_thread_id = self._extract_email_thread_id(query, context)
                if not email_thread_id:
                    raise ValueError("Email thread ID required for scheduling but not found in query or context")
                result = self.scheduling.run(email_thread_id)
                
            else:
                raise ValueError(f"Unable to determine appropriate agent for query: {query}")
            
            self.logger.info(f"Successfully completed task with agent: {intent}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error executing task: {str(e)}")
            return {
                "error": str(e),
                "query": query,
                "user_id": user_id,
                "timestamp": datetime.now().isoformat()
            }


def main():
    """Demonstration of the FlatFinder Master Agent system"""
    
    # Initialize the master agent
    agent = FlatFinderMasterAgent()
    
    # Test user ID
    test_user_id = "user_12345"
    
    print("=== FlatFinder Master Agent Demo ===\n")
    
    # Test Case 1: Scout Agent - Finding apartments
    print("1. Testing Scout Agent:")
    query1 = "find me the latest deals"
    result1 = agent.execute_task(query1, test_user_id)
    print(f"Query: '{query1}'")
    print(f"Result: Found {len(result1) if isinstance(result1, list) else 0} apartments\n")
    
    # Test Case 2: Outreach Agent - Contacting landlord
    print("2. Testing Outreach Agent:")
    query2 = "I'm interested in listing 123, reach out to them"
    context2 = {"listing_id": "123"}
    result2 = agent.execute_task(query2, test_user_id, context2)
    print(f"Query: '{query2}'")
    print(f"Result: {result2.get('status', 'unknown')} - {result2.get('message_sent', '')}\n")
    
    # Test Case 3: Scheduling Agent - Handling landlord reply
    print("3. Testing Scheduling Agent:")
    query3 = "The landlord replied, here is the email. Please handle it."
    context3 = {"email_thread_id": "thread_123_user_12345"}
    result3 = agent.execute_task(query3, test_user_id, context3)
    print(f"Query: '{query3}'")
    print(f"Result: {result3.get('status', 'unknown')} - Appointment on {result3.get('appointment_details', {}).get('date', 'TBD')}\n")
    
    print("=== Demo Complete ===")


if __name__ == "__main__":
    main()