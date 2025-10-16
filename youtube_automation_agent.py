#!/usr/bin/env python3
"""
YouTube Channel Automation Agent
Automatically creates and schedules livestreams with full metadata
"""

import os
import json
import pickle
import datetime
from pathlib import Path
from typing import Dict, List, Optional
import logging

# Google API imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('youtube_agent.log'),
        logging.StreamHandler()
    ]
)

# YouTube API scopes
SCOPES = [
    'https://www.googleapis.com/auth/youtube',
    'https://www.googleapis.com/auth/youtube.force-ssl',
    'https://www.googleapis.com/auth/youtube.upload'
]

class YouTubeAutomationAgent:
    """AI Agent for YouTube Channel Management"""
    
    def __init__(self, credentials_file='client_secrets.json', token_file='token.pickle'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.youtube = None
        self.channel_id = None
        
    def authenticate(self):
        """Authenticate with YouTube API using OAuth 2.0"""
        creds = None
        
        # Load existing credentials
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)
        
        # Refresh or get new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logging.info("Refreshing expired credentials...")
                creds.refresh(Request())
            else:
                logging.info("Getting new credentials...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)
        
        # Build YouTube service
        self.youtube = build('youtube', 'v3', credentials=creds)
        logging.info("✅ Successfully authenticated with YouTube API")
        
        # Get channel ID
        self._get_channel_id()
        
    def _get_channel_id(self):
        """Get the authenticated user's channel ID"""
        try:
            request = self.youtube.channels().list(
                part='id,snippet',
                mine=True
            )
            response = request.execute()
            
            if response['items']:
                self.channel_id = response['items'][0]['id']
                channel_title = response['items'][0]['snippet']['title']
                logging.info(f"📺 Channel: {channel_title} (ID: {self.channel_id})")
            else:
                logging.error("No channel found for this account")
        except HttpError as e:
            logging.error(f"Error getting channel ID: {e}")
    
    def create_livestream_broadcast(
        self,
        title: str,
        description: str,
        scheduled_start_time: datetime.datetime,
        tags: List[str] = None,
        category_id: str = "28",  # Science & Technology
        privacy_status: str = "public",
        enable_auto_start: bool = True,
        enable_auto_stop: bool = True
    ) -> Optional[Dict]:
        """
        Create a scheduled livestream broadcast
        
        Args:
            title: Video title
            description: Video description
            scheduled_start_time: When to start the stream
            tags: List of tags
            category_id: YouTube category ID
            privacy_status: public, private, or unlisted
            enable_auto_start: Auto-start when ready
            enable_auto_stop: Auto-stop when stream ends
        
        Returns:
            Broadcast details or None if failed
        """
        try:
            # Create broadcast
            broadcast_request = self.youtube.liveBroadcasts().insert(
                part='snippet,status,contentDetails',
                body={
                    'snippet': {
                        'title': title,
                        'description': description,
                        'scheduledStartTime': scheduled_start_time.isoformat(),
                        'categoryId': category_id
                    },
                    'status': {
                        'privacyStatus': privacy_status,
                        'selfDeclaredMadeForKids': False
                    },
                    'contentDetails': {
                        'enableAutoStart': enable_auto_start,
                        'enableAutoStop': enable_auto_stop,
                        'enableDvr': True,
                        'enableContentEncryption': False,
                        'enableEmbed': True,
                        'recordFromStart': True,
                        'startWithSlate': False
                    }
                }
            )
            
            broadcast_response = broadcast_request.execute()
            broadcast_id = broadcast_response['id']
            
            logging.info(f"✅ Created broadcast: {title}")
            logging.info(f"   ID: {broadcast_id}")
            logging.info(f"   Scheduled: {scheduled_start_time}")
            
            # Create stream
            stream = self._create_stream(title)
            
            if stream:
                # Bind broadcast to stream
                self._bind_broadcast_to_stream(broadcast_id, stream['id'])
                
                # Update video metadata (tags, etc.)
                self._update_video_metadata(broadcast_id, tags)
            
            return {
                'broadcast_id': broadcast_id,
                'stream_id': stream['id'] if stream else None,
                'title': title,
                'scheduled_time': scheduled_start_time.isoformat(),
                'watch_url': f"https://www.youtube.com/watch?v={broadcast_id}",
                'studio_url': f"https://studio.youtube.com/video/{broadcast_id}/livestreaming"
            }
            
        except HttpError as e:
            logging.error(f"❌ Error creating broadcast '{title}': {e}")
            return None
    
    def _create_stream(self, title: str) -> Optional[Dict]:
        """Create a livestream"""
        try:
            stream_request = self.youtube.liveStreams().insert(
                part='snippet,cdn,contentDetails,status',
                body={
                    'snippet': {
                        'title': f"Stream for: {title}"
                    },
                    'cdn': {
                        'frameRate': 'variable',
                        'ingestionType': 'rtmp',
                        'resolution': 'variable'
                    },
                    'contentDetails': {
                        'isReusable': True
                    }
                }
            )
            
            stream_response = stream_request.execute()
            logging.info(f"   ✓ Created stream: {stream_response['id']}")
            return stream_response
            
        except HttpError as e:
            logging.error(f"   ✗ Error creating stream: {e}")
            return None
    
    def _bind_broadcast_to_stream(self, broadcast_id: str, stream_id: str):
        """Bind a broadcast to a stream"""
        try:
            bind_request = self.youtube.liveBroadcasts().bind(
                part='id,snippet,status',
                id=broadcast_id,
                streamId=stream_id
            )
            bind_request.execute()
            logging.info(f"   ✓ Bound broadcast to stream")
        except HttpError as e:
            logging.error(f"   ✗ Error binding broadcast to stream: {e}")
    
    def _update_video_metadata(self, video_id: str, tags: List[str] = None):
        """Update video metadata (tags, etc.)"""
        if not tags:
            return
        
        try:
            update_request = self.youtube.videos().update(
                part='snippet',
                body={
                    'id': video_id,
                    'snippet': {
                        'tags': tags,
                        'categoryId': '28'  # Science & Technology
                    }
                }
            )
            update_request.execute()
            logging.info(f"   ✓ Updated metadata with {len(tags)} tags")
        except HttpError as e:
            logging.error(f"   ✗ Error updating metadata: {e}")
    
    def schedule_video_series(self, videos: List[Dict], start_date: datetime.datetime = None):
        """
        Schedule a series of videos
        
        Args:
            videos: List of video dictionaries with title, description, tags
            start_date: When to start scheduling (default: tomorrow)
        """
        if not start_date:
            start_date = datetime.datetime.now() + datetime.timedelta(days=1)
            start_date = start_date.replace(hour=10, minute=0, second=0, microsecond=0)
        
        scheduled_broadcasts = []
        current_date = start_date
        
        for i, video in enumerate(videos, 1):
            logging.info(f"\n[{i}/{len(videos)}] Scheduling: {video['title']}")
            
            broadcast = self.create_livestream_broadcast(
                title=video['title'],
                description=video['description'],
                scheduled_start_time=current_date,
                tags=video.get('tags', []),
                category_id=video.get('category_id', '28'),
                privacy_status=video.get('privacy_status', 'public')
            )
            
            if broadcast:
                scheduled_broadcasts.append(broadcast)
                
                # Schedule next video (default: 3 days later)
                days_between = video.get('days_between', 3)
                current_date += datetime.timedelta(days=days_between)
            else:
                logging.warning(f"Failed to schedule: {video['title']}")
        
        # Save schedule
        self._save_schedule(scheduled_broadcasts)
        
        logging.info(f"\n✅ Successfully scheduled {len(scheduled_broadcasts)}/{len(videos)} videos")
        return scheduled_broadcasts
    
    def _save_schedule(self, broadcasts: List[Dict]):
        """Save scheduled broadcasts to file"""
        schedule_file = 'youtube_schedule.json'
        
        with open(schedule_file, 'w') as f:
            json.dump(broadcasts, f, indent=2)
        
        logging.info(f"💾 Saved schedule to {schedule_file}")
    
    def list_upcoming_broadcasts(self, max_results: int = 50):
        """List all upcoming scheduled broadcasts"""
        try:
            request = self.youtube.liveBroadcasts().list(
                part='snippet,status,contentDetails',
                broadcastStatus='upcoming',
                maxResults=max_results
            )
            response = request.execute()
            
            broadcasts = response.get('items', [])
            logging.info(f"📅 Found {len(broadcasts)} upcoming broadcasts")
            
            for broadcast in broadcasts:
                title = broadcast['snippet']['title']
                scheduled = broadcast['snippet']['scheduledStartTime']
                broadcast_id = broadcast['id']
                logging.info(f"   • {title}")
                logging.info(f"     Scheduled: {scheduled}")
                logging.info(f"     URL: https://www.youtube.com/watch?v={broadcast_id}")
            
            return broadcasts
            
        except HttpError as e:
            logging.error(f"Error listing broadcasts: {e}")
            return []


def load_video_content_from_file(filepath: str) -> List[Dict]:
    """Load video content from JSON file"""
    with open(filepath, 'r') as f:
        return json.load(f)


def generate_video_metadata(video_ideas: List[str]) -> List[Dict]:
    """
    Generate full metadata for each video idea
    
    Args:
        video_ideas: List of video titles/ideas
    
    Returns:
        List of video dictionaries with full metadata
    """
    videos = []
    
    # Common tags for all videos
    common_tags = [
        'AI Agent',
        'Automation',
        'Cold Email',
        'Lead Generation',
        'Python',
        'Tutorial',
        'Make Money Online',
        'Business Automation',
        'AI Tools',
        'Productivity'
    ]
    
    for idea in video_ideas:
        # Generate description based on title
        description = f"""🚀 {idea}

In this video, I'll show you exactly how to build and deploy AI agents that automate your business.

🔗 Resources:
• GitHub: https://github.com/mikee-ai/autonomous-lead-gen-system
• Dashboard: http://cold-email-ai.mikee.ai/
• Documentation: https://github.com/mikee-ai/autonomous-lead-gen-system/blob/master/docs/DEPLOYMENT.md

📊 What You'll Learn:
• How to build autonomous AI agents
• Cold email automation strategies
• Lead generation at scale
• VPS deployment and management
• API integrations (Apollo, Instantly, Inframail)

💰 Tools Mentioned:
• Apollo.io - Lead database
• Instantly.ai - Email automation
• Inframail - Email deliverability
• Python - Programming language
• Docker - Containerization

🎯 Perfect For:
• Entrepreneurs
• Marketing agencies
• SaaS founders
• Freelancers
• Anyone who wants to automate outreach

⏱️ Timestamps:
0:00 - Introduction
2:00 - System Overview
5:00 - Step-by-Step Tutorial
15:00 - Results & ROI
18:00 - Q&A

🔔 Subscribe for more AI automation tutorials!

#AIAgent #Automation #ColdEmail #LeadGeneration #Python #BusinessAutomation

---

📧 Want to work with me? 
Visit: http://cold-email-ai.mikee.ai/

💬 Join the community:
GitHub Discussions: https://github.com/mikee-ai/autonomous-lead-gen-system/discussions

---

DISCLAIMER: Results may vary. This is for educational purposes only."""

        # Extract specific tags from title
        specific_tags = []
        if 'cold email' in idea.lower():
            specific_tags.extend(['Cold Email Marketing', 'Email Outreach'])
        if 'ai agent' in idea.lower():
            specific_tags.extend(['AI Automation', 'Autonomous Agents'])
        if 'python' in idea.lower():
            specific_tags.extend(['Python Programming', 'Python Tutorial'])
        if 'money' in idea.lower() or '$' in idea:
            specific_tags.extend(['Make Money Online', 'Passive Income'])
        if 'tutorial' in idea.lower():
            specific_tags.extend(['Step by Step', 'How To'])
        
        videos.append({
            'title': idea,
            'description': description,
            'tags': common_tags + specific_tags,
            'category_id': '28',  # Science & Technology
            'privacy_status': 'public',
            'days_between': 3  # Schedule every 3 days
        })
    
    return videos


def main():
    """Main function"""
    logging.info("="*60)
    logging.info("YouTube Channel Automation Agent")
    logging.info("="*60)
    
    # Initialize agent
    agent = YouTubeAutomationAgent()
    
    # Authenticate
    try:
        agent.authenticate()
    except Exception as e:
        logging.error(f"Authentication failed: {e}")
        logging.info("\n📝 Setup Instructions:")
        logging.info("1. Go to https://console.cloud.google.com/")
        logging.info("2. Create a new project")
        logging.info("3. Enable YouTube Data API v3")
        logging.info("4. Create OAuth 2.0 credentials")
        logging.info("5. Download client_secrets.json")
        logging.info("6. Place it in the same directory as this script")
        return
    
    # Load video ideas from content strategy
    video_ideas = [
        "I Built an AI Agent That Sends 2,000 Cold Emails Per Day (100% Automated)",
        "How to Build an Autonomous Cold Email System (Step-by-Step Tutorial)",
        "$0 to 2,000 Emails/Day in 7 Days (AI Agent Challenge)",
        "I Let an AI Agent Run My Cold Email for 30 Days - Here's What Happened",
        "The TRUTH About Sending 2,000 Cold Emails Per Day",
        "Apollo.io + Instantly.ai + Inframail = Unlimited Leads (Automation Tutorial)",
        "How to Get 600 Qualified Leads Per Day (Apollo.io Automation)",
        "Inframail vs. Regular Email: Which Gets Better Deliverability?",
        "I Spent $0 on Cold Email Infrastructure (Here's How)",
        "Cold Email Dashboard: Monitor 100 Accounts in Real-Time",
        "Building AI Agents with Python: Complete Beginner's Guide",
        "How to Deploy AI Agents on a VPS (DigitalOcean/Hetzner Tutorial)",
        "Building a Real-Time Dashboard for Your AI Agent",
        "AI Agent Architecture: How to Build Systems That Scale",
        "Automating Everything: Cron Jobs, Systemd, and Process Management",
        "I Built a Bible Study App with AI Commentary (100% Free)",
        "How I Used AI to Write Commentary for 7,543 Bible Verses",
        "Building a Bible App That Looks Like Bible.com (Design Tutorial)",
        "Free AI-Powered Bible Study Platform (Open Source)",
        "Sonship Theology Meets AI: The Future of Bible Study",
        "How to Automate Your Entire Sales Pipeline (AI Agents)",
        "I Automated My Business with AI Agents (Case Study)",
        "Building a CRM with AI: Never Lose a Lead Again",
        "AI Agents vs. Virtual Assistants: Which is Better?",
        "How I Replaced 3 Employees with AI Agents",
        "Docker + Caddy + PostgreSQL: The Perfect AI Agent Stack",
        "API Integration Masterclass: Apollo, Instantly, Inframail",
        "Building Bulletproof AI Agents: Error Handling & Monitoring",
        "Credit-Safe API Calls: Never Waste Money Again",
        "Reverse Proxy Deep Dive: Caddy for AI Agents",
        "How Much Money Can You Make with Cold Email Automation?",
        "Selling AI Agents as a Service (SaaS Business Model)",
        "I Built a $10K/Month AI Agent Business (Here's How)",
        "White-Label AI Agents: Build Once, Sell Forever",
        "The Real Cost of Running AI Agents (Complete Breakdown)",
        "AI Agents for Agencies: Automate Client Outreach",
        "AI Agents for SaaS Founders: Get Your First 100 Customers",
        "AI Agents for Coaches & Consultants: Fill Your Calendar",
        "AI Agents for Real Estate: Automate Lead Generation",
        "AI Agents for E-commerce: Abandoned Cart Recovery",
        "I Let AI Run My Business for 30 Days (Full Experiment)",
        "AI Agent vs. Human: Who's Better at Cold Email?",
        "This AI Agent Made Me $50K in 90 Days",
        "I Built an AI Employee (And It's Better Than Me)",
        "The AI Agent That Replaced My Sales Team",
        "AI Agents 101: Complete Beginner's Course",
        "Python for AI Agents: Learn by Building",
        "API Mastery: Build AI Agents That Actually Work",
        "DevOps for AI Agents: Deploy Like a Pro",
        "Building Production-Ready AI Agents (Advanced)"
    ]
    
    # Generate full metadata
    logging.info(f"\n📝 Generating metadata for {len(video_ideas)} videos...")
    videos = generate_video_metadata(video_ideas)
    
    # Save to file for review
    with open('youtube_videos_metadata.json', 'w') as f:
        json.dump(videos, f, indent=2)
    logging.info("💾 Saved metadata to youtube_videos_metadata.json")
    
    # Ask for confirmation
    print(f"\n⚠️  About to schedule {len(videos)} livestreams on your YouTube channel")
    print(f"   Starting: Tomorrow at 10:00 AM")
    print(f"   Frequency: Every 3 days")
    print(f"   Duration: ~{len(videos) * 3} days total")
    
    confirm = input("\nProceed? (yes/no): ").strip().lower()
    
    if confirm == 'yes':
        # Schedule all videos
        scheduled = agent.schedule_video_series(videos)
        
        logging.info(f"\n🎉 SUCCESS! Scheduled {len(scheduled)} videos")
        logging.info(f"📅 Check your schedule: youtube_schedule.json")
        logging.info(f"📺 View in YouTube Studio: https://studio.youtube.com/")
    else:
        logging.info("❌ Cancelled by user")
    
    # List upcoming broadcasts
    logging.info("\n📋 Current upcoming broadcasts:")
    agent.list_upcoming_broadcasts()


if __name__ == '__main__':
    main()

