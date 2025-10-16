# YouTube Automation Agent - Complete Setup Guide

This guide will help you deploy the YouTube automation agent that creates and schedules livestreams automatically.

---

## 🎯 What This Agent Does

The YouTube Automation Agent will:

1. **Authenticate** with your YouTube channel using OAuth 2.0
2. **Create scheduled livestreams** for all 60 video ideas
3. **Generate full metadata** (titles, descriptions, tags)
4. **Schedule automatically** (every 3 days starting tomorrow)
5. **Run continuously** on your VPS
6. **Monitor and log** all activities

---

## 📋 Prerequisites

- ✅ YouTube channel (must be verified for live streaming)
- ✅ Google Cloud account (free tier is fine)
- ✅ Hostinger VPS access
- ✅ Basic command line knowledge

---

## 🚀 Step 1: Set Up Google Cloud Project

### 1.1 Create Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Name it: `YouTube Automation Agent`
4. Click "Create"

### 1.2 Enable YouTube Data API v3

1. In the project, go to "APIs & Services" → "Library"
2. Search for "YouTube Data API v3"
3. Click on it and press "Enable"

### 1.3 Create OAuth 2.0 Credentials

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. If prompted, configure the OAuth consent screen:
   - User Type: **External**
   - App name: `YouTube Automation Agent`
   - User support email: Your email
   - Developer contact: Your email
   - Scopes: Add these:
     - `https://www.googleapis.com/auth/youtube`
     - `https://www.googleapis.com/auth/youtube.force-ssl`
     - `https://www.googleapis.com/auth/youtube.upload`
   - Test users: Add your Google account email
   - Click "Save and Continue"

4. Back to "Create OAuth client ID":
   - Application type: **Desktop app**
   - Name: `YouTube Agent Desktop Client`
   - Click "Create"

5. Download the JSON file:
   - Click "Download JSON"
   - Rename it to `client_secrets.json`
   - Save it securely

---

## 🖥️ Step 2: Deploy to VPS

### 2.1 Prepare Files

On your local machine:

```bash
# Make deployment script executable
chmod +x deploy_youtube_agent.sh

# Run deployment
./deploy_youtube_agent.sh
```

### 2.2 Upload OAuth Credentials

```bash
# Upload client_secrets.json to VPS
sshpass -p 'Kidessa231.@#' scp client_secrets.json root@31.97.145.136:/root/youtube_agent/
```

---

## 🔐 Step 3: Initial Authentication

### 3.1 SSH into VPS

```bash
ssh root@31.97.145.136
# Password: Kidessa231.@#
```

### 3.2 Run Agent for First Time

```bash
cd /root/youtube_agent
python3 youtube_automation_agent.py
```

### 3.3 Complete OAuth Flow

The script will:
1. Open a browser window (or give you a URL)
2. Ask you to sign in to Google
3. Request permissions for YouTube access
4. Save the token for future use

**Important:** You need to do this step manually the first time!

If you're on a headless server, you'll see a URL like:
```
Please visit this URL to authorize this application: https://accounts.google.com/o/oauth2/auth?...
```

Copy this URL and open it on your local computer, then:
1. Sign in to your Google account
2. Click "Allow" to grant permissions
3. Copy the authorization code
4. Paste it back into the terminal

---

## 📅 Step 4: Schedule Videos

### 4.1 Review Metadata

Before scheduling, review the generated metadata:

```bash
cat youtube_videos_metadata.json | less
```

### 4.2 Run Scheduling

```bash
python3 youtube_automation_agent.py
```

When prompted:
```
⚠️  About to schedule 50 livestreams on your YouTube channel
   Starting: Tomorrow at 10:00 AM
   Frequency: Every 3 days
   Duration: ~150 days total

Proceed? (yes/no):
```

Type `yes` and press Enter.

### 4.3 Verify Schedule

Check the generated schedule:

```bash
cat youtube_schedule.json | jq
```

Or visit [YouTube Studio](https://studio.youtube.com/) → Live → Manage

---

## 🤖 Step 5: Run as Service (Optional)

### 5.1 Start Service

```bash
systemctl start youtube-agent
systemctl status youtube-agent
```

### 5.2 Enable Auto-Start

```bash
systemctl enable youtube-agent
```

### 5.3 View Logs

```bash
# Real-time logs
tail -f /root/youtube_agent/youtube_agent.log

# Error logs
tail -f /root/youtube_agent/youtube_agent_error.log
```

---

## 📊 Step 6: Monitor & Manage

### 6.1 View Scheduled Broadcasts

```python
from youtube_automation_agent import YouTubeAutomationAgent

agent = YouTubeAutomationAgent()
agent.authenticate()
agent.list_upcoming_broadcasts()
```

### 6.2 YouTube Studio

Visit [YouTube Studio](https://studio.youtube.com/) to:
- View all scheduled livestreams
- Edit metadata
- Add custom thumbnails
- Monitor analytics

---

## 🎨 Step 7: Customize (Optional)

### 7.1 Edit Video Metadata

Edit `youtube_automation_agent.py` and modify the `generate_video_metadata()` function:

```python
def generate_video_metadata(video_ideas: List[str]) -> List[Dict]:
    # Customize description template
    description = f"""Your custom description here..."""
    
    # Customize tags
    common_tags = ['Your', 'Custom', 'Tags']
    
    # Customize scheduling
    videos.append({
        'title': idea,
        'description': description,
        'tags': common_tags,
        'days_between': 7  # Schedule every 7 days instead of 3
    })
```

### 7.2 Change Schedule

Modify the `schedule_video_series()` call:

```python
# Start scheduling from a specific date
start_date = datetime.datetime(2025, 11, 1, 10, 0, 0)
agent.schedule_video_series(videos, start_date=start_date)
```

---

## 🔧 Troubleshooting

### Issue: "Authentication failed"

**Solution:**
1. Check that `client_secrets.json` is in the correct directory
2. Verify the file is valid JSON
3. Make sure you enabled YouTube Data API v3
4. Try deleting `token.pickle` and re-authenticating

### Issue: "Quota exceeded"

**Solution:**
- YouTube API has daily quota limits (10,000 units/day)
- Creating a broadcast costs ~1,600 units
- You can create ~6 broadcasts per day
- Solution: Schedule in batches over multiple days

### Issue: "Channel not eligible for live streaming"

**Solution:**
1. Verify your YouTube channel
2. Enable live streaming in YouTube Studio
3. Wait 24 hours after verification

### Issue: "Invalid credentials"

**Solution:**
1. Regenerate OAuth credentials in Google Cloud Console
2. Download new `client_secrets.json`
3. Delete old `token.pickle`
4. Re-authenticate

---

## 📈 Best Practices

### 1. Test First

Before scheduling all 50 videos:
1. Test with 1-2 videos first
2. Verify they appear correctly in YouTube Studio
3. Check metadata, schedule, and settings

### 2. Stagger Scheduling

Instead of scheduling all at once:
- Schedule 10 videos per day
- This avoids hitting API quotas
- Gives you time to review each batch

### 3. Add Custom Thumbnails

After scheduling:
1. Create custom thumbnails for each video
2. Upload them in YouTube Studio
3. Thumbnails dramatically increase click-through rates

### 4. Monitor Analytics

Track performance:
- Which titles get most views?
- Which descriptions get best engagement?
- Adjust future videos based on data

---

## 🎯 Video Content Strategy

### Recommended Schedule

**Month 1: Foundation & Authority**
- Week 1: "I Built an AI Agent That Sends 2,000 Cold Emails Per Day"
- Week 2: "How to Build an Autonomous Cold Email System (Tutorial)"
- Week 3: "$0 to 2,000 Emails/Day in 7 Days (Challenge)"
- Week 4: "I Let an AI Agent Run My Cold Email for 30 Days"

**Month 2: Education & Value**
- Technical tutorials
- API integrations
- System architecture
- Best practices

**Month 3: Results & Monetization**
- Case studies
- Revenue breakdowns
- Business models
- Client results

### Content Types

1. **Results Videos** (Highest views)
   - "I made $X with..."
   - "X days of..."
   - "Here's what happened..."

2. **Tutorial Videos** (Evergreen)
   - "How to..."
   - "Step-by-step..."
   - "Complete guide..."

3. **Comparison Videos** (High engagement)
   - "X vs Y"
   - "Which is better?"
   - "The truth about..."

4. **Case Studies** (Authority building)
   - "I automated..."
   - "Case study..."
   - "Real results..."

---

## 📞 Support & Resources

### Documentation
- [YouTube Data API](https://developers.google.com/youtube/v3)
- [YouTube Live Streaming API](https://developers.google.com/youtube/v3/live)
- [OAuth 2.0 Guide](https://developers.google.com/youtube/v3/guides/authentication)

### Tools
- [YouTube Studio](https://studio.youtube.com/)
- [Google Cloud Console](https://console.cloud.google.com/)
- [API Explorer](https://developers.google.com/youtube/v3/live/docs)

### Community
- [GitHub Discussions](https://github.com/mikee-ai/autonomous-lead-gen-system/discussions)
- [YouTube Creator Community](https://support.google.com/youtube/community)

---

## ✅ Checklist

Before going live, make sure you've:

- [ ] Created Google Cloud project
- [ ] Enabled YouTube Data API v3
- [ ] Created OAuth 2.0 credentials
- [ ] Downloaded client_secrets.json
- [ ] Deployed agent to VPS
- [ ] Completed initial authentication
- [ ] Tested with 1-2 videos
- [ ] Reviewed all metadata
- [ ] Scheduled all videos
- [ ] Verified in YouTube Studio
- [ ] Created custom thumbnails
- [ ] Set up monitoring/logging
- [ ] Documented your process

---

## 🎉 You're Ready!

Your YouTube automation agent is now set up and ready to manage your channel!

**What happens next:**
1. Agent creates scheduled livestreams
2. You prepare content for each stream
3. Videos go live automatically
4. You monitor performance and adjust
5. Rinse and repeat!

**Good luck with your YouTube channel! 🚀**

---

**Questions?** Open an issue on GitHub or check the documentation.

